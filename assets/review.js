/* Blumer Homes — steveedit review mode.
   Activates ONLY with ?review=<key>. Normal visitors see nothing.
   Easy edits: click any text block to edit in place (inline markup preserved
   via a sanitized allowlist: strong, em, b, i, a[href], br);
   click any image to replace (client-side WebP compress <400KB, aspect kept, never crops).
   Every edit saves as a SUGGESTION (before/after, page, selector, who, timestamp)
   shown with a highlight + Undo. Nothing is applied directly.
   Selectors anchor to stable data-rv-id="<page>-<n>" attributes committed into the
   HTML (cssPath is only a fallback).
   Bigger edits: "Add text block below" / "Remove this block" per section —
   saved as suggestions (dashed outline = add, strike-through = remove).
   Risky edits (prices, $, %, legal/terms, stats/years, deletion) require "Why?".
   Ariana side: ?review=<key>&me=<adminkey> — Keep/Change/Reject + Apply approved
   (adminKey is sent with privileged calls; the server enforces REVIEW_ADMIN_KEY).
   If the server can't be reached, suggestions queue in localStorage and retry
   on every page load and every 60s. We never say "sent" unless the server
   returned ok.
   Mobile first: one-thumb, big targets, sticky Done bar clears the home bar. No emojis.
*/
(function(){
'use strict';
/* ---------- config ---------- */
var API=(new URLSearchParams(location.search).get('api')||'https://superagent-bd01ce0e.base44.app/functions/insight');
var QS=new URLSearchParams(location.search);
var KEY=QS.get('review');
if(!KEY)return;                                  // silent for normal visitors
var SITE='blumer-homes-review';
var ADMINKEY=QS.get('me')||'';                   // ?me=<adminkey> = Ariana/admin
var IS_ADMIN=!!ADMINKEY;
var PAGE=(location.pathname.split('/').pop()||'index.html').replace(/\.html$/,'')||'index';
var EDITQS='?review='+encodeURIComponent(KEY)+(IS_ADMIN?'&me='+encodeURIComponent(ADMINKEY):'');

/* ---------- state ---------- */
var me=localStorage.getItem('rv-who')||(IS_ADMIN?'Ariana':'Steve');
var editMode=false;
var picking=false;          // waiting for element tap
var pickKind=null;          // 'text' | 'image'
var activeEl=null;          // element being edited
var origState=null;         // {text|html|src} before editing
var overlays={};            // id -> {el,kind,orig,chip}
var sugs=[];                // server suggestions
var localSugs=[];           // unsent (queued in localStorage, retried)
var comments=[];            // comment threads (pins)
var editingBlock=false;
var addBlockEl=null;
var sentCount=0;            // suggestions the server accepted this session

/* ---------- utils ---------- */
function $(s){return document.querySelector(s)}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function nowISO(){return new Date().toISOString()}
function tsLabel(iso){try{return new Date(iso).toLocaleString()}catch(e){return iso}}
function toast(msg){var t=$('#rv-toast');if(!t)return;t.textContent=msg;t.classList.add('show');clearTimeout(t._h);t._h=setTimeout(function(){t.classList.remove('show')},3200)}

/* ---------- storage fallback (server unreachable) ---------- */
try{localSugs=JSON.parse(localStorage.getItem('rv-local-sugs')||'[]')}catch(e){localSugs=[]}
function saveLocal(){try{localStorage.setItem('rv-local-sugs',JSON.stringify(localSugs))}catch(e){}}

/* ---------- API (site & key always in the query string) ---------- */
function qsk(){return 'site='+encodeURIComponent(SITE)+'&key='+encodeURIComponent(KEY)}
function apiGet(action){return fetch(API+'?action='+action+'&'+qsk()).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()})}
function postJSON(action,obj){
  return fetch(API+'?action='+action+'&'+qsk(),{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(obj)})
    .then(function(r){if(!r.ok)throw new Error(r.status);return r.json()});
}
var UPLOAD_API=API.replace(/\/insight(\?.*)?$/,'/reviewUpload');
/* photos go to public storage first; the suggestion keeps only the photo's link */
function withUploadedPhoto(ev){
  var d=ev.imageBase64||'';
  if(d.indexOf('data:image/')!==0)return Promise.resolve(ev);
  return fetch(UPLOAD_API+'?site='+encodeURIComponent(SITE)+'&key='+encodeURIComponent(KEY),
    {method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({image:d})})
    .then(function(r){return r.json()})
    .then(function(j){
      if(!j||!j.url)throw new Error('upload failed');
      ev.imageBase64=j.url; if(ev.type==='image')ev.after=j.url;
      return ev;
    });
}
function postSuggestion(s){
  var ev={page:PAGE,selector:s.selector||'',type:s.type||s.kind||'text',
    before:s.before||'',after:s.after||'',author:me,why:s.why||'',
    imageBase64:s.imageBase64||s.image||null,risky:!!s.risky,rvid:s.rvid||''};
  return withUploadedPhoto(ev).then(function(e){return postJSON('suggest',e)})
    .then(function(j){sentCount++;return {ok:true,id:(j&&j.suggestion&&j.suggestion.id)||j.id||('srv-'+Date.now().toString(36))}})
    .catch(function(){queueLocal(ev);return {local:true,id:ev.id}});
}
function queueLocal(ev){
  ev._local=true;ev.id=ev.id||('loc-'+Date.now().toString(36));
  if(localSugs.indexOf(ev)===-1){localSugs.push(ev);saveLocal()}
}
/* retry queued suggestions: every page load + every 60s */
function retryLocal(){
  if(!localSugs.length)return Promise.resolve();
  var still=[];
  var chain=Promise.resolve();
  localSugs.forEach(function(ev){
    chain=chain.then(function(){
      var copy={};for(var k in ev){if(k==='_local'||k==='id')continue;copy[k]=ev[k]}
      return withUploadedPhoto(copy).then(function(e){return postJSON('suggest',e)})
        .then(function(j){sentCount++;var nid=(j&&j.suggestion&&j.suggestion.id)||ev.id;remapOverlay(ev.id,nid)})
        .catch(function(){still.push(ev)});
    });
  });
  return chain.then(function(){if(still.length!==localSugs.length){localSugs=still;saveLocal()}});
}
function remapOverlay(oldId,newId){
  if(oldId===newId||!overlays[oldId])return;
  overlays[newId]=overlays[oldId];delete overlays[oldId];
  overlays[newId].chip.setAttribute('data-sug-id',newId);
}
function postUpdate(id,status){
  var body={id:id,status:status,author:me};
  if(ADMINKEY)body.adminKey=ADMINKEY;
  return postJSON('suggest-update',body);
}
function postComment(text,sel){
  var body={page:PAGE,selector:sel||'system',author:me,text:text,ts:nowISO()};
  if(ADMINKEY&&(text==='APPLY-APPROVED'||text.indexOf('RESTORE ')===0))body.adminKey=ADMINKEY;
  return postJSON('comment',body);
}
function loadAll(){
  return apiGet('suggestions').then(function(j){sugs=(j&&j.suggestions)||[]}).catch(function(){sugs=[]})
    .then(function(){return apiGet('comments').then(function(j){comments=(j&&j.comments)||[]}).catch(function(){comments=[]})});
}

/* ---------- risky detection ---------- */
var RISKY=/\$|price|pricing|cost|fee|fees|deposit|refund|guarantee|warrant|legal|terms|contract|insurance|permit|\d+\s?%|\b(19|20)\d{2}\b|\b\d+\s?(years|yrs)\b/i;
function risky(t){return RISKY.test(t||'')}

/* ---------- selector helpers (data-rv-id first, cssPath fallback) ---------- */
function rvSelector(el){
  if(!el||el===document.body)return null;
  if(el.getAttribute){var id=el.getAttribute('data-rv-id');if(id)return '[data-rv-id="'+id+'"]'}
  var p=el.parentElement?rvSelector(el.parentElement):null;
  return p||cssPath(el);
}
function cssPath(el){
  if(!el||el===document.body)return'body';
  var parts=[];
  while(el&&el!==document.body&&parts.length<5){
    var p=el.parentElement;if(!p)break;
    var sibs=Array.prototype.filter.call(p.children,function(c){return c.tagName===el.tagName});
    var idx=sibs.indexOf(el);
    parts.unshift(el.tagName.toLowerCase()+(sibs.length>1?':nth-of-type('+(idx+1)+')':''));
    if(el.id){parts.unshift('#'+el.id);break}
    el=p;
  }
  return parts.join('>');
}
function resolveSel(sel){
  if(!sel||sel==='system'||sel==='body')return sel==='body'?document.body:null;
  try{var el=document.querySelector(sel);return el||null}catch(e){return null}
}

/* ---------- inline-markup editing (sanitized allowlist) ---------- */
var INLINE_OK=/^(STRONG|EM|B|I|A|BR|SPAN)$/;
function hasInlineMarkup(el){
  return !!(el&&el.children&&el.children.length&&Array.prototype.some.call(el.children,function(c){return INLINE_OK.test(c.tagName)}));
}
function sanitizeHTML(html){
  var t=document.createElement('template');t.innerHTML=String(html==null?'':html);
  (function walk(node){
    Array.prototype.slice.call(node.childNodes).forEach(function(n){
      if(n.nodeType===8){node.removeChild(n);return}           // strip comments
      if(n.nodeType!==1)return;                                 // keep text
      if(!INLINE_OK.test(n.tagName)){                           // unwrap disallowed tags
        while(n.firstChild)node.insertBefore(n.firstChild,n);
        node.removeChild(n);return;
      }
      Array.prototype.slice.call(n.attributes).forEach(function(a){n.removeAttribute(a.name)});
      if(n.tagName==='A'){
        var href=n.getAttribute('href')||'';
        if(/^(https?:|mailto:|sms:|tel:|#|\/)/i.test(href)&&!/\sjavascript:/i.test(href))n.setAttribute('href',href);
      }
      walk(n);
    });
  })(t.content);
  return t.innerHTML;
}
function setEdited(el,html){el.innerHTML=sanitizeHTML(html)}

/* ---------- find editable text block ---------- */
var UISEL='#rv-savebar,.rv-addblock,#rv-bar,#rv-box,#rv-th,#rv-panel,#rv-sug,#rv-why,#rv-done,.rv-stools,.rv-chip,.rv-pin,#rv-toast,.rv-cnt';
function textBlock(t){
  var el=t;
  while(el&&el!==document.body){
    if(el.closest&&el.closest(UISEL))return null;
    var tag=el.tagName.toLowerCase();
    var leaf=['p','h1','h2','h3','h4','h5','h6','li','figcaption','blockquote','td','th','summary','dt','dd','a','span','b','strong','em','small','label','div'].indexOf(tag)!==-1;
    if(leaf&&el.textContent.trim()&&!el.querySelector('div,p,ul,ol,section,img,svg,canvas,table,form,button'))return el;
    el=el.parentElement;
  }
  return null;
}

/* ============================================================
   STYLES
============================================================ */
var st=document.createElement('style');
st.textContent=
'#rv-bar{position:fixed;left:12px;bottom:calc(12px + env(safe-area-inset-bottom,0px));z-index:2147483000;display:flex;gap:6px;align-items:center;background:#10131A;color:#fff;padding:8px 10px;border-radius:12px;font:600 12px/1 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.3);max-width:calc(100vw - 24px);flex-wrap:wrap}'+
'#rv-bar .rv-t{opacity:.85;letter-spacing:.2px}'+
'.rv-b{background:#1E2530;color:#fff;border:1px solid #39414F;border-radius:8px;padding:7px 10px;font:600 12px/1 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;cursor:pointer;min-height:32px}'+
'.rv-b.on{background:#FF6B2C;border-color:#FF6B2C;color:#10131A}'+
'.rv-b.rv-p{background:#2E7D5B;border-color:#2E7D5B}'+
'.rv-n{background:#39414F;border-radius:999px;padding:4px 8px;font-size:11px}'+
'#rv-box{position:fixed;z-index:2147483001;display:none;width:min(92vw,320px);background:#fff;color:#10131A;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35);font:500 13px/1.4 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}'+
'#rv-box .rv-bx-in{padding:12px}'+
'#rv-box b{display:block;margin-bottom:8px;font-size:13px}'+
'#rv-tx,#rv-sg,#rv-why{width:100%;box-sizing:border-box;border:1px solid #D9D5CC;border-radius:8px;padding:8px;font:inherit;margin-bottom:8px;background:#FAFAF7}'+
'#rv-sg{margin-bottom:0}'+
'.rv-who{font-size:11px;color:#6B7280;margin:8px 0}'+
'.rv-addphoto figcaption[contenteditable=true]:empty::before{content:attr(data-ph);color:#9CA3AF}'+
'.rv-addphoto.rv-addblock{outline:2px dashed #2E7D5B;outline-offset:6px;border-radius:12px}'+
'[id^="rv-"] textarea,[id^="rv-"] input[type=text],[id^="rv-"] input:not([type]){color:#10131A!important;-webkit-text-fill-color:#10131A!important;background:#fff!important;font:400 16px/1.4 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif!important;opacity:1!important;letter-spacing:normal!important;text-transform:none!important}'+
'[id^="rv-"] textarea::placeholder,[id^="rv-"] input::placeholder{color:#9CA3AF!important;-webkit-text-fill-color:#9CA3AF!important}'+
'#rv-box *{letter-spacing:normal;text-transform:none;line-height:1.35}'+
'#rv-box b,#rv-box a,#rv-box .rv-who b{display:inline!important;margin:0!important;padding:0!important;font-size:inherit!important}'+
'#rv-box .rv-who{display:block;font-size:13px!important;color:#6B7280;margin:10px 0!important}'+
'#rv-box .rv-btns{display:flex;gap:10px;margin-top:6px}'+
'#rv-box .rv-btns button{min-height:44px;padding:10px 18px!important;font:600 15px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif!important}'+
'#rv-box .rv-bx-in{padding:14px}'+
'@media (max-width:640px){#rv-box{left:8px!important;right:8px!important;width:auto!important;top:auto!important;bottom:calc(8px + env(safe-area-inset-bottom,0px));max-height:70vh;overflow:auto}}'+
'.rv-btns{display:flex;gap:8px}'+
'#rv-th{position:fixed;z-index:2147483001;display:none;width:min(92vw,320px);max-height:60vh;overflow:auto;background:#fff;color:#10131A;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35);font:500 13px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;padding:12px;box-sizing:border-box}'+
'#rv-th .rv-msg{border-top:1px solid #ECE9E2;padding:8px 0}'+
'#rv-th .rv-msg:first-child{border-top:0;padding-top:0}'+
'#rv-th .rv-h{font-size:11px;color:#6B7280;display:flex;gap:6px;justify-content:space-between}'+
'#rv-th .rv-a{font-weight:700}'+
'#rv-th .rv-sg{background:#FFF4ED;border:1px solid #FFD9C2;border-radius:8px;padding:6px 8px;margin-top:4px;font-size:12px}'+
'#rv-th .rv-st{display:inline-block;background:#2E7D5B;color:#fff;border-radius:999px;padding:2px 8px;font-size:10px;font-weight:700;letter-spacing:.3px}'+
'#rv-th .rv-st.asked{background:#B45309}#rv-th .rv-st.ariana{background:#7C3AED}#rv-th .rv-st.live{background:#2E7D5B}#rv-th .rv-st.wait{background:#1E2530}'+
'#rv-th textarea{width:100%;box-sizing:border-box;border:1px solid #D9D5CC;border-radius:8px;padding:7px;font:inherit;margin-top:8px;background:#FAFAF7}'+
'.rv-pin{position:absolute;z-index:2147483002;width:26px;height:26px;border-radius:50% 50% 50% 4px;background:#FF6B2C;color:#10131A;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.35);font:800 12px/22px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;text-align:center;cursor:pointer;transform:translate(-4px,-26px);padding:0}'+
'.rv-pin.pending{background:#FF6B2C}'+
'.rv-pin.kept{background:#2E7D5B}'+
'.rv-pin.change{background:#B45309}'+
'.rv-pin.reject{background:#DC2626}'+
'body.rv-picking *{cursor:crosshair !important}'+
'body.rv-picking a,body.rv-picking button{pointer-events:auto !important}'+
'.rv-hover{outline:2px dashed #FF6B2C !important;outline-offset:2px}'+
'#rv-panel{position:fixed;z-index:2147483001;right:12px;top:12px;display:none;width:min(92vw,340px);max-height:70vh;overflow:auto;background:#fff;color:#10131A;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35);font:500 12px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;padding:12px;box-sizing:border-box}'+
'#rv-panel h4{margin:0 0 8px;font-size:13px}'+
'#rv-panel .rv-ver{border-top:1px solid #ECE9E2;padding:8px 0}'+
'#rv-panel .rv-ver b{font-size:12px}'+
'#rv-panel .rv-meta{color:#6B7280;font-size:11px}'+
'#rv-panel button{margin-top:4px;margin-right:6px}'+
'.rv-risky-notice{background:#FEF3C7;border:1px solid #FCD34D;border-radius:8px;padding:8px;margin:8px 0;font-size:12px;color:#92400E;margin-bottom:4px}'+
'@media (max-width:480px){#rv-bar{left:8px;right:8px;max-width:none;bottom:calc(8px + env(safe-area-inset-bottom,0px))}#rv-panel{left:8px;right:8px;width:auto;top:8px}}';
document.head.appendChild(st);

/* ============================================================
   UI SHELL
============================================================ */
var bar=document.createElement('div');
bar.id='rv-bar';
bar.innerHTML=
 '<span class="rv-t">Review</span>'+
 '<button id="rv-c" class="rv-b" type="button">Comment</button>'+
 '<button id="rv-e" class="rv-b" type="button">Edit</button>'+
 '<button id="rv-s" class="rv-b" type="button">Show comments</button>'+
 '<button id="rv-h" class="rv-b" type="button">History</button>'+
 '<span id="rv-n" class="rv-n">0</span>';
document.body.appendChild(bar);
var box=document.createElement('div');
box.id='rv-box';
document.body.appendChild(box);
var thread=document.createElement('div');
thread.id='rv-th';
document.body.appendChild(thread);
var panel=document.createElement('div');
panel.id='rv-panel';
document.body.appendChild(panel);

/* ============================================================
   MODES
============================================================ */
function pickStart(){commentMode=true;document.body.classList.add('rv-picking');$('#rv-c').classList.add('on');
  var cw=document.querySelector('.cw');if(cw)cw.style.display='none';}
function pickStop(){commentMode=false;document.body.classList.remove('rv-picking');$('#rv-c').classList.remove('on');
  var cw=document.querySelector('.cw');if(cw)cw.style.display='';}

function editStart(){
  editMode=true;
  picking=true;pickKind='text';
  document.body.classList.add('rv-editing');
  $('#rv-e').classList.add('on');
  $('#rv-c').style.display='none';
  $('#rv-s').style.display='none';
  $('#rv-h').style.display='none';
  var done=document.createElement('div');
  done.id='rv-done';
  done.innerHTML='<button class="rv-b rv-p" id="rv-donebtn" type="button">Done editing</button>';
  document.body.appendChild(done);
  $('#rv-donebtn').onclick=editStop;
  addSectionTools();
}
function editStop(){
  editMode=false;picking=false;
  document.body.classList.remove('rv-editing');
  $('#rv-e').classList.remove('on');
  $('#rv-c').style.display='';$('#rv-s').style.display='';$('#rv-h').style.display='';
  var d=$('#rv-done');if(d)d.remove();
  removeSectionTools();
  if(localSugs.length)toast('Not sent yet, saved on this device. Will retry.');
  else if(sentCount)toast('Suggestions sent for approval.');
  else toast('No changes saved.');
}

/* ============================================================
   SECTION TOOLS  ("Add text block below" / "Remove this block")
============================================================ */
function addSectionTools(){
  Array.prototype.forEach.call(document.querySelectorAll('section,footer'),function(sec){
    if(sec.closest('#rv-bar,#rv-box,#rv-th,#rv-panel,#rv-sug,#rv-done'))return;
    sec.classList.add('rv-sec');
    var tools=document.createElement('div');
    tools.className='rv-stools';
    tools.innerHTML='<button class="rv-st rv-add" type="button">+ Text</button><button class="rv-st rv-addimg" type="button">+ Photo</button><button class="rv-st rv-del" type="button">Remove</button>';
    sec.appendChild(tools);
    tools.querySelector('.rv-add').onclick=function(ev){ev.stopPropagation();startAdd(sec)};
    tools.querySelector('.rv-addimg').onclick=function(ev){ev.stopPropagation();startAddPhoto(sec)};
    tools.querySelector('.rv-del').onclick=function(ev){ev.stopPropagation();startRemove(sec)};
  });
}
function removeSectionTools(){
  Array.prototype.forEach.call(document.querySelectorAll('.rv-stools'),function(t){t.remove()});
  Array.prototype.forEach.call(document.querySelectorAll('.rv-sec'),function(s){s.classList.remove('rv-sec')});
}

/* --- add --- */
function startAdd(sec){
  var p=document.createElement('p');
  p.className='rv-addblock';
  p.contentEditable='true';
  p.setAttribute('data-ph','Type the new text here');
  var wrap=sec.querySelector('.wrap')||sec;
  wrap.appendChild(p);
  p.focus();
  addBlockEl={el:p,sec:sec,sel:rvSelector(sec)};
  showSaveBar('Save new block',function(){
    var txt=p.textContent.trim();
    if(!txt){toast('Type the text first.');return}
    var rec={selector:addBlockEl.sel,kind:'add',before:'',after:txt,risky:false};
    submitSuggestion(rec,function(id){
      p.classList.remove('rv-addblock');p.contentEditable='false';
      p.classList.add('rv-added');
      attachChip(p,id,'add',{});
    });
    hideSaveBar();addBlockEl=null;
  },function(){p.remove();hideSaveBar();addBlockEl=null});
}

/* --- add photo (scaled only, never cropped) --- */
function makePhotoBlock(src,cap){
  var fig=document.createElement('figure');
  fig.className='rv-addphoto';
  fig.innerHTML='<img alt="" style="display:block;width:100%;height:auto;max-height:none;object-fit:contain;border-radius:12px"><figcaption style="margin-top:8px;font-size:15px;color:#555;outline:none"></figcaption>';
  fig.querySelector('img').src=src;
  var c=fig.querySelector('figcaption'); if(cap)c.textContent=cap;
  return fig;
}
function startAddPhoto(sec){
  var inp=document.createElement('input');
  inp.type='file';inp.accept='image/*';
  inp.onchange=function(){
    var f=inp.files[0];if(!f)return;
    compress(f,function(dataUrl,bytes){
      if(bytes>400*1024){toast('Could not get under 400 KB. Try a smaller photo.');return}
      var wrap=sec.querySelector('.wrap')||sec;
      var fig=makePhotoBlock(dataUrl,'');
      fig.classList.add('rv-addblock');
      var cap=fig.querySelector('figcaption');
      cap.contentEditable='true';cap.setAttribute('data-ph','Optional caption (tap to type)');
      wrap.appendChild(fig);
      fig.scrollIntoView({behavior:'smooth',block:'center'});
      var sel=rvSelector(sec);
      showSaveBar('Save new photo',function(){
        var txt=cap.textContent.trim();
        var rec={selector:sel,kind:'add',before:'',after:txt||'[photo]',image:dataUrl,risky:false};
        submitSuggestion(rec,function(id){
          fig.classList.remove('rv-addblock');cap.contentEditable='false';
          fig.classList.add('rv-added');
          attachChip(fig,id,'add',{});
        });
        hideSaveBar();
      },function(){fig.remove();hideSaveBar()});
    });
  };
  inp.click();
}

/* --- remove --- */
function startRemove(sec){
  var label=(sec.querySelector('h1,h2,h3,h4')||sec).textContent.trim().slice(0,80);
  askWhy('Remove this section?',label,function(why){
    var rec={selector:rvSelector(sec),kind:'remove',before:label,after:'',risky:true,why:why};
    submitSuggestion(rec,function(id){
      sec.classList.add('rv-removed');
      attachChip(sec,id,'remove',{});
    });
  });
}

/* ============================================================
   SAVE BAR (Save / Discard while editing)
============================================================ */
function showSaveBar(saveLabel,onSave,onCancel){
  hideSaveBar();
  var sb=document.createElement('div');
  sb.id='rv-savebar';
  sb.innerHTML='<button class="rv-b rv-p" id="rv-sb-save" type="button">'+esc(saveLabel)+'</button>'+
    '<button class="rv-b" id="rv-sb-no" type="button">Discard</button>';
  document.body.appendChild(sb);
  $('#rv-sb-save').onclick=onSave;
  $('#rv-sb-no').onclick=onCancel;
}
function hideSaveBar(){var sb=$('#rv-savebar');if(sb)sb.remove()}

/* ============================================================
   WHY MODAL
============================================================ */
function askWhy(title,context,onOk){
  var w=document.createElement('div');
  w.id='rv-why';
  w.innerHTML='<div class="rv-why-card">'+
    '<b>'+esc(title)+'</b>'+
    (context?'<div class="rv-why-ctx">'+esc(context)+'</div>':'')+
    '<div class="rv-risky-notice">This touches pricing, legal, stats, or removes content. Say why so Ariana can check it.</div>'+
    '<textarea id="rv-why-t" rows="3" maxlength="300" placeholder="Why is this change needed?"></textarea>'+
    '<div class="rv-btns"><button class="rv-b rv-p" id="rv-why-ok" type="button" disabled>Save suggestion</button>'+
    '<button class="rv-b" id="rv-why-no" type="button">Cancel</button></div></div>';
  document.body.appendChild(w);
  var ta=$('#rv-why-t'),ok=$('#rv-why-ok');
  ta.addEventListener('input',function(){ok.disabled=!ta.value.trim()});
  ta.focus();
  ok.onclick=function(){var v=ta.value.trim();if(!v)return;w.remove();onOk(v)};
  $('#rv-why-no').onclick=function(){w.remove()};
  // Close on backdrop click
  w.addEventListener('click',function(ev){if(ev.target===w)w.remove()});
}

/* ============================================================
   EDIT PICKING (tap to edit text / image)
============================================================ */
document.addEventListener('click',function(ev){
  if(!editMode||!picking||editingBlock)return;
  var t=ev.target;
  if(t.closest(UISEL)||t.closest('.rv-stools'))return;
  ev.preventDefault();ev.stopPropagation();
  if(t.tagName==='IMG'){openImageEdit(t);return}
  var tb=textBlock(t);
  if(!tb){toast('Tap a text block or image to edit.');return}
  startTextEdit(tb);
},true);

function startTextEdit(el){
  editingBlock=true;
  activeEl=el;
  var inline=hasInlineMarkup(el);
  origState=inline?{html:el.innerHTML}:{text:el.textContent};
  el.setAttribute('contenteditable','true');
  el.classList.add('rv-active');
  el.addEventListener('paste',plainPaste);
  el.focus();
  showSaveBar('Save change',function(){
    if(inline){
      var after=el.innerHTML.trim(),before=origState.html.trim();
      if(after===before){cancelTextEdit();return}
      var riskyNow=risky(el.textContent)||risky(origState.text||'');
      finishTextEdit(after,before,riskyNow,true);
    }else{
      var afterT=el.textContent.trim(),beforeT=origState.text.trim();
      if(afterT===beforeT){cancelTextEdit();return}
      var riskyNowT=risky(beforeT)||risky(afterT);
      finishTextEdit(afterT,beforeT,riskyNowT,false);
    }
  },cancelTextEdit);
}
function cancelTextEdit(){
  if(activeEl){
    activeEl.removeAttribute('contenteditable');
    activeEl.classList.remove('rv-active');
    activeEl.removeEventListener('paste',plainPaste);
    if(origState){if(origState.html!=null)activeEl.innerHTML=origState.html;else activeEl.textContent=origState.text}
  }
  activeEl=null;origState=null;editingBlock=false;
  hideSaveBar();
}
function finishTextEdit(after,before,isRisky,wasInline){
  var el=activeEl,sel=rvSelector(el);
  el.removeAttribute('contenteditable');
  el.classList.remove('rv-active');
  el.removeEventListener('paste',plainPaste);
  activeEl=null;origState=null;editingBlock=false;
  hideSaveBar();
  var rec={selector:sel,kind:'text',before:before,after:after,risky:isRisky,inline:!!wasInline};
  var apply=function(){
    if(wasInline)setEdited(el,after);else el.textContent=after;
    el.classList.add('rv-edited');
    attachChip(el,idOf,'text',wasInline?{html:before}:{text:before});
  };
  var idOf='';
  if(isRisky){
    askWhy('This edit looks risky',String(before).slice(0,80),function(why){
      rec.why=why;
      submitSuggestion(rec,function(id){idOf=id;apply()});
    });
  }else{
    submitSuggestion(rec,function(id){idOf=id;apply()});
  }
}
function plainPaste(e){
  e.preventDefault();
  var txt=(e.clipboardData||window.clipboardData).getData('text/plain');
  document.execCommand('insertText',false,txt);
}

/* ============================================================
   IMAGE EDIT (WebP <400KB, aspect kept, never crops)
============================================================ */
function openImageEdit(img){
  var sel=rvSelector(img),origSrc=img.getAttribute('src')||'';
  var inp=document.createElement('input');
  inp.type='file';inp.accept='image/*';
  inp.onchange=function(){
    var f=inp.files[0];if(!f)return;
    compress(f,function(dataUrl,bytes){
      if(bytes>400*1024){toast('Could not get under 400 KB. Try a smaller photo.');return}
      img.src=dataUrl;
      var rec={selector:sel,kind:'image',before:origSrc,after:dataUrl,image:dataUrl,risky:false};
      submitSuggestion(rec,function(id){
        attachChip(img,id,'image',{src:origSrc});
      });
    });
  };
  inp.click();
}
function compress(file,cb){
  var url=URL.createObjectURL(file);
  var img=new Image();
  img.onload=function(){
    var w=img.naturalWidth,h=img.naturalHeight;
    var max=1600;
    var scale=Math.min(1,max/Math.max(w,h));
    var cw=Math.max(1,Math.round(w*scale)),ch=Math.max(1,Math.round(h*scale));
    var cv=document.createElement('canvas');cv.width=cw;cv.height=ch;
    cv.getContext('2d').drawImage(img,0,0,cw,ch);   // scale only, never crop
    URL.revokeObjectURL(url);
    var q=0.85,data='';
    (function attempt(){
      data=cv.toDataURL('image/webp',q);
      if(data.indexOf('data:image/webp')!==0)data=cv.toDataURL('image/jpeg',q); // Safari fallback
      var bytes=Math.round((data.length-data.indexOf(',')-1)*0.75);
      if(bytes<=400*1024||q<=0.35){cb(data,bytes);return}
      q-=0.1;attempt();
    })();
  };
  img.src=url;
}

/* ============================================================
   SUGGESTION SUBMIT
============================================================ */
function submitSuggestion(rec,cb){
  rec.page=PAGE;
  postSuggestion(rec).then(function(res){
    if(res&&res.local){
      toast('Not sent yet, saved on this device. Will retry.');
      if(cb)cb(res.id);
      return;
    }
    toast('Saved as suggestion. Waiting for Ariana.');
    if(cb)cb(res.id);
  });
}

/* ============================================================
   OVERLAY CHIPS + UNDO
============================================================ */
function attachChip(el,id,kind,orig){
  el.classList.add('rv-marked');
  var chip=document.createElement('button');
  chip.type='button';
  chip.className='rv-chip';
  chip.textContent='Undo';
  chip.setAttribute('data-sug-id',id);
  chip.onclick=function(ev){
    ev.stopPropagation();
    undoSug(id,el,kind,orig,chip);
  };
  el.style.position=el.style.position||'relative';
  el.appendChild(chip);
  overlays[id]={el:el,kind:kind,orig:orig,chip:chip};
}
function undoSug(id,el,kind,orig,chip){
  if(kind==='text'){if(orig&&orig.html!=null)el.innerHTML=sanitizeHTML(orig.html);else el.textContent=(orig&&orig.text)||''}
  if(kind==='image')el.src=orig.src;
  if(kind==='add')el.remove();
  if(kind==='remove')el.classList.remove('rv-removed');
  el.classList.remove('rv-marked','rv-edited','rv-added');
  chip.remove();
  delete overlays[id];
  if(id.indexOf('loc-')!==0){
    postUpdate(id,'undone').catch(function(){});
  }else{
    localSugs=localSugs.filter(function(s){return s.id!==id});saveLocal();
  }
  toast('Undone. Suggestion withdrawn.');
}

/* re-apply pending suggestions after reload */
function applyServerOverlays(){
  sugs.forEach(function(s){
    var kind=s.type||s.kind;
    if(s.status!=='pending')return;
    if(s.page!==PAGE)return;
    if(overlays[s.id])return;
    var el=resolveSel(s.selector);
    if(!el)return;
    if(kind==='text'&&s.after){
      if(hasInlineMarkup(el))setEdited(el,s.after);else el.textContent=s.after;
      el.classList.add('rv-edited');attachChip(el,s.id,'text',{text:s.before||el.textContent});
    }
    else if(kind==='image'&&(s.imageBase64||s.after)){el.src=s.imageBase64||s.after;attachChip(el,s.id,'image',{src:s.before||el.src})}
    else if(kind==='add'){
      var w=el.querySelector('.wrap')||el, blk;
      if(s.imageBase64){blk=makePhotoBlock(s.imageBase64,s.after&&s.after!=='[photo]'?s.after:'')}
      else{blk=document.createElement('p');blk.textContent=s.after||''}
      blk.classList.add('rv-added');w.appendChild(blk);attachChip(blk,s.id,'add',{});
    }
    else if(kind==='remove'){el.classList.add('rv-removed');attachChip(el,s.id,'remove',{})}
  });
}

/* ============================================================
   COMMENT MODE (pins + threads, unchanged behaviour)
============================================================ */
var commentMode=false;

var selPin=null;
document.addEventListener('click',function(ev){
  if(!commentMode||editMode)return;
  var t=ev.target;
  if(t.closest(UISEL))return;
  ev.preventDefault();ev.stopPropagation();
  selPin=t;
  openBox(t);
},true);

function openBox(target){
  var r=target.getBoundingClientRect();
  var bxa=$('#rv-box');
  bxa.style.display='block';
  if(window.innerWidth>640){
    var left=r.left; if(left+330>window.innerWidth-8)left=window.innerWidth-338;
    bxa.style.left=Math.max(8,left)+'px';
    bxa.style.top=Math.min(Math.max(8,r.top-10),window.innerHeight-260)+'px';
    bxa.style.bottom='';
  } else {
    var vv=window.visualViewport;
    var place=function(){if(bxa.style.display==='none'){vv&&vv.removeEventListener('resize',place);vv&&vv.removeEventListener('scroll',place);return}
      var kb=vv?Math.max(0,window.innerHeight-vv.height-vv.offsetTop):0; bxa.style.bottom=(8+kb)+'px';};
    if(vv){vv.addEventListener('resize',place);vv.addEventListener('scroll',place)}
    setTimeout(place,50); setTimeout(place,400);
  }
  var sel=rvSelector(target)||cssPath(target)||'body';
  var before=target.tagName==='IMG'?(target.getAttribute('alt')||''):(target.textContent||'').trim().slice(0,200);
  bxa.innerHTML='<div class="rv-bx-in">'+
    '<b>Comment</b>'+
    '<textarea id="rv-tx" rows="3" maxlength="500" placeholder="What should change here?"></textarea>'+
    '<div class="rv-who">Posting as <b>'+esc(me)+'</b> · <a href="#" id="rv-who-change">change</a></div>'+
    '<div class="rv-btns"><button id="rv-ok" class="rv-b rv-p" type="button">Save</button>'+
    '<button id="rv-no" class="rv-b" type="button">Cancel</button></div></div>';
  $('#rv-tx').focus();
  $('#rv-ok').onclick=function(){
    var txt=$('#rv-tx').value.trim();if(!txt)return;
    postComment(txt,sel).then(function(){
      bxa.style.display='none';
      return loadAll();
    }).then(renderComments);
  };
  $('#rv-no').onclick=function(){bxa.style.display='none'};
  $('#rv-who-change').onclick=function(e){e.preventDefault();var v=prompt('Posting as:',me);if(v){me=v.slice(0,20);localStorage.setItem('rv-who',me);location.reload()}};
}

function renderComments(){
  Array.prototype.forEach.call(document.querySelectorAll('.rv-pin'),function(p){p.remove()});
  comments.forEach(function(c,i){
    var t=resolveSel(c.selector);
    if(!t)return;
    var p=document.createElement('button');
    p.type='button';p.className='rv-pin';p.textContent=String(i+1);
    p.setAttribute('aria-label','Comment '+(i+1));
    var r=t.getBoundingClientRect();
    p.style.left=Math.round(window.scrollX+r.left+r.width*0.5)+'px';
    p.style.top=Math.round(window.scrollY+r.top-12)+'px';
    p.onclick=function(ev){ev.stopPropagation();openThread(c)};
    document.body.appendChild(p);
  });
  $('#rv-n').textContent=String(comments.length);
}

function openThread(c){
  var t=$('#rv-th');
  var reps=comments.filter(function(x){return x.reply_to===c.id});
  var html='<div style="display:flex;justify-content:space-between;align-items:center"><b>Comment</b><button type="button" class="rv-b" id="rv-tx">Close</button></div>';
  [c].concat(reps).forEach(function(m){
    html+='<div class="rv-msg"><div class="rv-h"><span class="rv-a">'+esc(m.author||m.who||'')+'</span><span>'+tsLabel(m.ts)+'</span></div><div>'+esc(m.text)+'</div></div>';
  });
  html+='<textarea id="rv-rep" rows="2" maxlength="500" placeholder="Reply..."></textarea>'+
    '<div class="rv-btns" style="margin-top:6px"><button type="button" class="rv-b rv-p" id="rv-send">Reply</button></div>';
  t.innerHTML=html;t.style.display='block';
  $('#rv-tx').onclick=function(){t.style.display='none'};
  $('#rv-send').onclick=function(){
    var v=$('#rv-rep').value.trim();if(!v)return;
    postComment(v,c.selector||'system').then(loadAll).then(function(){openThread(c)});
  };
}

/* ============================================================
   ARIANA PANEL (keep/change/reject need the admin key)
============================================================ */
function openAriana(){
  var p=$('#rv-sug');
  if(!p){
    p=document.createElement('div');p.id='rv-sug';document.body.appendChild(p);
  }
  var all=sugs.concat(localSugs);
  var pending=all.filter(function(s){return s.status==='pending'||s.status==='local'});
  var html='<div class="rv-sug-hd"><b>Suggestions ('+pending.length+' pending)</b>'+
    '<div class="rv-btns">'+(IS_ADMIN?'<button class="rv-b rv-p" id="rv-apply" type="button">Apply approved</button>':'')+
    '<button class="rv-b" id="rv-sug-x" type="button">Close</button></div></div>';
  if(!pending.length)html+='<div class="rv-sug-empty">No pending suggestions.</div>';
  pending.forEach(function(s){
    var kind=s.type||s.kind;
    var kb=kind==='text'?'Text':kind==='image'?'Image':kind==='add'?'Add block':kind==='remove'?'Remove block':kind;
    html+='<div class="rv-sug-row">'+
      '<span class="rv-sug-kind">'+esc(kb)+'</span>'+
      '<div class="rv-sug-page">'+esc(s.page||PAGE)+' · '+esc((s.selector||'').slice(0,40))+'</div>'+
      (kind==='image'?'<img class="rv-sug-img" src="'+esc(s.after||'')+'" alt="suggested">':'')+
      (s.before?'<div class="rv-sug-ba"><b>Before</b> '+esc(String(s.before).slice(0,120))+'</div>':'')+
      (s.after&&kind!=='image'?'<div class="rv-sug-ba"><b>After</b> '+esc(String(s.after).slice(0,120))+'</div>':'')+
      (s.why?'<div class="rv-sug-why"><b>Why</b> '+esc(s.why)+'</div>':'')+
      '<div class="rv-sug-meta">'+esc(s.author||s.who||'')+' · '+tsLabel(s.ts)+(s._local?' · on this device':'')+'</div>'+
      '<div class="rv-btns">'+
      (IS_ADMIN?
        '<button class="rv-b rv-p" data-id="'+esc(s.id)+'" data-st="keep" type="button">Keep</button>'+
        '<button class="rv-b" data-id="'+esc(s.id)+'" data-st="change" type="button">Change</button>'+
        '<button class="rv-b" data-id="'+esc(s.id)+'" data-st="reject" type="button">Reject</button>':
        '<span class="rv-sug-meta">Waiting for Ariana</span>')+
      '</div></div>';
  });
  p.innerHTML=html;
  p.style.display='block';
  $('#rv-sug-x').onclick=function(){p.style.display='none'};
  var ap=$('#rv-apply');
  if(ap)ap.onclick=function(){
    if(!pending.length){toast('Nothing to apply.');return}
    if(!confirm('Apply all suggestions marked Keep? This creates a new version.'))return;
    postComment('APPLY-APPROVED','system').then(function(){
      toast('Apply queued. New version builds shortly.');
      p.style.display='none';
    }).catch(function(){toast('Could not queue apply. Check connection.')});
  };
  Array.prototype.forEach.call(p.querySelectorAll('[data-st]'),function(b){
    b.onclick=function(){
      var id=b.getAttribute('data-id'),stt=b.getAttribute('data-st');
      if(id.indexOf('loc-')===0){
        localSugs=localSugs.filter(function(s){return s.id!==id});saveLocal();
        toast('Marked '+stt+' (local).');
        openAriana();
        return;
      }
      postUpdate(id,stt).then(function(){toast('Marked '+stt+'.');openAriana()})
        .catch(function(){toast('Not allowed — this needs the admin key.')});
    };
  });
}

/* ============================================================
   HISTORY PANEL
============================================================ */
var versions=[];
function openHistory(){
  var p=$('#rv-panel');
  if(p.style.display==='block'){p.style.display='none';return}
  fetch('https://api.github.com/repos/ari-builds/blumer-homes-review/commits?per_page=30')
    .then(function(r){return r.json()})
    .then(function(vs){versions=vs||[];renderHistory();p.style.display='block'});
}
function renderHistory(){
  var p=$('#rv-panel');
  var html='<div style="display:flex;justify-content:space-between;align-items:center"><h4 style="margin:0">Version history</h4><button type="button" class="rv-b" id="rv-hx">Close</button></div>';
  if(!versions.length)html+='<div class="rv-ver">Loading versions...</div>';
  versions.forEach(function(v,i){
    var m=(v.commit.message||'').split('\n')[0];
    html+='<div class="rv-ver"><b>'+esc(m.slice(0,60))+'</b>'+
      '<div class="rv-meta">'+tsLabel(v.commit.author.date)+' · '+v.sha.slice(0,7)+'</div>'+
      '<div class="rv-btns">'+
      '<button type="button" class="rv-b" onclick="window.open(\'https://ari-builds.github.io/blumer-homes-review/'+EDITQS+'&v='+v.sha+'\',\'_blank\')">Preview</button>'+
      (i>0&&IS_ADMIN?'<button type="button" class="rv-b" data-restore="'+v.sha+'">Restore</button>':'')+
      '</div></div>';
  });
  p.innerHTML=html;
  $('#rv-hx').onclick=function(){p.style.display='none'};
  Array.prototype.forEach.call(p.querySelectorAll('[data-restore]'),function(b){
    b.onclick=function(){
      var sha=b.getAttribute('data-restore');
      postComment('RESTORE '+sha,'system').then(function(){toast('Restore queued.')})
        .catch(function(){toast('Could not queue restore. Check connection.')});
    };
  });
}

/* ============================================================
   STYLES (edit mode)
============================================================ */
var st2=document.createElement('style');
st2.textContent=
'#rv-done{position:fixed;left:0;right:0;bottom:0;z-index:2147483006;background:#10131A;padding:12px 16px calc(12px + env(safe-area-inset-bottom,0px));display:flex;justify-content:center;border-top:1px solid #39414F}'+
'#rv-done .rv-b{min-height:48px;min-width:200px;font-size:15px;border-radius:12px}'+
'#rv-savebar{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(76px + env(safe-area-inset-bottom,0px));z-index:2147483005;display:flex;gap:8px;background:#10131A;padding:8px;border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.3)}'+
'#rv-savebar .rv-b{min-height:44px}'+
'#rv-why{position:fixed;inset:0;z-index:2147483004;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:16px}'+
'.rv-why-card{background:#fff;color:#10131A;border-radius:14px;padding:16px;width:min(92vw,380px);font:500 13px/1.4 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}'+
'.rv-why-card b{display:block;margin-bottom:6px;font-size:14px}'+
'.rv-why-ctx{color:#6B7280;font-size:12px;margin-bottom:8px}'+
'#rv-why-t{width:100%;box-sizing:border-box;border:1px solid #D9D5CC;border-radius:8px;padding:10px;font:inherit;margin-bottom:10px;background:#FAFAF7;min-height:72px}'+
'.rv-stools{position:absolute;top:6px;right:6px;display:flex;gap:6px;z-index:2147482995}'+
'.rv-st{background:#10131A;color:#fff;border:1px solid #39414F;border-radius:8px;padding:8px 10px;font:700 12px/1 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;cursor:pointer;min-height:36px}'+
'.rv-st.rv-add{background:#2E7D5B;border-color:#2E7D5B}'+
'.rv-st.rv-del{background:#DC2626;border-color:#DC2626}'+
'.rv-sec{position:relative}'+
'body.rv-editing section,body.rv-editing footer{outline:1px dashed rgba(255,107,44,.35);outline-offset:4px}'+
'[contenteditable="true"].rv-active{outline:2px solid #2E7D5B !important;outline-offset:2px;cursor:text}'+
'[contenteditable="true"]:empty:before{content:attr(data-ph);color:#9CA3AF}'+
'.rv-addblock{min-height:44px;border:2px dashed #2E7D5B;border-radius:8px;padding:8px;margin:8px 0;font:inherit}'+
'.rv-added{border:2px dashed #2E7D5B;border-radius:8px;padding:8px;margin:8px 0}'+
'.rv-removed{position:relative;opacity:.55}'+
'.rv-removed:after{content:"Marked for removal";position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;justify-content:center;background:repeating-linear-gradient(45deg,rgba(220,38,38,.08),rgba(220,38,38,.08) 8px,transparent 8px,transparent 16px);color:#DC2626;font:700 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;pointer-events:none;z-index:5}'+
'.rv-marked{outline:2px solid #FF6B2C !important;outline-offset:2px}'+
'.rv-edited{outline:2px solid #FF6B2C !important;outline-offset:2px}'+
'.rv-chip{position:absolute;top:-14px;right:4px;background:#10131A;color:#fff;border:1px solid #39414F;border-radius:8px;padding:6px 10px;font:700 11px/1 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;cursor:pointer;z-index:2147482996;min-height:28px}'+
'#rv-sug{position:fixed;inset:0;z-index:2147483006;background:rgba(16,19,26,.6);display:none;overflow:auto;padding:16px;padding-bottom:calc(16px + env(safe-area-inset-bottom,0px));box-sizing:border-box}'+
'.rv-sug-hd{position:sticky;top:0;background:#10131A;color:#fff;padding:12px;border-radius:12px 12px 0 0;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}'+
'#rv-sug>*:not(.rv-sug-hd){background:#fff;margin:0;padding:12px;border:1px solid #ECE9E2;border-top:none}'+
'#rv-sug>*:last-child{border-radius:0 0 12px 12px}'+
'.rv-sug-empty{padding:16px;color:#6B7280;font:500 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}'+
'.rv-sug-row{font:500 13px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}'+
'.rv-sug-kind{display:inline-block;background:#1E2530;color:#fff;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700;margin-bottom:6px}'+
'.rv-sug-page{color:#6B7280;font-size:11px;margin-bottom:6px}'+
'.rv-sug-img{max-width:160px;max-height:100px;border-radius:8px;margin:6px 0;border:1px solid #ECE9E2}'+
'.rv-sug-ba{margin:4px 0;font-size:12px}'+
'.rv-sug-ba b{color:#FF6B2C}'+
'.rv-sug-why{background:#FFF8E1;border:1px solid #FCD34D;border-radius:8px;padding:6px 8px;margin:6px 0;font-size:12px}'+
'.rv-sug-why b{color:#92400E}'+
'.rv-sug-meta{color:#6B7280;font-size:11px;margin:6px 0}'+
'#rv-toast{position:fixed;left:50%;transform:translateX(-50%) translateY(20px);bottom:calc(140px + env(safe-area-inset-bottom,0px));z-index:2147483007;background:#10131A;color:#fff;padding:10px 16px;border-radius:10px;font:600 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;max-width:90vw}'+
'#rv-toast.show{opacity:1;transform:translateX(-50%) translateY(0)}';
document.head.appendChild(st2);

/* ============================================================
   WIRE BAR BUTTONS
============================================================ */
$('#rv-c').onclick=pickStart;
$('#rv-e').onclick=editMode?editStop:editStart;
$('#rv-h').onclick=openHistory;
var sugBtn=document.createElement('button');
sugBtn.id='rv-a';sugBtn.className='rv-b';sugBtn.type='button';
sugBtn.textContent=IS_ADMIN?'Suggestions':'My edits';
sugBtn.onclick=openAriana;
bar.insertBefore(sugBtn,$('#rv-h'));
var toastEl=document.createElement('div');
toastEl.id='rv-toast';
document.body.appendChild(toastEl);

/* ============================================================
   INIT
============================================================ */
retryLocal().then(function(){return loadAll()}).then(function(){renderComments();applyServerOverlays()});
setInterval(function(){retryLocal().then(function(){return loadAll()}).then(function(){renderComments();applyServerOverlays()})},60000);
})();
/* Blumer Homes review sandbox — live edit review mode.
   Activates ONLY with ?review=<key>. Everyone else sees nothing.
   Taps any element to leave a pin + comment. Comments live in the
   insight collector (type=comment). This is the review site copy:
   edits the robot applies land here, never on the official site. */
(function(){
'use strict';
var API='https://superagent-bd01ce0e.base44.app/functions/insight';
var qs=new URLSearchParams(location.search);
var KEY=qs.get('review');
if(!KEY)return; // silent for normal visitors
var SITE='blumer-homes';
var IS_ARIANA=qs.get('me')==='ariana';
var AUTHOR=null;
try{AUTHOR=localStorage.getItem('nc-review-author')}catch(e){}
if(!AUTHOR){AUTHOR=IS_ARIANA?'Ariana':'Steve';try{localStorage.setItem('nc-review-author',AUTHOR)}catch(e){}}
var PAGE=(location.pathname.split('/').pop()||'index.html');
if(PAGE==='' )PAGE='index.html';
var QS=new URLSearchParams(location.search);
if(QS.get('keep')){
  postComment({selector:'system',offsetX:0,offsetY:0,text:'KEEP-EDIT '+QS.get('keep'),author:'Ariana'});
  alert('Kept. Issue closed.');
}
if(QS.get('revert') && IS_ARIANA){
  postComment({selector:'system',offsetX:0,offsetY:0,text:'REVERT-OFFICIAL '+QS.get('revert'),author:'Ariana'});
  alert('Revert requested on official repo.');
}

// ---------- state ----------
var comments=[];      // loaded from API
var loopState={};     // .review/state.json (statuses + official pushes)
var pins={};          // comment id -> pin element
var commentMode=false;
var showAll=true;
var me={};
var selectedEl=null;
var activeThread=null;

function http(url,opt){return fetch(url,opt).then(function(r){return r.json()})}
function esc(s){return String(s||'').replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function saveAuthor(a){AUTHOR=a;try{localStorage.setItem('nc-review-author',a)}catch(e){}}
function elNum(n){return (Math.round(n*1000)/1000)}
function loadLoopState(){
  return http('https://raw.githubusercontent.com/ari-builds/blumer-homes-review/main/.review/state.json?t='+Date.now())
    .then(function(s){loopState=s||{};return loopState})
    .catch(function(){loopState={};return loopState});
}
function statusOf(c){
  var st=(loopState.comments||{})[c.id];
  return st?st.status:null;
}

// ---------- element anchoring ----------
function cssPath(el){
  if(!(el instanceof Element))return'';
  var parts=[];
  while(el&&el.nodeType===1&&el!==document.body){
    var s=el.tagName.toLowerCase();
    if(el.id){parts.unshift('#'+el.id);break;}
    var p=el.parentNode;
    if(p){
      var same=Array.prototype.filter.call(p.children,function(c){return c.tagName===el.tagName});
      if(same.length>1){s+=':nth-of-type('+(Array.prototype.indexOf.call(same,el)+1)+')'}
    }
    parts.unshift(s);
    el=el.parentElement;
  }
  return parts.join(' > ');
}
function resolveSel(sel){
  try{var e=document.querySelector(sel);return e||null}catch(e){return null}
}

// ---------- API ----------
function loadComments(){
  return http(API+'?action=comments&site='+SITE+'&key='+encodeURIComponent(KEY)+'&page='+encodeURIComponent(PAGE))
    .then(function(j){
      comments=(j&&j.comments)||[];
      return comments;
    })
    .catch(function(){comments=[];return comments});
}
function postComment(data){
  var ev={
    site:SITE,sessionId:'rv-'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),
    type:'comment',timestamp:Date.now(),pathname:PAGE,title:document.title,
    userAgent:navigator.userAgent,referrer:document.referrer||'direct',
    text:data.text,
    extra:{
      page:PAGE,selector:data.selector,offsetX:elNum(data.offsetX),offsetY:elNum(data.offsetY),
      text:data.text,suggested_text:data.suggested_text||'',
      author:data.author||AUTHOR,reply_to:data.reply_to||null,
      resolved:!!data.resolved,reviewed:data.reviewed||null,status:data.status||null
    }
  };
  // plain text body avoids CORS preflight (same as tracker)
  return fetch(API+'?action=events',{method:'POST',headers:{'Content-Type':'text/plain'},body:JSON.stringify({events:[ev]})})
    .then(function(r){return r.json()});
}

// ---------- UI shell ----------
var bar=document.createElement('div');
bar.id='rv-bar';
bar.innerHTML=
 '<span class="rv-t">Review mode</span>'+
 '<button id="rv-c" class="rv-b" type="button">Comment</button>'+
 '<button id="rv-s" class="rv-b" type="button">Show comments</button>'+
 '<button id="rv-h" class="rv-b" type="button">History</button>'+
 '<span id="rv-n" class="rv-n">0</span>';
document.body.appendChild(bar);
var box=document.createElement('div');
box.id='rv-box';
box.innerHTML='<div class="rv-bx-in"><b>Comment</b>'+
 '<textarea id="rv-tx" rows="3" maxlength="400" placeholder="What should change here?"></textarea>'+
 '<input id="rv-sg" maxlength="300" placeholder="Suggested new text (optional)">'+
 '<div class="rv-who">Posting as <b>'+esc(AUTHOR)+'</b>'+(IS_ARIANA?'':' · <a href="#" id="rv-who">change</a>')+'</div>'+
 '<div class="rv-btns"><button id="rv-ok" class="rv-b rv-p" type="button">Save</button>'+
 '<button id="rv-no" class="rv-b" type="button">Cancel</button></div></div>';
document.body.appendChild(box);
var thread=document.createElement('div');
thread.id='rv-th';
document.body.appendChild(thread);

// inject styles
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
'#rv-tx,#rv-sg{width:100%;box-sizing:border-box;border:1px solid #D9D5CC;border-radius:8px;padding:8px;font:inherit;margin-bottom:8px;background:#FAFAF7}'+
'#rv-sg{margin-bottom:0}'+
'.rv-who{font-size:11px;color:#6B7280;margin:8px 0}'+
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
'.rv-pin.res{background:#9CA3AF}'+
'.rv-pin.applied{background:#2E7D5B}'+
'.rv-pin.asked{background:#B45309}'+
'body.rv-picking *{cursor:crosshair !important}'+
'body.rv-picking a,body.rv-picking button{pointer-events:auto !important}'+
'.rv-hover{outline:2px dashed #FF6B2C !important;outline-offset:2px}'+
'#rv-panel{position:fixed;z-index:2147483001;right:12px;top:12px;display:none;width:min(92vw,340px);max-height:70vh;overflow:auto;background:#fff;color:#10131A;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35);font:500 12px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;padding:12px;box-sizing:border-box}'+
'#rv-panel h4{margin:0 0 8px;font-size:13px}'+
'#rv-panel .rv-ver{border-top:1px solid #ECE9E2;padding:8px 0}'+
'#rv-panel .rv-ver b{font-size:12px}'+
'#rv-panel .rv-meta{color:#6B7280;font-size:11px}'+
'#rv-panel button{margin-top:4px;margin-right:6px}'+
'@media (max-width:480px){#rv-bar{left:8px;right:8px;max-width:none;bottom:calc(8px + env(safe-area-inset-bottom,0px))}#rv-panel{left:8px;right:8px;width:auto;top:8px}}';
document.head.appendChild(st);

// ---------- pins ----------
function pinFor(c,idx){
  var p=document.createElement('button');
  p.type='button';
  p.className='rv-pin'+(c.resolved?' res':'')+(c.status==='applied'?' applied':'')+(c.status==='asked'?' asked':'');
  p.textContent=String(idx);
  p.setAttribute('aria-label','Comment '+idx);
  p.onclick=function(ev){ev.stopPropagation();openThread(c)};
  pins[c.id]=p;
  document.body.appendChild(p);
  placePin(c,p);
  return p;
}
function placePin(c,p){
  var t=resolveSel(c.selector);
  if(!t){p.style.display='none';return}
  var r=t.getBoundingClientRect();
  var sx=window.scrollX,sy=window.scrollY;
  p.style.display='block';
  p.style.left=Math.round(sx+r.left+(c.offsetX||0.5)*r.width)+'px';
  p.style.top=Math.round(sy+r.top+(c.offsetY||0.1)*r.height)+'px';
}
function renumberAndPlace(){
  // clear
  Object.keys(pins).forEach(function(k){if(pins[k])pins[k].remove()});
  pins={};
  var tops=comments.filter(function(c){return !c.reply_to});
  tops.forEach(function(c,i){
    var idx=i+1;
    var pin=pinFor(c,idx);
    // replies under same element share pin index via title
    var reps=comments.filter(function(r){return r.reply_to===c.id});
    if(reps.length&&pin)pin.title=reps.length+' replies';
  });
  $('#rv-n').textContent=String(tops.length);
}
var $=function(s){return document.querySelector(s)};
function placeAll(){
  comments.forEach(function(c){var p=pins[c.id];if(p)placePin(c,p)});
}
window.addEventListener('resize',function(){placeAll()});
window.addEventListener('scroll',function(){placeAll()},{passive:true});

// ---------- picking ----------
function pickStart(){
  commentMode=true;
  document.body.classList.add('rv-picking');
  $('#rv-c').classList.add('on');
  var cw=document.querySelector('.cw');if(cw)cw.style.display='none'; // hide chat pill
}
function pickStop(){
  commentMode=false;
  document.body.classList.remove('rv-picking');
  $('#rv-c').classList.remove('on');
  var cw=document.querySelector('.cw');if(cw)cw.style.display='';
}
document.addEventListener('click',function(ev){
  if(!commentMode)return;
  var t=ev.target;
  if(t.closest('#rv-bar')||t.closest('#rv-box')||t.closest('#rv-th')||t.closest('#rv-panel')||t.classList.contains('rv-pin'))return;
  ev.preventDefault();
  ev.stopPropagation();
  if(selectedEl)selectedEl.classList.remove('rv-hover');
  selectedEl=t;
  t.classList.add('rv-hover');
  openBox(t);
},true);
document.addEventListener('mouseover',function(ev){
  if(!commentMode)return;
  if(ev.target.closest('#rv-bar')||ev.target.closest('#rv-box')||ev.target.closest('#rv-th'))return;
  if(selectedEl&&selectedEl!==ev.target)selectedEl.classList.remove('rv-hover');
  selectedEl=ev.target;ev.target.classList.add('rv-hover');
},{passive:true});

function openBox(target){
  var r=target.getBoundingClientRect();
  var x=window.scrollX+r.left,y=window.scrollY+r.top;
  var bxa=$('#rv-box');
  bxa.style.display='block';
  var bw=bxa.offsetWidth,bh=bxa.offsetHeight;
  var left=Math.min(Math.max(8,x),window.scrollX+window.innerWidth-bw-8);
  var top=y-bh-10;if(top<window.scrollY+8)top=y+30;
  bxa.style.left=Math.round(left)+'px';bxa.style.top=Math.round(top)+'px';
  $('#rv-tx').value='';$('#rv-sg').value='';
  $('#rv-ok').onclick=function(){
    var txt=$('#rv-tx').value.trim();
    if(!txt){$('#rv-tx').focus();return}
    var sug=$('#rv-sg').value.trim();
    postComment({selector:cssPath(target),offsetX:0.5,offsetY:0.1,text:txt,suggested_text:sug,author:AUTHOR})
      .then(function(){bxa.style.display='none';return loadComments()})
      .then(renumberAndPlace);
  };
  $('#rv-no').onclick=function(){bxa.style.display='none';if(selectedEl)selectedEl.classList.remove('rv-hover')};
  $('#rv-tx').focus();
}

// ---------- thread ----------
function threadTop(){return comments.find(function(c){return c.id===activeThread})}
function repliesOf(id){return comments.filter(function(c){return c.reply_to===id})}
function statusLabel(c){
  var st=statusOf(c);
  if(st==='applied')return['applied','applied'];
  if(st==='asked')return['asked why','asked'];
  if(st==='ariana')return['needs ariana','ariana'];
  if(st==='live')return['live','live'];
  if(st==='clarify')return['needs more info',''];
  if(st==='failed')return['failed',''];
  if(c.approved)return['waiting for approval','wait'];
  return['new',''];
}
function openThread(c){
  activeThread=c.id;
  var t=$('#rv-th');
  var msg=[c].concat(repliesOf(c.id));
  var sl=statusLabel(c);
  var st=statusOf(c);
  var isApplied = st === 'applied';
  var isLive = st === 'live';
  var html='<div style="display:flex;justify-content:space-between;align-items:center"><b>Comment</b><button type="button" class="rv-b" id="rv-tx">Close</button></div>'+
   '<div class="rv-st '+sl[1]+'" style="margin:6px 0;display:inline-block">'+esc(sl[0])+'</div>';
  msg.forEach(function(m){
    html+='<div class="rv-msg"><div class="rv-h"><span class="rv-a">'+esc(m.author)+'</span><span>'+new Date(m.ts).toLocaleString()+'</span></div>'+
      '<div>'+esc(m.text)+'</div>'+
      (m.suggested_text?'<div class="rv-sg"><b>Suggested:</b> '+esc(m.suggested_text)+'</div>':'')+
      '</div>';
  });
  if(isApplied){
    html+='<div class="rv-btns" style="margin-top:6px;display:flex;gap:8px">'+
      '<button type="button" class="rv-b rv-p" id="rv-approve">Approve</button>'+
      '<button type="button" class="rv-b" id="rv-change">Change</button>'+
      '</div>';
  }else if(isLive){
    html+='<div style="margin-top:6px;color:#2E7D5B;font-size:12px">This change is live on the official site.</div>';
  }
  html+='<textarea id="rv-rep" rows="2" maxlength="400" placeholder="Reply..."></textarea>'+
   '<div class="rv-btns" style="margin-top:6px"><button type="button" class="rv-b rv-p" id="rv-send">Reply</button>'+
   (IS_ARIANA&&!c.resolved?'<button type="button" class="rv-b" id="rv-res">Mark resolved</button>':'')+
   '</div>';
  t.innerHTML=html;
  t.style.display='block';
  var pin=pins[c.id];
  if(pin){
    var pr=pin.getBoundingClientRect();
    var tw=t.offsetWidth;
    var l=pr.right+10+window.scrollX;
    if(l+tw>window.scrollX+window.innerWidth-8)l=pr.left-tw-10+window.scrollX;
    t.style.left=Math.max(8,Math.round(l-window.scrollX)+window.scrollX)+'px';
    t.style.top=Math.round(pr.top+window.scrollY)+'px';
  }else{
    t.style.left='16px';t.style.top='16px';
  }
  $('#rv-tx').onclick=function(){t.style.display='none';activeThread=null};
  var ap=$('#rv-approve');
  if(ap)ap.onclick=function(){
    postComment({selector:c.selector,offsetX:c.offsetX,offsetY:c.offsetY,text:'Approve',author:'Steve',reply_to:c.id})
      .then(function(){t.style.display='none';activeThread=null});
  };
  var ch=$('#rv-change');
  if(ch)ch.onclick=function(){$('#rv-rep').focus();$('#rv-rep').value='';};
  $('#rv-send').onclick=function(){
    var v=$('#rv-rep').value.trim();if(!v)return;
    postComment({selector:c.selector,offsetX:c.offsetX,offsetY:c.offsetY,text:v,author:AUTHOR,reply_to:c.id})
      .then(function(){return loadComments()}).then(function(){openThread(threadTop()||c)});
  };
  var rr=$('#rv-res');
  if(rr)rr.onclick=function(){
    postComment({selector:c.selector,offsetX:c.offsetX,offsetY:c.offsetY,text:c.text,author:AUTHOR,reply_to:c.reply_to,resolved:true})
      .then(function(){return loadComments()}).then(function(){renumberAndPlace();t.style.display='none'});
  };
}

// ---------- bar buttons ----------
$('#rv-c').onclick=function(){
  if(commentMode)pickStop();else pickStart();
};
$('#rv-s').onclick=function(){
  showAll=!showAll;
  this.classList.toggle('on',showAll);
  Object.keys(pins).forEach(function(k){
    if(pins[k])pins[k].style.visibility=showAll?'visible':'hidden';
  });
};
$('#rv-s').classList.add('on');
$('#rv-h').onclick=function(){openHistory()};

// ---------- who ----------
var whoA=$('#rv-who');
if(whoA)whoA.onclick=function(ev){
  ev.preventDefault();
  var v=prompt('Posting as:',AUTHOR);
  if(v){saveAuthor(v.slice(0,20));location.reload()}
};

// ---------- version history panel ----------
var versions=[];
function openHistory(){
  var p=$('#rv-panel');
  if(p&&p.style.display==='block'){p.style.display='none';return}
  Promise.all([
    fetch('https://api.github.com/repos/ari-builds/blumer-homes-review/commits?per_page=30').then(function(r){return r.json()}),
    loadLoopState()
  ]).then(function(res){
    versions=res[0]||[];
    renderHistory();
    p.style.display='block';
  });
}
function renderHistory(){
  var p=$('#rv-panel');
  if(!p){
    p=document.createElement('div');p.id='rv-panel';document.body.appendChild(p);
  }
  var st=(loopState.comments||{});
  var off=(loopState.official||[]);
  var html='<div style="display:flex;justify-content:space-between;align-items:center"><h4 style="margin:0">Version history</h4><button type="button" class="rv-b" id="rv-hx">Close</button></div>';
  if(!versions.length){html+='<div class="rv-ver">Loading versions…</div>'}
  versions.forEach(function(v,i){
    var m=v.commit.message.split('\n')[0];
    var steve=m.indexOf('Steve #')===0||m.indexOf('Steve approved')===0;
    var cid=null, whostatus='', who='';
    if(m.indexOf('Steve #')===0){
      var mm=m.match(/Steve #([^\s:]+)/);
      if(mm){cid=mm[1]; var cs=st[cid]; if(cs){who=' (Steve)'; whostatus=' · '+cs.status}}
    }else if(m.indexOf('Steve approved')===0){
      var mm=m.match(/Steve approved #([^\s:]+)/);
      if(mm){cid=mm[1]; var cs=st[cid]; if(cs){who=' (Steve approved)'; whostatus=' · '+cs.status}}
    }
    html+='<div class="rv-ver"><b>'+esc(m.slice(0,60))+'</b>'+
      '<div class="rv-meta">'+new Date(v.commit.author.date).toLocaleString()+' · '+v.sha.slice(0,7)+who+whostatus+'</div>'+
      '<div class="rv-btns">'+
      '<button type="button" class="rv-b" onclick="window.open(\'https://ari-builds.github.io/blumer-homes-review/?review='+KEY+'&v='+v.sha+'\',\'_blank\')">Preview</button>'+
      (i>0?'<button type="button" class="rv-b" data-sha="'+v.sha+'" data-act="restore">Restore</button>':'')+
      '</div></div>';
  });
  // Official pushes (Ariana only)
  if(IS_ARIANA && off.length){
    html+='<hr style="margin:12px 0;border:none;border-top:1px solid #ECE9E2"><h5 style="margin:0 0 6px">Official pushes</h5>';
    off.forEach(function(o){
      var m=o.summary||'Steve edit';
      html+='<div class="rv-ver"><b>'+esc(m)+'</b>'+
        '<div class="rv-meta">'+new Date(o.ts).toLocaleString()+' · '+o.sha.slice(0,7)+
        (o.revert_of?' · revert of '+o.revert_of.slice(0,7):'')+'</div>'+
        '<div class="rv-btns">'+
        '<button type="button" class="rv-b" onclick="window.open(\'https://ari-builds.github.io/blumer-homes-preview/?v='+o.sha+'\',\'_blank\')">Preview</button>'+
        '<button type="button" class="rv-b" data-sha="'+o.sha+'" data-act="revert-official">Revert</button>'+
        '</div></div>';
    });
  }
  html+='<div class="rv-btns" style="margin-top:10px"><button type="button" class="rv-b" id="rv-undo">Undo last change</button></div>';
  p.innerHTML=html;
  $('#rv-hx').onclick=function(){p.style.display='none'};
  $('#rv-undo').onclick=function(){
    if(!versions.length)return;
    var prev=versions[1];if(!prev)return;
    restoreTo(prev.sha);
  };
  Array.prototype.forEach.call(p.querySelectorAll('[data-act="restore"]'),function(b){
    b.onclick=function(){restoreTo(b.getAttribute('data-sha'))};
  });
  Array.prototype.forEach.call(p.querySelectorAll('[data-act="revert-official"]'),function(b){
    b.onclick=function(){
      var sha=b.getAttribute('data-sha');
      postComment({selector:'system',offsetX:0,offsetY:0,text:'REVERT-OFFICIAL '+sha,author:'Ariana'})
        .then(function(){b.textContent='Requested';b.disabled=true});
    };
  });
}
function restoreTo(sha){
  postComment({selector:'system',offsetX:0,offsetY:0,text:'RESTORE '+sha,author:AUTHOR})
    .then(function(){openHistory()});
}

// ---------- init ----------
loadLoopState();
loadComments().then(renumberAndPlace);
setInterval(function(){
  loadLoopState();
  loadComments().then(function(){renumberAndPlace();placeAll()})
},20000);
})();

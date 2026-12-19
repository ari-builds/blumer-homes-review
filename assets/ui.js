/* Shared site UI: mobile menu + chat assistant. Needs <body data-site="..."> */
(function(){
const d=document,site=d.body.dataset.site,API='https://superagent-bd01ce0e.base44.app/functions/siteChat';
const CFG={blumer:{name:'Blumer Homes',hi:"Hi, I'm Steve's assistant. Ask about building, costs or timelines.",chips:['Do you build duplexes?','How do the 3 ways to build work?','Do you work outside Calgary?'],cta:['Text 403-923-0015','sms:+14039230015']},
grandascension:{name:'Grand Ascension',hi:"Hi! Ask me how credit restoration works here.",chips:['When do I pay?','How does it work?','Do you serve Boston?'],cta:['Book a free review','contact.html']},
netclicks:{name:'NetClicks by Ari',hi:"Hi, I'm Ari's assistant. Ask about sites, leads or how we get paid.",chips:['How do result-based ads work?','What is Permit Watch?','Is this a fit for my business?'],cta:['Apply','apply.html']}}[site]||{name:'',hi:'Hi! How can I help?',chips:[],cta:['Contact','contact.html']};

/* ---- mobile menu ---- */
const nav=d.querySelector('header nav'),links=nav&&nav.querySelector('.links,.nl');
if(nav&&links){const b=d.createElement('button');b.className='burger';b.setAttribute('aria-label','Menu');b.setAttribute('aria-expanded','false');b.innerHTML='<i></i><i></i><i></i>';nav.appendChild(b);
  const m=d.createElement('div');m.className='mnav';m.innerHTML='<div class="mnav-in">'+[...links.querySelectorAll('a')].map((a,i)=>`<a href="${a.getAttribute('href')}" style="--i:${i}" class="${a.classList.contains('on')?'on':''}">${a.textContent}</a>`).join('')+`<a class="mnav-cta" style="--i:${links.children.length}" href="${CFG.cta[1]}">${CFG.cta[0]}</a></div>`;d.body.appendChild(m);
  const set=o=>{d.body.classList.toggle('menu-open',o);b.setAttribute('aria-expanded',o)};b.onclick=()=>set(!d.body.classList.contains('menu-open'));m.addEventListener('click',e=>{if(e.target.tagName==='A'||e.target===m)set(false)});d.addEventListener('keydown',e=>{if(e.key==='Escape')set(false)})}

/* ---- chat ---- */
const w=d.createElement('div');w.className='cw';w.innerHTML=`<button class="cw-btn" aria-label="Chat"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg><span>Ask a question</span></button>
<div class="cw-pan" role="dialog" aria-label="Chat"><div class="cw-top"><b>${CFG.name}</b><small><i></i>Usually replies instantly</small><button class="cw-x" aria-label="Close">×</button></div>
<div class="cw-log"></div><div class="cw-chips">${CFG.chips.map(c=>`<button>${c}</button>`).join('')}</div>
<form class="cw-in"><input placeholder="Type a question…" maxlength="500" aria-label="Message"><button aria-label="Send">➤</button></form><div class="cw-note">AI assistant. For anything important, <a href="${CFG.cta[1]}">${CFG.cta[0].toLowerCase()}</a>.</div></div>`;
d.body.appendChild(w);
const log=w.querySelector('.cw-log'),inp=w.querySelector('input'),hist=JSON.parse(sessionStorage.getItem('cw-'+site)||'[]');
const add=(r,t)=>{const p=d.createElement('div');p.className='m '+r;p.textContent=t;log.appendChild(p);log.scrollTop=log.scrollHeight;return p};
if(!hist.length)add('assistant',CFG.hi);else hist.forEach(m=>add(m.role,m.content));
const open=o=>{w.classList.toggle('open',o);if(o)setTimeout(()=>inp.focus(),200)};
w.querySelector('.cw-btn').onclick=()=>open(true);w.querySelector('.cw-x').onclick=()=>open(false);
async function send(t){t=t.trim();if(!t)return;w.querySelector('.cw-chips').style.display='none';add('user',t);hist.push({role:'user',content:t});inp.value='';
  const ty=add('assistant typing','');ty.innerHTML='<i></i><i></i><i></i>';
  try{const r=await fetch(API,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site,messages:hist})});const j=await r.json();ty.remove();const msg=j.reply||'Sorry, try the contact page.';add('assistant',msg);hist.push({role:'assistant',content:msg})}
  catch(e){ty.remove();add('assistant',"I can't connect right now. Please use the contact page.")}
  sessionStorage.setItem('cw-'+site,JSON.stringify(hist.slice(-20)))}
w.querySelector('form').onsubmit=e=>{e.preventDefault();send(inp.value)};w.querySelectorAll('.cw-chips button').forEach(c=>c.onclick=()=>send(c.textContent));
})();
/* smooth inertia scroll, same settings Azends uses (Lenis lerp .1) */
(function(){if(matchMedia('(prefers-reduced-motion: reduce)').matches||matchMedia('(pointer:coarse)').matches)return;const s=document.createElement('script');s.src='https://unpkg.com/lenis@1.1.13/dist/lenis.min.js';s.onload=()=>{const l=new Lenis({lerp:.1});const raf=t=>{l.raf(t);requestAnimationFrame(raf)};requestAnimationFrame(raf);window.__lenis=l};document.head.appendChild(s)})();
/* ---- mailto forms: validate, attempt mailto, show inline confirmation ---- */
(function(){
const d=document,TEL='sms:+14039230015';
const mailBody=h=>{try{const q=h.indexOf('?');return q<0?'':(new URLSearchParams(h.slice(q+1)).get('body')||'')}catch(e){return''}};
async function copyText(t){try{if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(t);return true}}catch(e){}
  const ta=d.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');ta.style.cssText='position:fixed;top:-1000px;left:-1000px;opacity:0';d.body.appendChild(ta);ta.select();let ok=false;try{ok=d.execCommand('copy')}catch(e){}ta.remove();return ok}
function panel(text){const p=d.createElement('div');p.className='f-confirm';p.setAttribute('role','status');
  p.innerHTML='<div class="f-check" aria-hidden="true">✓</div><h3>Your message is ready in your email app.</h3><p>If nothing opened, text Steve or copy your details and send them from any email or text.</p><a class="btn btn-cu" href="'+TEL+'">Text Steve: 403-923-0015</a><button type="button" class="btn f-copy">Copy my details</button>';
  const c=p.querySelector('.f-copy');c.addEventListener('click',async()=>{const ok=await copyText(text);const old=c.textContent;c.textContent=ok?'Copied':'Copy failed';c.classList.toggle('is-copied',ok);c.disabled=true;setTimeout(()=>{c.textContent=old;c.classList.remove('is-copied');c.disabled=false},1900)});
  return p}
function compose(form){const get=n=>{const el=form.elements[n];return el?String(el.value||'').trim():''};const lines=[];
  if(get('name'))lines.push('Name: '+get('name'));if(get('phone'))lines.push('Phone: '+get('phone'));if(get('type'))lines.push('Project: '+get('type'));if(get('lot'))lines.push('Lot: '+get('lot'));if(get('msg'))lines.push('\n'+get('msg'));
  return {body:lines.join('\n'),type:get('type')}}
function enhance(form){if(form.dataset.mailtoReady)return;form.dataset.mailtoReady='1';
  const required=[...form.querySelectorAll('[required]')];required.forEach(el=>el.addEventListener('input',()=>el.setCustomValidity('')));
  form.onsubmit=function(e){e.preventDefault();let ok=true;
    required.forEach(el=>{if(!el.value.trim()){el.setCustomValidity('Please fill in this field.');ok=false}else el.setCustomValidity('')});
    if(!ok||!form.checkValidity()){form.reportValidity();return}
    const c=compose(form),url='mailto:steve.blumer@gmail.com?subject='+encodeURIComponent('New project: '+c.type)+'&body='+encodeURIComponent(c.body);
    form.appendChild(panel(c.body));form.classList.add('f-sent');window.location.href=url}}
d.querySelectorAll('form#f').forEach(enhance);
const send=d.querySelector('a#send[href^="mailto:"]');
if(send&&!send.dataset.mailtoReady){send.dataset.mailtoReady='1';send.addEventListener('click',e=>{
  const href=send.getAttribute('href');if(!href||!/^mailto:/i.test(href))return;e.preventDefault();
  const mount=send.parentNode,body=mailBody(href);if(!mount.querySelector('.f-confirm'))mount.appendChild(panel(body));send.style.display='none';window.location.href=href})}
})();

/* Mobile polish: swipe the reviews carousel, hide floating buttons while a form or call button is on screen */
(()=>{const d=document;
d.querySelectorAll('.car').forEach(car=>{let x0=null,y0=0;const dots=car.parentElement.querySelector('.dots')||d.querySelector('.dots');
 const go=dir=>{if(!dots)return;const b=[...dots.children],i=b.findIndex(e=>e.classList.contains('on'));const n=(i+dir+b.length)%b.length;b[n]&&b[n].click()};
 car.addEventListener('touchstart',e=>{x0=e.touches[0].clientX;y0=e.touches[0].clientY},{passive:true});
 car.addEventListener('touchend',e=>{if(x0===null)return;const dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;if(Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy))go(dx<0?1:-1);x0=null});
 if(dots)dots.setAttribute('aria-label','Reviews');});
if(!('IntersectionObserver' in window))return;const seen=new Set();
const io=new IntersectionObserver(es=>{es.forEach(e=>e.isIntersecting?seen.add(e.target):seen.delete(e.target));d.body.classList.toggle('hide-floats',seen.size>0)},{threshold:.15});
d.querySelectorAll('form, main .btn[href^="sms:"], section .btn[href^="sms:"]').forEach(el=>{if(!el.closest('header,footer'))io.observe(el)});
})();

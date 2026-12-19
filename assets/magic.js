/* Shared custom animation engine. No libraries. Each block activates only if its markup exists. */
(function(){
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const cl=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2,easeO=t=>1-Math.pow(1-t,3);
const rnd=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};

/* 1. reveal (observes the parent for clipped images, which IntersectionObserver cannot see) */
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){(e.target._t||e.target).classList.add('in');io.unobserve(e.target)}}),{threshold:.12});
$$('.reveal,.rv,.bars,.curve,.map,.gauge').forEach(el=>io.observe(el));
$$('.clip').forEach(el=>{const p=el.parentElement;p._t=el;io.observe(p)});
$$('[data-count]').forEach(el=>{const o=new IntersectionObserver(es=>{if(!es[0].isIntersecting)return;o.disconnect();const end=+el.dataset.count;let t0=null;const step=ts=>{t0??=ts;const p=Math.min(1,(ts-t0)/1500);el.textContent=Math.round(end*easeO(p)).toLocaleString()+(el.dataset.suf||'');if(p<1)requestAnimationFrame(step)};requestAnimationFrame(step)});o.observe(el)});

/* 2. REBUILD: a photo (or screenshot) is built from a blueprint. Tiles fly in as line art, then colour rises from the foundation. */
$$('.rebuild').forEach(box=>{
  const cv=$('canvas',box),ctx=cv.getContext('2d'),A=new Image(),B=new Image();let ok=0;
  const stages=($('.rb-stages',box)||{children:[]}).children,mo=$('.rb-month',box),bar=$('.rb-bar i',box);
  A.src=box.dataset.color;B.src=box.dataset.blue;A.onload=B.onload=()=>{ok++;resize()};
  let W,H,D,cols,rows,tiles=[],cur=-1,tgt=0;
  function resize(){if(ok<2)return;const r=cv.getBoundingClientRect();D=Math.min(devicePixelRatio||1,2);W=cv.width=Math.round(r.width*D);H=cv.height=Math.round(r.height*D);
    cols=W>700*D?16:10;rows=Math.round(cols*H/W*1.0)||6;tiles=[];for(let i=0;i<cols*rows;i++)tiles.push({c:i%cols,r:(i/cols)|0,d:rnd(i)*.55+((i/cols|0)/rows)*.0,a:(rnd(i+9)-.5)*3.2,x:(rnd(i+3)-.5)*1.6,y:(rnd(i+5)-.2)*-1.4});draw(tgt,true)}
  function cover(img){const k=Math.max(W/img.width,H/img.height),sw=W/k,sh=H/k;return[(img.width-sw)/2,(img.height-sh)/2,sw,sh]}
  function draw(p){ctx.clearRect(0,0,W,H);const sb=cover(B),sa=cover(A),tw=W/cols,th=H/rows;
    ctx.fillStyle='#0e2a5c';ctx.fillRect(0,0,W,H);
    const p1=cl(p/.5);
    for(const t of tiles){const e=easeO(cl((p1-t.d)/.45));if(e<=0)continue;
      const dx=t.c*tw,dy=t.r*th;ctx.save();ctx.globalAlpha=e;ctx.translate(dx+tw/2+t.x*W*(1-e),dy+th/2+t.y*H*(1-e));ctx.rotate(t.a*(1-e));
      ctx.drawImage(B,sb[0]+t.c*sb[2]/cols,sb[1]+t.r*sb[3]/rows,sb[2]/cols,sb[3]/rows,-tw/2,-th/2,tw+1,th+1);ctx.restore()}
    /* blueprint grid fades as the build starts */
    const q=cl((p-.45)/.5),ge=1-q;ctx.strokeStyle='rgba(190,220,255,'+(.18*ge)+')';ctx.lineWidth=1;ctx.beginPath();
    for(let i=0;i<=cols;i++){ctx.moveTo(i*tw,0);ctx.lineTo(i*tw,H)}for(let j=0;j<=rows;j++){ctx.moveTo(0,j*th);ctx.lineTo(W,j*th)}ctx.stroke();
    if(q>0){const qq=ease(q),y=H*(1-qq);ctx.save();ctx.beginPath();ctx.rect(0,y,W,H-y);ctx.clip();ctx.drawImage(A,sa[0],sa[1],sa[2],sa[3],0,0,W,H);ctx.restore();
      if(q<1){const g=ctx.createLinearGradient(0,y-40*D,0,y+4*D);g.addColorStop(0,'rgba(255,190,80,0)');g.addColorStop(1,'rgba(255,190,80,.9)');ctx.fillStyle=g;ctx.fillRect(0,y-40*D,W,44*D);
        ctx.fillStyle='#ffd27a';ctx.fillRect(0,y,W,2*D);for(let i=0;i<9;i++){const x=(i+.5)*W/9;ctx.fillRect(x,y,1.5*D,26*D*Math.min(1,qq*3))}}}
    const m=Math.round(p*9);if(mo)mo.textContent=m;if(bar)bar.style.width=(p*100)+'%';
    const si=Math.min(stages.length-1,Math.floor(p*stages.length*.999));for(let i=0;i<stages.length;i++)stages[i].classList.toggle('on',i<=si)}
  function frame(){cur+=(tgt-cur)*.14;if(Math.abs(tgt-cur)<.0005)cur=tgt;if(ok>=2)draw(cur);requestAnimationFrame(frame)}
  function onS(){const r=box.getBoundingClientRect(),span=r.height-innerHeight*.9;tgt=cl(-r.top/Math.max(1,span))}
  addEventListener('scroll',onS,{passive:true});addEventListener('resize',()=>{resize();onS()});onS();requestAnimationFrame(frame)});

/* 3. WALKTHROUGH: scroll walks you room to room with a moving dot on the plan */
$$('.walk').forEach(w=>{const fr=$$('.wf',w),dot=$('.wdot',w),rooms=$$('.wroom',w),name=$('.wname',w),cap=$('.wcap',w),pts=fr.map(f=>[+f.dataset.x,+f.dataset.y]);
  function upd(){const r=w.getBoundingClientRect(),span=r.height-innerHeight;let p=cl(-r.top/Math.max(1,span))*(fr.length-.001);const i=Math.floor(p),f=p-i;
    fr.forEach((el,k)=>{const d=k-p;el.style.opacity=k===i?1-Math.max(0,f-.7)/.3:(k===i+1?Math.max(0,f-.7)/.3:0);el.firstElementChild.style.transform='scale('+(1.02+cl(1-Math.abs(d),0,1)*.1+f*(k===i?.05:0))+') translate('+((k===i?-f:1-f)*18)+'px,0)'});
    const a=pts[i],b=pts[Math.min(i+1,pts.length-1)],t=ease(cl(f*1.4));dot.style.left=(a[0]+(b[0]-a[0])*t)+'%';dot.style.top=(a[1]+(b[1]-a[1])*t)+'%';
    const cur=f>.5&&i+1<fr.length?i+1:i;rooms.forEach((rm,k)=>rm.classList.toggle('on',k===cur));name.textContent=fr[cur].dataset.name;cap.textContent=fr[cur].dataset.cap;
    $('.wbar i',w).style.width=(p/fr.length*100)+'%'}
  addEventListener('scroll',upd,{passive:true});upd()});

/* 4. scroll timeline */
$$('.tl').forEach(tl=>{const fill=$('.fill',tl),its=$$('.it',tl);const f=()=>{const r=tl.getBoundingClientRect(),mid=innerHeight*.6;fill.style.height=cl((mid-r.top)/r.height)*100+'%';its.forEach(it=>it.classList.toggle('on',it.getBoundingClientRect().top<mid))};addEventListener('scroll',f,{passive:true});f()});
/* 6. range before/after with idle wiggle */
$$('.ba2').forEach(b=>{const r=$('input',b);let idle=true,t0=performance.now();r.oninput=()=>{idle=false;b.style.setProperty('--p',r.value+'%')};const lp=t=>{if(idle){const v=50+30*Math.sin((t-t0)/1300);b.style.setProperty('--p',v+'%');r.value=v}requestAnimationFrame(lp)};requestAnimationFrame(lp)});
/* 5. count-up bars etc handled by CSS; lightbox helper */
})();

#!/usr/bin/env python3
"""Builds every page of the Blumer Homes preview from shared parts."""
import re, json, glob, urllib.parse
SITE = 'https://ari-builds.github.io/blumer-homes-preview/'
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,600;1,9..144,400&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
TEL = 'sms:+14039230015'
NAV = [('index.html', 'Home'), ('services.html', 'Services'), ('work.html', 'Our work'), ('plan-your-build.html', 'Plan your build'), ('how-we-build.html', 'How we build'),
       ('areas.html', 'Areas'), ('about.html', 'About'), ('coaching.html', 'Coaching'), ('contact.html', 'Contact')]

GC_LD = json.dumps({
    "@context": "https://schema.org", "@type": "GeneralContractor", "name": "Blumer Homes",
    "telephone": "+1-403-923-0015", "email": "steve.blumer@gmail.com", "url": SITE,
    "areaServed": [{"@type": "City", "name": n} for n in ["Calgary", "Fort McMurray", "Strathmore", "High River"]],
    "founder": {"@type": "Person", "name": "Steve Blumer"}})
GC = '<script type="application/ld+json">' + GC_LD + '</script>'

def crumb_ld(items):
    return '<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h}
                            for i, (n, h) in enumerate(items)]}) + '</script>'

def MAP(q, z=10):
    return f'<div class="map-emb"><a class="map-fb" href="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}" target="_blank" rel="noopener">Open {q} in Google Maps</a><iframe loading="lazy" referrerpolicy="no-referrer-when-downgrade" title="Map of {q}" src="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}&z={z}&output=embed"></iframe></div><p class="map-cap"><a href="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}" target="_blank" rel="noopener">Open in Google Maps →</a></p>'

EXTRA = r"""
.phero{padding:70px 0 34px}.phero h1{font-size:clamp(2.4rem,5vw,3.9rem);max-width:17ch}.phero p{color:var(--mute);font-size:1.15rem;max-width:56ch;margin-top:16px}
.crumb{font-size:.85rem;color:var(--mute);margin-bottom:14px}.links a.on{color:var(--ink);font-weight:600}
.two{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center}@media(max-width:860px){.two{grid-template-columns:1fr}}
/* filter gallery */
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:28px}
.chip{border:1.5px solid var(--line);background:#fff;border-radius:999px;padding:.55em 1.15em;font:inherit;cursor:pointer;transition:all .2s}
.chip.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.grid{columns:3 300px;column-gap:14px}
.grid figure{break-inside:avoid;margin-bottom:14px;border-radius:14px;overflow:hidden;position:relative;cursor:zoom-in;transition:opacity .45s,transform .45s}
.grid figure.out{opacity:0;transform:scale(.94);position:absolute;pointer-events:none;width:0;height:0;margin:0}
.grid img{width:100%;transition:transform .7s}.grid figure:hover img{transform:scale(1.05)}
.grid figcaption{position:absolute;left:10px;bottom:10px;background:rgba(29,27,24,.8);color:#fff;font-size:.78rem;padding:.3em .7em;border-radius:999px}
.lb{flex-direction:column;gap:14px}.lb .nav{display:flex;gap:12px}.lb button{background:#fff;border:0;border-radius:999px;width:46px;height:46px;font-size:1.2rem;cursor:pointer}
.lb p{color:#e9e2d3}
/* clip reveal */
.clip{clip-path:inset(0 100% 0 0);transition:clip-path 1.3s cubic-bezier(.7,0,.2,1)}.clip.in{clip-path:inset(0 0 0 0)}
/* story blocks */
.story{display:grid;grid-template-columns:1.1fr .9fr;gap:48px;align-items:center;padding:56px 0;border-bottom:1px solid var(--line)}
.story:nth-child(even){grid-template-columns:.9fr 1.1fr}.story:nth-child(even) .pic{order:2}
.story img{border-radius:20px;aspect-ratio:4/3;object-fit:cover;width:100%}
.story ul{list-style:none;margin-top:16px}.story li{padding:8px 0 8px 26px;position:relative;color:var(--mute);border-bottom:1px dashed var(--line)}
.story li::before{content:"";position:absolute;left:0;top:16px;width:12px;height:2px;background:var(--cu)}
@media(max-width:860px){.story,.story:nth-child(even){grid-template-columns:1fr}.story:nth-child(even) .pic{order:0}}
/* money flow */
.flow{background:#fff;border:1px solid var(--line);border-radius:24px;padding:26px}
.flow svg{width:100%;height:auto}.flow .node rect{fill:var(--paper);stroke:var(--line);stroke-width:1.5}
.flow text{font:600 14px Inter,sans-serif;fill:var(--ink)}.flow .sub{font:400 11px Inter;fill:var(--mute)}
.flow .path{fill:none;stroke:var(--line);stroke-width:2}.flow .coin{fill:var(--cu)}
.tabs{display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap}
/* bars */
.bars{display:grid;gap:18px}.bar{display:grid;grid-template-columns:170px 1fr;align-items:center;gap:16px}
.bar .t{height:18px;background:var(--line);border-radius:10px;overflow:hidden}.bar .t i{display:block;height:100%;width:0;background:var(--cu);border-radius:10px;transition:width 1.6s cubic-bezier(.3,.8,.3,1)}
.bars.in .t i{width:var(--w)}.bar small{display:block;color:var(--mute)}
.curve{background:#fff;border:1px solid var(--line);border-radius:24px;padding:26px}
.curve path.c{fill:none;stroke:var(--cu);stroke-width:3;stroke-dasharray:600;stroke-dashoffset:600;transition:stroke-dashoffset 2s ease}
.curve.in path.c{stroke-dashoffset:0}.curve text{font:12px Inter;fill:var(--mute)}
/* count up + badges */
.counts{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.counts div{background:#fff;border:1px solid var(--line);border-radius:20px;padding:28px}.counts b{font-family:Fraunces,serif;font-size:3rem;display:block;line-height:1}
.counts span{color:var(--mute)}@media(max-width:760px){.counts{grid-template-columns:1fr}}
.badges{display:flex;gap:16px;flex-wrap:wrap}.badge{display:flex;align-items:center;gap:12px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 18px}
.badge i{width:42px;height:42px;border-radius:50%;background:var(--cu);color:#fff;display:grid;place-items:center;font-style:normal;font-weight:700}
/* testimonial carousel */
.car{position:relative;min-height:230px}.car .q{position:absolute;inset:0;opacity:0;transform:translateX(30px);transition:all .7s}
.car .q.on{opacity:1;transform:none}.dots{display:flex;gap:8px;margin-top:18px}.dots b{width:9px;height:9px;border-radius:50%;background:var(--line);cursor:pointer}.dots b.on{background:var(--cu)}
/* alberta map */
.map{background:#fff;border:1px solid var(--line);border-radius:24px;padding:18px}
.map svg{width:100%;height:auto}.map .prov{fill:var(--paper2);stroke:var(--ink);stroke-width:2;stroke-dasharray:2000;stroke-dashoffset:2000;transition:stroke-dashoffset 2.4s ease}
.map.in .prov{stroke-dashoffset:0}.map .route{fill:none;stroke:var(--cu);stroke-width:2.5;stroke-dasharray:6 6;animation:dash 1.4s linear infinite}
@keyframes dash{to{stroke-dashoffset:-24}}.map .pin{fill:var(--ink)}.map .home{fill:var(--cu)}
.map .pulse{fill:none;stroke:var(--cu);stroke-width:2;transform-box:fill-box;transform-origin:center;animation:pl 2.2s ease-out infinite}
@keyframes pl{from{transform:scale(.4);opacity:1}to{transform:scale(3.2);opacity:0}}.map text{font:600 12px Inter;fill:var(--ink)}
.cards3{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}@media(max-width:860px){.cards3{grid-template-columns:1fr}}
.ac{background:#fff;border:1px solid var(--line);border-radius:20px;overflow:hidden;text-decoration:none;transition:transform .25s}
.ac:hover{transform:translateY(-5px)}.ac img{aspect-ratio:16/10;object-fit:cover;width:100%}.ac div{padding:22px}.ac p{color:var(--mute);font-size:.95rem;margin-top:6px}
.ac span{display:block;margin-top:12px;color:var(--cu2);font-weight:600}
.facts{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.facts div{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px}
.facts b{display:block;font-family:Fraunces,serif;font-size:1.25rem}.facts span{color:var(--mute);font-size:.93rem}
@media(max-width:700px){.facts{grid-template-columns:1fr}}
.ways3{display:grid;gap:14px}.ways3 a{display:flex;justify-content:space-between;align-items:center;background:#fff;border:1px solid var(--line);border-radius:18px;padding:22px 24px;text-decoration:none;font-weight:600;transition:transform .2s}
.ways3 a:hover{transform:translateX(6px)}.ways3 small{display:block;color:var(--mute);font-weight:400}
.marq{overflow:hidden;border-block:1px solid var(--line);padding:18px 0}.marq div{display:flex;gap:54px;width:max-content;animation:mq 34s linear infinite;font-family:Fraunces,serif;font-size:1.6rem;font-style:italic;color:var(--mute)}
.marq span::after{content:"✦";font-style:normal;color:var(--cu);margin-left:54px;font-size:1rem}@keyframes mq{to{transform:translateX(-50%)}}
"""

JS = r"""
// carousel
const car=document.querySelector('.car');if(car){const qs=[...car.querySelectorAll('.q')],dots=document.querySelector('.dots');let i=0;
qs.forEach((_,k)=>{const b=document.createElement('b');b.onclick=()=>go(k);dots.appendChild(b)});
function go(k){i=k;qs.forEach((q,j)=>q.classList.toggle('on',j===i));[...dots.children].forEach((d,j)=>d.classList.toggle('on',j===i))}go(0);setInterval(()=>go((i+1)%qs.length),5200)}
"""

def page(fn, title, desc, body, js=''):
    nav = ''.join(f'<a href="{h}"{" class=on" if h == fn else ""}>{t}</a>' for h, t in NAV if h != 'index.html')
    # Version for cache busting - updated Dec 14
    V = '?v=menustyle1'
    open(fn, 'w').write(f"""<!doctype html>
<html class="no-js" lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script>document.documentElement.classList.remove('no-js')</script>
<meta name="robots" content="noindex,nofollow"><title>{title}</title><meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>{FONTS}
<link rel="stylesheet" href="assets/site.css{V}"><link rel="stylesheet" href="assets/extra.css{V}"><link rel="stylesheet" href="assets/magic.css{V}"><link rel="stylesheet" href="assets/ui.css{V}"><link rel="stylesheet" href="assets/mobile-menu.css{V}"><script src="assets/pref.js{V}" data-domain="ari-builds.github.io/blumer-homes-preview" defer></script><script src="https://ari-builds.github.io/netclicks-jobs/insight/nc-insight.js" data-site="blumer-homes" async defer></script></head><body data-site="blumer">
<div class="preview">Private preview built for Steve Blumer by NetClicks by Ari. Real photos and words from the old blumerhomes.ca.</div>
<header><div class="wrap"><nav><a class="logo" href="index.html">Blumer <span>Homes</span></a><div class="links">{nav}</div><a class="navcall" href="{TEL}">Text Steve</a></nav></div></header>
{body}
<footer><div class="wrap">Blumer Homes, Calgary, Alberta · <a href="{TEL}">Text Steve</a> · <a href="mailto:steve.blumer@gmail.com">steve.blumer@gmail.com</a><br>
<span style="display:inline-flex;gap:16px;flex-wrap:wrap;margin-top:10px">{''.join(f'<a href="{h}">{t}</a>' for h,t in NAV)}</span><br>
Member of the RMWB Approved Builders List and the National Home Warranty program.</div></footer>
<a class="btn btn-dark mcall" href="{TEL}">Text Steve</a><div class="lb" id="lb"><img alt=""></div>
<script src="assets/magic.js{V}"></script><script>{JS}{js}</script><script src="assets/mobile-menu.js{V}" defer></script><script src="assets/menu-init.js{V}" defer></script><script src="assets/ui.js{V}" defer></script></body></html>""")

CTA = f"""<section style="padding-top:0"><div class="wrap"><div class="contact reveal">
<div><div class="eyebrow" style="color:#e2a571">Start here</div><h2 style="margin-top:12px">Tell Steve about <em>your project.</em></h2><p>Lot address, rough size, and when you want to start. He'll text you back himself.</p></div>
<div style="display:grid;gap:12px;align-content:center"><a class="btn btn-cu" href="{TEL}">Text Steve</a><a class="btn" style="background:#26231f;color:var(--paper)" href="contact.html">Send your lot or plans</a></div>
</div></div></section>"""

# ---------- index ----------
b = open('src/index_body.html').read()
for a, h in [('#ways', 'how-we-build.html'), ('#contact', 'contact.html')]:
    pass
marq = '<div class="marq"><div>' + ''.join(f'<span>{p}</span>' for p in ['West Coast Modern', 'Traditional Elegance', 'Contemporary Showstopper', 'Walnut Kitchen', 'Contemporary Infill', 'Transitional 2-Storey', 'Sophisticated and Traditional', 'Beauty on a Budget', 'Dignified Duplex', 'Glenmore Sailing Club'] * 2) + '</div></div>'
b = b.replace('<section id="ways">', marq + '<section id="ways">', 1)
b = b.replace('<div class="head reveal"><div class="eyebrow">Recent work</div>', '<div class="head reveal"><div class="eyebrow">Recent work · <a href="work.html">see all</a></div>')
# Add Permit Watch mention after the commercial section
pw_section = '''
<section style="padding-top:0"><div class="wrap">
<div class="head reveal"><div class="eyebrow">Permit Watch</div><h2>We track new Calgary permits <em>so you don't have to.</em></h2><p style="color:var(--mute)">Every Saturday, Steve gets a curated list of new development, townhome, multi-family and large renovation permits in Calgary and Airdrie. No addresses shared here—just the signal that a project is starting. <a href="contact.html">Ask Steve about it.</a></p>
</div></section>'''
b = b.replace('<section id="faq"', pw_section + '<section id="faq"')
page('index.html', "Blumer Homes | Custom homes and infill in Calgary, built at builder's cost",
     "Steve Blumer has planned, designed and built custom homes in Calgary for 34 years. You pay builder's cost. He manages everything.", GC + b, """// scroll-drawn house - robust cross-browser implementation
(function(){
  const prefersReduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const paths = [...document.querySelectorAll('#house .ln')];
  const svg = document.getElementById('house');
  const steps = [...document.querySelectorAll('#steps li')];
  const bar = document.getElementById('bar');
  const section = document.querySelector('.build');
  let animationDone = false;
  let scrollListenerAttached = false;

  // Fallback: show everything immediately (reduced motion, no-JS fallback via CSS)
  function showAll() {
    if (animationDone) return;
    animationDone = true;
    paths.forEach(p => { p.style.strokeDashoffset = '0'; });
    steps.forEach(li => { li.classList.add('on'); li.classList.remove('dim'); });
    if (bar) bar.style.width = '100%';
    section?.classList.remove('build-active');
    section?.classList.add('build-complete');
    if (scrollListenerAttached) {
      window.removeEventListener('scroll', onScroll, {passive: true});
      scrollListenerAttached = false;
    }
  }

  // Initialize paths for animation
  paths.forEach(p => {
    const L = p.getTotalLength();
    p.style.strokeDasharray = L;
    p.style.strokeDashoffset = L;
    p.dataset.l = L;
  });

  if (prefersReduced) { showAll(); return; }

  // Activate animation mode (JS is working) - CSS handles initial hidden state
  section?.classList.add('build-active');
  steps.forEach(li => li.classList.add('dim'));

  // Progress calculation using getBoundingClientRect (real-time, handles layout shifts)
  function calculateProgress() {
    if (!svg || !section) return 1;
    const r = svg.getBoundingClientRect();
    const vh = window.innerHeight;
    // Progress: 0 when SVG top at viewport bottom, 1 when SVG bottom at viewport top
    // Using a slightly extended range for smoother feel
    const start = vh;           // SVG top at viewport bottom
    const end = -r.height * 0.2; // SVG bottom slightly above viewport top
    const range = start - end;
    const pos = r.top;
    return Math.max(0, Math.min(1, (start - pos) / range));
  }

  function onScroll() {
    if (animationDone) return;
    const progress = calculateProgress();

    // Draw house paths sequentially
    paths.forEach((p, i) => {
      const s = i / paths.length;
      const e = (i + 1) / paths.length;
      const k = Math.max(0, Math.min(1, (progress - s) / (e - s)));
      p.style.strokeDashoffset = p.dataset.l * (1 - k);
    });

    // Light up steps - each step activates at its threshold
    steps.forEach((li, i) => {
      const threshold = (i + 1) / (steps.length + 1); // Distribute evenly
      li.classList.toggle('on', progress >= threshold);
      li.classList.toggle('dim', progress < threshold);
    });

    // Progress bar
    if (bar) bar.style.width = Math.round(progress * 100) + '%';

    if (progress >= 1) {
      showAll();
    }
  }

  // Use IntersectionObserver only to attach scroll listener when section is near
  // Pixel-based rootMargin (not percentage) for WebKit compatibility
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting && !scrollListenerAttached && !animationDone) {
        window.addEventListener('scroll', onScroll, {passive: true});
        scrollListenerAttached = true;
        onScroll(); // Initial draw
        observer.unobserve(entry.target);
      }
    });
  }, {
    rootMargin: '300px 0px', // 300px before section enters viewport
    threshold: 0
  });

  if (section) observer.observe(section);

  // Safety timeout: if observer never fires within 5s, attach listener anyway
  setTimeout(() => {
    if (!scrollListenerAttached && !animationDone) {
      window.addEventListener('scroll', onScroll, {passive: true});
      scrollListenerAttached = true;
      onScroll();
      observer.disconnect();
    }
  }, 5000);

  // Also handle case where section is already in view on load
  setTimeout(() => {
    if (!scrollListenerAttached && !animationDone && section) {
      const r = section.getBoundingClientRect();
      const vh = window.innerHeight;
      if (r.top < vh && r.bottom > 0) {
        window.addEventListener('scroll', onScroll, {passive: true});
        scrollListenerAttached = true;
        onScroll();
        observer.disconnect();
      }
    }
  }, 100);
})();
// lightbox
const lb=document.getElementById('lb');document.querySelectorAll('.gal figure').forEach(f=>f.onclick=()=>{lb.querySelector('img').src=f.querySelector('img').src;lb.classList.add('on')});lb.onclick=()=>lb.classList.remove('on');
// form -> email app, no backend
document.getElementById('f').onsubmit=e=>{e.preventDefault();const d=new FormData(e.target);
const body='Name: '+d.get('name')+'\\nPhone: '+d.get('phone')+'\\nProject: '+d.get('type')+'\\nLot: '+(d.get('lot')||'not provided')+'\\n\\n'+d.get('msg');
location.href='mailto:steve.blumer@gmail.com?subject='+encodeURIComponent('New project: '+d.get('type'))+'&body='+encodeURIComponent(body)};""")

# ---------- work ----------
P = [('hero', 'Contemporary Infill', 'homes'), ('modern-3storey', 'West Coast Modern', 'homes'), ('walnut-kitchen', 'Walnut Kitchen', 'kitchens'),
     ('house-2', 'Sophisticated and Traditional', 'homes'), ('stair-1', 'Open tread stairs', 'details'), ('white-kitchen', 'Bright kitchen', 'kitchens'),
     ('traditional', 'Traditional Elegance', 'homes'), ('ensuite', 'Steam shower ensuite', 'kitchens'), ('modern-2', 'Contemporary Showstopper', 'homes'),
     ('stair-2', 'Floating staircase', 'details'), ('kitchen-3', 'Kitchen and dining', 'kitchens'), ('infill', 'Inner city infill', 'homes'),
     ('great-room', 'Great room', 'kitchens'), ('house-winter', 'Fort McMurray', 'homes'), ('fm-4', 'Deck with fireplace', 'details'),
     ('stair-3', 'Curved staircase', 'details'), ('kitchen-2', 'Walnut and white', 'kitchens'), ('fm-3', 'Transitional 2-Storey', 'homes'),
     ('closet', 'Walk-in closet', 'details'), ('interior-2', 'Open main floor', 'kitchens'), ('fm-kitchen', 'Fort McMurray kitchen', 'kitchens'),
     ('interior-1', 'Bright hallway', 'details'), ('fm-1', 'New community build', 'homes'), ('comm-6', 'Calgary Yacht Club', 'commercial'),
     ('comm-2', 'Glenmore Sailing Club', 'commercial'), ('comm-5', 'Goodies Deli, before', 'commercial'), ('comm-1', 'Clubhouse interior', 'commercial'),
     ('comm-4', 'Good Earth Cafe', 'commercial'), ('comm-3', 'Clubhouse', 'commercial')]
grid = ''.join(f'<figure data-c="{c}"><img loading="lazy" src="img/{f}.jpg" alt="{t}"><figcaption>{t}</figcaption></figure>' for f, t, c in P)
stories = [('modern-3storey', 'West Coast Modern', 'Calgary', "Crafted with a keen focus on wood accents and natural elements. The goal was to marry comfort with function, so the home flows room to room and still looks great.", ['Custom cabinetry throughout', 'Wood accents and natural materials', 'Every detail matched to the owners\' taste']),
           ('house-winter', 'The Fort McMurray build', 'Fort McMurray', 'Nearly 3,000 sq ft, built during the Fort McMurray rebuild with craftsmanship seldom seen anywhere.', ['Custom cabinets built on site', 'Open tread custom stairs and railing', '9 ft steam shower with dual heads and body sprays', 'Second floor bonus room under a 15 ft ceiling', 'Main floor deck with hot tub and fireplace']),
           ('house-2', 'Hillhurst traditional', 'Calgary inner city', 'A traditional design that fits right into Hillhurst. Subtle taupe and brown give it a warm, elegant look.', ['Beautiful curved staircase at the entrance', 'Designed to blend into the street', '"We love how much natural light comes in." Taryn and Alistair']),
           ('modern-2', 'The parapet modern', 'Calgary', 'At 2,466 sq ft, this modern home only looks like it has a flat roof. The vaulted gables are hidden behind a parapet.', ['Two-way indoor-outdoor family fireplace', 'A single 16 ft window around it', '11 ft ceilings on the main, 10 ft upstairs', 'Walk-in closet and ensuite with an 8 ft shower'])]
st = ''.join(f'<div class="story"><div class="pic"><img class="clip" src="img/{f}.jpg" alt="{t}"></div><div class="reveal"><div class="eyebrow">{w}</div><h2 style="margin:8px 0 12px">{t}</h2><p style="color:var(--mute)">{d}</p><ul>{"".join(f"<li>{x}</li>" for x in li)}</ul></div></div>' for f, t, w, d, li in stories)
page('work.html', 'Our work | Blumer Homes Calgary', 'Custom homes, infill, kitchens and commercial projects built by Blumer Homes in Calgary and across Alberta.', f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Our work</div><div class="eyebrow">Our work</div><h1>34 years of homes <em>people are proud of.</em></h1>
<p>From a modest price point to price-is-no-object. Tap any photo to see it big.</p></div></section>
<section style="padding-top:10px"><div class="wrap">
<div class="chips" id="chips"><button class="chip on" data-f="all">All</button><button class="chip" data-f="homes">Homes</button><button class="chip" data-f="kitchens">Kitchens and interiors</button><button class="chip" data-f="details">Stairs and details</button><button class="chip" data-f="commercial">Commercial</button></div>
<div class="grid" id="grid">{grid}</div></div></section>
<section style="padding-top:0"><div class="wrap"><div class="head reveal"><div class="eyebrow">Project stories</div><h2>A closer look.</h2></div>{st}</div></section>{CTA}""",
"""const ch=[...document.querySelectorAll('.chip')],fs=[...document.querySelectorAll('#grid figure')];
ch.forEach(c=>c.onclick=()=>{ch.forEach(x=>x.classList.remove('on'));c.classList.add('on');const f=c.dataset.f;fs.forEach((g,i)=>{const show=f==='all'||g.dataset.c===f;g.classList.add('out');if(show)setTimeout(()=>g.classList.remove('out'),60+i*25)})});
const lb=document.getElementById('lb');let cur=0;lb.innerHTML='<img alt=""><p></p><div class="nav"><button id="pv">←</button><button id="nx">→</button><button id="cl">✕</button></div>';
const vis=()=>fs.filter(g=>!g.classList.contains('out'));function open(i){const v=vis();cur=(i+v.length)%v.length;lb.querySelector('img').src=v[cur].querySelector('img').src;lb.querySelector('p').textContent=v[cur].querySelector('figcaption').textContent;lb.classList.add('on')}
fs.forEach(g=>g.onclick=()=>open(vis().indexOf(g)));pv.onclick=e=>{e.stopPropagation();open(cur-1)};nx.onclick=e=>{e.stopPropagation();open(cur+1)};cl.onclick=()=>lb.classList.remove('on');
lb.onclick=e=>{if(e.target===lb)lb.classList.remove('on')};addEventListener('keydown',e=>{if(!lb.classList.contains('on'))return;if(e.key==='ArrowRight')open(cur+1);if(e.key==='ArrowLeft')open(cur-1);if(e.key==='Escape')lb.classList.remove('on')});""")

# ---------- how we build ----------
flow_svg = """<svg viewBox="0 0 640 300"><g class="node"><rect x="20" y="120" width="130" height="60" rx="14"/><text x="85" y="148" text-anchor="middle">You</text><text class="sub" x="85" y="166" text-anchor="middle" id="youSub">own the lot</text></g>
<g class="node"><rect x="255" y="20" width="130" height="60" rx="14"/><text x="320" y="48" text-anchor="middle">Steve</text><text class="sub" x="320" y="66" text-anchor="middle">manages the build</text></g>
<g class="node"><rect x="255" y="220" width="130" height="60" rx="14"/><text x="320" y="248" text-anchor="middle" id="midT">Your bank</text><text class="sub" x="320" y="266" text-anchor="middle" id="midS">mortgage draws</text></g>
<g class="node"><rect x="490" y="120" width="130" height="60" rx="14"/><text x="555" y="148" text-anchor="middle">Trades</text><text class="sub" x="555" y="166" text-anchor="middle">paid at cost</text></g>
<path id="p1" class="path" d="M150 150 C 230 150, 400 150, 490 150"/><path id="p2" class="path" d="M150 140 C 200 60, 220 50, 255 50"/><path id="p3" class="path" d="M150 162 C 200 240, 220 250, 255 250"/><path id="p4" class="path" d="M385 250 C 430 250, 460 200, 490 165"/>
<g id="coins"></g></svg>"""
page('how-we-build.html', "How we build | Blumer Homes", "Three ways to build with Blumer Homes: project management at builder's cost, bank draws, or builder financing.", f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / How we build</div><div class="eyebrow">How we build</div><h1>Pay what the trades charge. <em>Not a markup.</em></h1>
<p>Every option uses Steve's trades, suppliers and site supervisors. What changes is who buys the land and who pays the invoices.</p></div></section>
<section style="padding-top:10px"><div class="wrap two">
<div><div class="tabs" id="tabs"><button class="chip on" data-m="0">1. We manage your build</button><button class="chip" data-m="1">2. Bank draws</button><button class="chip" data-m="2">3. We finance it</button></div>
<h2 id="mt" style="margin:8px 0 12px">You pay builder's cost.</h2><p id="md" style="color:var(--mute)">You buy the land and pay the construction invoices yourself. We do everything else: permits, demolition, design, plans and construction.</p></div>
<div class="flow reveal">{flow_svg}<p style="font-size:.8rem;color:var(--mute);text-align:center">Watch where the money goes.</p></div>
</div></section>
<section class="build"><div class="wrap two">
<div class="reveal"><div class="eyebrow">Cost compared</div><h2 style="margin:10px 0 14px">Same trades. <em>Different total.</em></h2><p style="color:var(--mute)">Option 1 costs the least because nothing sits between you and the trades. Option 3 costs the most because it needs financing and credit.</p></div>
<div class="bars"><div class="bar"><div><b>1. We manage</b><small>Lowest cost</small></div><div class="t"><i style="--w:55%"></i></div></div>
<div class="bar"><div><b>2. Bank draws</b><small>Low cost</small></div><div class="t"><i style="--w:68%"></i></div></div>
<div class="bar"><div><b>3. We finance</b><small>Highest cost</small></div><div class="t"><i style="--w:92%"></i></div></div>
<div class="bar"><div><b>Typical builder</b><small>Markup on everything</small></div><div class="t"><i style="--w:100%;background:#8a8378"></i></div></div>
<p style="font-size:.78rem;color:var(--mute)">Relative, not to scale. Steve gives you real numbers for your lot.</p></div>
</div></section>
<section><div class="wrap two">
<div class="curve reveal"><svg viewBox="0 0 420 240"><line x1="40" y1="200" x2="400" y2="200" stroke="#d9cfbf"/><line x1="40" y1="20" x2="40" y2="200" stroke="#d9cfbf"/>
<path class="c" d="M50 40 C 140 120, 240 160, 390 178"/><text x="44" y="222">Smaller home</text><text x="320" y="222">Bigger home</text><text x="50" y="16">Cost per sq ft</text></svg></div>
<div class="reveal"><div class="eyebrow">Steve's tip</div><h2 style="margin:10px 0 14px">Bigger costs less <em>per square foot.</em></h2><p style="color:var(--mute)">Foundations, permits and kitchens cost about the same either way. So the bigger the home, the less each square foot costs. Worth knowing before you settle on a size.</p></div>
</div></section>
<section class="build"><div class="wrap"><div class="head reveal"><div class="eyebrow">What Steve handles</div><h2>Everything but <em>the cheque.</em></h2></div>
<div class="facts"><div class="reveal"><b>Permits and the city</b><span>Drawings, approvals and inspections.</span></div><div class="reveal"><b>Demolition</b><span>If there's an old house on the lot, it's handled.</span></div>
<div class="reveal"><b>Design and plans</b><span>Steve on layout, Rosanne on exteriors, kitchens and baths.</span></div>
<div class="reveal"><b>Construction</b><span>His trades and site supervisors, start to finish.</span></div></div></div></section>

<section style="padding-top:0"><div class="wrap"><div class="head reveal"><div class="eyebrow">Project management fee</div><h2>Project management fee – set and fixed in advance rather than cost plus</h2><p style="color:var(--mute);max-width:70ch">Steve charges a project management fee for running the build, set and fixed in advance rather than cost plus. Because the fee is much lower than a typical builder mark-up, you save, sometimes substantially. On larger residential work — townhome complexes, multi-unit builds — the low fee means you’re paying barely over cost. It depends on the size of the project. Smaller projects pay a higher percentage and larger ones a lower percentage. The fee is set in advance before anything starts.</p></div></section>

{CTA}""", """const M=[{t:"You pay builder's cost.",d:"You buy the land and pay the construction invoices yourself. We do everything else: permits, demolition, design, plans and construction.",paths:['p1','p2'],mid:['—','not used'],you:'own the lot'},
{t:'Your bank pays as you go.',d:'Your bank pays out mortgage draws at each stage of construction. You use them to pay invoices at builder\\'s cost, and we look after the rest.',paths:['p3','p4','p2'],mid:['Your bank','mortgage draws'],you:'own the lot'},
{t:'We carry the build.',d:"Our builder partner buys the lot and finances construction. It costs the most because it needs financing and credit, but you don't have to carry the build.",paths:['p2','p1'],mid:['Builder partner','buys lot, finances'],you:'buys the finished home'}];
const coins=document.getElementById('coins');let mode=0,anims=[];
function setMode(m){mode=m;document.querySelectorAll('#tabs .chip').forEach((c,i)=>c.classList.toggle('on',i===m));mt.textContent=M[m].t;md.textContent=M[m].d;midT.textContent=M[m].mid[0];midS.textContent=M[m].mid[1];youSub.textContent=M[m].you;
document.querySelectorAll('.flow .path').forEach(p=>p.style.stroke=M[m].paths.includes(p.id)?'#b5652b':'#d9cfbf');coins.innerHTML='';
M[m].paths.forEach((id,k)=>{for(let j=0;j<3;j++){const c=document.createElementNS('http://www.w3.org/2000/svg','circle');c.setAttribute('r',6);c.setAttribute('class','coin');c.dataset.p=id;c.dataset.o=j/3+k*.13;coins.appendChild(c)}})}
document.querySelectorAll('#tabs .chip').forEach((c,i)=>c.onclick=()=>setMode(i));setMode(0);
function tick(t){[...coins.children].forEach(c=>{const p=document.getElementById(c.dataset.p),L=p.getTotalLength(),u=((t/2600)+ +c.dataset.o)%1,pt=p.getPointAtLength(u*L);c.setAttribute('cx',pt.x);c.setAttribute('cy',pt.y)});requestAnimationFrame(tick)}requestAnimationFrame(tick);""")

# ---------- commercial (redirect to the service page) ----------
open('commercial.html', 'w').write(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Commercial construction | Blumer Homes</title>
<meta http-equiv="refresh" content="0;url=service-commercial-builds.html">
<link rel="canonical" href="{SITE}service-commercial-builds.html"></head><body>
<p>This page has moved. <a href="service-commercial-builds.html">Continue to Commercial and clubhouses</a>.</p>
</body></html>""")

# ---------- areas ----------
def axy(lat, lon):  # Alberta-ish projection
    return (60 + (lon + 120) * 34, 30 + (60 - lat) * 46)
prov = [(-120, 60), (-110, 60), (-110, 49), (-114.06, 49), (-114.7, 49.6), (-115.2, 50.5), (-116.4, 51.4), (-117.5, 52.2), (-118.4, 53), (-120, 53.8)]
poly = ' '.join(f'{x:.0f},{y:.0f}' for x, y in (axy(la, lo) for lo, la in prov))
cities = {'Calgary': (51.05, -114.07), 'Fort McMurray': (56.73, -111.38), 'Strathmore': (51.04, -113.4), 'High River': (50.58, -113.87), 'Chestermere': (51.05, -113.82)}
cx, cy = axy(*cities['Calgary']); fx, fy = axy(*cities['Fort McMurray'])
pins = ''.join(f'<circle class="pin{" home" if c=="Calgary" else ""}" cx="{axy(*v)[0]:.0f}" cy="{axy(*v)[1]:.0f}" r="{7 if c=="Calgary" else 4.5}"/><text x="{axy(*v)[0]+9:.0f}" y="{axy(*v)[1]+(14 if c in ("Chestermere","High River") else -6):.0f}">{c}</text>' for c, v in cities.items())
amap = f'<div class="map"><svg viewBox="0 0 470 560"><polygon class="prov" points="{poly}"/><path class="route" d="M{cx:.0f} {cy:.0f} Q {cx+120:.0f} {(cy+fy)/2:.0f} {fx:.0f} {fy:.0f}"/>{pins}<circle class="pulse" cx="{cx:.0f}" cy="{cy:.0f}" r="8"/></svg></div>'
AREAS = {
 'calgary-inner-city': ('Calgary inner city', 'infill', 'Infill, duplexes and custom homes in Calgary\'s inner city.', 'Calgary\'s inner city is where Blumer Homes does most of its work: old lots, new homes that fit the street, and floor plans that make a 25 or 50 ft lot feel bigger than it is.',
   [('Fits the street', 'Like the Hillhurst traditional, designed to blend in with its neighbours.'), ('Feels bigger', 'Extra tall ceilings and oversized windows make an infill floor plan bright and open.'), ('Duplexes and suites', 'Dignified duplexes and homes with legal basement suites.'), ('Investor friendly', 'Building under market value makes a strong case for investors who flip or hold.')]),
 'fort-mcmurray': ('Fort McMurray', 'house-winter', 'Rebuilding homes in Fort McMurray, as an approved builder.', 'Blumer Homes is on the Government of Alberta RMWB Approved Builders List and helped Fort McMurray families rebuild after the fire. A replica of the home you lost, or an upgraded version: either way, built the way you want it.',
   [('Approved builder', 'Member of the RMWB Approved Builders List.'), ('Replica or upgrade', 'Rebuild the home you had, or the one you wish you had.'), ('Nearly 3,000 sq ft build', 'Custom site-built cabinets, open tread stairs, a 9 ft steam shower and a deck with a hot tub and fireplace.'), ('Warranty', 'National Home Warranty program member.')]),
 'southern-alberta': ('Strathmore, High River and Chestermere', 'traditional', 'Custom homes and larger projects across southern Alberta.', 'Steve has built in Strathmore, High River and around Chestermere, and as far as Thompson, Manitoba. If the project is big enough, location isn\'t the problem.',
   [('Strathmore and High River', 'Custom homes for families who want more space than the city allows.'), ('Chestermere', 'Including the new Calgary Yacht Club clubhouse on the lake.'), ('Larger projects', 'Townhomes and multi-unit work outside Calgary when the project fits, like Fort McMurray.'), ('Same model', 'Project management at builder\'s cost, wherever you build.')]),
}
AREA_MAP = {'calgary-inner-city': 'Calgary, Alberta', 'fort-mcmurray': 'Fort McMurray, Alberta', 'southern-alberta': 'High River, Alberta'}
cards = ''.join(f'<a class="ac reveal" href="{k}.html"><img src="img/{v[1]}.jpg" alt="{v[0]}"><div><h3>{v[0]}</h3><p>{v[2]}</p><span>See {v[0].split(",")[0]} →</span></div></a>' for k, v in AREAS.items())
page('areas.html', 'Where we build | Blumer Homes', 'Blumer Homes builds in Calgary\'s inner city, Fort McMurray, Strathmore, High River, Chestermere and across Alberta.', f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Areas</div><div class="eyebrow">Where we build</div><h1>Calgary first. <em>Alberta when it's the right project.</em></h1></div></section>
<section style="padding-top:10px"><div class="wrap two">{amap}<div class="reveal"><h2 style="margin-bottom:12px">From Hillhurst <em>to Fort McMurray.</em></h2><p style="color:var(--mute)">Most of Steve's work is in Calgary's inner city. He has also built in Fort McMurray during the rebuild, in Strathmore, High River and Chestermere, and in Thompson, Manitoba.</p></div></div></section>
<section style="padding-top:0"><div class="wrap"><div class="cards3">{cards}</div></div></section>{CTA}""")
for k, (name, img, sub, intro, facts) in AREAS.items():
    fx_ = ''.join(f'<div class="reveal"><b>{a}</b><span>{b}</span></div>' for a, b in facts)
    page(f'{k}.html', f'{name} home builder | Blumer Homes', sub, GC + crumb_ld([('Home', 'index.html'), ('Areas', 'areas.html'), (name, f'{k}.html')]) + f"""
<section class="phero"><div class="wrap two" style="align-items:end"><div><div class="crumb"><a href="index.html">Home</a> / <a href="areas.html">Areas</a> / {name}</div><div class="eyebrow">{name}</div><h1>{sub.split('.')[0]}.</h1><p>{intro}</p>
<div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap"><a class="btn btn-dark" href="{TEL}">Text Steve</a><a class="btn btn-line" href="work.html">See the work</a></div></div>
<img class="clip" src="img/{img}.jpg" alt="{name}" style="border-radius:22px;aspect-ratio:4/3;object-fit:cover"></div></section>
<section class="build"><div class="wrap"><div class="facts">{fx_}</div></div></section>
<section><div class="wrap two"><div class="reveal"><div class="eyebrow">How it works here</div><h2 style="margin:10px 0 14px">Three ways to build, <em>same as Calgary.</em></h2><p style="color:var(--mute)">Project management at builder's cost, bank draws, or builder financing. <a href="how-we-build.html">See how each one works.</a></p></div>{amap}</div></section>
<section style="padding-top:0"><div class="wrap">{MAP(AREA_MAP[k], 10)}</div></section>{CTA}""")

# ---------- about ----------
quotes = [('Cozy and beautiful', 'Steve, thank you for building such a cozy and beautiful house for us! We are very happy here and our house quickly became our home. It was a pleasure to deal with you!', 'Scott, Lisa and Elie'),
          ('Attentive and helpful', 'From start to finish, Steve was attentive to our concerns, respectful to our needs and helpful in explaining different aspects of each part of the buildout. He cares about his clients and goes out of his way to make sure they are happy.', 'Michael and Tracy'),
          ('Love our house', 'We absolutely love our house! The design is beautiful and we love how much natural light comes in. Steve has been great to work with!', 'Taryn and Alistair'),
          ('Very high quality', "Steve's attention to detail and commitment to use best in class tradespeople results in homes of very high quality. Without hesitation, I would recommend Steve and will most definitely build another home with him in the future.", 'Chris')]
qhtml = ''.join(f'<div class="q"><div class="eyebrow">{a}</div><p style="margin-top:10px">"{b}"</p><span>{c}</span></div>' for a, b, c in quotes)
page('about.html', 'About Steve Blumer | Blumer Homes', 'Steve Blumer has 34 years of planning, designing and building custom homes in Calgary. Designer Rosanne Fleury has a Masters in Design.', GC + f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / About</div><div class="eyebrow">The full story</div><h1>The personal touch <em>big builders can't give you.</em></h1>
<p>Blumer Homes is a Calgary builder and renovator with an unwavering commitment to quality, detail and customer service. Homes that are a source of pride for years to come.</p></div></section>
<section style="padding-top:0"><div class="wrap counts"><div class="reveal"><b data-count="34">0</b><span>years building in Alberta</span></div><div class="reveal"><b data-count="14">0</b><span>homes built in a single year</span></div><div class="reveal"><b data-count="3">0</b><span>ways to build with Steve</span></div></div></section>
<section class="build"><div class="wrap team">
<div class="person reveal"><img src="img/steve.jpg" alt="Steve Blumer"><div><h3>Steve Blumer, President</h3><p>34 years planning, designing and building custom homes in Calgary and the surrounding area, Fort McMurray, Strathmore, High River and Thompson, MB.</p><p>His layouts combine good looks, space efficiency and function. He enjoys designing plans with clients that fit their needs, taste and budget.</p></div></div>
<div class="person reveal"><img src="img/rosanne.jpg" alt="Rosanne Fleury"><div><h3>Rosanne Fleury, Designer</h3><p>BFA with Honours and a Masters in Design, with over 20 years of design experience.</p><p>Rosanne designs exterior elevations and the details inside: kitchens, bathrooms, fireplaces, islands and feature walls.</p></div></div>
</div></section>
<section><div class="wrap two"><div class="reveal"><div class="eyebrow">What clients say</div><h2 style="margin-top:10px">In their <em>own words.</em></h2><div class="dots"></div></div><div class="car">{qhtml}</div></div></section>
<section style="padding-top:0"><div class="wrap"><div class="badges reveal"><div class="badge"><i>✓</i><div><b>RMWB Approved Builders List</b><br><small>Government of Alberta</small></div></div><div class="badge"><i>✓</i><div><b>National Home Warranty</b><br><small>Program member</small></div></div><div class="badge"><i>34</i><div><b>Years in construction</b><br><small>Calgary and Alberta</small></div></div></div></div></section>
{CTA}""")

# ---------- coaching ----------
page('coaching.html', 'Coaching with Steve Blumer | Blumer Homes', 'Steve Blumer offers construction coaching for owners building their own project. 34 years of experience, ready-to-go floor plans, and hands-on guidance.', GC + crumb_ld([('Home', 'index.html'), ('Coaching', 'coaching.html')]) + f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Coaching</div><div class="eyebrow">Build it yourself, with Steve</div><h1>Contract your own build. <em>Steve in your corner.</em></h1>
<p>Want to act as your own general contractor? Steve works with you for a relatively small fee. He'll teach you the construction business from 34 years on the job, and he has ready-to-go floor plans you can buy—some of the best layouts he's ever drawn. His background in family and marriage counselling means he's good at listening first and coaching clearly.</p>
<div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap"><a class="btn btn-dark" href="{TEL}">Text Steve</a><a class="btn btn-line" href="plan-your-build.html">Plan your build</a></div></div></section>

<section class="build"><div class="wrap"><div class="head reveal"><div class="eyebrow">What's included</div><h2 style="margin:10px 0 14px">Everything you need to run the job.</h2></div>
<div class="facts">
<div class="reveal"><b>Planning &amp; permits</b><span>Help with drawings, approvals and the city process.</span></div>
<div class="reveal"><b>Trade scheduling</b><span>Who to call, when to call them, and what to expect.</span></div>
<div class="reveal"><b>Site inspections</b><span>Steve checks the work at key stages so you catch issues early.</span></div>
<div class="reveal"><b>Floor plans to buy</b><span>Proven layouts from 34 years of builds—ready for your lot.</span></div>
<div class="reveal"><b>Construction coaching</b><span>Lessons in the business: budgets, contracts, sequencing, problem-solving.</span></div>
<div class="reveal"><b>Ongoing support</b><span>Text or call when something comes up. Steve's been through it all.</span></div>
</div></div></section>

<section><div class="wrap two"><div class="reveal"><div class="eyebrow">Who this is for</div><h2 style="margin:10px 0 14px">Owners who want <em>control without the chaos.</em></h2><p style="color:var(--mute)">You've pulled your own permit, or you're about to. You want to save the markup but you don't want to learn everything the hard way. Steve's coaching bridges that gap.</p></div>
<div class="reveal"><img src="img/house-2.jpg" alt="Coaching consultation" style="border-radius:22px;aspect-ratio:4/3;object-fit:cover;width:100%"></div></div></section>

<section style="padding-top:0"><div class="wrap" style="max-width:860px"><div class="head reveal"><h2>Common <em>questions.</em></h2></div>
<details class="reveal"><summary>I already pulled my own permit. Can Steve still help?</summary><p>Yes. This is made for people contracting their own job.</p></details>
<details class="reveal"><summary>Can I just buy a floor plan?</summary><p>Yes. Steve has many ready-to-go plans, some of the best layouts he's drawn in 34 years.</p></details>
<details class="reveal"><summary>What does it cost?</summary><p>A relatively small fee. Steve quotes it once he knows the project scope and how much help you want.</p></details>
<details class="reveal"><summary>Does Steve show up on site?</summary><p>Yes, at key milestones—foundation, framing, pre-drywall, final. You get a report after each visit.</p></details>
</div></section>{CTA}""")

# ---------- townhomes & multi-family for landowners/investors ----------
page('townhomes-multi-family.html', 'Townhomes & Multi-Family for Landowners & Investors | Blumer Homes', 'Steve Blumer manages townhome and multi-unit projects for developers and landowners. 8-unit project awaiting permits, 10,000 sq ft church underway.', GC + crumb_ld([('Home', 'index.html'), ('Services', 'services.html'), ('Townhomes & Multi-Family', 'townhomes-multi-family.html')]) + f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / <a href="services.html">Services</a> / Townhomes & Multi-Family</div><div class="eyebrow">Townhomes & Multi-Family</div><h1>Larger residential builds <em>for landowners and investors.</em></h1>
<p>Steve manages townhome and multi-unit projects from permits through completion. An 8-unit project is waiting on permits now. A 10,000 sq ft church is underway. If you have land zoned for multi-family—or want to rezone—Steve runs the build at builder's cost with his own supervisors and clear reporting to owners.</p>
<div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap"><a class="btn btn-dark" href="{TEL}">Text Steve</a><a class="btn btn-line" href="contact.html">Send your site or plans</a></div></div></section>

<section class="build"><div class="wrap"><div class="head reveal"><div class="eyebrow">What Steve brings</div><h2 style="margin:10px 0 14px">Project management <em>at builder's cost.</em></h2></div>
<div class="facts">
<div class="reveal"><b>Permits &amp; approvals</b><span>Drawings, city process, rezoning support.</span></div>
<div class="reveal"><b>Site supervision</b><span>His own contract supervisors, daily coordination.</span></div>
<div class="reveal"><b>Trade scheduling</b><span>Sequencing so units finish together, not months apart.</span></div>
<div class="reveal"><b>Clear reporting</b><span>Weekly updates to owners and investors, with photos and budget tracking.</span></div>
<div class="reveal"><b>Cost transparency</b><span>You pay what trades charge. Steve's fee is a percentage of construction cost.</span></div>
<div class="reveal"><b>Warranty</b><span>National Home Warranty program member on every unit.</span></div>
</div></div></section>

<section><div class="wrap two"><div class="reveal"><div class="eyebrow">How the fee works</div><h2 style="margin:10px 0 14px">Project management fee – set and fixed in advance rather than cost plus</h2><p style="color:var(--mute)">Steve charges a project management fee for running the build, set and fixed in advance rather than cost plus. Because the fee is much lower than a typical builder mark-up, you save, sometimes substantially. On larger residential work — townhome complexes, multi-unit builds — the low fee means you’re paying barely over cost. It depends on the size of the project. Smaller projects pay a higher percentage and larger ones a lower percentage. The fee is set in advance before anything starts.</p></div><div class="reveal"><img src="img/hero.jpg" alt="Townhome development" style="border-radius:22px;aspect-ratio:4/3;object-fit:cover;width:100%"></div></div></section>

<section class="build"><div class="wrap two"><div class="reveal"><div class="eyebrow">Who this is for</div><h2 style="margin:10px 0 14px">Developers, landowners, <em>investors with zoned land.</em></h2><ul style="list-style:none;display:grid;gap:10px;margin-top:14px">
<li style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px">You own land zoned for townhomes, rowhouses or multi-family</li>
<li style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px">You want to rezone a lot for higher density</li>
<li style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px">You're an investor who wants a builder who reports weekly</li>
<li style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px">You need a PM who knows Alberta, not just Calgary</li>
</ul></div>
<div class="tl"><div class="rail"></div><div class="fill"></div><div class="it"><h3>Scope</h3><p>Units, lot, budget, timeline and zoning check.</p></div><div class="it"><h3>Design &amp; approvals</h3><p>Plans, permits, rezoning if needed.</p></div><div class="it"><h3>Trade schedule</h3><p>Sequencing so units finish together.</p></div><div class="it"><h3>Build &amp; handover</h3><p>Supervised start to finish, warranty registered.</p></div></div></div></section>

<section><div class="wrap two"><div class="reveal"><div class="eyebrow">Where we build</div><h2 style="margin:10px 0 14px">Calgary first. <em>Alberta for the right project.</em></h2><p style="color:var(--mute)">Inner-city Calgary is home base. Larger projects elsewhere in Alberta—Fort McMurray, Strathmore, High River—when the scale makes sense.</p></div>{MAP('Calgary, Alberta', 10)}</div></section>

<section style="padding-top:0"><div class="wrap" style="max-width:860px"><div class="head reveal"><h2>Common <em>questions.</em></h2></div>
<details class="reveal"><summary>How many units?</summary><p>Duplexes, rowhouses, townhome complexes, and larger multi-unit. Bigger projects are welcome.</p></details>
<details class="reveal"><summary>Anywhere in Alberta?</summary><p>If the project is big enough, yes. Steve has built in Fort McMurray, Strathmore, High River, Chestermere and Thompson, MB.</p></details>
<details class="reveal"><summary>What's the PM fee on a 20-unit townhome project?</summary><p>The fee is set and fixed in advance rather than cost plus. It depends on the size of the project. Smaller projects pay a higher percentage and larger ones a lower percentage. The fee is set in advance before anything starts.</p></details>
<details class="reveal"><summary>Does Steve do the design?</summary><p>Steve plans the layout. Rosanne Fleury (Masters in Design) does exterior elevations and interior details—kitchens, baths, feature walls.</p></details>
</div></section>{CTA}""")

# ---------- contact ----------
page('contact.html', 'Contact Steve Blumer | Blumer Homes', 'Text Steve Blumer at 403-923-0015 or send your lot and plans.', GC + f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Contact</div><div class="eyebrow">Start here</div><h1>Tell Steve about <em>your project.</em></h1><p>He'll text you back himself. No sales team.</p></div></section>
<section style="padding-top:10px"><div class="wrap two" style="align-items:start">
<div class="ways3 reveal"><a href="{TEL}">Text Steve<small>403-923-0015</small><span>→</span></a><a href="mailto:steve.blumer@gmail.com">Email<small>steve.blumer@gmail.com</small><span>→</span></a><a href="how-we-build.html">Not sure how it works?<small>See the three ways to build</small><span>→</span></a></div>
<form id="f" class="reveal" style="background:#fff;border:1px solid var(--line);border-radius:24px;padding:30px">
<input name="name" placeholder="Your name" required style="background:var(--paper);color:var(--ink);border-color:var(--line)"><input name="phone" placeholder="Phone" required style="background:var(--paper);color:var(--ink);border-color:var(--line)">
<select name="type" style="background:var(--paper);color:var(--ink);border-color:var(--line)"><option>New custom home</option><option>Infill or duplex</option><option>Townhomes or multi-unit</option><option>Large renovation</option><option>Commercial</option><option>Fort McMurray rebuild</option></select>
<input name="lot" placeholder="Lot address or area" style="background:var(--paper);color:var(--ink);border-color:var(--line)">
<textarea name="msg" placeholder="Size, timing, budget, anything else" style="background:var(--paper);color:var(--ink);border-color:var(--line)"></textarea>
<button class="btn btn-cu" type="submit" style="border:0;cursor:pointer">Send to Steve</button></form></div></section>
<section style="padding-top:0"><div class="wrap">{MAP('Calgary, Alberta', 10)}</div></section>""",
"""document.getElementById('f').onsubmit=e=>{e.preventDefault();const d=new FormData(e.target);location.href='mailto:steve.blumer@gmail.com?subject='+encodeURIComponent('New project: '+d.get('type'))+'&body='+encodeURIComponent(`Name: ${d.get('name')}\\nPhone: ${d.get('phone')}\\nProject: ${d.get('type')}\\nLot: ${d.get('lot')}\\n\\n${d.get('msg')}`)};""")
exec(open('more.py').read())
open('assets/extra.css', 'w').write(EXTRA)
urls = ''.join(f'  <url><loc>{SITE}{p}</loc></url>\n' for p in sorted(glob.glob('*.html')))
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
open('robots.txt', 'w').write('User-agent: *\nDisallow: /\nSitemap: ' + SITE + 'sitemap.xml\n')
print('built')

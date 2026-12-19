# New pages and injected animation sections for Steve's site. Executed from build.py.
import json, urllib.parse, sys
if 'page' not in globals():
    sys.exit(0)

def rebuild_block(color, blue, title, sub):
    return f"""<section style="padding:0"><div class="wrap"><div class="rebuild" data-color="img/{color}.jpg" data-blue="img/bp-{blue}.jpg">
<div class="rb-stick"><div class="rb-head"><div><div class="eyebrow">Scroll to build</div><h2 style="margin-top:8px">{title}</h2><p style="color:var(--mute);max-width:46ch;margin-top:8px">{sub}</p></div>
<div class="rb-m"><b class="rb-month">0</b><small>months in</small></div></div>
<canvas></canvas><div class="rb-stages"><span>Plan</span><span>Foundation</span><span>Frame</span><span>Roof</span><span>Finish</span></div><div class="rb-bar"><i></i></div></div></div></div></section>"""

WALK = [('modern-3storey', 'From the street', 'Curb appeal first. Wood accents and clean lines.', 50, 99),
        ('interior-1', 'The entry', 'A bright, open way in.', 50, 85),
        ('great-room', 'The great room', 'Tall ceilings, big windows, room to live.', 26, 59),
        ('walnut-kitchen', 'The kitchen', 'Custom cabinets built to the owner\'s taste.', 74, 59),
        ('stair-2', 'The staircase', 'Open treads, custom railing.', 50, 33),
        ('ensuite', 'The ensuite', 'Soaker, glass shower, his and her vanities.', 20, 21),
        ('fm-4', 'The deck', 'Space outside that feels like another room.', 80, 21)]
ROOMS = [(0, 97, 100, 3, 'Street'), (36, 74, 28, 22, 'Entry'), (4, 46, 44, 26, 'Great room'), (52, 46, 44, 26, 'Kitchen'), (40, 22, 20, 22, 'Stairs'), (4, 4, 32, 34, 'Ensuite'), (64, 4, 32, 34, 'Deck')]

def walk_block():
    fr = ''.join(f'<div class="wf" data-name="{n}" data-cap="{c}" data-x="{x}" data-y="{y}"><img src="img/{f}.jpg" alt="{n}" loading="lazy"></div>' for f, n, c, x, y in WALK)
    rm = ''.join(f'<div class="wroom" style="left:{l}%;top:{t}%;width:{w}%;height:{h}%">{n if h>6 else ""}</div>' for l, t, w, h, n in ROOMS)
    return f"""<section style="padding:0"><div class="wrap"><div class="walk"><div class="w-stick">
<div class="w-view">{fr}<div class="w-ui"><div class="wname"></div><div class="wcap"></div><div class="wbar"><i></i></div></div></div>
<div class="plan"><h5>Walk the plan</h5><div class="pf">{rm}<div class="wdot" style="left:50%;top:99%"></div></div><p style="font-size:.72rem;color:var(--mute);margin-top:10px">Photos are from different Blumer projects, shown as one walk.</p></div>
</div></div></div></section>"""

def inject(fn, marker, html, before=True):
    s = open(fn).read()
    if html in s: return
    s = s.replace(marker, (html + marker) if before else (marker + html), 1)
    open(fn, 'w').write(s)

# ---------- index + work injections ----------
inject('index.html', '<div class="marq">', rebuild_block('modern-3storey', 'modern-3storey', 'Watch a Blumer home <em>go up.</em>', 'Blueprint to finished home as you scroll. This is how Steve runs a build: plan, foundation, frame, roof, finish.') + walk_block())
inject('work.html', '<section style="padding-top:0"><div class="wrap"><div class="head reveal"><div class="eyebrow">Project stories</div>', walk_block())

# ---------- services ----------
ICON = {
 'house': '<path pathLength="1" d="M8 34 L40 10 L72 34"/><path pathLength="1" d="M16 30 V56 H64 V30"/><path class="ac" pathLength="1" d="M34 56 V40 H46 V56"/>',
 'duplex': '<path pathLength="1" d="M6 56 H78"/><path pathLength="1" d="M10 56 V26 L30 12 L42 22 L54 12 L74 26 V56"/><path class="ac" pathLength="1" d="M26 56 V42 H34 V56 M50 56 V42 H58 V56"/>',
 'row': '<path pathLength="1" d="M4 56 H80"/><path pathLength="1" d="M8 56 V24 H28 V56 M28 56 V18 H48 V56 M48 56 V24 H68 V56 H72"/><path class="ac" pathLength="1" d="M14 34 H22 M34 28 H42 M54 34 H62"/>',
 'reno': '<path pathLength="1" d="M10 56 V30 L34 14 L58 30 V56 Z"/><path class="ac" pathLength="1" d="M58 40 H76 V56 H58"/><path pathLength="1" d="M66 22 L74 14 L80 20 L72 28 Z"/>',
 'comm': '<path pathLength="1" d="M8 56 H76 M14 56 V22 H46 V56 M46 56 V34 H70 V56"/><path class="ac" pathLength="1" d="M22 30 H30 M22 40 H30 M22 50 H30 M54 42 H62"/>',
 'fire': '<path pathLength="1" d="M6 56 H78"/><path pathLength="1" d="M14 56 V34 L38 18 L62 34 V56"/><path class="ac" pathLength="1" d="M40 12 C 36 20, 46 22, 42 30 C 52 24, 50 14, 40 12"/>',
}
SERV = {
 'custom-homes': dict(n='Custom homes', ic='house', img='modern-3storey', short='Designed with you, built on your lot.',
   intro='Steve has planned, designed and built custom homes in Calgary for 34 years, from budget-minded to price-is-no-object. His layouts combine good looks, space efficiency and function.',
   inc=['Floor plan work with Steve, exteriors and interiors with Rosanne Fleury', 'Permits, drawings and city approvals', 'His own trades and site supervisors', 'Three ways to build: you pay builder\'s cost, bank draws, or builder financing'],
   steps=[('Talk it through', 'Lot, size, taste, timing. Steve texts you back himself.'), ('Design', 'Layouts, elevations, kitchens and baths.'), ('Permits and pricing', 'Drawings, approvals and a clear scope.'), ('Build', 'Trades booked, site supervised, updates as it goes.')],
   faq=[('Can I build on a lot I already own?', 'Yes. Most of Steve\'s clients do.'), ('Who designs it?', 'Steve plans the layout. Rosanne Fleury, with a Masters in Design, does exteriors and interior details.'), ('How do I pay?', 'Pick one of the three ways to build. Option 1 is builder\'s cost with no markup.')]),
 'infill-duplexes': dict(n='Infill and duplexes', ic='duplex', img='infill', short='New homes that fit old streets.',
   intro='Calgary\'s inner city is where Blumer Homes does most of its work: older lots, new homes that fit the street, and plans that make a narrow lot feel bigger than it is.',
   inc=['Homes designed to blend in with their neighbours', 'Tall ceilings and big windows for light on narrow lots', 'Duplexes and homes with legal basement suites', 'Pricing that makes sense for investors'],
   steps=[('Check the lot', 'Size, zoning and what fits.'), ('Design for the street', 'Massing and materials that suit the block.'), ('Permits', 'Development and building permits handled.'), ('Build', 'Demolition if needed, then construction.')],
   faq=[('Do you handle demolition?', 'Yes. If there is an old house on the lot, Steve manages it.'), ('Can it have a basement suite?', 'Yes, a legal developed suite is a common request.'), ('Which neighbourhoods?', 'Calgary inner city, including Hillhurst, and around the city.')]),
 'townhomes-multi-unit': dict(n='Townhomes and multi-unit', ic='row', img='hero', short='The bigger builds Steve wants more of.',
   intro='Steve manages larger residential projects, and townhome and multi-unit work is exactly what he wants more of. An 8-unit project is waiting on permits now. Landowners and investors: <a href="townhomes-multi-family.html">see the dedicated Townhomes &amp; Multi-Family page</a> for fees and process on bigger builds.',
   inc=['Project management from permits through completion', 'Site supervision by his own contract supervisors', 'Scheduling trades across several units at once', 'Clear reporting to owners and investors'],
   steps=[('Scope', 'Units, lot, budget and timeline.'), ('Design and approvals', 'Plans and permits for multiple units.'), ('Trade schedule', 'Sequencing so units finish together.'), ('Build and handover', 'Supervised start to finish.')],
   faq=[('How many units?', 'Duplexes, rowhouses, and larger. Bigger projects are welcome.'), ('Anywhere in Alberta?', 'If the project is big enough, yes.'), ('Who is this for?', 'Developers, investors and landowners.')]),
 'renovations-additions': dict(n='Renovations and additions', ic='reno', img='house-2', short='Big changes to a home you already own.',
   intro='Blumer Homes is a builder and renovator. Large renovations, additions and garage suites get the same planning, trades and supervision as a new build.',
   inc=['Design and drawings for the new layout', 'Permits and inspections', 'Demolition and rebuild of the affected areas', 'One point of contact from start to finish'],
   steps=[('Walk the house', 'What you want and what the structure allows.'), ('Design', 'Plans that fit your home and budget.'), ('Permits', 'Drawings and approvals.'), ('Build', 'Trades and supervision to completion.')],
   faq=[('Garage suites?', 'Yes. Garage suites and additions are common projects.'), ('Do I move out?', 'It depends on scope. Steve tells you before you commit.'), ('Small jobs?', 'This is for larger renovations, not small repairs.')]),
 'coaching': dict(n='Build it yourself, with Steve', ic='reno', img='house-2', short='Contract your own build, with Steve in your corner.',
   intro="Want to contract your own home or renovation? Steve works with you for a relatively small fee. He'll also teach you the construction business, and he has ready-to-go floor plans you can buy.",
   inc=['Help planning and running your own home build or renovation', 'Lessons in the construction business from 34 years on the job', 'Ready-to-go floor plans to buy, some of the best layouts Steve has drawn', 'Help with permits, trades, scheduling and inspections as you go'],
   steps=[('Tell Steve the project', 'What you are building and how much you want to run yourself.'), ('Pick your help', 'Coaching on your own build, a plan to buy, or both.'), ('Build it', 'You run the job. Steve helps you plan, check the work and avoid mistakes.'), ('Finish strong', 'Inspections, punch list and handover.')],
   faq=[('I already pulled my own permit. Can Steve still help?', 'Yes. This is made for people contracting their own job.'), ('Can I just buy a floor plan?', 'Yes. Steve has many ready-to-go plans.'), ('What does it cost?', 'A relatively small fee. Steve quotes it once he knows the project.')]),
 'commercial-builds': dict(n='Commercial and clubhouses', ic='comm', img='comm-2', short='Clubhouses, cafes and more.',
   intro='The same project management on commercial work: the Glenmore Sailing Club renovation, the Calgary Yacht Club clubhouse and the Good Earth Cafe second floor.',
   inc=['Renovations that keep the original design', 'New clubhouse builds from an architect\'s plans', 'Interior fit-outs, including a new commercial kitchen', 'A 10,000 sq ft church currently underway'],
   steps=[('Brief', 'What the building needs to do.'), ('Plans', 'Your architect\'s, or Blumer Homes designs it.'), ('Approvals', 'Permits and inspections.'), ('Build', 'Managed to your budget.')],
   faq=[('Which projects?', 'See Glenmore Sailing Club, Calgary Yacht Club and Good Earth Cafe on the Commercial page.'), ('Do you work from our architect?', 'Yes, as at the Yacht Club.'), ('Budget?', 'Steve scopes it with you before anything starts.')]),
 'fort-mcmurray-rebuilds': dict(n='Fort McMurray rebuilds', ic='fire', img='house-winter', short='Rebuild the home you lost, or a better one.',
   intro='Blumer Homes is on the Government of Alberta RMWB Approved Builders List and helped families rebuild after the fire. A replica of the home you lost, or an upgraded version.',
   inc=['Approved builder: RMWB list', 'National Home Warranty program member', 'Custom site-built cabinets, open tread stairs, steam shower', 'Replica or upgrade, your call'],
   steps=[('Your plan', 'What you had, what you want.'), ('Approvals', 'Permits and insurer paperwork support.'), ('Build', 'Managed start to finish.'), ('Move in', 'A home built the way you want it.')],
   faq=[('Can you rebuild exactly what I had?', 'Yes, a replica is possible if you have the plans.'), ('Are you approved?', 'Blumer Homes is on the RMWB Approved Builders List.'), ('Warranty?', 'National Home Warranty program.')]),
}

MAP = lambda q, z=10: f'<div class="map-emb"><a class="map-fb" href="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}" target="_blank" rel="noopener">Open {q} in Google Maps</a><iframe loading="lazy" referrerpolicy="no-referrer-when-downgrade" title="Map of {q}" src="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}&z={z}&output=embed"></iframe></div><p class="map-cap"><a href="https://www.google.com/maps?q={urllib.parse.quote_plus(q)}" target="_blank" rel="noopener">Open in Google Maps →</a></p>'

def svc_ld(v, slug):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "Service", "name": v['n'], "serviceType": v['n'], "description": v['intro'],
        "provider": {"@type": "HomeAndConstructionBusiness", "name": "Blumer Homes", "telephone": "+1-403-923-0015", "email": "steve.blumer@gmail.com", "address": {"@type": "PostalAddress", "addressLocality": "Calgary", "addressRegion": "AB", "addressCountry": "CA"}},
        "areaServed": [{"@type": "City", "name": "Calgary"}, {"@type": "AdministrativeArea", "name": "Alberta"}]}) + '</script>'

cards = ''.join(f'<a class="scard reveal" href="service-{k}.html"><svg viewBox="0 0 84 64">{ICON[v["ic"]]}</svg><h3>{v["n"]}</h3><p>{v["short"]}</p><span class="go">Learn more →</span></a>' for k, v in SERV.items())
page('services.html', 'Services | Blumer Homes Calgary', 'Custom homes, infill and duplexes, townhomes and multi-unit, renovations and additions, commercial builds and Fort McMurray rebuilds by Blumer Homes.', f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Services</div><div class="eyebrow">What Steve builds</div><h1>Seven ways to <em>get built.</em></h1><p>Same trades, same supervisors, same builder's cost. Pick the kind of project and see how it works.</p></div></section>
<section style="padding-top:10px"><div class="wrap"><div class="sgrid">{cards}</div></div></section>
{rebuild_block('traditional', 'traditional', 'Every project goes up <em>the same way.</em>', 'Plan, foundation, frame, roof, finish. Steve manages each stage.')}
<section style="padding-top:0"><div class="wrap"><div class="head reveal"><div class="eyebrow">Landowners &amp; investors</div><h2>Got land for <em>townhomes or multi-family?</em></h2><p style="color:var(--mute)">Steve manages larger residential projects end to end. <a href="townhomes-multi-family.html">See the Townhomes &amp; Multi-Family page</a> for how the PM fee works on bigger builds.</p></div></div></section>
<section><div class="wrap two"><div class="reveal"><div class="eyebrow">Service area</div><h2 style="margin:10px 0 14px">Calgary first. <em>Alberta for the right project.</em></h2><p style="color:var(--mute)">Inner-city Calgary is home base. Larger projects elsewhere in Alberta, like Fort McMurray.</p><a class="btn btn-dark" style="margin-top:18px" href="areas.html">See areas</a></div>{MAP('Calgary, Alberta', 9)}</div></section>{CTA}""")

for k, v in SERV.items():
    inc = ''.join(f'<li>{x}</li>' for x in v['inc'])
    tl = ''.join(f'<div class="it"><h3>{a}</h3><p>{b}</p></div>' for a, b in v['steps'])
    fq = ''.join(f'<details class="reveal"><summary>{q}</summary><p>{a}</p></details>' for q, a in v['faq'])
    ld = svc_ld(v, k) + '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in v['faq']]}) + '</script>' + crumb_ld([('Home', 'index.html'), ('Services', 'services.html'), (v['n'], f'service-{k}.html')])
    others = ''.join(f'<a class="chip" href="service-{o}.html">{ov["n"]}</a>' for o, ov in SERV.items() if o != k)
    place = 'Fort McMurray, Alberta' if k == 'fort-mcmurray-rebuilds' else 'Calgary, Alberta'
    page(f'service-{k}.html', f'{v["n"]} in Calgary | Blumer Homes', v['intro'][:155], f"""{ld}
<section class="phero"><div class="wrap two" style="align-items:end"><div><div class="crumb"><a href="index.html">Home</a> / <a href="services.html">Services</a> / {v['n']}</div><div class="eyebrow">{v['n']}</div><h1>{v['short']}</h1><p>{v['intro']}</p>
<div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap"><a class="btn btn-dark" href="{TEL}">Text Steve</a><a class="btn btn-line" href="plan-your-build.html">Plan your build</a></div></div>
<img class="clip" src="img/{v['img']}.jpg" alt="{v['n']}" style="border-radius:22px;aspect-ratio:4/3;object-fit:cover;width:100%"></div></section>
<section class="build"><div class="wrap two"><div class="reveal"><div class="eyebrow">What's included</div><h2 style="margin:10px 0 14px">Everything but <em>the cheque.</em></h2><ul style="list-style:none;display:grid;gap:10px">{''.join(f'<li style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px">{x}</li>' for x in v['inc'])}</ul></div>
<div class="tl"><div class="rail"></div><div class="fill"></div>{tl}</div></div></section>
<section><div class="wrap two"><div class="reveal"><div class="eyebrow">Where we build</div><h2 style="margin:10px 0 14px">{v['n']} in <em>{place.split(',')[0]}.</em></h2><p style="color:var(--mute)">Blumer Homes, Calgary, Alberta. Text 403-923-0015 or <a href="contact.html">send your lot</a>.</p></div>{MAP(place, 10)}</div></section>
<section style="padding-top:0"><div class="wrap" style="max-width:860px"><div class="head reveal"><h2>Common <em>questions.</em></h2></div>{fq}<div class="chips" style="margin-top:30px">{others}</div></div></section>{CTA}""")

# ---------- plan your build (configurator) ----------
page('plan-your-build.html', 'Plan your build | Blumer Homes', 'Sketch your home: lot width, storeys, style, basement suite and garage. Send the plan to Steve.', f"""
<section class="phero"><div class="wrap"><div class="crumb"><a href="index.html">Home</a> / Plan your build</div><div class="eyebrow">Plan your build</div><h1>Sketch it. <em>Send it to Steve.</em></h1><p>Pick a lot, a size and a style and watch it draw itself. Steve takes it from there and texts you back.</p></div></section>
<section style="padding-top:10px"><div class="wrap cfg">
<div class="ctl"><div><h6>Lot width</h6><div class="seg" data-k="w"><button data-v="25">25 ft</button><button data-v="35" class="on">35 ft</button><button data-v="50">50 ft</button></div></div>
<div><h6>Storeys</h6><div class="seg" data-k="s"><button data-v="1">1</button><button data-v="2" class="on">2</button><button data-v="3">3</button></div></div>
<div><h6>Style</h6><div class="seg" data-k="y"><button data-v="trad" class="on">Traditional</button><button data-v="mod">Modern</button><button data-v="wc">West Coast</button></div></div>
<div><h6>Extras</h6><div style="display:grid;gap:10px"><div class="sw" data-k="b"><i></i>Legal basement suite</div><div class="sw on" data-k="g"><i></i>Attached garage</div></div></div>
<div><h6>How do you want to build?</h6><div class="seg" data-k="m"><button data-v="1" class="on">I pay builder's cost</button><button data-v="2">Bank draws</button><button data-v="3">Builder finances</button></div></div></div>
<div><div class="stage3"><svg id="hs" viewBox="0 0 640 380"></svg></div>
<div class="readout"><div><b id="o1">0</b><span>sq ft footprint</span></div><div><b id="o2">0</b><span>sq ft total, rough</span></div><div><b id="o3">0</b><span>floors</span></div></div>
<p style="font-size:.82rem;color:var(--mute);margin:10px 0 16px">Rough numbers for a sketch. Steve confirms everything on your actual lot.</p>
<a class="btn btn-dark" id="send" href="mailto:steve.blumer@gmail.com">Send this plan to Steve</a> <a class="btn btn-line" href="{TEL}">Or text 403-923-0015</a></div>
</div></section>
{CTA}""", """
const st={w:35,s:2,y:'trad',b:false,g:true,m:1};const hs=document.getElementById('hs');
const L=(d,a='',dl=0)=>`<path class="dr" pathLength="1" d="${d}" style="--d:${dl}s" ${a}/>`;
function draw(){const sc=5.2,GY=270,wpx=Math.min(430,(st.w-6)*sc+60),x0=230-wpx/2+ (st.g?-38:0),h=74,bh=st.s*h,top=GY-bh;let o='';
 o+=`<rect x="0" y="${GY}" width="640" height="110" fill="#d8c7a8" class="fi" style="--d:.1s"/><line class="dr" pathLength="1" x1="0" y1="${GY}" x2="640" y2="${GY}" stroke="#6b5a3e" stroke-width="2.5" style="--d:0s"/>`;
 if(st.b)o+=`<rect x="${x0}" y="${GY}" width="${wpx}" height="70" fill="#c9b894" class="fi" style="--d:1s"/>`+L(`M${x0} ${GY}V${GY+70}H${x0+wpx}V${GY}`,'stroke="#6b5a3e" stroke-width="2" fill="none" stroke-dasharray="1" ',.9)+`<rect x="${x0+14}" y="${GY+6}" width="34" height="26" fill="#fff" stroke="#6b5a3e" stroke-width="2" class="fi" style="--d:1.5s"/><text x="${x0+wpx/2}" y="${GY+54}" text-anchor="middle" font-size="13" fill="#4e3f27" class="fi" style="--d:1.6s">Legal basement suite</text>`;
 o+=`<rect x="${x0}" y="${top}" width="${wpx}" height="${bh}" fill="${st.y==='wc'?'#e9ddc6':'#f6efe2'}" class="fi" style="--d:.5s"/>`+L(`M${x0} ${GY}V${top}H${x0+wpx}V${GY}`,'stroke="#1d1b18" stroke-width="3" fill="none"',.2);
 if(st.y==='trad')o+=`<polygon points="${x0-12},${top} ${x0+wpx/2},${top-58} ${x0+wpx+12},${top}" fill="#8a6a4f" class="fi" style="--d:.9s"/>`+L(`M${x0-12} ${top}L${x0+wpx/2} ${top-58}L${x0+wpx+12} ${top}Z`,'stroke="#1d1b18" stroke-width="3" fill="none"',.7);
 if(st.y==='mod')o+=`<rect x="${x0-14}" y="${top-14}" width="${wpx+28}" height="14" fill="#2b2926" class="fi" style="--d:.9s"/>`+L(`M${x0-14} ${top-14}H${x0+wpx+14}V${top}H${x0-14}Z`,'stroke="#1d1b18" stroke-width="3" fill="none"',.7);
 if(st.y==='wc')o+=`<polygon points="${x0-14},${top} ${x0+wpx+14},${top} ${x0+wpx+14},${top-30} ${x0-14},${top-52}" fill="#b5652b" class="fi" style="--d:.9s"/>`+L(`M${x0-14} ${top}H${x0+wpx+14}V${top-30}L${x0-14} ${top-52}Z`,'stroke="#1d1b18" stroke-width="3" fill="none"',.7)+Array.from({length:Math.floor(wpx/14)},(_,i)=>`<line x1="${x0+8+i*14}" y1="${GY-4}" x2="${x0+8+i*14}" y2="${GY-h+8}" stroke="#a88459" stroke-width="3" class="fi" style="--d:${1+i*.03}s"/>`).join('');
 const n=Math.max(1,Math.floor(wpx/62));for(let f=0;f<st.s;f++){const fy=GY-(f+1)*h+16;for(let i=0;i<n;i++){const wx=x0+16+i*((wpx-32)/n)+((wpx-32)/n-30)/2;if(f===0&&i===0)continue;o+=`<rect x="${wx}" y="${fy}" width="30" height="34" fill="#cfe3ee" stroke="#1d1b18" stroke-width="2.5" class="fi" style="--d:${1.1+f*.2+i*.08}s"/><line x1="${wx+15}" y1="${fy}" x2="${wx+15}" y2="${fy+34}" stroke="#1d1b18" stroke-width="1.5" class="fi" style="--d:${1.2+f*.2}s"/>`}}
 o+=`<rect x="${x0+14}" y="${GY-52}" width="26" height="52" fill="#7a4a2a" stroke="#1d1b18" stroke-width="2.5" class="fi" style="--d:1.3s"/>`;
 if(st.g){const gx=x0+wpx+12;o+=`<rect x="${gx}" y="${GY-64}" width="82" height="64" fill="#f6efe2" class="fi" style="--d:1s"/>`+L(`M${gx} ${GY}V${GY-64}H${gx+82}V${GY}`,'stroke="#1d1b18" stroke-width="3" fill="none"',.8)+`<rect x="${gx+10}" y="${GY-46}" width="62" height="46" fill="#cbbfa9" stroke="#1d1b18" stroke-width="2.5" class="fi" style="--d:1.5s"/>`+[1,2,3].map(i=>`<line x1="${gx+10}" y1="${GY-46+i*11.5}" x2="${gx+72}" y2="${GY-46+i*11.5}" stroke="#1d1b18" stroke-width="1.5" class="fi" style="--d:1.6s"/>`).join('')}
 o+=`<g class="fi" style="--d:1.8s"><circle cx="560" cy="${GY-18}" r="20" fill="#7aa572"/><rect x="558" y="${GY-6}" width="4" height="10" fill="#6b5a3e"/></g><g class="fi" style="--d:.3s"><circle cx="560" cy="60" r="26" fill="#f4c46b"/></g>`;
 hs.innerHTML=o;const foot=Math.round((st.w-10)*40),tot=foot*st.s+(st.b?Math.round(foot*.6):0);o1.textContent=foot.toLocaleString();o2.textContent=tot.toLocaleString();o3.textContent=st.s+(st.b?' + suite':'');
 const ways={1:"I'd pay builder's cost",2:'Bank draws',3:'Builder finances'},nm={trad:'Traditional',mod:'Modern',wc:'West Coast'};
 const body=`Hi Steve,\\n\\nI sketched a project on your site:\\n- Lot width: ${st.w} ft\\n- Storeys: ${st.s}\\n- Style: ${nm[st.y]}\\n- Legal basement suite: ${st.b?'yes':'no'}\\n- Attached garage: ${st.g?'yes':'no'}\\n- How I want to build: ${ways[st.m]}\\n- Rough size: about ${tot.toLocaleString()} sq ft\\n\\nMy lot or area:\\nMy phone:\\n`;
 send.href='mailto:steve.blumer@gmail.com?subject='+encodeURIComponent('Plan my build: '+st.w+' ft lot, '+st.s+' storey')+'&body='+encodeURIComponent(body)}
document.querySelectorAll('.seg').forEach(g=>g.querySelectorAll('button').forEach(b=>b.onclick=()=>{g.querySelectorAll('button').forEach(x=>x.classList.remove('on'));b.classList.add('on');const k=g.dataset.k;st[k]=isNaN(b.dataset.v)?b.dataset.v:+b.dataset.v;draw()}));
document.querySelectorAll('.sw').forEach(s=>s.onclick=()=>{s.classList.toggle('on');st[s.dataset.k]=s.classList.contains('on');draw()});draw();""")

"""Build the whole site into public/. No downloads: everything comes from data/.
Usage: python3 build/build.py"""
import csv, hashlib, html, io, json, math, os, re, shutil, sys, time
from datetime import date, timedelta
import blog, geo, guides, lakepage as P, model
from lakepage import AND, chg, e, feet, fit, n1, n2, table
from model import MONTHS, nice
from states import STATES
from systems import SYS
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../public'; BASE = 'https://lakelevelsinformation.com'; SITE = 'Lake Levels Information'
CSS = open(HERE + '/assets/site.css').read(); JS = open(HERE + '/assets/app.js').read(); ver = lambda s: hashlib.md5(s.encode()).hexdigest()[:8]
PAGES = []           # (path, last change)
LOGO = '<svg viewBox="0 0 17 32" aria-hidden="true"><rect x="1" y="1" width="15" height="30" fill="#fff"/><rect x="1" y="17" width="15" height="14" fill="#35a3bb"/><path d="M16 5h-7M16 9h-4M16 13h-7M16 17h-4M16 21h-7M16 25h-4" stroke="#0b3c49" stroke-width="1.8"/></svg>'
NAV = [('All lakes', '/lakes/'), ('States', '/states/'), ('Highs and lows', '/rankings/'), ('River systems', '/lake-systems/'), ('Guides', '/guides/')]
N = ' class="n"'


GA = 'G-PY3295M570'      # Google Analytics 4 measurement ID

class Shell:
    day = None; stamp = ''
    def url(s, p): return BASE + p
    def __call__(s, path, title, desc, body, crumbs=(), ld=(), day=None, noindex=False):
        assert title.count('"') == 0; ld = list(ld)
        if crumbs: ld.append({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': BASE + u} for i, (n, u) in enumerate((('Lake levels', '/'),) + tuple(crumbs))]})
        nav = ''.join(f'<li><a href="{u}"{" aria-current=page" if path.startswith(u) else ""}>{t}</a></li>' for t, u in NAV)
        h = f'''<!doctype html><html lang="en" data-v="{s.stamp}"><head><meta charset="utf-8"><script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA}')</script><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}">{'<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{BASE}{path}">'}<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{BASE}/share.png"><meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0b3c49"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="manifest" href="/site.webmanifest"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600&amp;family=Public+Sans:wght@400;500;600&amp;display=swap"><link rel="stylesheet" href="/site.css?v={ver(CSS)}">{"".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>' for x in ld)}</head><body><a class="skip" href="#main">Skip to content</a><header class="top"><div class="w"><a class="logo" href="/">{LOGO}<span>{SITE}</span></a><nav aria-label="Main"><ul>{nav}</ul></nav><div class="find"><input type="search" placeholder="Find a lake" aria-label="Find a lake" autocomplete="off"><ul class="hits"></ul></div></div></header><main id="main">{body}</main><footer class="foot"><div class="w"><ul><li><a href="/about/">About</a></li><li><a href="/data-sources/">Data sources</a></li><li><a href="/contact/">Contact</a></li><li><a href="/privacy/">Privacy</a></li></ul><p>Lake levels come from public agencies and are provisional. Do not use them for navigation or in a flood emergency: follow the National Weather Service and local officials. {SITE} is independent and is not a government site.</p></div></footer><script src="/app.js?v={ver(JS)}" defer></script></body></html>'''
        write(path + 'index.html' if path.endswith('/') else path, h)
        if not noindex: PAGES.append((path, day or s.day))


def write(p, t):
    f = OUT + p; os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'wb' if isinstance(t, bytes) else 'w', **({} if isinstance(t, bytes) else {'encoding': 'utf-8'})) as fh: fh.write(t)


def dist(a, b):
    p = math.radians; h = math.sin(p(b.lat - a.lat) / 2) ** 2 + math.cos(p(a.lat)) * math.cos(p(b.lat)) * math.sin(p(b.lon - a.lon) / 2) ** 2
    return 7917.6 * math.asin(math.sqrt(h))


def lake_table(ls, state=False, pct=None):
    pct = any(l.x.get('pct') for l in ls) if pct is None else pct
    head = [('Lake', ''), ('Level (ft)', N), ('7-day change', N), ('Against full (ft)', N), ('Against average for the date (ft)', N)] + ([('Percent full', N)] if pct else []) + [('Reading', ' class="n hidem"')]
    v = lambda x: '' if x is None else f'{x}'; sg = lambda x: '' if x is None else '0.0' if abs(x) < .05 else f'{"+" if x > 0 else "&minus;" if x < 0 else ""}{abs(x):,.1f}'
    rows = [f'<tr><th scope="row"><a href="/lakes/{l.slug}/">{e(l.short)}</a>{f" <small>{chr(44).join(l.states)}</small>" if state or len(l.states) > 1 else ""}</th><td{N} data-v="{l.now}">{n2(l.now)}</td><td{N} data-v="{v(l.d7)}">{chg(l.d7) if l.d7 is not None else ""}</td><td{N} data-v="{v(l.gap)}">{sg(l.gap)}</td><td{N} data-v="{v(l.vs)}">{sg(l.vs)}</td>' + (f'<td{N} data-v="{l.x["pct"][0] if l.x.get("pct") else ""}">{f"{l.x['pct'][0]:g}%" if l.x.get("pct") else ""}</td>' if pct else '') + f'<td class="n hidem" data-v="{l.day.toordinal()}">{MONTHS[l.day.month - 1][:3]} {l.day.day}</td></tr>' for l in ls]
    if all(l.gap is None for l in ls):              # no official full level for any of them: leave the empty column out
        head.pop(3); rows = [r.replace(f'<td{N} data-v=""></td>', '', 1) if ls[i].d7 is not None else r.replace(f'<td{N} data-v=""></td>', '\0', 1).replace(f'<td{N} data-v=""></td>', '', 1).replace('\0', f'<td{N} data-v=""></td>') for i, r in enumerate(rows)]
    return table(head, rows, ' class="sort"')


def tally(ls):
    """'Of the 40 lakes with enough history ...' in one or two plain sentences."""
    k = [l for l in ls if l.vs is not None]
    if len(k) < 3: return ''
    lo, hi = sum(l.vs <= -2 for l in k), sum(l.vs >= 2 for l in k); mid = len(k) - lo - hi; up, dn = sum((l.d7 or 0) >= .1 for l in ls), sum((l.d7 or 0) <= -.1 for l in ls)
    return f'Of the {len(k)} with enough history to compare, {hi} {"is" if hi == 1 else "are"} 2 feet or more above average for the date, {lo} {"is" if lo == 1 else "are"} 2 feet or more below, and {mid} {"is" if mid == 1 else "are"} close to normal. Over the past week, {up} rose and {dn} fell.'


def key(): return '<ul class="key"><li><span class="dot" style="background:#0b3c49"></span>2 ft or more above average for the date</li><li><span class="dot" style="background:#1f9bb5"></span>Near average</li><li><span class="dot" style="background:#d1451f"></span>2 ft or more below</li><li><span class="dot" style="background:#7d959c"></span>Not enough history</li></ul>'


def main():
    t0 = time.time(); L = model.load(); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); shell = Shell()
    shell.day = max(l.day for l in L); shell.stamp = ver(str(shell.day) + str(sum(l.now for l in L))); by = {l.slug: l for l in L}; rec = json.load(open(HERE + '/../data/recreation.json'))
    top = sorted(L, key=lambda l: (-l.vol, l.short)); alpha = sorted(L, key=lambda l: re.sub(r'^lake (of the )?', '', l.short.lower()))
    posts = blog.load()
    for l in L: l.posts = [(p['slug'], p['h1']) for p in posts if l.slug in p.get('lakes', [])][:4]
    if posts and NAV[-1][1] != '/blog/': NAV.append(('Blog', '/blog/'))
    if os.path.isdir(HERE + '/assets/photos'): shutil.copytree(HERE + '/assets/photos', OUT + '/photos')
    write('/site.css', CSS); write('/app.js', JS); write('/favicon.svg', LOGO.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" '))
    write('/site.webmanifest', json.dumps(dict(name=SITE, short_name='Lake Levels', start_url='/', display='standalone', background_color='#ffffff', theme_color='#0b3c49', icons=[dict(src='/favicon.svg', sizes='any', type='image/svg+xml')])))
    if os.path.exists(HERE + '/assets/share.png'): shutil.copy(HERE + '/assets/share.png', OUT + '/share.png')
    idx = []
    for l in L:
        try: x, y = geo.project(l.lon, l.lat, l.states[0])
        except Exception: x = y = None
        idx.append([l.slug, l.short, ', '.join(l.states), l.now, l.vs, l.d7, round(x, 1), round(y, 1), l.day.isoformat(), l.vol])
    write('/lakes.json', json.dumps(idx, separators=(',', ':'), ensure_ascii=False))
    # ---- lake pages
    for l in L:
        near = sorted(((dist(l, m), m) for m in L if m is not l), key=lambda t: t[0])[:6]
        s2 = lambda *a, **k: shell(*a, **{**k, 'day': l.day}); s2.url = shell.url; P.page(l, near, rec.get(l.slug), s2)
        write(f'/embed/{l.slug}.html', P.embed(l, BASE)); buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n'); w.writerow(['date', 'level_ft'])
        for i in range(730, -1, -1):
            d = l.day - timedelta(days=i); v = l.now if i == 0 else l.at(d)
            if v is not None: w.writerow([d, f'{v:.2f}'])
        write(f'/lakes/{l.slug}/levels.csv', buf.getvalue())
    # ---- states
    ST = {s: [l for l in alpha if s in l.states] for s in STATES}; natl = geo.paths()
    assert all(ST.values()), [s for s in ST if not ST[s]]
    for s, info in STATES.items():
        ls = ST[s]; nm = info['name']; n = len(ls); pop = sorted(ls, key=lambda l: (-l.vol, -(l.f.get('area') or 0)))[:3]
        path, h, f = geo.state_map(nm)
        def dot(l):
            x, y = f(l.lon, l.lat); c = '#7d959c' if l.vs is None else '#d1451f' if l.vs <= -2 else '#0b3c49' if l.vs >= 2 else '#1f9bb5'
            return f'<a href="/lakes/{l.slug}/"><circle cx="{x:.0f}" cy="{y:.0f}" r="7" fill="{c}"><title>{e(l.short)}: {n2(l.now)} ft</title></circle></a>' if -8 < x < 648 and -8 < y < h + 8 else ''
        big = sorted([l for l in ls if l.f.get('area')], key=lambda l: -l.f['area'])[:5]
        moves = sorted([l for l in ls if l.d7 is not None and abs(l.d7) >= .5], key=lambda l: -abs(l.d7))[:3]
        words = f'<p class="lead">Today&rsquo;s water level for {n} {nm} {"lake" if n == 1 else "lakes"}, updated every day from official gauges.' + (f' {tally(ls)}' if tally(ls) else '') + '</p>'
        if moves: words += '<p class="prose">Biggest moves this week: ' + AND([f'<a href="/lakes/{l.slug}/">{e(l.short)}</a> ({"up" if l.d7 > 0 else "down"} {feet(l.d7)})' for l in moves]) + '.</p>'
        sysl = [(p, t) for p, t, short_, test, *_ in SYS if sum(test(l) for l in ls) >= 3]
        src = AND(sorted({P.SRC[l.k][0] for l in ls}))
        nb = f'''<div class="w"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Lake levels</a> &rsaquo; <a href="/states/">States</a> &rsaquo; {nm}</nav><section style="padding-top:14px"><h1>{nm} lake levels</h1>{words}</section></div>
<section><div class="w"><div class="two"><figure><svg class="map" viewBox="0 0 640 {h}" role="img" aria-label="Map of {nm} lakes in this list"><path d="{path}"/>{"".join(dot(l) for l in ls)}</svg></figure><div><h2>Where the lakes are</h2><p>Each dot is a lake. Its color shows how today&rsquo;s level compares with the average for the date.</p>{key()}{("<h3>Most looked-up</h3><ul>" + "".join(f"<li><a href=/lakes/{l.slug}/>{e(l.short)}</a>: {n2(l.now)} ft</li>" for l in pop) + "</ul>") if n > 5 else ""}</div></div></div></section>
<section><div class="w"><h2>All {nm} lakes on this site</h2><p class="prose">Select a column heading to sort. &ldquo;Against full&rdquo; uses the full or normal level set by the lake&rsquo;s operator, where there is one.</p>{lake_table(ls)}</div></section>
{f'<section><div class="w"><h2>Largest of these lakes by area</h2>{table([("Lake", ""), ("Acres", N), ("Dam", ""), ("Dam completed", N)], [f"<tr><th scope=row><a href=/lakes/{l.slug}/>{e(l.short)}</a></th><td{N}>{l.f['area']:,}</td><td>{e(l.f.get('dam', ''))}</td><td{N}>{l.f.get('year', '')}</td></tr>" for l in big])}<p class="note">Source: National Inventory of Dams.</p></div></section>' if len(big) >= 3 else ''}
<section><div class="w"><h2>Fishing and boating in {nm}</h2><ul><li><a href="{info["fish"]}">{e(info["agency"])}: fishing</a></li><li><a href="{info["lic"]}">{nm} fishing licenses</a></li>{f'<li><a href="{info["boat"]}">Boating rules and safety in {nm}</a></li>' if info["boat"] else ""}</ul>{("<h3>Lake systems in " + nm + "</h3><ul>" + "".join(f'<li><a href="/{p}/">{t}</a></li>' for p, t in sysl) + "</ul>") if sysl else ""}<p class="note">Levels on this page come from the {src}.</p></div></section>'''
        ex = AND([l.short for l in pop[:2]]) if n > 1 else pop[0].short
        desc = fit([f'Today’s {nm} lake levels', f' for {n} lakes' if n > 1 else '', f', including {ex}', ', updated daily', ' from official gauges', ', with weekly changes', ', full pool', ', averages', ', a map', ' and fishing links', '.'] if n > 1 else [f'Today’s {nm} lake levels', f' at {ex}', ', updated daily', ' from the official gauge', ', with weekly change', ', history', ', weather', ', a map', ' and links for fishing and boating', '.'])
        title = f'{nm} Lake Levels Today: {n} Lakes Updated Daily' if n > 4 else f'{nm} Lake Levels Today: Current Level & History'
        shell(f'/{info["slug"]}/', title, desc if desc.endswith('.') else desc[:159] + '.', nb, crumbs=[('States', '/states/'), (nm, f'/{info["slug"]}/')], ld=[{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'{nm} lake levels', 'url': f'{BASE}/{info["slug"]}/', 'dateModified': shell.day.isoformat()}])
    # ---- national map used on the home page and the states page
    mp = lambda: f'<svg class="map" data-dots viewBox="0 0 975 610" role="img" aria-label="Map of the United States. Each dot is a lake.">' + ''.join(f'<a href="/{STATES[s]["slug"]}/"><path d="{natl[STATES[s]["name"]]}"><title>{STATES[s]["name"]}: {len(ST[s])} {"lake" if len(ST[s]) == 1 else "lakes"}</title></path></a>' for s in STATES) + '</svg>'
    stl = '<ul class="states">' + ''.join(f'<li><a href="/{i["slug"]}/">{i["name"]}</a> <small>{len(ST[s])}</small></li>' for s, i in STATES.items()) + '</ul>'
    rise = sorted([l for l in L if l.d7 is not None and l.age <= 4], key=lambda l: -l.d7); fall = rise[::-1]
    mv = lambda ls: '<ul>' + ''.join(f'<li><a href="/lakes/{l.slug}/">{e(l.short)}</a> <small>{", ".join(l.states)}</small>: {chg(l.d7)}</li>' for l in ls) + '</ul>'
    pop = [l for l in top if l.vol][:24]
    home = f'''<div class="hero"><div class="w"><div><h1>Lake levels today</h1><p class="lead">Water levels for {len(L)} lakes and reservoirs in all 50 states, updated every day from official gauges. Find your lake to see how far it is from full, how it has changed and what is normal for the date.</p><p>{tally(L)}</p></div><figure>{mp()}{key()}</figure></div></div>
<section id="mine" hidden><div class="w"><h2>Your lakes</h2><ul class="mine"></ul></div></section>
<section><div class="w"><h2>Most looked-up lakes</h2>{lake_table(pop, True, False)}<p><a href="/lakes/">See all {len(L)} lakes A to Z</a></p></div></section>
<section><div class="w"><h2>Biggest changes this week</h2><div class="two"><div><h3>Rising</h3>{mv(rise[:7])}</div><div><h3>Falling</h3>{mv(fall[:7])}</div></div><p><a href="/rankings/">More highs, lows and records</a></p></div></section>
<section><div class="w"><h2>Lake levels by state</h2>{stl}</div></section>
<section><div class="w"><h2>Lakes that work together</h2><p class="prose">One operator or one river often ties a group of lakes together. These pages show each group side by side.</p><ul class="states">{"".join(f'<li><a href="/{p}/">{t}</a></li>' for p, t, *_ in SYS)}</ul></div></section>
<section><div class="w"><h2>Make sense of the numbers</h2><ul>{"".join(f'<li><a href="/guides/{g["slug"]}/">{g["h1"]}</a>: {g["card"]}</li>' for g in guides.G)}</ul></div></section>''' + (f'<section><div class="w prose"><h2>From the blog</h2>{blog.cards(posts[:4], "h3")}<p><a href="/blog/">All articles</a></p></div></section>' if posts else '')
    shell('/', 'Lake Levels Today: Current Water Levels in All 50 States', fit([f'Check today’s lake levels for {len(L)} lakes and reservoirs in all 50 states', ', updated daily from official gauges', ', with charts', ', full pool', ', history', ', weather', ', fishing', ' and boating', ' info', '.']), home,
          ld=[{'@context': 'https://schema.org', '@type': 'WebSite', 'name': SITE, 'url': BASE + '/', 'description': 'Daily water levels for lakes and reservoirs in all 50 states.'}, {'@context': 'https://schema.org', '@type': 'Organization', 'name': SITE, 'url': BASE + '/', 'logo': BASE + '/favicon.svg'}])
    shell('/states/', 'Lake Levels by State: All 50 States, Updated Daily', fit(['Pick a state to see today’s lake levels', f' for its lakes and reservoirs. {len(L)} lakes in all 50 states', ', updated daily', ' from official gauges', ', with maps', ', weekly changes', ' and history', '.']), f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; States</nav><section style="padding-top:14px"><h1>Lake levels by state</h1><p class="lead">Choose a state on the map or in the list. The number beside each state is how many of its lakes are on this site.</p></section></div><section><div class="w">{mp()}{key()}</div></section><section><div class="w"><h2>All 50 states</h2>{stl}</div></section>', crumbs=[('States', '/states/')])
    # ---- A to Z
    letters = {}
    for l in alpha: letters.setdefault(re.sub(r'^lake (of the )?', '', l.short.lower())[0].upper(), []).append(l)
    az = ''.join(f'<section id="{k}"><div class="w"><h2>{k}</h2><ul class="states">' + ''.join(f'<li><a href="/lakes/{l.slug}/">{e(l.short)}</a> <small>{", ".join(l.states)}</small></li>' for l in v) + '</ul></div></section>' for k, v in sorted(letters.items()))
    shell('/lakes/', f'All Lakes A to Z: {len(L)} Lake Levels Updated Daily', fit([f'An A to Z list of all {len(L)} lakes and reservoirs with daily water levels', ' on this site', ', from every state', '. Pick a lake to see its level today', ', a 12-month chart', ', full pool', ', history', ' and weather', '.']), f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; All lakes</nav><section style="padding-top:14px"><h1>All lakes A to Z</h1><p class="lead">{len(L)} lakes and reservoirs, sorted by the main word in the name. Lake Mead is under M.</p></section></div><nav class="toc" aria-label="Letters"><div class="w"><ul>{"".join(f"<li><a href=#{k}>{k}</a></li>" for k in sorted(letters))}</ul></div></nav>{az}', crumbs=[('All lakes', '/lakes/')])
    # ---- rankings
    fr = [l for l in L if l.age <= 5]; vs = sorted([l for l in fr if l.vs is not None and l.ny >= 10], key=lambda l: l.vs); gp = [l for l in fr if l.gap is not None and not l.seasonal and l.pool[2] != 'BOR']
    row = lambda l, x: f'<tr><th scope="row"><a href="/lakes/{l.slug}/">{e(l.short)}</a> <small>{", ".join(l.states)}</small></th><td{N}>{n2(l.now)}</td><td{N}>{x}</td></tr>'
    tb = lambda ls, h, f: table([('Lake', ''), ('Level (ft)', N), (h, N)], [row(l, f(l)) for l in ls]); s1 = lambda v: f'{"+" if v > 0 else "&minus;"}{abs(v):,.1f} ft'
    newlo = sorted([l for l in fr if l.n > 3650 and l.rec_lo[1] > l.day - timedelta(days=120)], key=lambda l: -l.vol); newhi = sorted([l for l in fr if l.n > 3650 and l.rec_hi[1] > l.day - timedelta(days=120)], key=lambda l: -l.vol)
    recs = lambda ls, w: '<ul>' + ''.join(f'<li><a href="/lakes/{l.slug}/">{e(l.short)}</a> ({", ".join(l.states)}): {n2((l.rec_lo if w else l.rec_hi)[0])} feet on {nice((l.rec_lo if w else l.rec_hi)[1])}, in a record that starts in {l.start.year}</li>' for l in ls[:20]) + '</ul>' if ls else '<p>None right now.</p>'
    tx = sorted([l for l in fr if l.x.get('pct')], key=lambda l: l.x['pct'][0])
    body = f'''<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; Highs and lows</nav><section style="padding-top:14px"><h1>Lake level highs and lows</h1><p class="lead">The lakes that rose and fell most this week, the ones furthest from normal and any new records. Rebuilt every day. Latest readings: {nice(shell.day)}.</p></section></div>
<section><div class="w"><h2>This week&rsquo;s biggest moves</h2><div class="two"><div><h3>Rose the most</h3>{tb(rise[:15], "7 days", lambda l: chg(l.d7))}</div><div><h3>Fell the most</h3>{tb(fall[:15], "7 days", lambda l: chg(l.d7))}</div></div></div></section>
<section><div class="w"><h2>Furthest from average for the date</h2><p class="prose">Compared with the average for the same week of the year, using up to 30 years of readings.</p><div class="two"><div><h3>Furthest below</h3>{tb(vs[:20], "Below average", lambda l: s1(l.vs))}</div><div><h3>Furthest above</h3>{tb(vs[::-1][:20], "Above average", lambda l: s1(l.vs))}</div></div></div></section>
<section><div class="w"><h2>Furthest below full</h2><p class="prose">Lakes with a fixed full level set by their operator.</p>{tb(sorted(gp, key=lambda l: l.gap)[:25], "Below full", lambda l: s1(l.gap))}</div></section>
<section><div class="w"><h2>Records set in the past four months</h2><p class="prose">Only lakes with at least 10 years of daily readings count here.</p><h3>New record lows</h3>{recs(newlo, True)}<h3>New record highs</h3>{recs(newhi, False)}</div></section>
<section><div class="w"><h2>Emptiest Texas reservoirs</h2><p class="prose">Percent of conservation storage, from the Texas Water Development Board.</p>{tb(tx[:15], "Percent full", lambda l: f"{l.x['pct'][0]:g}%")}</div></section>'''
    shell('/rankings/', 'Highest and Lowest Lake Levels: Records and Big Changes', fit(['See which U.S. lakes rose and fell the most this week', ', which are furthest below full', ' or above normal', ', and any new record highs and lows', ', rebuilt daily', ' from official gauges', '.']), body, crumbs=[('Highs and lows', '/rankings/')])
    # ---- systems
    cards = ''
    for p, t, short_, test, intro, u, ul in SYS:
        ls = [l for l in alpha if test(l)]; assert len(ls) >= 4, (p, len(ls)); cards += f'<li><a href="/{p}/">{t}</a> <small>{len(ls)} lakes</small></li>'; sts = sorted({STATES[s]['name'] for l in ls for s in l.states})
        b = f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; <a href="/lake-systems/">River systems</a> &rsaquo; {t}</nav><section style="padding-top:14px"><h1>{t} today</h1><p class="lead">{intro}</p><p class="prose">{tally(ls)}</p></section></div><section><div class="w"><h2>{len(ls)} lakes, updated daily</h2>{lake_table(ls, True)}<p class="note">Official page: <a href="{u}">{ul}</a>. States: {AND(sts)}.</p></div></section>'
        hist_ = sorted([l for l in ls if l.n > 1500], key=lambda l: l.start)
        if len(hist_) >= 3: b += f'<section><div class="w"><h2>Record highs and lows</h2>{table([("Lake", ""), ("Highest (ft)", N), ("Date", ""), ("Lowest (ft)", N), ("Date", ""), ("Record starts", N)], [f"<tr><th scope=row><a href=/lakes/{l.slug}/>{e(l.short)}</a></th><td{N}>{n2(l.rec_hi[0])}</td><td>{model.short(l.rec_hi[1])}</td><td{N}>{n2(l.rec_lo[0])}</td><td>{model.short(l.rec_lo[1])}</td><td{N}>{l.start.year}</td></tr>" for l in sorted(ls, key=lambda l: l.short) if l.n > 1500])}</div></section>'
        big3 = [l.short for l in sorted(ls, key=lambda l: -l.vol)[:3]]
        shell(f'/{p}/', f'{t.replace(" levels", " Levels").replace(" lake ", " Lake ").replace(" water ", " Water ").replace(" reservoir ", " Reservoir ")} Today: All {len(ls)} Lakes', fit([f'Today’s {t}', f' for all {len(ls)} lakes', f', including {AND(big3)}', ', updated daily', ', with weekly changes', ', full pool', ', records', ' and averages', '.']), b, crumbs=[('River systems', '/lake-systems/'), (t, f'/{p}/')])
    shell('/lake-systems/', 'Lake Levels by River System and Operator', fit(['Compare lake levels by river system or operator', ': TVA', ', Duke Energy', ', Corps of Engineers districts', ', the Great Lakes', ', the Colorado River', ' and more', ', updated daily', '.']), f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; River systems</nav><section style="padding-top:14px"><h1>Lake levels by river system and operator</h1><p class="lead">Water let out of one lake often ends up in the next. These pages put lakes that share a river or an operator side by side.</p><ul class="states">{cards}</ul></section></div>', crumbs=[('River systems', '/lake-systems/')])
    guides.build(shell, L, by, table, fit); blog.build(shell, posts, by, lake_table, feet, n2)
    # ---- service files
    write('/robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
    write('/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{BASE}{p}</loc><lastmod>{d}</lastmod></url>\n' for p, d in PAGES) + '</urlset>\n')
    write('/_headers', '/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Strict-Transport-Security: max-age=31536000\n/lakes/*\n  Content-Security-Policy: frame-ancestors \'self\'\n/site.css\n  Cache-Control: public, max-age=31536000, immutable\n/app.js\n  Cache-Control: public, max-age=31536000, immutable\n/lakes.json\n  Cache-Control: public, max-age=3600\nhttps://:sub.:account.workers.dev/*\n  X-Robots-Tag: noindex\nhttps://:sub.workers.dev/*\n  X-Robots-Tag: noindex\n')
    print(len(PAGES), 'pages,', len(L), 'lakes,', round(time.time() - t0), 'seconds')


if __name__ == '__main__': main()

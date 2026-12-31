"""Checks every built page: titles, descriptions, one h1, headings, internal links and anchors, structured data, leftover code.
Exit code 1 if anything is wrong. Usage: python3 build/check.py"""
import collections, glob, html, json, os, re, sys
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../public'; bad = []; T, D, H = (collections.defaultdict(list) for _ in range(3)); files = [f for f in glob.glob(OUT + '/**/*.html', recursive=True) if '/embed/' not in f]; ids = {}; links = collections.defaultdict(set)
path = lambda f: '/' + os.path.relpath(f, OUT).replace('index.html', '')
for f in files:
    p = path(f); s = open(f, encoding='utf-8').read(); E = lambda m: bad.append(f'{p}: {m}')
    t = html.unescape(re.search(r'<title>(.*?)</title>', s)[1]); d = html.unescape(re.search(r'<meta name="description" content="(.*?)">', s)[1]); ids[p] = set(re.findall(r' id="?([\w-]+)', s))
    if p != '/404.html':
        if not 25 <= len(t) < 70: E(f'title {len(t)}: {t}')
        if not 150 <= len(d) <= 160: E(f'description {len(d)}: {d}')
        if re.search(r'\b20\d\d\b', t + d): E('year in title or description')
        T[t].append(p); D[d].append(p)
        if f'<link rel="canonical" href="https://lakelevelsinformation.com{p}">' not in s: E('canonical')
    h1 = re.findall(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    if len(h1) != 1: E(f'{len(h1)} h1')
    else: H[h1[0]].append(p)
    lv = [int(x) for x in re.findall(r'<h([1-6])', s)]
    if any(b - a > 1 for a, b in zip(lv, lv[1:])): E(f'heading level skipped {lv}')
    for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: json.loads(j)
        except ValueError: E('broken structured data')
    body = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', s, flags=re.S); txt = html.unescape(re.sub(r'<[^>]+>', ' ', body))
    if re.search(r'\bNone\b(?! (today|right now))|\bnan\b|\binf\b|\{\w+|undefined|&(lt|amp|rsquo);|chr\(', txt): E('leftover code: ' + re.search(r'.{30}(\bNone\b(?! (today|right now))|\bnan\b|\binf\b|\{\w+|undefined|&(lt|amp|rsquo);|chr\().{20}', ' ' * 30 + txt + ' ' * 30)[0])
    if re.search(r'\b(\w+) \1\b(?<!that that)(?<!had had)', re.sub(r'\s+', ' ', ' '.join(re.findall(r'<(?:p|li|dd)[^>]*>([^<]+)', body)))) and p.startswith(('/guides', '/blog')): E('doubled word')
    if p.startswith('/blog/') and p != '/blog/':          # house rules for articles
        art = re.search(r'<article.*?</article>', s, re.S)[0]
        if len(re.findall(r'<h2 id', art)) < 4: E('article needs at least 4 sections for its table of contents')
        if len(re.findall('<details', art)) < 3: E('article needs an FAQ with at least 3 questions')
        if len(set(re.findall(r'href="(/[^"]+)"', art))) < 3: E('article needs at least 3 internal links')
        if len(re.findall(r'href="https?://', art)) < 2: E('article needs at least 2 sources')
        if '{{' in s: E('unfilled number')
        if '<img' in s and '/photos/' not in s: E('photo is not stored on this site')
        if '<figure class="photo"' in s and 'Photo: <a' not in s: E('photo without credit')
    for h in re.findall(r'href="?([^" >]+)', s): links[h].add(p)
for h, ps in links.items():
    h = html.unescape(h)
    if h.startswith('#'):
        for p in ps:
            if h[1:] not in ids[p] and h != '#main': bad.append(f'{p}: anchor {h}')
    elif h.startswith('/'):
        u = h.split('?')[0].split('#')[0]
        if not os.path.exists(OUT + u + ('index.html' if u.endswith('/') else '')): bad.append(f'{sorted(ps)[:2]}: broken link {h}')
for name, m in (('title', T), ('description', D), ('h1', H)):
    for k, ps in m.items():
        if len(ps) > 1: bad.append(f'same {name} on {ps[:4]}: {k[:80]}')
sm = re.findall(r'<loc>https://lakelevelsinformation.com([^<]*)', open(OUT + '/sitemap.xml').read())
if set(sm) != set(ids) - {'/404.html'}: bad.append(f'sitemap differs: {list(set(sm) ^ (set(ids) - {"/404.html"}))[:5]}')
print('\n'.join(bad[:60])); print(f'{len(files)} pages checked, {len(bad)} problems'); sys.exit(bool(bad))

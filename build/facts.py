"""Build data/facts.json: checked facts for each lake.
Dam facts: National Inventory of Dams (U.S. Army Corps of Engineers). Photo, Wikipedia title: Wikidata. Search demand: OpenSEO."""
import collections, html, json, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); C = HERE + '/cache/'
N = collections.defaultdict(list)
for x in json.load(open(C + 'nid.json')): N[x['nid'][:7]].append(x)
W = list(json.load(open(C + 'wd.json')).values())
for w in W: w['lon'], w['lat'] = map(float, re.findall(r'-?\d+\.?\d*', w['c'])[:2])
fl = lambda v: float(v) if v else 0.0
km = lambda a, b, c, d: 111.2 * math.hypot(a - c, (b - d) * math.cos(math.radians(a)))
STOP = {'lake', 'reservoir', 'the', 'of', 'dam', 'and', 'o', 'on', 'usa', 'us'}
tok = lambda s: set(re.findall(r'[a-z0-9]+', s.lower().replace("'", ''))) - STOP
PURP = {'Flood Risk Reduction': 'flood control', 'Hydroelectric': 'hydropower', 'Water Supply': 'water supply', 'Irrigation': 'irrigation', 'Recreation': 'recreation', 'Navigation': 'navigation', 'Fish and Wildlife Pond': 'fish and wildlife'}
OWN = [('CESWL|USACE|CORPS OF ENG|DOD|US ARMY', 'U.S. Army Corps of Engineers'), ('RECLAMATION|DOI BR|USBR|^BOR|DOI, BR', 'Bureau of Reclamation'), ('TENNESSEE VALLEY|^TVA', 'Tennessee Valley Authority'), ('DUKE', 'Duke Energy'), ('ALABAMA POWER', 'Alabama Power'), ('GEORGIA POWER', 'Georgia Power'), ('PACIFIC GAS|PG&E', 'Pacific Gas and Electric')]


def titled(s):
    s = s.split(';')[0].strip()
    s = re.sub(r"[A-Za-z][A-Za-z']*", lambda m: m[0][0].upper() + m[0][1:].lower(), s) if s.isupper() or s.islower() else s
    return re.sub(r'\b(Of|And|The|At|On)\b', lambda m: m[0].lower(), s[:1] + s[1:])


out = {}; flags = []
for r in json.load(open(C + 'reg2.json')):
    f = {}; g = N.get((r.get('nid') or '')[:7], [])
    if g:
        main = sorted(g, key=lambda x: (x['assoc'] == 'Yes', bool(re.search(r'dike|saddle|spillway|levee|auxiliary|flats', x['dam'], re.I)), -fl(x['height'])))[0]
        d = titled(main['dam']); h, vol, area = fl(main['height']), fl(main['normal']), fl(main['area'])
        ok = not re.search(r'dike|saddle|spillway|levee|auxiliary|flats|diversion', d, re.I)
        if ok:
            f['dam'] = d if re.search(r'dam|lock', d, re.I) else d + ' Dam'
            y = main['year']
            if re.fullmatch(r'1[89]\d\d|20[012]\d', y): f['year'] = int(y)
            if h: f['height'] = round(h)
            if fl(main['length']): f['length'] = round(fl(main['length']))
        # surface area and storage must agree with each other and with the height of the dam
        if area and vol and h > 30:
            q = vol / area / h
            if .035 <= q <= 1.05: f['area'], f['storage'] = round(area), round(vol)
            else: flags.append((r['slug'], round(area), round(vol), round(h), round(q, 3)))
        elif area and h: f['area'] = round(area)
        elif vol and h > 30: f['storage'] = round(vol)
        if main['river'] and len(main['river']) < 40 and 'OFFSTREAM' not in main['river'].upper():
            v = titled(re.sub(r'(?i)^(TR|OS|TRIB)[- ].*', '', main['river'])).strip(' -,')
            if v and not re.search(r'\bTr\b|Unnamed|Offstream|N/a|None', v, re.I): f['river'] = v if re.search(r'river|creek|fork|branch|run|bayou|brook|wash|slough|canyon|draw|stream', v, re.I) else v + ' River' if main['owner'].startswith('USACE') and fl(main['drain']) > 100 else v
        f['county'] = titled(main['county']) if main['county'] else ''
        if main['city'] and main['city'].lower() != 'none': f['city'] = titled(main['city'])
        o = next((n for p, n in OWN if re.search(p, main['owner'].upper())), titled(main['owner']) if main['owner'] and len(main['owner']) < 60 else '')
        if o and not re.search(r'not available|private|individual', o, re.I): f['owner'] = o
        p = [PURP[x] for x in main['purp'].split(';') if x in PURP]
        if p: f['purpose'] = list(dict.fromkeys(p))
    # Wikidata: same name close by
    names = [re.sub(r'\s*\(.*?\)', '', r['name'])] + re.findall(r'\((.*?)\)', r['name']); best = None
    for w in W:
        k = km(r['lat'], r['lon'], w['lat'], w['lon'])
        if k > 45: continue
        lab = re.sub(r'\s*\(.*?\)|,.*', '', w.get('iLabel', ''))
        if any(tok(n) and tok(n) == tok(lab) for n in names) and (best is None or k < best[0]): best = (k, w)
    if best:
        w = best[1]; f['wd'] = w['i'].split('/')[-1]; f['wiki'] = w['art'].split('/wiki/')[-1]
        if w.get('img') and re.search(r'\.jpe?g$', w['img'], re.I): f['img'] = w['img'].split('/')[-1]
    out[r['slug']] = f
# search demand per lake (largest monthly volume among its 'level' searches)
K = {}
for fn in ('kw1.json', 'kw2.json'):
    if os.path.exists(C + fn): K.update(json.load(open(C + fn)))
R = json.load(open(C + 'reg2.json')); idx = [(r['slug'], [tok(re.sub(r'\s*\(.*?\)', '', r['name']))] + [tok(n) for n in re.findall(r'\((.*?)\)', r['name'])], {s.lower() for s in r['states']}) for r in R]
JUNK = {'level', 'levels', 'water', 'today', 'current', 'texas', 'tx', 'oklahoma', 'ok', 'tn', 'nc', 'sc', 'ga', 'al', 'alabama', 'az', 'arizona', 'ar', 'arkansas', 'mo', 'missouri', 'ky', 'nm', 'ca', 'california', 'in', 'elevation', 'chart', 'pool', 'now'}
SN = {'texas': 'tx', 'oklahoma': 'ok', 'alabama': 'al', 'arizona': 'az', 'arkansas': 'ar', 'missouri': 'mo', 'california': 'ca'}
for k, (v, kd) in K.items():
    if 'level' not in k: continue
    t = tok(k); st = {SN.get(x, x) for x in t if SN.get(x, x) in {'tx', 'ok', 'tn', 'nc', 'sc', 'ga', 'al', 'az', 'ar', 'mo', 'ky', 'nm', 'ca'}}; t -= JUNK
    hit = [s for s, ns, sts in idx if t and t in ns and (not st or st & sts)]
    if len(hit) == 1: out[hit[0]]['vol'] = max(out[hit[0]].get('vol', 0), v)
    elif len(hit) > 1:
        for s in hit: out[s].setdefault('amb', v)
# found by comparing with Wikidata, the ground height and the gauge names: the dam registry has the wrong dam or a wrong size for these
NODAM = 'lake-monona devils-lake-nd long-pond lake-bowen'.split()
NOAREA = 'lake-eufaula wheeler-lake lahontan-reservoir chatfield-reservoir lake-skinner lake-piru lake-entiat fourmile-lake lake-memphremagog mark-twain-lake'.split()
for s in NODAM:
    for k in 'area storage height length dam owner purpose river year city'.split(): out.get(s, {}).pop(k, None)
for s in NOAREA: out.get(s, {}).pop('area', None); out.get(s, {}).pop('storage', None) if s != 'mark-twain-lake' else None
if 'grand-lake' in out: out['grand-lake-o-the-cherokees']['vol'] = out['grand-lake'].pop('vol', 0)   # people who search for Grand Lake's level mean the one in Oklahoma
json.dump(out, open(HERE + '/../data/facts.json', 'w'), indent=0, sort_keys=True)
c = collections.Counter(k for f in out.values() for k in f); print(c); print(len(flags), flags)
print(sorted(((f['vol'], s) for s, f in out.items() if 'vol' in f), reverse=True)[:60])

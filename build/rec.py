"""Match every lake to recreation sites in the federal Recreation Information Database (RIDB full export, recreation.gov).
Usage: python3 build/rec.py <folder with the unzipped RIDB CSV files>"""
import csv, html, json, math, os, re, sys, collections
csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__)); B = sys.argv[1] + '/'
rd = lambda n: list(csv.DictReader(open(B + n + '_API_v1.csv', encoding='utf-8')))
A = {a['RecAreaID']: a for a in rd('RecAreas')}; F = {f['FacilityID']: f for f in rd('Facilities')}
ACT = {a['ActivityID']: a['ActivityName'].title() for a in rd('Activities')}
act = collections.defaultdict(set)
for x in rd('EntityActivities'): act[x['EntityID']].add(ACT.get(x['ActivityID'], ''))
sites = collections.Counter()
for c in csv.DictReader(open(B + 'Campsites_API_v1.csv', encoding='utf-8')): sites[c['FacilityID']] += 1
links = collections.defaultdict(list)
for l in rd('Links'):
    if l['LinkType'] in ('Official Web Site',): links[l['EntityID']].append(l['URL'])
fl = lambda v: float(v) if v else 0.0
km = lambda a, b, c, d: 111.2 * math.hypot(a - c, (b - d) * math.cos(math.radians(a)))
norm = lambda s: ' '.join(sorted(set(re.findall(r'[a-z0-9]+', s.lower().replace("'", ''))) - {'lake', 'reservoir', 'dam', 'the', 'and', 'of', 'o'}))
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
kids = collections.defaultdict(list)
for f in F.values(): kids[f['ParentRecAreaID']].append(f)
FISH = ['largemouth bass', 'smallmouth bass', 'spotted bass', 'striped bass', 'hybrid striped bass', 'white bass', 'rock bass', 'black bass', 'channel catfish', 'blue catfish', 'flathead catfish', 'catfish', 'crappie', 'walleye', 'sauger', 'saugeye', 'northern pike', 'muskellunge', 'muskie', 'tiger muskie', 'yellow perch', 'perch', 'bluegill', 'redear sunfish', 'sunfish', 'rainbow trout', 'brown trout', 'lake trout', 'cutthroat trout', 'brook trout', 'bull trout', 'trout', 'kokanee', 'chinook salmon', 'coho salmon', 'salmon', 'steelhead', 'paddlefish', 'sturgeon', 'carp', 'bass']
def species(t):
    t = t.lower(); got = [f for f in FISH if re.search(r'\b' + f + r's?\b', t)]
    return [f for f in got if not any(f != g and f in g for g in got)]
out = {}
for r in json.load(open(HERE + '/cache/reg2.json')):
    names = [r['name']] + re.findall(r'\((.*?)\)', r['name']); names = {norm(re.sub(r'\(.*?\)', '', n)) for n in names}
    area = None
    for a in A.values():
        if norm(a['RecAreaName']) in names and re.search(r'lake|reservoir|dam|pool', a['RecAreaName'], re.I) and km(r['lat'], r['lon'], fl(a['RecAreaLatitude']), fl(a['RecAreaLongitude'])) < 60:
            if area is None or len(kids[a['RecAreaID']]) > len(kids[area['RecAreaID']]): area = a
    got = {f['FacilityID']: f for f in (kids[area['RecAreaID']] if area else [])}
    for f in F.values():
        if f['FacilityID'] in got or not fl(f['FacilityLatitude']): continue
        d = km(r['lat'], r['lon'], fl(f['FacilityLatitude']), fl(f['FacilityLongitude']))
        near = d < 40 and any(n and all(w in f['FacilityName'].lower().replace("'", '') for w in n.split()) for n in names) and re.search(r'lake|res|camp|marina|boat|ramp|dam|park|point|beach', f['FacilityName'], re.I)
        if near: got[f['FacilityID']] = f
    res = []
    for i, f in got.items():
        if f['Enabled'] != 'true' or f['FacilityTypeDescription'] not in ('Facility', 'Campground'): continue
        n = f['FacilityName'].strip(); n = n.title() if n.isupper() else n
        n = re.sub(r"\b(Coe|Usfs|Rv|Ii|Iii)\b", lambda m: m[0].upper(), re.sub(r"'S\b", "'s", n)); n = re.sub(r'\s*\(.*?\)$', '', n)
        res.append(dict(id=i, n=n, camp=f['FacilityTypeDescription'] == 'Campground', book=f['Reservable'] == 'true', sites=sites[i], act=sorted(act[i] - {''}), num=i.isdigit()))
    txt = [clean(area['RecAreaDescription'])] if area else []
    txt += [clean(f['FacilityDescription']) for f in got.values()]
    fish = collections.Counter()
    for t in txt:
        sen = ' '.join(x for x in re.split(r'(?<=[.!?])\s+', t) if re.search(r'\bfish|\bangl|\bcatch|\bcaught', x, re.I))
        for f in species(sen): fish[f] += 1
    fish = [f for f in fish if not any(f != g and f in g for g in fish)]
    acts = set(act[area['RecAreaID']]) if area else set()
    for x in res: acts |= set(x['act'])
    if area or res:
        out[r['slug']] = dict(area=dict(id=area['RecAreaID'], name=clean(area['RecAreaName']), text=clean(area['RecAreaDescription'])[:3000], phone=area['RecAreaPhone'], url=(links[area['RecAreaID']] or [''])[0], org=area['ParentOrgID']) if area else None, acts=sorted(acts - {''}), fish=sorted(fish), sites=sorted(res, key=lambda x: (not x['book'], not x['camp'], x['n'])))
json.dump(out, open(HERE + '/cache/rec.json', 'w'), indent=0)
print(sum(bool(v['fish']) for v in out.values()), 'with fish named')
print(len(out), 'lakes matched;', sum(bool(v['area']) for v in out.values()), 'with a recreation area;', sum(len(v['sites']) for v in out.values()), 'sites')
for s in ('table-rock-lake', 'lake-mead', 'lake-travis', 'norris-lake'): print(s, json.dumps(out.get(s))[:900])

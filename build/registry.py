"""Write data/lakes.json (one lake per line) from the working files, plus TVA's guide for each day of the year."""
import json, os, sources as S
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + '/../data/'
P = json.load(open(HERE + '/cache/pools.json')); R = json.load(open(HERE + '/cache/reg3.json')); G = {}
from timezonefinder import TimezoneFinder
TF = TimezoneFinder()
# checked against the ground height at each lake (USGS 3D Elevation Program): LOCAL gauges count from their own zero, SEA gauges give feet above sea level
LOCAL = set('caples-lake silver-lake bridgeport-reservoir henrys-lake lyman-lake payette-lake topaz-lake milner-lake keno-reservoir rainbow-flowage west-okoboji-lake lake-vermilion big-creek-lake lake-monona swift-creek-reservoir'.split())
SEA = set('lake-lawtonka san-carlos-lake lake-eucha lake-hamilton lake-hefner lake-catherine chester-morse-lake lake-ellsworth lake-fuqua ross-barnett-reservoir atoka-reservoir lake-conway lake-stanley-draper deadwood-reservoir lake-humphreys lake-minnetonka lake-overholser alder-lake bay-springs-lake'.split())
for r in R:
    r['tz'] = TF.timezone_at(lat=r['lat'], lng=r['lon']) or 'America/New_York'
    r.pop('pools', None); r['pool'] = P.get(r['slug']); r['elev'] = r['slug'] not in LOCAL and (r['src'][0].get('elev', True) or r['slug'] in SEA)
    for s in r['src']: s.pop('elev', None)
    if r['src'][0]['k'] == 'tva':
        g = {}
        for x in json.loads(S.get(f"https://www.tva.com/RestApi/operating-guide/{r['src'][0]['a'][0]}.json")).get('items') or []:
            v = x.get('FloodGuide') or x.get('GuideCurve') or x.get('TopOpZone')
            if v and v > 0: g[x['Day'][:5].replace('/', '-')] = round(v, 1)
        if len(g) > 300: G[r['slug']] = g
        print(r['slug'], len(g), min(g.values()) if g else '', max(g.values()) if g else '')
json.dump(G, open(D + 'tva_guide.json', 'w'), separators=(',', ':'))
with open(D + 'lakes.json', 'w') as f: f.write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in sorted(R, key=lambda r: r['slug'])) + '\n]\n')
print(len(R), len(G))

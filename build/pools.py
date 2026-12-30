"""Pick one official 'full' or 'normal' level per lake, checked against the lake's own history. Writes build/cache/pools.json."""
import json, os, re, sys
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ['Top of Normal', 'Top of Conservation', 'Top of Constant Conservation', 'Top of Multi-Purpose', 'Top of Full', 'Top of Recreation', 'Guide Curve', 'Seasonal Rule Curve', 'Top of Power', 'Top of Operating', 'Top of Joint Use', 'Normal', 'Top of Gross Pool']


# read by hand from the operator's own page
HAND = {'kerr-lake': (300, 'Top of conservation pool', 'U.S. Army Corps of Engineers water control plan'), 'lake-gaston': (200, 'Top of the normal range', 'Dominion Energy'),
        'smith-mountain-lake': (795, 'Full pond', 'Appalachian Power'), 'claytor-lake': (1846, 'Full pond', 'Appalachian Power'), 'jordan-lake': (216, 'Normal pool', 'U.S. Army Corps of Engineers water control plan'),
        'lake-berryessa': (440, 'Spillway level', 'Bureau of Reclamation'), 'weiss-lake': (564, 'Full summer pool', 'Alabama Power'), 'neely-henry-lake': (508, 'Full summer pool', 'Alabama Power'),
        'logan-martin-lake': (465, 'Full summer pool', 'Alabama Power'), 'lake-wedowee': (793, 'Full summer pool', 'Alabama Power'), 'lewis-smith-lake': (510, 'Full summer pool', 'Alabama Power'), 'lake-martin': (490, 'Full summer pool', 'Alabama Power'),
        'lake-murray': (360, 'Full pool', 'Dominion Energy'), 'lake-mcconaughy': (3265, 'Maximum operating level', 'Central Nebraska Public Power and Irrigation District'),
        'elephant-butte-lake': (4407, 'Top of conservation pool', 'Bureau of Reclamation'), 'lake-mead': (1229, 'Full pool', 'Bureau of Reclamation'), 'lake-mohave': (647, 'Full pool', 'Bureau of Reclamation'), 'lake-powell': (3700, 'Full pool', 'Bureau of Reclamation'), 'flaming-gorge-reservoir': (6040, 'Full pool', 'Bureau of Reclamation')}
for _l in 'lake-james lake-rhodhiss lake-hickory lookout-shoals-lake lake-norman mountain-island-lake lake-wylie fishing-creek-reservoir cedar-creek-reservoir-sc lake-wateree lake-keowee lake-jocassee lake-summit nantahala-lake lake-glenville'.split(): HAND[_l] = (100, 'Full pond', 'Duke Energy')


def unpack(h):
    out = {}; d = date.fromisoformat(h['s']); p = 0
    for t in h['v'].split(','):
        if t[0] == 'x': d += timedelta(days=int(t[1:] or 1)); continue
        p += int(t); out[d.isoformat()] = p / 100; d += timedelta(days=1)
    return out


if __name__ == '__main__':
    TW = {v['condensed_name']: v['conservation_pool_elevation'] for v in json.load(open(HERE + '/cache/twdb.json')).values()}
    F = json.load(open(HERE + '/../data/facts.json')); BOR = json.load(open(HERE + '/cache/bor.json')); rec = json.load(open(HERE + '/../data/recent.json')); out = {}; none = []; odd = []
    for r in json.load(open(HERE + '/cache/reg3.json')):
        f = HERE + f"/../data/hist/{r['slug']}.json"; by = unpack(json.load(open(f))) if os.path.exists(f) else {}
        v = sorted(x for d, x in by.items() if d >= '2005') or [x for x in rec[r['slug']]['v'] if x is not None]
        q = lambda p: v[min(len(v) - 1, int(len(v) * p))]
        c = []
        for s in r['src']:
            if s['k'] == 'twdb': c.append((TW.get(s.get('key')), 'Conservation pool', 'CONSTANT'))
        if r['slug'] in HAND: c.append((HAND[r['slug']][0], HAND[r['slug']][1] + '|' + HAND[r['slug']][2], 'HAND'))
        for o in ORDER:
            for lab, val, typ in r['pools']:
                if lab == o and val: c.append((val, lab, typ))
        b = BOR.get((r.get('nid') or '')[:7])
        if b and r['src'][0]['k'] in ('rise', 'cdec', 'corps'): c.append((max(x for x in b[1:] if x), 'Top of conservation pool|Bureau of Reclamation', 'BOR'))
        for val, lab, typ in c:
            if not val: continue
            # a real full pool is a level the lake actually sits near: not above every reading, not below nearly all of them
            if typ == 'HAND' or (r['src'][0]['k'] == 'twdb' and lab == 'Conservation pool') or q(.02) - 1 <= val <= q(.995) + (25 if typ == 'BOR' else 6): out[r['slug']] = [round(val, 2), lab, typ]; break
        else:
            none.append((F[r['slug']].get('vol', 0), r['slug'], r['src'][0]['k'], round(q(.02), 1), round(q(.5), 1), round(q(.98), 1), [x[0] for x in c][:3]))
    json.dump(out, open(HERE + '/cache/pools.json', 'w'), indent=0)
    import collections; print(len(out), collections.Counter(v[1] + ' ' + v[2] for v in out.values())); none.sort(reverse=True); print(len(none))
    for n in none[:int(sys.argv[1]) if len(sys.argv) > 1 else 200]: print(*n)

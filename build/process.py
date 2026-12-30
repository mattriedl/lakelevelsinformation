"""One-time step: turn the downloaded histories (build/cache/h) into the compact files the site is built from.
data/hist/<slug>.json   {"s": first day, "v": level in 1/100 ft as differences, blank = no reading}
data/recent.json        {slug: {"s": first day after the history file, "v": [levels], "last": [time, level]}}
data/lakes.json         the lake list with sources"""
import json, os, re, statistics, sys
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); H = HERE + '/cache/h/'; D = HERE + '/../data/'
BASE = date(2026, 12, 15)                     # history files end the day before; recent.json starts here


FLOOR = {'pickwick-lake': 405, 'upper-klamath-lake': 4000}   # Pickwick: older archive reports are for the river below the dam. Upper Klamath: the gauge counted from another zero before 1982
SINCE = {'black-hawk-lake': '2002-01-01'}         # the gauge got a new zero in 2001


def pack(by, end):
    ds = sorted(d for d in by if d < end.isoformat()); a = date.fromisoformat(ds[0]); out = []; p = 0; gap = 0
    d = a
    while d < end:
        v = by.get(d.isoformat())
        if v is None: gap += 1
        else:
            if gap: out.append(f'x{gap}' if gap > 1 else 'x'); gap = 0
            c = round(v * 100); out.append(str(c - p)); p = c
        d += timedelta(days=1)
    return {'s': a.isoformat(), 'v': ','.join(out)}


def clean(by, log, slug):
    """Drop sensor errors: single-day spikes and readings far from the days around them."""
    ds = sorted(d for d, v in by.items() if d <= '2026-12-31'); vs = [by[d] for d in ds]; out = {}; bad = []
    if len(vs) < 5: return by
    if statistics.median(vs) > 40:                # an exact zero is a dead sensor, not a level
        ds, vs = zip(*[(d, v) for d, v in zip(ds, vs) if v > 1]); ds, vs = list(ds), list(vs)
        if len(vs) < 5: return {}
    # a level that sits hundreds of feet from the lake's own middle range is a wrong datum or a dead sensor
    s = sorted(vs); lo, hi = s[int(len(s) * .02)], s[int(len(s) * .98)]; room = max(30, (hi - lo) * 1.5)
    good = [(d, v) for d, v in zip(ds, vs) if lo - room <= v <= hi + room]; bad = [(d, v) for d, v in zip(ds, vs) if not lo - room <= v <= hi + room]
    for i, (d, v) in enumerate(good):
        if 0 < i < len(good) - 1:
            a, b = good[i - 1][1], good[i + 1][1]; jump = min(abs(v - a), abs(v - b))
            # one lone day that jumps away and comes straight back
            if jump > 6 and (v - a) * (v - b) > 0 and abs(a - b) < .15 * jump: bad.append((d, v)); continue
        out[d] = v
    ds = sorted(out); vs = [out[d] for d in ds]
    for i in range(3, len(vs) - 3):               # lakes do not fall 5 feet and come back within days
        b, a = vs[max(0, i - 7):i], vs[i + 1:i + 8]
        if vs[i] < min(statistics.median(b), statistics.median(a)) - 5: bad.append((ds[i], vs[i])); del out[ds[i]]
    if bad: log.append((slug, len(bad), bad[:3]))
    return out


TAIL = []


def fill(by, other):
    """Days a second gauge can add: older than the first one's record, or in its gaps if they agree with the days around them."""
    from bisect import bisect_left
    ds = sorted(by); out = {}
    for d, v in other.items():
        if d in by: continue
        i = bisect_left(ds, d); near = [by[ds[j]] for j in (i - 1, i) if 0 <= j < len(ds)]
        if i == 0 or min(abs(v - x) for x in near) <= 10: out[d] = v
    return out


def blocks(by, height, log, slug):
    """Drop stretches that leave the real level by a sudden jump and come back by another one, and levels lower than the dam allows."""
    ds = sorted(by); vs = [by[d] for d in ds]
    if len(vs) < 60: return by
    s = sorted(vs); top = s[int(len(s) * .999)]; bad = set()
    if height > 30 and vs[-1] >= top - height * 1.03: bad = {d for d, v in zip(ds, vs) if v < top - height * 1.03}
    ds = [d for d in ds if d not in bad]; vs = [by[d] for d in ds]; o = [date.fromisoformat(d).toordinal() for d in ds]
    step = sorted(abs(b - a) for a, b, i, j in zip(vs, vs[1:], o, o[1:]) if j - i == 1)
    if len(step) > 50:
        J = max(14, 4 * step[int(len(step) * .998)])       # a flashy flood control lake gets a wider limit than a steady one
        seg = [[0]]
        for i in range(1, len(vs)):
            if abs(vs[i] - vs[i - 1]) > J + 1.0 * (o[i] - o[i - 1] - 1): seg.append([])
            seg[-1].append(i)
        med = [statistics.median(vs[i] for i in g) for g in seg]
        for k, g in enumerate(seg):
            if k == len(seg) - 1:                              # never throw away the present: list it for a person to look at
                if len(seg) > 1 and len(g) <= 200: TAIL.append((slug, ds[g[0]], vs[g[0] - 1], vs[g[0]], vs[-1]))
                continue
            up = vs[g[0]] - vs[g[0] - 1] if k else None; back = vs[g[-1] + 1] - vs[g[-1]]
            if len(g) > 200 or (up is not None and up * back > 0): continue   # a flood that rises fast and drains slowly is real
            if k and abs(up + back) > .5 * max(abs(up), abs(back)): continue
            if any(len(seg[j]) > len(g) and abs(med[k] - med[j]) > J * .75 for j in (k - 1, k + 1) if 0 <= j < len(seg)): bad |= {ds[i] for i in g}
    if bad: log.append((slug, len(bad), (min(bad), by[min(bad)], max(bad), by[max(bad)])))
    return {d: v for d, v in by.items() if d not in bad}


def main():
    R = json.load(open(HERE + '/cache/reg2.json')); os.makedirs(D + 'hist', exist_ok=True); recent = {}; keep = []; log = []; drop = []; merged = []
    F = json.load(open(D + 'facts.json')); blog = []
    fresh = (date.today() - timedelta(days=12)).isoformat()
    for r in R:
        got = []
        for i, s in enumerate(r['src'][:2]):
            f = f"{H}{r['slug']}.{i}.json"
            if not os.path.exists(f): continue
            j = json.load(open(f)); raw = {d: v for d, v in j['by'].items() if v > FLOOR.get(r['slug'], -1e9) and d >= SINCE.get(r['slug'], '')}; by = blocks(clean(raw, log, f"{r['slug']}.{i}"), F.get(r['slug'], {}).get('height') or 0, blog, f"{r['slug']}.{i}")
            if len(by) >= 25 and max(by) >= fresh: got.append((s, by, j['last'], True))
            elif len(by) >= 300: got.append((s, by, j['last'], False))
        live = [g for g in got if g[3]]
        if not live: drop.append((r['slug'], [(g[0]['k'], max(g[1])) for g in got])); continue
        s, by, last, _ = live[0]; by = dict(by); also = []
        for o in got:
            if o[0] is s: continue
            common = [d for d in o[1] if d in by]
            if len(common) < 60: continue
            diff = [o[1][d] - by[d] for d in common]; m = statistics.median(diff)
            if abs(m) <= .2 and statistics.median(abs(x - m) for x in diff) <= .2:
                add = fill(by, o[1]); by.update({d: v for d, v in add.items()}); also.append(o[0]); merged.append((r['slug'], o[0]['k'], len(add)))
        old = {d: v for d, v in by.items() if d < BASE.isoformat()}
        if len(old) >= 20: json.dump(pack(old, BASE), open(D + f"hist/{r['slug']}.json", 'w'), separators=(',', ':'))
        n = (date.today() - BASE).days + 1; v = [by.get((BASE + timedelta(days=i)).isoformat()) for i in range(n)]
        while v and v[-1] is None: v.pop()
        recent[r['slug']] = {'s': BASE.isoformat(), 'v': v, 'last': last}
        r['src'] = [s] + [x for x in also]; keep.append(r)
    json.dump(keep, open(HERE + '/cache/reg3.json', 'w'), indent=0)
    with open(D + 'recent.json', 'w') as f: f.write('{\n' + ',\n'.join(f'{json.dumps(k)}:{json.dumps(v, separators=(",", ":"))}' for k, v in sorted(recent.items())) + '\n}\n')
    print('kept', len(keep), 'dropped', len(drop)); print('DROP', drop); print('merged', len(merged), sum(m[2] > 0 for m in merged)); print('BLOCKS', len(blog), sorted(blog, key=lambda x: -x[1])); print('cleaned', len(log)); print(sorted(log, key=lambda x: -x[1])[:40])


if __name__ == '__main__': main()

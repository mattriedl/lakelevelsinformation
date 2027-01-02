"""Numbers for each lake: joins the history files with the recent readings and works out changes, averages, records and seasons."""
import json, os, statistics
from array import array
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + '/../data/'
MONTHS = 'January February March April May June July August September October November December'.split()
nice = lambda d: f'{MONTHS[d.month - 1]} {d.day}, {d.year}'
short = lambda d: f'{MONTHS[d.month - 1][:3]} {d.day}, {d.year}'
NONE = -10**9


class Lake:
    def __init__(s, reg, facts, recent, extra, guide):
        s.__dict__.update({k: reg[k] for k in ('slug', 'name', 'states', 'lat', 'lon', 'elev', 'pool', 'tz')}); s.src = reg['src']; s.f = facts; s.x = extra; s.guide = guide
        s.k = s.src[0]['k']; s.short = s.name.split(' (')[0]; s.aka = s.name.split(' (')[1].rstrip(')') if ' (' in s.name else ''
        s.vol = facts.get('vol', 0); p = f"{D}hist/{s.slug}.json"; a0 = date.fromisoformat(recent['s']); v = array('l')
        if os.path.exists(p):
            h = json.load(open(p)); a0 = date.fromisoformat(h['s']); c = 0
            for t in h['v'].split(','):
                if t[0] == 'x': v.extend([NONE] * int(t[1:] or 1))
                else: c += int(t); v.append(c)
            gap = (date.fromisoformat(recent['s']) - a0).days - len(v); v.extend([NONE] * gap)
        v.extend(NONE if x is None else round(x * 100) for x in recent['v'])
        # a gauge that falls more than 8 feet to an exact whole foot, day after day, has failed: leave those days out
        good = [i for i in range(max(0, len(v) - 40), len(v)) if v[i] != NONE]; ref = None; s.failed = None
        for i in good:
            if ref is not None and ref - v[i] > 800 and (v[i] % 100 == 0 or s.failed) and ref - v[i] > 800: s.failed = v[i] / 100; v[i] = NONE; continue
            ref = v[i]
        while v and v[-1] == NONE: v.pop()
        k = len(v) - 1                                  # the same hundredth of a foot for seven weeks is a frozen feed: go back to the day it froze
        while k > 0 and v[k - 1] in (v[-1], NONE): k -= 1
        if len(v) - k > 49 and len(v) > 400: del v[k + 1:]; recent = {**recent, 'last': None}
        s.start, s.v = a0, v; s.trim(); s.last(recent['last']); s.stats()

    def at(s, d):
        i = (d - s.start).days
        return s.v[i] / 100 if 0 <= i < len(s.v) and s.v[i] != NONE else None

    def trim(s):
        """Leave out the years when a new reservoir was filling for the first time: those lows are not droughts."""
        y = s.f.get('year')
        if not y or s.start.year > y + 12 or len(s.v) < 3000: return
        g = sorted(x for x in s.v if x != NONE); mid = g[len(g) // 2]; low = g[int(len(g) * .01)]
        i = next(i for i, x in enumerate(s.v) if x != NONE and x >= mid)
        if i and min(x for x in s.v[:i + 1] if x != NONE) < low: s.v = s.v[i:]; s.start += timedelta(days=i); s.filled = s.start.year

    def last(s, last):
        s.day = s.start + timedelta(days=len(s.v) - 1); s.now = s.v[-1] / 100; s.time = ''
        if last:
            t = last[0]
            if t.endswith('Z'): t = datetime.fromisoformat(t[:16] + '+00:00').astimezone(ZoneInfo(s.tz)).replace(tzinfo=None)
            else: t = datetime.fromisoformat(t[:16])
            if t.date() >= s.day - timedelta(days=1) and abs(last[1] - s.now) <= 15 and not (s.failed is not None and abs(last[1] - s.now) > 5): s.day, s.now = t.date(), last[1]; s.time = f"{t.hour % 12 or 12}:{t.minute:02d} {'a.m.' if t.hour < 12 else 'p.m.'}"
        s.age = (date.today() - s.day).days

    def ago(s, n):
        for k in (0, 1, -1, 2, -2) if n > 3 else (0,):
            x = s.at(s.day - timedelta(days=n + k))
            if x is not None: return round(s.now - x, 2)

    def stats(s):
        s.d1, s.d7, s.d30, s.d365 = (s.ago(n) for n in (1, 7, 30, 365))
        yr = {}; mo = {}; Y = s.day.year; o = s.start; doy = {}
        for i, x in enumerate(s.v):
            if x == NONE: continue
            d = o + timedelta(days=i)
            yr.setdefault(d.year, []).append((x, d)); mo.setdefault((d.year, d.month), []).append(x)
        s.years = {y: dict(hi=max(v, key=lambda t: (t[0], t[1])), lo=min(v, key=lambda t: (t[0], t[1])), avg=sum(x for x, _ in v) / len(v) / 100, n=len(v)) for y, v in yr.items()}
        s.n = sum(v['n'] for v in s.years.values()); s.first = s.start
        s.rec_hi = max((v['hi'] for v in s.years.values()), key=lambda t: t[0]); s.rec_lo = min((v['lo'] for v in s.years.values()), key=lambda t: t[0])
        s.rec_hi, s.rec_lo = (s.rec_hi[0] / 100, s.rec_hi[1]), (s.rec_lo[0] / 100, s.rec_lo[1])
        # monthly picture from the last 30 full years
        base = range(Y - 30, Y); s.mon = []
        for m in range(1, 13):
            ys = {y: mo[(y, m)] for y in base if len(mo.get((y, m), ())) >= 10}
            s.mon.append(dict(n=len(ys), avg=statistics.mean(sum(v) / len(v) for v in ys.values()) / 100, hi=max(max(v) for v in ys.values()) / 100, lo=min(min(v) for v in ys.values()) / 100) if len(ys) >= 3 else None)
        # average for each calendar day: every reading within three days of it, last 30 years, at least five of them
        s.avg = {}
        def normal(d):
            vs = []
            for y in base:
                try: c = d.replace(year=y)
                except ValueError: c = date(y, 2, 28)
                w = [s.v[j] for j in range((c - o).days - 3, (c - o).days + 4) if 0 <= j < len(s.v) and s.v[j] != NONE]
                if w: vs.append((y, sum(w) / len(w) / 100))
            return vs
        s.normal = normal; vs = normal(s.day); s.ny = len(vs)
        s.mean = round(statistics.mean(v for _, v in vs), 2) if len(vs) >= 5 else None
        s.vs = round(s.now - s.mean, 2) if s.mean is not None else None
        s.below = sum(v > s.now for _, v in vs) if len(vs) >= 5 else None; s.nyears = (vs[0][0], vs[-1][0]) if vs else None
        # the level that counts as full
        s.full = s.x.get('pool') or (s.pool[0] if s.pool else None); s.flab, s.fsrc = '', ''
        if s.pool:
            lab = s.pool[1].split('|'); s.fsrc = lab[1] if len(lab) > 1 else {'twdb': 'Texas Water Development Board', 'corps': 'U.S. Army Corps of Engineers'}.get('twdb' if lab[0] == 'Conservation pool' else 'corps')
            s.flab = lab[0]; s.seasonal = s.pool[2] in ('REGULAR', 'IRREGULAR')
        else: s.seasonal = False
        s.target = s.guide.get(s.day.strftime('%m-%d')) if s.guide else None
        s.gap = round(s.now - s.full, 2) if s.full else None
        good = [(m, x['avg']) for m, x in enumerate(s.mon) if x]
        s.season = None
        if len(good) == 12:
            a, b = max(good, key=lambda t: t[1]), min(good, key=lambda t: t[1])
            s.season = (a[0], b[0], a[1] - b[1])
        s.scale = (min(s.rec_lo[0], s.now), max(s.rec_hi[0], s.now, s.full if s.full and s.full - s.rec_hi[0] < 60 else -9e9))

    @property
    def ref(s): return s.fsrc == 'Duke Energy'      # Duke Energy's scale, where 100 feet is full


def load():
    J = lambda f: json.load(open(D + f, encoding='utf-8')); fa, re_, ex, gu = J('facts.json'), J('recent.json'), J('extra.json'), J('tva_guide.json')
    L = [Lake(r, fa.get(r['slug'], {}), re_[r['slug']], ex.get(r['slug'], {}), gu.get(r['slug'])) for r in J('lakes.json')]
    n = Counter(l.short for l in L)
    dp = J('depths.json')
    for l in L: l.twin = n[l.short] > 1; l.depth = dp.get(l.slug)
    return L


if __name__ == '__main__':
    import time; t = time.time(); L = load(); print(len(L), 'lakes', round(time.time() - t), 's', sum(l.n for l in L), 'daily readings')
    for sl in ('lake-mead', 'lake-travis', 'table-rock-lake', 'norris-lake', 'lake-norman', 'lake-superior', 'devils-lake-nd'):
        l = next((l for l in L if l.slug == sl), None)
        if l: print(sl, l.now, l.day, l.time, 'd7', l.d7, 'yr', l.d365, 'avg', l.mean, l.vs, 'below in', l.below, '/', l.ny, 'full', l.full, l.gap, l.flab, 'rec', l.rec_lo, l.rec_hi, 'since', l.start, l.season, l.target)
    # sanity: today's level against the lake's own history
    for l in L:
        lo, hi = l.rec_lo[0], l.rec_hi[0]; g = sorted(x for x in l.v[-9000:] if x != NONE); q = lambda p: g[int(len(g) * p)] / 100
        if len(g) > 400 and (q(.5) - q(.02) > 60 or q(.98) - q(.5) > 60 or l.now < q(.001) - 15 or l.now > q(.999) + 15 or l.age > 6): print('CHECK', l.slug, l.k, 'now', l.now, l.day, 'range', q(0), q(.02), q(.5), q(.98), hi)

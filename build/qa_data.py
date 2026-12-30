"""Data checks: ranges that a real lake cannot have. Prints suspects."""
import model, statistics
from model import NONE
L = model.load(); n = 0
for l in L:
    g = sorted(x for x in l.v if x != NONE); q = lambda p: g[min(len(g) - 1, int(len(g) * p))] / 100
    r = l.rec_hi[0] - l.rec_lo[0]; h = l.f.get('height') or 0; why = []
    if h and r > h * 1.02: why.append(f'range {r:.0f} > dam {h}')
    if q(.003) - l.rec_lo[0] > max(12, (q(.9) - q(.1)) * .8): why.append(f'lone low {l.rec_lo[0]} {l.rec_lo[1]} (0.3% = {q(.003)})')
    if l.rec_hi[0] - q(.997) > max(12, (q(.9) - q(.1)) * .8): why.append(f'lone high {l.rec_hi[0]} {l.rec_hi[1]} (99.7% = {q(.997)})')
    # sudden permanent jumps: the datum or the sensor changed
    yr = {y: v['avg'] for y, v in l.years.items() if v['n'] > 200}; ys = sorted(yr)
    if l.full and abs(l.gap) > max(60, .7 * h if h else 60): why.append(f'gap {l.gap}')
    if l.k != 'noaa':
        for a, b in zip(ys, ys[1:]):
            if b - a == 1 and abs(yr[b] - yr[a]) > max(25, (q(.95) - q(.05)) * .75): why.append(f'jump {a}->{b} {yr[a]:.0f} {yr[b]:.0f}')
    if why: n += 1; print(l.slug, l.k, len(g), 'now', l.now, '|', '; '.join(why)[:230])
print(n, 'suspects of', len(L))

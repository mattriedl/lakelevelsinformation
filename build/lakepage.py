"""One lake page."""
import html, json, re
from datetime import date, timedelta
from model import MONTHS, NONE, nice, short
from states import STATES
e = html.escape
n2 = lambda v: f'{v:,.2f}'
n1 = lambda v: f'{v:,.1f}'
feet = lambda v: f'{abs(v):,.1f} feet' if abs(v) >= 9.95 else f'{abs(v):.1f} feet' if abs(v) >= .95 else f'{abs(v) * 12:.0f} inch' + ('' if round(abs(v) * 12) == 1 else 'es')
def chg(v): return 'No change' if v is None or abs(v) < .005 else f'<span class="{"up" if v > 0 else "down"}">{"+" if v > 0 else "&minus;"}{abs(v):.2f} ft</span>'
SRC = {'usgs': ('U.S. Geological Survey', lambda a: f'https://waterdata.usgs.gov/monitoring-location/USGS-{a[0]}/'), 'corps': ('U.S. Army Corps of Engineers', lambda a: f'https://water.usace.army.mil/overview/{a[0]}'),
       'rise': ('Bureau of Reclamation', lambda a: f'https://data.usbr.gov/time-series/search?v=1'), 'twdb': ('Texas Water Development Board', lambda a: f'https://www.waterdatafortexas.org/reservoirs/individual/{a[0]}'),
       'cdec': ('California Data Exchange Center', lambda a: f'https://cdec.water.ca.gov/dynamicapp/staMeta?station_id={a[0]}'), 'tva': ('Tennessee Valley Authority', lambda a: 'https://www.tva.com/environment/lake-levels'),
       'nwps': ('National Weather Service', lambda a: f'https://water.noaa.gov/gauges/{a[0].lower()}'), 'noaa': ('National Oceanic and Atmospheric Administration', lambda a: f'https://tidesandcurrents.noaa.gov/stationhome.html?id={a[0]}')}
AND = lambda l: l[0] if len(l) == 1 else ' and '.join(l) if len(l) == 2 else ', '.join(l[:-1]) + ' and ' + l[-1]


def fit(parts, lo=150, hi=160):
    """Join sentence pieces into a description of 150 to 160 characters."""
    best = ''
    def go(cur, rest):
        nonlocal best
        if len(cur) <= hi and (len(cur) > len(best)): best = cur
        if lo <= len(best) <= hi: return
        for i, p in enumerate(rest):
            if len(cur) + len(p) <= hi: go(cur + p, rest[i + 1:])
            if lo <= len(best) <= hi: return
    go(parts[0], parts[1:]); return best


def names(l):
    st = AND([STATES[s]['name'] for s in l.states]); return st


def describe(l):
    """The first paragraph: every number comes from the readings."""
    unit = ' on Duke Energy&rsquo;s scale, where 100 feet is full pond' if l.ref else ' on its gauge' if not l.elev else ' above sea level' if l.now > 0 else ''
    t = f'{e(l.short)} is at <strong>{n2(l.now)} feet</strong>{unit} as of {nice(l.day)}. '
    if l.gap is not None:
        w = {'Conservation pool': 'its conservation pool, the level Texas counts as 100 percent full', 'Full pond': 'full pond', 'Full pool': 'full pool', 'Full summer pool': 'its full summer level', 'Normal pool': 'its normal pool', 'Spillway level': 'the spillway'}.get(l.flab, 'its normal pool' if l.seasonal or 'Normal' in l.flab else 'the top of its normal pool')
        if l.seasonal: w += ' for this time of year'
        t += (f'That is right at {w}' if abs(l.gap) < .1 else f'That is {feet(l.gap)} {"above" if l.gap > 0 else "below"} {w}') + f' ({n1(l.full)} feet). '
    elif l.target:
        g = l.now - l.target; t += (f'That is right on TVA&rsquo;s guide' if abs(g) < .1 else f'That is {feet(g)} {"above" if g > 0 else "below"} TVA&rsquo;s guide') + f' for the date ({n1(l.target)} feet). '
    if l.d7 is not None: t += f'The lake has {"risen" if l.d7 > 0 else "fallen"} {feet(l.d7)} in the past week' if abs(l.d7) >= .04 else 'The level has barely moved in the past week'
    if l.d7 is not None and l.vs is not None: t += ' and ' + (f'is {feet(l.vs)} {"higher" if l.vs > 0 else "lower"} than its average for the date.' if abs(l.vs) >= .1 else 'is right at its average for the date.')
    elif l.d7 is not None: t += '.'
    return t


def gauge(l):
    """The staff gauge: the painted ruler on a dam pier, filled to today's level."""
    lo, hi = l.scale; pad = max((hi - lo) * .07, .5); lo -= pad; hi += pad; H, T = 430, 14; y = lambda v: T + (hi - v) / (hi - lo) * H
    span = hi - lo; step = next(s for s in (.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000) if span / s <= 9); o = []
    o.append(f'<rect x="0" y="{y(l.now):.1f}" width="92" height="{T + H - y(l.now):.1f}" fill="#1f7f95"/><rect x="26" y="{T}" width="40" height="{H}" fill="#fff" stroke="#0b3c49" stroke-width="2"/><rect x="27" y="{y(l.now):.1f}" width="38" height="{T + H - y(l.now) - 1:.1f}" fill="#1f7f95" opacity=".3"/>')
    v = (int(lo / (step / 5)) + 1) * step / 5; k = 0
    while v < hi and k < 80:
        big = abs(v / step - round(v / step)) < 1e-6; o.append(f'<path d="M66 {y(v):.1f}h-{18 if big else 9}" stroke="#0b3c49" stroke-width="{2.4 if big else 1.4}"/>'); v += step / 5; k += 1
    marks = [(l.now, 'Today', n2(l.now), '#d1451f')]
    if l.full: marks.append((l.full, 'Full' if not l.seasonal else 'Normal now', n1(l.full), '#0b3c49'))
    elif l.target: marks.append((l.target, 'TVA guide', n1(l.target), '#0b3c49'))
    if l.mean is not None: marks.append((l.mean, 'Average', n1(l.mean), '#4d6972'))
    if l.n > 700: marks += [(l.rec_hi[0], 'Highest', n1(l.rec_hi[0]), '#4d6972'), (l.rec_lo[0], 'Lowest', n1(l.rec_lo[0]), '#4d6972')]
    marks = [m for m in marks if lo <= m[0] <= hi]; marks.sort(key=lambda m: -m[0]); ys = []
    for m in marks: ys.append(max(y(m[0]), ys[-1] + 33 if ys else T + 6))
    if ys and ys[-1] > T + H - 4:
        ys[-1] = T + H - 4
        for i in range(len(ys) - 2, -1, -1): ys[i] = min(ys[i], ys[i + 1] - 33)
    for m, yy in zip(marks, ys):
        b = m[1] == 'Today'; o.append(f'<path d="M{0 if b else 66} {y(m[0]):.1f}H100L112 {yy:.1f}" fill="none" stroke="{m[3]}" stroke-width="{3.2 if b else 1.6}"/><text x="117" y="{yy + 1:.1f}" fill="{m[3]}" font-weight="600" font-size="{21 if b else 17}" font-family="Barlow Condensed,Arial Narrow,sans-serif">{m[2]}</text><text x="117" y="{yy + 15:.1f}" fill="#4d6972" font-size="13">{m[1]}</text>')
    return f'<svg class="gauge" viewBox="0 0 200 {T + H + 18}" role="img" aria-label="Gauge showing {e(l.short)} at {n2(l.now)} feet">{"".join(o)}</svg>'


def ticks(lo, hi, n=5):
    span = max(hi - lo, .1); step = next((s for s in (.1, .2, .5, 1, 2, 5, 10, 20, 25, 50, 100, 200) if span / s <= n), 500); v = (int(lo // step) + 1) * step; out = []
    while v < hi: out.append(round(v, 2)); v += step
    return out


def year_chart(l):
    N = 366; a = l.day - timedelta(days=N - 1); v = [l.at(a + timedelta(days=i)) for i in range(N)]
    if sum(x is not None for x in v) < 25: return ''
    if v[-1] is None or l.now: v[-1] = l.now
    av = None
    if l.ny >= 5:
        av = [None] * N
        pts = [(i, l.normal(a + timedelta(days=i))) for i in list(range(0, N, 7)) + [N - 1]]; pts = [(i, sum(x for _, x in w) / len(w)) for i, w in pts if len(w) >= 5]
        for (i, p), (j, q) in zip(pts, pts[1:]):
            if j - i < 30:
                for k in range(i, j + 1): av[k] = round(p + (q - p) * (k - i) / (j - i), 1)
    allv = [x for x in v if x is not None] + [x for x in av or [] if x is not None]; lo, hi = min(allv), max(allv)
    full = l.full if l.full and not l.seasonal and l.full < hi + max(12, (hi - lo) * 1.2) and l.full > lo - 5 else None
    if full: lo, hi = min(lo, full), max(hi, full)
    pad = max((hi - lo) * .08, .4); lo -= pad; hi += pad; W, H, ML, MR, MT, MB = 860, 330, 84, 14, 14, 34; X = lambda i: ML + i / (N - 1) * (W - ML - MR); Y = lambda z: MT + (hi - z) / (hi - lo) * (H - MT - MB); o = []
    tk = ticks(lo, hi); dec = 1 if tk and any(t != int(t) for t in tk) else 0
    for t in tk: o.append(f'<path d="M{ML} {Y(t):.1f}H{W - MR}" stroke="#dbe7e9"/><text x="{ML - 8}" y="{Y(t) + 5:.1f}" text-anchor="end">{t:,.{dec}f}</text>')
    d = a
    for i in range(N):
        d = a + timedelta(days=i)
        if d.day == 1 and d.month % 2 == 1 and ML + 10 < X(i) < W - 40: o.append(f'<path d="M{X(i):.1f} {H - MB}v5" stroke="#4d6972"/><text x="{X(i):.1f}" y="{H - 8}" text-anchor="middle">{MONTHS[d.month - 1][:3]}</text>')
    def line(z, st):
        p, pen = [], False; gap = 0
        for i, x in enumerate(z):
            if x is None:
                gap += 1
                if gap > 20: pen = False
                continue
            p.append(f'{"L" if pen else "M"}{X(i):.1f} {Y(x):.1f}'); pen = True; gap = 0
        return f'<path d="{"".join(p)}" fill="none" {st}/>'
    if full: o.append(f'<path d="M{ML} {Y(full):.1f}H{W - MR}" stroke="#0b3c49" stroke-width="1.6" stroke-dasharray="2 5"/>')
    if av: o.append(line(av, 'stroke="#c9a66b" stroke-width="2.6" stroke-dasharray="8 5"'))
    o.append(line(v, 'stroke="#1f7f95" stroke-width="3.2" stroke-linejoin="round"')); o.append(f'<path class="cur" style="display:none" d=""/>')
    data = json.dumps(dict(w=W, l=ML, r=MR, s=[a.year, a.month, a.day], v=v, a=av), separators=(',', ':'))
    key = '<li><i style="background:#1f7f95"></i>Daily level</li>' + ('<li><i style="background:#c9a66b"></i>Average for the date</li>' if av else '') + (f'<li><i style="background:#0b3c49"></i>{"Full pond" if l.ref else e(l.flab)} ({n1(full)} ft)</li>' if full else '')
    svg = ''.join(o).replace('<path class="cur" style="display:none" d=""/>', f'<line class="cur" style="display:none" x1="0" x2="0" y1="{MT}" y2="{H - MB}" stroke="#0b3c49"/>')
    return f'<figure><div class="chart" data-c=\'{data}\'><svg viewBox="0 0 {W} {H}" role="img" aria-label="Chart of {e(l.short)} water levels over the past 12 months" font-size="14" fill="#4d6972" font-family="Public Sans,sans-serif">{svg}</svg></div><ul class="key">{key}</ul></figure>'


def history_chart(l):
    ys = [y for y in sorted(l.years) if l.years[y]['n'] >= (300 if y not in (l.day.year,) else 1)]
    if len(ys) < 5: return ''
    y0, y1 = ys[0], ys[-1]; lo = min(l.years[y]['lo'][0] for y in ys) / 100; hi = max(l.years[y]['hi'][0] for y in ys) / 100; pad = max((hi - lo) * .06, .4); lo -= pad; hi += pad
    W, H, ML, MR, MT, MB = 860, 290, 84, 14, 14, 34; n = y1 - y0 + 1; bw = (W - ML - MR) / n; Y = lambda z: MT + (hi - z) / (hi - lo) * (H - MT - MB); o = []
    tk = ticks(lo, hi); dec = 1 if any(t != int(t) for t in tk) else 0
    for t in tk: o.append(f'<path d="M{ML} {Y(t):.1f}H{W - MR}" stroke="#dbe7e9"/><text x="{ML - 8}" y="{Y(t) + 5:.1f}" text-anchor="end">{t:,.{dec}f}</text>')
    for y in ys:
        v = l.years[y]; x = ML + (y - y0) * bw; o.append(f'<rect x="{x + bw * .14:.1f}" y="{Y(v["hi"][0] / 100):.1f}" width="{bw * .72:.1f}" height="{max(Y(v["lo"][0] / 100) - Y(v["hi"][0] / 100), 1.5):.1f}" fill="{"#d1451f" if y == l.day.year else "#1f7f95"}"><title>{y}: {v["lo"][0] / 100:,.1f} to {v["hi"][0] / 100:,.1f} ft</title></rect>')
    st = next(s for s in (1, 2, 5, 10, 20) if n / s <= 10)
    for y in range(y0, y1 + 1):
        if y % st == 0: o.append(f'<text x="{ML + (y - y0 + .5) * bw:.1f}" y="{H - 8}" text-anchor="middle">{y}</text>')
    return f'<figure><div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Lowest to highest level of {e(l.short)} in each year from {y0} to {y1}" font-size="14" fill="#4d6972" font-family="Public Sans,sans-serif">{"".join(o)}</svg></div><figcaption>Each bar runs from the year&rsquo;s lowest daily level to its highest. {l.day.year} is in orange{" and covers the year so far" if l.day < date(l.day.year, 12, 31) else ""}.</figcaption></figure>'


def compare_chart(l):
    """This calendar year against the four before it."""
    Y = l.day.year; ys = [y for y in range(Y, Y - 5, -1) if l.years.get(y, {}).get('n', 0) >= (250 if y != Y else 1)]
    if l.day.month < 2: ys = [y for y in range(Y, Y - 6, -1) if l.years.get(y, {}).get('n', 0) >= (250 if y != Y else 1)][:5]
    if len(ys) < 3: return ''
    S = {y: [l.at(date(y, 1, 1) + timedelta(days=i)) for i in range(0, 366, 3) if (date(y, 1, 1) + timedelta(days=i)).year == y and date(y, 1, 1) + timedelta(days=i) <= l.day] for y in ys}
    al = [v for s in S.values() for v in s if v is not None]; lo, hi = min(al), max(al); pad = max((hi - lo) * .07, .4); lo -= pad; hi += pad
    W, H, ML, MR, MT, MB = 860, 320, 84, 14, 14, 34; X = lambda i: ML + i / 121.7 * (W - ML - MR); Y_ = lambda z: MT + (hi - z) / (hi - lo) * (H - MT - MB); o = []
    tk = ticks(lo, hi); dec = 1 if any(t != int(t) for t in tk) else 0; C = ['#d1451f', '#0b3c49', '#1f9bb5', '#c9a66b', '#9db4ba']
    for t in tk: o.append(f'<path d="M{ML} {Y_(t):.1f}H{W - MR}" stroke="#dbe7e9"/><text x="{ML - 8}" y="{Y_(t) + 5:.1f}" text-anchor="end">{t:,.{dec}f}</text>')
    for m in range(0, 12, 2): o.append(f'<text x="{X((date(2023, m + 1, 1) - date(2023, 1, 1)).days / 3):.0f}" y="{H - 8}" text-anchor="{"start" if m == 0 else "middle"}">{MONTHS[m][:3]}</text>')
    for y, c in list(zip(ys, C))[::-1]:
        d, pen, gap = [], False, 0
        for i, v in enumerate(S[y]):
            if v is None:
                gap += 1; pen = pen and gap < 6; continue
            d.append(f'{"L" if pen else "M"}{X(i):.0f} {Y_(v):.1f}'); pen, gap = True, 0
        o.append(f'<path d="{"".join(d)}" fill="none" stroke="{c}" stroke-width="{3.4 if y == Y else 2.2}" stroke-linejoin="round"><title>{y}</title></path>')
    key = ''.join(f'<li><i style="background:{c}"></i>{y}</li>' for y, c in zip(ys, C))
    return f'<h3>{Y} against recent years</h3><figure><div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(l.short)} levels through the year, {ys[-1]} to {Y}" font-size="14" fill="#4d6972" font-family="Public Sans,sans-serif">{"".join(o)}</svg></div><ul class="key">{key}</ul></figure>'


def days(l):
    """The last two weeks, day by day."""
    rows = []; seen = [(l.day - timedelta(days=i), l.now if i == 0 else l.at(l.day - timedelta(days=i))) for i in range(15)]
    if sum(v is not None for _, v in seen) < 6: return ''
    for (d, v), (_, w) in zip(seen[:14], seen[1:]):
        if v is not None: rows.append(f'<tr><th scope="row">{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d.weekday()]}, {MONTHS[d.month - 1][:3]} {d.day}</th><td{N}>{n2(v)}</td><td{N}>{chg(round(v - w, 2)) if w is not None else ""}</td></tr>')
    return f'<h3>Day by day</h3>' + table([('Day', ''), ('Level (ft)', N), ('Change', N)], rows) + ('<p class="note">Each past day shows the source&rsquo;s daily figure, or the average of that day&rsquo;s readings. The top row is the newest reading.</p>' if l.time else '')


def table(head, rows, cls=''):
    if any(h[0] == '7-day change' for h in head): head = [('7-day change (ft)', h[1]) if h[0] == '7-day change' else h for h in head]; rows = [r.replace(' ft</span>', '</span>') for r in rows]
    return f'<div class="tw"><table{cls}><thead><tr>{"".join(f"<th{c}>{t}</th>" for t, c in head)}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
N = ' class="n"'


def history(l):
    o = []; nm = e(l.short); full_years = [y for y in l.years if l.years[y]['n'] >= 300]
    if l.n < 60: return f'<p class="prose">Daily readings for {nm} are just starting to build up here. Averages, records and year-by-year figures appear once there is enough history to make them meaningful.</p>'
    since = f'since {nice(l.start)}'
    t = f'<p class="prose">This record holds {l.n:,} daily readings {since}' + (f', when the new lake first filled' if hasattr(l, 'filled') else '') + f'. The highest was <strong>{n2(l.rec_hi[0])} feet</strong> on {nice(l.rec_hi[1])}. The lowest was <strong>{n2(l.rec_lo[0])} feet</strong> on {nice(l.rec_lo[1])}.'
    if l.below is not None:
        t += (f' On this date, it has been higher than now in every one of the {l.ny} years on record' if l.below == l.ny else f' On this date, it has never been higher than now in the {l.ny} years on record' if not l.below else f' On this date, it has been higher than now in {l.below} of the {l.ny} years on record') + (' since ' + str(l.day.year - 30) if l.ny >= 29 else '') + '.'
    o.append(t + '</p>'); o.append(history_chart(l))
    if l.season and l.season[2] >= .8 and all(m and m['n'] >= 3 for m in l.mon):
        a, b, s = l.season; o.append(f'<h3>Average {nm} level by month</h3><p class="prose">{nm} is usually highest in {MONTHS[a]} and lowest in {MONTHS[b]}. The average swing between them is about {feet(s)}.</p>')
    elif any(l.mon): o.append(f'<h3>Average {nm} level by month</h3>')
    if any(l.mon):
        rows = [f'<tr><th scope="row">{MONTHS[i]}</th><td{N}>{n1(m["avg"])}</td><td{N}>{n1(m["hi"])}</td><td{N}>{n1(m["lo"])}</td></tr>' for i, m in enumerate(l.mon) if m]; k = max(m['n'] for m in l.mon if m)
        o.append(table([('Month', ''), ('Average (ft)', N), ('Highest day (ft)', N), ('Lowest day (ft)', N)], rows)); o.append(f'<p class="note">From the last {k} full years of readings in this record.</p>')
    past = [(y, l.at(date(y, l.day.month, min(l.day.day, 28) if l.day.month == 2 else l.day.day))) for y in range(l.day.year - 1, l.start.year - 1, -1)]; past = [(y, v) for y, v in past if v is not None][:12]
    if len(past) >= 2:
        o.append(f'<h3>{MONTHS[l.day.month - 1]} {l.day.day} in past years</h3>' + table([('Year', ''), ('Level (ft)', N), ('Compared with now', N)], [f'<tr><th scope="row">{y}</th><td{N}>{n2(v)}</td><td{N}>{"Same" if abs(l.now - v) < .05 else f"{abs(l.now - v):.1f} ft {'lower' if v < l.now else 'higher'}"}</td></tr>' for y, v in past]))
    if len(l.years) >= 2:
        rows = []
        for y in sorted(l.years, reverse=True):
            v = l.years[y]; part = '' if v['n'] >= 300 else ' <small>(part)</small>'
            rows.append(f'<tr><th scope="row">{y}{part}</th><td{N}>{n1(v["avg"])}</td><td{N}>{n1(v["hi"][0] / 100)} <small class="hidem">{short(v["hi"][1])[:-6]}</small></td><td{N}>{n1(v["lo"][0] / 100)} <small class="hidem">{short(v["lo"][1])[:-6]}</small></td></tr>')
        head = [('Year', ''), ('Average (ft)', N), ('Highest (ft)', N), ('Lowest (ft)', N)]; o.append(f'<h3>{nm} levels by year</h3>' + table(head, rows[:12]))
        if len(rows) > 12: o.append(f'<details><summary>Show {len(rows) - 12} earlier years, back to {min(l.years)}</summary>{table(head, rows[12:])}</details>')
    o.append(f'<p><a href="levels.csv" download="{l.slug}-levels.csv">Download the last two years of daily levels (CSV)</a></p>')
    return ''.join(o)


def outdoors(l, rec):
    """Fishing, boating, camping."""
    nm = e(l.short); r = rec or {}; st = [STATES[s] for s in l.states]; o = [f'<section id="fishing"><div class="w"><h2>Fishing {nm}</h2>']
    if r.get('fish'):
        o.append(f'<p class="prose">Recreation.gov, the federal recreation site, names {AND([f.replace("chinook", "Chinook") for f in r["fish"]])} among the fish anglers go after here.</p>')
    a = 'The level matters to anglers as much as the weather. '
    if l.d7 is not None and abs(l.d7) >= .5: a += f'{nm} has {"come up" if l.d7 > 0 else "dropped"} {feet(l.d7)} in a week. ' + ('Rising water floods new ground along the banks, and many fish move shallow to feed there.' if l.d7 > 0 else 'When the water falls, fish often pull off the banks to the first deeper edge.')
    else: a += f'{nm} has been steady this week, which usually makes fish easier to pattern than a fast rise or fall.'
    o.append(f'<p class="prose">{a} Read more about <a href="/guides/fishing-changing-water-levels/">fishing when lake levels change</a>.</p><h3>Sun, moon and feeding times today</h3><dl class="facts"><div><dt>Sunrise</dt><dd data-sky="rise">&hellip;</dd></div><div><dt>Sunset</dt><dd data-sky="set">&hellip;</dd></div><div><dt>Moon</dt><dd data-sky="moon">&hellip;</dd></div></dl><p class="prose">Main feeding periods: <strong data-sky="major">&hellip;</strong>. Shorter periods: <strong data-sky="minor">&hellip;</strong>. These come from solunar theory, which links fish activity to the moon. Many anglers use it, but the evidence is mixed, so treat it as a guide.</p>')
    o.append('<h3>Licenses, rules and reports</h3><ul>' + ''.join(f'<li><a href="{s["fish"]}">{e(s["agency"])}: fishing in {s["name"]}</a></li><li><a href="{s["lic"]}">{s["name"]} fishing licenses</a></li>' for s in st) + '</ul>' + (f'<p class="prose">{nm} touches more than one state. Check which state&rsquo;s license covers the water you plan to fish.</p>' if len(st) > 1 else '') + '</div></section>')
    o.append(f'<section id="boating"><div class="w"><h2>Boating and recreation at {nm}</h2>'); area = r.get('area'); acts = [x for x in r.get('acts', []) if re.fullmatch(r'(Boating|Camping|Fishing|Hiking|Swimming( Site)?|Hunting|Picnicking|Kayaking|Canoeing|Water Skiing|Jet Skiing|Biking|Horseback Riding|Birding|Wildlife Viewing|Sailing|Paddling|Diving|Photography|Off Highway Vehicle|Playground|Visitor Center|Beachcombing|Windsurfing|Ice Fishing|Winter Sports)', x)]
    w = ''
    if l.gap is not None and l.gap < -10 and not l.seasonal: w = f'With the lake {feet(l.gap)} below full, some ramps, docks and coves may be out of the water. Check that your ramp is open before you tow a boat. '
    elif l.full and l.gap is not None and l.gap > 5: w = f'With the lake {feet(l.gap)} above its normal pool, low-lying ramps, campsites and roads can be under water. Check with the lake office before you go. '
    elif l.vs is not None and l.vs < -5: w = f'The lake is {feet(l.vs)} lower than usual for the date, so ramps that normally work now may not reach the water. '
    o.append(f'<p class="prose">{w}Watch for stumps, rocks and floating wood whenever the level has changed. Our <a href="/guides/boating-low-water/">guide to boating in low water</a> covers what to look for.</p>')
    if acts: o.append(f'<p class="prose">Activities listed for the lake on Recreation.gov: {AND([x.replace(" Site", "").lower() for x in acts])}.</p>')
    sites = r.get('sites', [])
    if sites:
        camp = [x for x in sites if x['camp']]; rest = [x for x in sites if not x['camp']]
        def li(x):
            u = (f'https://www.recreation.gov/camping/campgrounds/{x["id"]}' if x['camp'] else f'https://www.recreation.gov/camping/gateways/{x["id"]}') if x['num'] and x['book'] and x['camp'] else ''
            d = AND([a.lower() for a in x['act'] if a in ('Boating', 'Fishing', 'Swimming', 'Swimming Site', 'Hiking', 'Picnicking', 'Water Skiing', 'Kayaking')][:4]).replace(' site', '') if any(a in ('Boating', 'Fishing', 'Swimming', 'Swimming Site', 'Hiking', 'Picnicking', 'Water Skiing', 'Kayaking') for a in x['act']) else ''
            s = f'{x["sites"]} campsites' if x['sites'] > 1 else ''
            t = '. '.join(filter(None, [s, d[:1].upper() + d[1:] if d else '', 'Reserve on Recreation.gov' if u else '']))
            return f'<li>{f'<a href="{u}">' if u else ""}{e(x["n"])}{"</a>" if u else ""}{f"<small>{e(t)}</small>" if t else ""}</li>'
        if camp: o.append(f'<h3>Campgrounds</h3><ul class="sites">{"".join(li(x) for x in camp[:24])}</ul>')
        if rest: o.append(f'<h3>Parks, ramps and marinas</h3><ul class="sites">{"".join(li(x) for x in rest[:24])}</ul>' + (f'<p class="note">{len(rest) - 24} more are listed on Recreation.gov.</p>' if len(rest) > 24 else ''))
    lk = []
    if area:
        lk.append(f'<li><a href="https://www.recreation.gov/gateways/{area["id"]}">{e(area["name"])} on Recreation.gov</a></li>')
        if area['phone'] and re.search(r'\d{3}.*\d{4}', area['phone']): lk.append(f'<li>Lake office: {e(area["phone"])}</li>')
    lk += [f'<li><a href="{s["boat"]}">Boating rules and safety in {s["name"]}</a></li>' for s in st if s['boat']]
    o.append(f'<h3>Before you go</h3><ul>{"".join(lk)}</ul></div></section>'); return ''.join(o)


def depth(l):
    """(short figure, sentence) for lakes with a sourced depth, or None."""
    if not l.depth: return None
    v, k, who, _ = l.depth; who = ('the ' if not re.match(r'(Texas|King|History)', who) else '') + who; nm = l.short
    if l.slug == 'great-salt-lake': now = v - (4200 - l.now); return f'About {v} feet', f'The Utah Geological Survey gives a maximum depth of about {v} feet when the surface is at 4,200 feet. At today’s level of {n1(l.now)} feet, the deepest water is closer to {now:.0f} feet.'
    if k == 'avg': return f'{v} feet on average', f'{nm} is shallow. It averages only about {v:g} feet deep, according to {who}.'
    s = f'{nm} is {v:,g} feet deep at its deepest point, according to {who}.' if k == 'max' else f'{nm} is about {v:,g} feet deep at the dam when it is full, according to {who}.'
    if l.gap is not None and l.gap < -12 and not l.seasonal and v + l.gap > 15: s += f' That is for a full lake. With the water {feet(l.gap)} below full, the deepest spot is now closer to {round((v + l.gap) / 5) * 5:,.0f} feet.'
    return (f'{v:,g} feet' if k == 'max' else f'{v:,g} feet at the dam, when full'), s


def about(l, near):
    f = l.f; nm = e(l.short); o = [f'<section id="about"><div class="w"><h2>About {nm}</h2>']; s = []
    if f.get('dam'):
        t = f'{nm} is held back by {e(f["dam"])}' + (f' on the {e(f["river"])}' if f.get('river') and len(f['river']) > 3 else '')
        if f.get('county'): t += f' in {e(f["county"])} {"Parish" if l.states[0] == "LA" else "County"}'
        s.append(t + '.')
        if f.get('year'): s.append(f'The dam was completed in {f["year"]}' + (f' and belongs to {"the " if re.match(r"(U.S.|Bureau|Tennessee)", f["owner"]) else ""}{e(f["owner"])}.' if f.get('owner') else '.'))
    if f.get('purpose') and len(f['purpose']) > 0: s.append(f'Its listed purposes are {AND(f["purpose"])}.' if len(f['purpose']) > 1 else f'Its listed purpose is {f["purpose"][0]}.')
    if s: o.append(f'<p class="prose">{" ".join(s)}</p>')
    d = []
    if f.get('area'): d.append(('Surface area', f'{f["area"]:,} acres'))
    if depth(l): d.append(('Depth' if l.depth[1] != 'max' else 'Maximum depth', depth(l)[0]))
    if f.get('storage'): d.append(('Normal storage', f'{f["storage"]:,} acre-feet'))
    if f.get('height'): d.append(('Dam height', f'{f["height"]:,} feet'))
    if f.get('length'): d.append(('Dam length', f'{f["length"]:,} feet'))
    if l.full: d.append((e('Full pond' if l.ref else l.flab), f'{n1(l.full)} feet'))
    d.append(('Location', f'{abs(l.lat):.3f}&deg; N, {abs(l.lon):.3f}&deg; W'))
    if len(d) > 1: o.append('<dl class="facts">' + ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in d) + '</dl>')
    src = ['<a href="https://nid.sec.usace.army.mil/">National Inventory of Dams</a>'] if f.get('dam') else []
    if l.depth: src.append(f'depth from <a href="{e(l.depth[3])}">{e(l.depth[2])}</a>')
    if l.fsrc: src.append(f'full level from {e(l.fsrc)}')
    if src: o.append(f'<p class="note">Sources: {"; ".join(src)}.</p>')
    if l.slug == 'lake-ontario': o.append('<p>Since August 2026, U.S. federal agencies call this lake Lake America, under a <a href="https://www.federalregister.gov/documents/2026/09/02/2026-18020/honoring-the-american-history-of-the-great-lakes-and-renaming-lake-ontario-as-lake-america">presidential order</a>. Canada and most people around the lake still say Lake Ontario. The gauge and the readings are the same.</p>')
    if l.slug == 'lake-hartwell': o.append('<p>In 2026 the Corps of Engineers lowered the lake&rsquo;s normal level to 656 feet all year because water is seeping under a dike near Clemson. The summer level used to be about 660 feet. The Corps says a permanent fix <a href="https://www.fox5atlanta.com/news/hartwell-lake-wont-be-same-why-army-corps-is-changing-how-high-water-can-rise">could take ten years or more</a>.</p>')
    if l.slug == 'lake-barkley': o.append('<p>A canal joins Lake Barkley and <a href="/lakes/kentucky-lake/">Kentucky Lake</a>, so the two stand at nearly the same height. This page uses the Kentucky Dam reading.</p>')
    o.append(f'<p><a href="https://www.openstreetmap.org/?mlat={l.lat}&amp;mlon={l.lon}#map=11/{l.lat}/{l.lon}">See {nm} on a map</a></p>')
    o.append('<h3>Nearby lakes</h3>' + table([('Lake', ''), ('Distance', N), ('Level (ft)', N), ('7-day change', N)], [f'<tr><th scope="row"><a href="/lakes/{x.slug}/">{e(x.short)}</a> <small>{", ".join(x.states)}</small></th><td{N}>{k:.0f} mi</td><td{N}>{n2(x.now)}</td><td{N}>{chg(x.d7) if x.d7 is not None else ""}</td></tr>' for k, x in near]) + '</div></section>')
    return ''.join(o)


def faq(l):
    nm = l.short; q = [(f'What is the water level of {nm} today?', re.sub(r'<[^>]+>', '', describe(l)).split('. ')[0] + '.')]
    if l.full:
        q.append((f'What is full pool at {nm}?', f'{l.fsrc} lists {n1(l.full)} feet as the {"full pond" if l.ref else l.flab[0].lower() + l.flab[1:]}' + (' for this time of year. The figure changes with the season.' if l.seasonal else '.') + (f' Duke Energy measures its lakes on a scale where 100 feet means full, so a reading of {n1(l.now)} feet is {feet(100 - l.now)} below full.' if l.ref and l.now < 100 else '')))
        if not l.seasonal and l.gap is not None: q.append((f'Is {nm} full?', (f'Yes. The latest reading is {feet(l.gap)} above that level.' if l.gap > .1 else 'Yes. The latest reading is right at that level.' if l.gap >= -.1 else f'Not right now. The latest reading, from {nice(l.day)}, is {feet(l.gap)} below that level.') + (f' The Texas Water Development Board puts the lake at {l.x["pct"][0]:g} percent full.' if l.x.get('pct') else '')))
    if l.vs is not None and l.vs <= -1.5:
        a = f'{nm} is {feet(l.vs)} below its average for the date, and it has been higher on this date in {"all" if l.below == l.ny else l.below} of {"the " if l.below == l.ny else ""}{l.ny} years on record.'
        if l.season and l.season[2] >= 2 and l.now < sum(m["avg"] for m in l.mon if m) / 12: a += f' Part of that is the time of year: the lake is usually lowest around {MONTHS[l.season[1]]}.'
        a += f' It is {feet(l.d365)} {"higher" if l.d365 > 0 else "lower"} than a year ago.' if l.d365 is not None and abs(l.d365) >= .5 else ''
        q.append((f'Why is {nm} so low right now?', a + ' A lake that is low for the season has usually had less rain or snowmelt than normal, or more water taken out than came in. The operator listed on this page can explain planned drawdowns.'))
    elif l.vs is not None and l.vs >= 2.5: q.append((f'Why is {nm} so high right now?', f'{nm} is {feet(l.vs)} above its average for the date' + (f' and {"rose" if l.d30 > 0 else "fell"} {feet(l.d30)} in the past 30 days' if l.d30 is not None and abs(l.d30) >= .5 else '') + '. Lakes run high after heavy rain or snowmelt, or when the dam holds water back to protect the river below.'))
    elif l.season and l.season[2] >= 5 and l.vs is not None and l.now < min(m["avg"] for m in l.mon if m) + l.season[2] * .35: q.append((f'Why is {nm} low right now?', f'It is mostly the season. {nm} is usually lowest around {MONTHS[l.season[1]]} and highest around {MONTHS[l.season[0]]}, and today&rsquo;s level is close to the average for the date.'))
    if l.n > 1500: q.append((f'What is the lowest level ever recorded at {nm}?', f'The lowest daily level in this record, which starts in {l.start.year}, is {n2(l.rec_lo[0])} feet on {nice(l.rec_lo[1])}. The highest is {n2(l.rec_hi[0])} feet on {nice(l.rec_hi[1])}.'))
    if depth(l): q.append((f'How deep is {nm}?', depth(l)[1]))
    if l.season and l.season[2] >= .8: q.append((f'When is {nm} highest and lowest?', f'On average it is highest in {MONTHS[l.season[0]]} and lowest in {MONTHS[l.season[1]]}, with about {feet(l.season[2])} between the two.'))
    if l.x.get('temp'): q.append((f'What is the water temperature at {nm}?', f'The gauge at the lake last read about {l.x["temp"][0]} degrees Fahrenheit. Shallow coves can be warmer or colder.'))
    q.append((f'How often is the {nm} level updated?', f'This page is rebuilt every day from {SRC[l.k][0]} readings. The newest one shown is from {nice(l.day)}.'))
    return q


def page(l, near, rec, shell):
    nm, st = l.short, names(l); ab = '/'.join(l.states[:2])
    title = next((t for t in (f'{nm} Water Level Today, {st}: Chart & History', f'{nm} Water Level Today ({ab}): Chart & History', f'{nm} Water Level Today: Chart & History', f'{nm} Water Level Today: Chart', f'{nm} Water Level Today') if len(t) < 68))
    pool = f' vs. {"full pond" if l.ref else "full pool"}' if l.full else ' vs. average'
    desc = fit([f'See today’s {nm} water level{pool}', f', {st}', ', updated daily', ', with a 12-month chart', ', record highs and lows', ', levels by year', ', weather', ', fishing', ' and boating info', ' and campgrounds', ' and more', ' daily', '.'])
    if not desc.endswith('.'): desc = desc[:159] + '.'
    d = []
    if l.d1 is not None: d.append(('Past 24 hours', chg(l.d1)))
    if l.d7 is not None: d.append(('Past 7 days', chg(l.d7)))
    if l.d30 is not None: d.append(('Past 30 days', chg(l.d30)))
    if l.d365 is not None: d.append(('A year ago', chg(l.d365)))
    if l.vs is not None: d.append((f'Against the average for {MONTHS[l.day.month - 1]} {l.day.day}', chg(l.vs)))
    if l.gap is not None: d.append((f'Against {"normal for now" if l.seasonal else "full pond" if l.ref else "full"} ({n1(l.full)} ft)', chg(l.gap)))
    elif l.target: d.append((f'Against TVA&rsquo;s guide ({n1(l.target)} ft)', chg(round(l.now - l.target, 2))))
    if l.x.get('pct'): d.append(('Percent full', f'{l.x["pct"][0]:g}%'))
    if l.x.get('temp'): d.append(('Water temperature', f'{l.x["temp"][0]}&deg;F'))
    if l.x.get('in'): d.append(('Water flowing in', f'{l.x["in"][0]:,} cfs'))
    if l.x.get('out'): d.append(('Water released', f'{l.x["out"][0]:,} cfs'))
    s0 = SRC[l.k]; ch = year_chart(l); unit = 'feet on the gauge' if not l.elev else 'feet'
    body = f'''<div class="w"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Lake levels</a> &rsaquo; <a href="/{STATES[l.states[0]]["slug"]}/">{STATES[l.states[0]]["name"]}</a> &rsaquo; {e(nm)}</nav>
<div class="now"><div><h1>{e(nm)}{f" ({ab})" if l.twin else ""} water level</h1>{f'<p class="asof" style="margin:.2em 0 0">Also known as {e(l.aka)}. {st}.</p>' if l.aka else f'<p class="asof" style="margin:.2em 0 0">{st}</p>'}
<p class="big">{n2(l.now)}<small>{unit}</small></p><p class="asof">Reading from {nice(l.day)}{f" at {l.time}" if l.time else ""}{"" if l.time else "."} Source: {s0[0]}.</p><p class="old" data-day="{l.day}" hidden></p>
<p class="lead">{describe(l)}</p><dl class="facts">{"".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in d)}</dl><button class="btn" id="save" data-slug="{l.slug}" aria-pressed="false">Save this lake</button></div><div class="gw">{gauge(l)}</div></div></div>
<nav class="toc" aria-label="On this page"><div class="w"><ul><li><a href="#chart">12-month chart</a></li><li><a href="#history">History and records</a></li><li><a href="#weather">Weather</a></li><li><a href="#fishing">Fishing</a></li><li><a href="#boating">Boating and camping</a></li><li><a href="#about">About the lake</a></li><li><a href="#faq">Questions</a></li></ul></div></nav>
<section id="chart"><div class="w"><h2>{e(nm)} level over the past 12 months</h2>{ch or "<p>The chart appears once there are enough readings.</p>"}{compare_chart(l)}{days(l)}<p class="note">Levels are in feet{" above sea level" if l.elev and not l.ref else ""}. They are provisional and can be corrected later. Official source: <a href="{s0[1](l.src[0]["a"])}">{s0[0]}</a>.{" Older days come from the Iowa Environmental Mesonet archive of the same reports." if l.k in ("nwps", "tva") else ""}</p></div></section>
<section id="history"><div class="w"><h2>{e(nm)} water level history</h2>{history(l)}</div></section>
<section id="weather"><div class="w" id="wx" data-lat="{l.lat}" data-lon="{l.lon}" data-tz="{l.tz}"><h2>{e(nm)} weather and wind</h2><ul class="wx"></ul><p class="note"><span class="wm">Live forecast from the National Weather Service for the lake&rsquo;s gauge.</span> <a href="https://forecast.weather.gov/MapClick.php?lat={l.lat}&amp;lon={l.lon}">Full forecast and warnings</a></p></div></section>
{outdoors(l, rec)}{about(l, near)}'''
    qs = faq(l)
    body += f'<section id="faq"><div class="w"><h2>Questions about {e(nm)} levels</h2>' + ''.join(f'<details{" open" if i == 0 else ""}><summary>{e(q)}</summary><p>{e(a.replace("&rsquo;", "’"))}</p></details>' for i, (q, a) in enumerate(qs)) + '</div></section>'
    if getattr(l, 'posts', None): body += f'<section id="articles"><div class="w"><h2>Articles about {e(nm)}</h2><ul>' + ''.join(f'<li><a href="/blog/{s}/">{e(t)}</a></li>' for s, t in l.posts) + '</ul></div></section>'
    code = f'<iframe src="{shell.url("/embed/" + l.slug + ".html")}" width="300" height="190" style="border:0" title="{nm} water level" loading="lazy"></iframe><p><a href="{shell.url("/lakes/" + l.slug + "/")}">{nm} water level</a></p>'
    body += f'<section id="embed"><div class="w"><h2>Show this level on your website</h2><p class="prose">Marinas, campgrounds and lake groups can show today&rsquo;s {e(nm)} level for free. It updates by itself. Copy this code into your page:</p><textarea class="code" readonly rows="4" aria-label="Code to copy">{e(code)}</textarea></div></section>'
    ld = [{'@context': 'https://schema.org', '@type': 'Dataset', 'name': f'{nm} water levels', 'description': f'Daily water levels of {nm} in {st} from {SRC[l.k][0]}, with averages and records since {l.start.year}.', 'url': shell.url(f'/lakes/{l.slug}/'), 'dateModified': l.day.isoformat(), 'temporalCoverage': f'{l.start}/{l.day}', 'isAccessibleForFree': True, 'creator': {'@type': 'Organization', 'name': s0[0]}, 'spatialCoverage': {'@type': 'Place', 'name': nm, 'geo': {'@type': 'GeoCoordinates', 'latitude': l.lat, 'longitude': l.lon}}, 'variableMeasured': 'Lake water level in feet', 'distribution': {'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': shell.url(f'/lakes/{l.slug}/levels.csv')}},
          {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a.replace('&rsquo;', '’')}} for q, a in qs]}]
    if l.k in ('usgs', 'corps', 'rise', 'nwps', 'noaa'): ld[0]['license'] = 'https://www.usa.gov/government-works'
    return shell(f'/lakes/{l.slug}/', title, desc, body, crumbs=[(STATES[l.states[0]]['name'], f'/{STATES[l.states[0]]["slug"]}/'), (nm, f'/lakes/{l.slug}/')], ld=ld)


def embed(l, base):
    """Small stand-alone panel for other websites. Not indexed."""
    g = f'{feet(l.gap)} {"above" if l.gap > 0 else "below"} {"normal for now" if l.seasonal else "full"}' if l.gap is not None and abs(l.gap) >= .1 else 'At full' if l.gap is not None else ''
    w = 'No change in a week' if l.d7 is not None and abs(l.d7) < .04 else f'{"Up" if l.d7 > 0 else "Down"} {feet(l.d7)} in a week' if l.d7 is not None else ''
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(l.short)} water level</title><style>*{{box-sizing:border-box;margin:0}}body{{font:15px/1.45 system-ui,sans-serif;color:#12303a}}a{{display:block;height:100vh;padding:14px 16px;color:inherit;text-decoration:none;border:2px solid #0b3c49;border-left:14px solid #1f7f95;background:#fff}}b{{display:block;font-size:17px;color:#0b3c49}}strong{{display:block;font-size:34px;line-height:1.2;font-variant-numeric:tabular-nums}}small{{color:#4d6972}}</style></head><body><a href="{base}/lakes/{l.slug}/" target="_blank" rel="noopener"><b>{e(l.short)}</b><strong>{n2(l.now)} ft</strong>{g}<br>{w}<br><small>{short(l.day)}. Lake Levels Information</small></a></body></html>'

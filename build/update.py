"""Daily update: newest official readings for every lake. Writes data/recent.json and data/extra.json only.
Usage: python3 build/update.py        (runs from the "Update lake levels" GitHub Action)"""
import collections, json, os, re, statistics, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import sources as S
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + '/../data/'
load = lambda f: json.load(open(D + f, encoding='utf-8'))
DAYS = 14


def dump_lines(name, obj):
    """One lake per line, so the daily change in git stays small and readable."""
    with open(D + name, 'w', encoding='utf-8') as f: f.write('{\n' + ',\n'.join(f'{json.dumps(k)}:{json.dumps(v, separators=(",", ":"), ensure_ascii=False)}' for k, v in sorted(obj.items())) + '\n}\n')


def usgs_batch(lakes, start, end):
    """All U.S. Geological Survey lakes in a few requests."""
    got = collections.defaultdict(lambda: [{}, {}, None])
    by = collections.defaultdict(list)
    for r in lakes: by[(r['src'][0]['a'][1], r['src'][0]['a'][2])].append(r)
    for (param, stat), rs in by.items():
        for i in range(0, len(rs), 40):
            part = {'USGS-' + r['src'][0]['a'][0]: r['slug'] for r in rs[i:i + 40]}; ids = ','.join(part)
            if stat:
                for x in S.ogc('daily', monitoring_location_id=ids, parameter_code=param, statistic_id=stat, time=f'{start}/{end}'):
                    v = float(x['value'] or -9999)
                    if v > -900: got[part[x['monitoring_location_id']]][0][x['time']] = round(v, 2)
            for x in S.ogc('latest-continuous', monitoring_location_id=ids, parameter_code=param):
                v = float(x['value'] or -9999); g = got[part[x['monitoring_location_id']]]; t = x['time'][:16].replace(' ', 'T') + 'Z'
                if v > -900 and (g[2] is None or t > g[2][0]): g[2] = (t, round(v, 2)); g[1][t[:10]] = round(v, 2)
    return {k: ({**g[1], **g[0]}, g[2]) for k, g in got.items()}


def corps_extras(lakes, extra):
    """Water temperature, flows and today's official pool level for Corps of Engineers lakes."""
    provs = sorted({r['src'][0]['a'][0] for r in lakes if r['src'][0]['k'] == 'corps'}); loc = {}
    def one(p):
        try: return p, json.loads(S.get(f'https://water.usace.army.mil/cda/reporting/providers/{p}/locations', 3, 120))
        except Exception as ex: print(f'::warning::{p} extras: {str(ex)[:120]}'); return p, []
    with ThreadPoolExecutor(4) as ex:
        for p, l in ex.map(one, provs):
            for x in l:
                for t in x['timeseries'] or []: loc[(p, t['tsid'])] = x
    now = datetime.now(timezone.utc); cut = (now - timedelta(days=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    for r in lakes:
        s = r['src'][0]
        if s['k'] != 'corps' or tuple(s['a']) not in loc: continue
        x = loc[tuple(s['a'])]; e = extra.setdefault(r['slug'], {})
        for t in x['timeseries'] or []:
            if not t['latest_time'] or t['latest_time'] < cut or t['latest_value'] is None: continue
            v = t['latest_value']; lab = t['label'].lower()
            if t['parameter'].startswith('Temp-Water') and not re.search(r'tail|tw\b|below|downstream', (lab + t['tsid']).lower()):
                f = v * 9 / 5 + 32 if t['unit'].upper() in ('C', 'DEGC') else v
                if 31 <= f <= 105: e['temp'] = [round(f), t['latest_time'][:16] + 'Z']
            if lab == 'inflow' and t['unit'] == 'cfs' and 0 <= v < 3e6: e['in'] = [round(v), t['latest_time'][:16] + 'Z']
            if lab == 'outflow' and t['unit'] == 'cfs' and 0 <= v < 3e6: e['out'] = [round(v), t['latest_time'][:16] + 'Z']
        if r.get('pool') and r['pool'][2] in ('REGULAR', 'IRREGULAR'):
            for l in x['levels'] or []:
                if l['label'] == r['pool'][1] and l['parameter'].startswith(('Elev', 'Stage')) and l['latest_value']: e['pool'] = round(l['latest_value'], 2); break


def main():
    lakes = load('lakes.json'); recent = load('recent.json')
    try: extra = load('extra.json')
    except FileNotFoundError: extra = {}
    end = datetime.now(ZoneInfo('America/New_York')).date(); start = end - timedelta(days=DAYS); got = {}; bad = []
    for e in extra.values():                       # flows and temperatures go stale; the pool level does not
        for k in ('temp', 'in', 'out', 'pct'): e.pop(k, None)
    tx = [r for r in lakes if r['src'][0]['k'] == 'twdb']; us = [r for r in lakes if r['src'][0]['k'] == 'usgs']
    try:                                            # every Texas reservoir comes in one file
        j = {v['condensed_name']: v for v in json.loads(S.get('https://www.waterdatafortexas.org/reservoirs/recent-conditions.json')).values()}
        for r in tx:
            v = j.get(r['src'][0]['key'])
            if v and v['elevation'] and v['timestamp'] >= start.isoformat():
                got[r['slug']] = ({v['timestamp'][:10]: round(v['elevation'], 2)}, None)
                if v['percent_full'] is not None: extra.setdefault(r['slug'], {})['pct'] = [v['percent_full'], v['timestamp'][:10]]
    except Exception as ex: print('::warning::Texas file:', str(ex)[:200])
    try: got.update(usgs_batch(us, start, end))
    except Exception as ex: print('::warning::USGS batch:', str(ex)[:200])
    def gap(r): return len(recent[r['slug']]['v']) + (date.fromisoformat(recent[r['slug']]['s']) - start).days < 1
    todo = [r for r in lakes if r['slug'] not in got or (r['src'][0]['k'] == 'twdb' and (end - date.fromisoformat(recent[r['slug']]['s'])).days - len(recent[r['slug']]['v']) > 2)]
    def one(r):
        s = r['src'][0]
        try: return r['slug'], S.READ[s['k']](*s['a'], start, end), None
        except Exception as ex: return r['slug'], None, str(ex)[:160]
    with ThreadPoolExecutor(14) as ex:
        for slug, res, err in ex.map(one, todo):
            if res and (res[0] or res[1]): got[slug] = res
            else: bad.append((slug, err or 'no new readings'))
    try:                                            # Lake Mead, Lake Mohave and Lake Havasu: hourly readings, a day or two ahead of the daily file
        for s in json.loads(S.get('https://www.usbr.gov/lc/region/g4000/riverops/webreports/hourlyweb.json'))['Series']:
            slug = {'1930': 'lake-mead', '2100': 'lake-mohave', '2101': 'lake-havasu'}.get(s['SDI'])
            if not slug: continue
            h = {datetime.strptime(x['t'], '%m/%d/%Y %I:%M:%S %p'): float(x['v']) for x in s['Data'] if x['v'] and x['v'].replace('.', '', 1).isdigit()}
            if not h: continue
            days = {t.date().isoformat(): round(v, 2) for t, v in h.items() if t.hour == 23}; t = max(h); by = got.get(slug, ({}, None))[0]
            got[slug] = ({**days, **by, t.date().isoformat(): round(h[t], 2)}, ((t + timedelta(hours=7)).strftime('%Y-%m-%dT%H:%MZ'), round(h[t], 2)))   # the file runs on Arizona time
    except Exception as ex: print('::warning::Lower Colorado hourly file:', str(ex)[:200])
    try: corps_extras(lakes, extra)
    except Exception as ex: print('::warning::Corps extras:', str(ex)[:200])
    try:                                            # surface water temperature at U.S. Geological Survey lake gauges
        cut = (datetime.now(timezone.utc) - timedelta(days=2)).strftime('%Y-%m-%d')
        for i in range(0, len(us), 60):
            part = {'USGS-' + r['src'][0]['a'][0]: r['slug'] for r in us[i:i + 60]}; seen = collections.defaultdict(list)
            for x in S.ogc('latest-continuous', monitoring_location_id=','.join(part), parameter_code='00010'):
                if x['value'] and x['time'] >= cut: seen[part[x['monitoring_location_id']]].append((float(x['value']) * 9 / 5 + 32, x['time'][:16].replace(' ', 'T') + 'Z'))
            for k, v in seen.items():
                if len(v) == 1 and 31 <= v[0][0] <= 105: extra.setdefault(k, {})['temp'] = [round(v[0][0]), v[0][1]]   # several depths = no single surface value
    except Exception as ex: print('::warning::USGS temperature:', str(ex)[:200])
    new = 0
    for slug, (by, last) in got.items():
        R = recent[slug]; s0 = date.fromisoformat(R['s']); v = R['v']; prev = next((x for x in reversed(v) if x is not None), None)
        # the newest reading also stands for its own day until the day is complete
        for d, x in sorted(by.items()):
            i = (date.fromisoformat(d) - s0).days
            if i < 0 or d > end.isoformat(): continue
            near = [y for y in v[max(0, i - 3):i] if y is not None] or ([prev] if prev is not None else [])
            if near and abs(x - near[-1]) > 60: print('IGNORED', slug, d, x, near[-1]); continue
            while len(v) <= i: v.append(None)
            if v[i] != x: new += 1
            v[i] = x
        ok = [y for y in v[-5:] if y is not None]
        if last and ok and abs(last[1] - ok[-1]) <= 60 and (not R['last'] or last[0][:16] >= R['last'][0][:16]): R['last'] = list(last)
    print(f'{len(got)} of {len(lakes)} lakes read, {new} new or changed daily values, {len(bad)} without news')
    for b in bad: print('::warning::' if len(bad) < 40 else '  ', *b)
    if len(got) < len(lakes) * .5: sys.exit('More than half of the lakes could not be read; nothing saved.')
    dump_lines('recent.json', recent); dump_lines('extra.json', {k: v for k, v in extra.items() if v})


if __name__ == '__main__': main()

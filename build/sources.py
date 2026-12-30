"""Readers for the official lake level sources. Each returns ({'YYYY-MM-DD': level}, last) where last = (ISO time, level) or None.

usgs   U.S. Geological Survey            waterservices.usgs.gov
corps  U.S. Army Corps of Engineers      water.usace.army.mil (Access to Water)
rise   Bureau of Reclamation             data.usbr.gov (RISE)
twdb   Texas Water Development Board     waterdatafortexas.org
cdec   California Data Exchange Center   cdec.water.ca.gov
tva    Tennessee Valley Authority        tva.com
nwps   National Weather Service          api.water.noaa.gov (older days: Iowa Environmental Mesonet archive of the same reports)
noaa   NOAA Great Lakes gauges           api.tidesandcurrents.noaa.gov
"""
import csv, gzip, io, json, re, statistics, threading, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

UA = {'User-Agent': 'LakeLevelsInformation/1.0 (+https://github.com/mattriedl/lakelevelsinformation)', 'Accept-Encoding': 'gzip'}
GATE = {}; LOCK = threading.Lock()


def get(url, tries=4, timeout=90, per_host=4):
    host = url.split('/')[2]
    with LOCK: gate = GATE.setdefault(host, threading.Semaphore(per_host))
    for i in range(tries):
        try:
            with gate, urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                b = r.read()
                return (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8', 'replace')
        except Exception as ex:
            err = ex
            if getattr(ex, 'code', 0) in (400, 401, 404): break
            time.sleep(4 * (i + 1))
    raise RuntimeError(f'{url[:160]}: {err}')


def med(by): return {d: round(statistics.median(v), 2) for d, v in by.items()}


OGC = 'https://api.waterdata.usgs.gov/ogcapi/v0/collections/'


def ogc(coll, **q):
    """Rows from the U.S. Geological Survey's water data API (all pages)."""
    q = {'f': 'csv', 'skipGeometry': 'true', 'limit': 50000, **q}; out = []; off = 0
    while True:
        rows = list(csv.DictReader(io.StringIO(get(OGC + coll + '/items?' + urllib.parse.urlencode({**q, 'offset': off}, safe=',/'), 5, 120, 3))))
        out += rows
        if len(rows) < q['limit']: return out
        off += len(rows)


def usgs(site, param, stat, start, end):
    """stat '' = the gauge has no daily value, only frequent readings"""
    out = {}; sid = 'USGS-' + site
    if stat:
        best = {}
        for x in ogc('daily', monitoring_location_id=sid, parameter_code=param, statistic_id=stat, time=f'{start}/{end}'):
            v = float(x['value'] or -9999)
            if v > -900: best.setdefault(x['time_series_id'], {})[x['time']] = round(v, 2)
        for ts in sorted(best.values(), key=max): out.update(ts)        # if a gauge has two sensors the newer one wins
    by = {}; last = None; a = max(start, end - timedelta(days=8 if stat else 400))
    for u, w in years(a, end, 100):
        for x in ogc('continuous', monitoring_location_id=sid, parameter_code=param, time=f'{u}T00:00:00Z/{w}T23:59:59Z'):
            v = float(x['value'] or -9999)
            if v < -900: continue
            by.setdefault(x['time'][:10], []).append(v)
            if last is None or x['time'] > last[0]: last = (x['time'][:16].replace(' ', 'T') + 'Z', round(v, 2))
    for d, v in med(by).items(): out.setdefault(d, v)
    return out, last


def years(a, b, step=365):
    while a <= b:
        c = min(a + timedelta(days=step), b); yield a, c; a = c + timedelta(days=1)


def corps(prov, series, start, end):
    by, last = {}, None
    for a, b in years(start, end):
        q = urllib.parse.urlencode({'name': series, 'begin': f'{a}T00:00:00Z', 'end': f'{b}T23:59:00Z'}, quote_via=urllib.parse.quote)
        try: txt = get(f'https://water.usace.army.mil/cda/reporting/providers/{prov}/timeseries?{q}', 3, 120)
        except RuntimeError:
            if b < end: continue                       # an old year that is not on file
            raise
        for d, h, v in re.findall(r'\["(\d{4}-\d\d-\d\d)T([\d:]+)Z",\s*(-?\d+(?:\.\d+)?)', txt):
            v = float(v)
            if v < -900 or v > 20000: continue
            by.setdefault(d, []).append(v)
            if last is None or d + 'T' + h[:5] + 'Z' > last[0]: last = (f'{d}T{h[:5]}Z', round(v, 2))
    return med(by), last


def rise(item, start, end):
    out = {}; page = 1
    while True:
        j = json.loads(get(f'https://data.usbr.gov/rise/api/result?itemId={item}&dateTime%5Bafter%5D={start}&dateTime%5Bbefore%5D={end + timedelta(days=1)}&page={page}&itemsPerPage=10000&order%5BdateTime%5D=ASC', 4, 180, 3))
        for x in j['data']:
            a = x['attributes']
            if a['result'] is not None and float(a['result']) > -900: out[a['dateTime'][:10]] = round(float(a['result']), 2)
        if len(j['data']) < 10000: break
        page += 1
    return out, None


def twdb(key, start, end):
    out = {}
    for r in csv.reader(io.StringIO(get(f'https://www.waterdatafortexas.org/reservoirs/individual/{key}.csv'))):
        if len(r) > 1 and re.fullmatch(r'\d{4}-\d\d-\d\d', r[0]) and r[1].strip() and str(start) <= r[0] <= str(end): out[r[0]] = round(float(r[1]), 2)
    return out, None


def cdec(sta, start, end):
    out = {}
    for dur in ('D', 'H'):
        if dur == 'H' and out and max(out) >= str(end - timedelta(days=5)): break
        a = start if dur == 'D' else max(start, end - timedelta(days=20))
        by = {}
        for x in json.loads(get(f'https://cdec.water.ca.gov/dynamicapp/req/JSONDataServlet?Stations={sta}&SensorNums=6&dur_code={dur}&Start={a}&End={end}', 4, 120, 3) or '[]'):
            if x['value'] is None or x['value'] < -500: continue
            y, m, d = x['date'].split(' ')[0].split('-'); by.setdefault(f'{y}-{int(m):02d}-{int(d):02d}', []).append(x['value'])
        for d, v in med(by).items(): out.setdefault(d, v)
    return out, None


def tva(code, start, end):
    """This year and last year by day from TVA; older days from the Weather Service archive."""
    out, last = {}, None; obs = json.loads(get(f'https://www.tva.com/RestApi/observed-data/{code}.json', 3))
    if (end - start).days > 800:
        try: out = iem(code, start, end, float(obs[-1]['ReservoirElevation'].replace(',', '')), 45)
        except RuntimeError: pass
    for x in json.loads(get(f'https://www.tva.com/RestApi/operating-guide/{code}.json', 3)).get('items') or []:
        md = x['Day'][:5].replace('/', '-')
        for y, k in ((end.year - 1, 'PrevYrElev'), (end.year, 'CurYrElev')):
            d = f'{y}-{md}'
            if x.get(k) and x[k] > 0 and str(start) <= d < str(end): out[d] = round(x[k], 2)
    for x in obs:
        v = float(x['ReservoirElevation'].replace(',', ''))
        if v > 0:
            m, d, y = x['Day'].split('/'); w = x['Time'].split()
            h = {'NOON': 12, 'MIDNIGHT': 0}.get(w[0].upper())
            if h is None: h = int(w[0].split(':')[0]) % 12 + (12 if w[1].upper().startswith('P') else 0); t = f'{y}-{m}-{d}T{h:02d}:00'
            if last is None or t > last[0]: last = (t, round(v, 2))
    if last: out[last[0][:10]] = last[1]
    return out, last


def iem(lid, start, end, near=None, span=60):
    """Daily medians from the Iowa Environmental Mesonet archive of Weather Service gauge reports."""
    out = {}; name = None
    for a, b in reversed(list(years(start, end, 89))):      # long requests are very slow on that server
        txt = get(f'https://mesonet.agron.iastate.edu/cgi-bin/request/hml.py?station={lid}&kind=obs&tz=UTC&fmt=csv&sts={a}T00:00Z&ets={b + timedelta(days=1)}T00:00Z', 5, 45, 8)
        rows = list(csv.reader(io.StringIO(txt)))
        if len(rows) < 3 or 'label' in rows[0]: continue
        head = rows[0]; cols = {}
        for r in rows[1:]:
            for i in range(2, min(len(r), len(head))):
                try: cols.setdefault(i, []).append((r[1][:10], float(r[i])))
                except ValueError: pass
        cand = []
        for i, vs in cols.items():
            if 'cfs' in head[i].lower() or 'kcfs' in head[i].lower(): continue
            m = statistics.median(v for _, v in vs)
            if near is not None and abs(m - near) > span: continue
            cand.append((abs(m - near) if near is not None else 0, i, m))
        if not cand: continue
        same = [c for c in cand if head[c[1]] == name]
        _, i, m = (same or [min(cand)])[0]
        name, near = head[i], m
        by = {}
        for d, v in cols[i]:
            if abs(v - m) <= span: by.setdefault(d, []).append(v)
        out.update(med(by))
    return out


def nwps(lid, start, end):
    j = json.loads(get(f'https://api.water.noaa.gov/nwps/v1/gauges/{lid}/stageflow/observed', 4, 90, 4)); by = {}; last = None
    for x in j.get('data') or []:
        v = x['primary']
        if v is None or v <= -900: continue
        by.setdefault(x['validTime'][:10], []).append(v); last = (x['validTime'][:16] + 'Z', round(v, 2))
    out = med(by)
    if (end - start).days > 30:
        old = iem(lid, start, end, statistics.median(out.values()) if out else None); old.update(out); out = old
    return out, last


def noaa(station, start, end):
    out = {}
    for a, b in years(start, end):
        try: j = json.loads(get(f'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date={a:%Y%m%d}&end_date={b:%Y%m%d}&station={station}&product=daily_mean&datum=IGLD&time_zone=lst&units=english&format=json&application=LakeLevelsInformation'))
        except RuntimeError: continue
        for x in j.get('data', []):
            if x['v']: out[x['t'][:10]] = round(float(x['v']), 2)
    # daily means are published once a month; fill the days since with the preliminary 6-minute readings
    a = max(start, end - timedelta(days=30), date.fromisoformat(max(out)) + timedelta(days=1) if out else start)
    last, by = None, {}
    for x in json.loads(get(f'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date={a:%Y%m%d}&end_date={end:%Y%m%d}&station={station}&product=water_level&datum=IGLD&time_zone=lst&units=english&format=json&application=LakeLevelsInformation')).get('data', []):
        if x['v']: by.setdefault(x['t'][:10], []).append(float(x['v'])); last = (x['t'].replace(' ', 'T'), round(float(x['v']), 2))
    for d, v in med(by).items(): out.setdefault(d, v)
    return out, last


READ = dict(usgs=usgs, corps=corps, rise=rise, twdb=twdb, cdec=cdec, tva=tva, nwps=nwps, noaa=noaa)

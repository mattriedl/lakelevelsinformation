"""U.S. map: state outlines and the Albers USA projection (same numbers as d3.geoAlbersUsa at 975 x 610)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); R = math.radians


def conic(lat0, lat1, lon_rot, center, k, tx, ty):
    s0, s1 = math.sin(R(lat0)), math.sin(R(lat1)); n = (s0 + s1) / 2; c = 1 + s0 * (2 * n - s0); r0 = math.sqrt(c) / n
    def raw(lon, lat):
        x = R(lon); r = math.sqrt(c - 2 * n * math.sin(R(lat))) / n
        return r * math.sin(x * n), r0 - r * math.cos(x * n)
    cx, cy = raw(*center)
    def f(lon, lat):
        x = (lon + lon_rot + 540) % 360 - 180; a, b = raw(x, lat)
        return tx + k * (a - cx), ty - k * (b - cy)
    return f


K = 1300; X, Y = 487.5, 305
LOWER = conic(29.5, 45.5, 96, (-.6, 38.7), K, X, Y)
ALASKA = conic(55, 65, 154, (-2, 58.5), K * .35, X - .307 * K, Y + .201 * K)
HAWAII = conic(8, 18, 157, (-3, 19.9), K, X - .205 * K, Y + .212 * K)
project = lambda lon, lat, st: (ALASKA if st == 'AK' else HAWAII if st == 'HI' else LOWER)(lon, lat)


def topo(name):
    t = json.load(open(HERE + '/geo/' + name)); sx, sy = t['transform']['scale']; tx, ty = t['transform']['translate']; arcs = []
    for a in t['arcs']:
        x = y = 0; p = []
        for dx, dy in a: x += dx; y += dy; p.append((x * sx + tx, y * sy + ty))
        arcs.append(p)
    out = {}
    for g in t['objects']['states']['geometries']:
        polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]; rings = []
        for poly in polys:
            for ring in poly:
                pts = []
                for i in ring:
                    a = arcs[i] if i >= 0 else arcs[~i][::-1]; pts += a[1:] if pts else a
                rings.append(pts)
        out[g['properties']['name']] = rings
    return out


def thin(pts, tol):
    out = [pts[0]]
    for p in pts[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= tol: out.append(p)
    return out + [pts[-1]]


def area(r): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))) / 2


def paths(tol=1.2, small=2):
    out = {}
    for n, rings in topo('states-albers-10m.json').items():
        rs = [thin(r, tol) for r in rings if area(r) > small]
        out[n] = ''.join('M' + 'L'.join(f'{x:.0f},{y:.0f}' for x, y in r) + 'Z' for r in rs if len(r) > 3)
    return out


def state_map(name, w=640):
    """One state in its own box: (svg path, height, function lon/lat -> x/y)."""
    rings = topo('states-10m.json')[name]; big = max(area(r) for r in rings); rings = [r for r in rings if area(r) > big * .002]
    xs = [p[0] if p[0] < 0 else p[0] - 360 for r in rings for p in r]; ys = [p[1] for r in rings for p in r]; lat = (min(ys) + max(ys)) / 2; k = math.cos(R(lat))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); s = (w - 24) / ((x1 - x0) * k); h = (y1 - y0) * s + 24
    if h > 520: s *= 496 / (h - 24); h = 520
    ox = (w - (x1 - x0) * k * s) / 2
    f = lambda lon, la: (ox + ((lon if lon < 0 else lon - 360) - x0) * k * s, 12 + (y1 - la) * s)
    return ''.join('M' + 'L'.join(f'{a:.1f},{b:.1f}' for a, b in thin([f(*p) for p in r], 1)) + 'Z' for r in rings), round(h), f

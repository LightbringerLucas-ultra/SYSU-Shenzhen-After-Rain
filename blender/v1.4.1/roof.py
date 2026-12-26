"""Standing seams, valleys, ridge cover and ventilation strips. Keep the surveyed roof polygons."""

from geometry import Solid, Z, clean, drop, finish, line, mat, norm, sources, stats
from mathutils import Vector as V

ROOFS = {
    "文学园 1 栋 · 西段": "文一西",
    "文学园 1 栋 · 东段": "文一东",
    "文学园 2 栋": "文二",
    "文学园 3 栋": "文三",
    "文学园 4 栋": "文四",
    "文学园 5 栋": "文五",
    "东区教学楼 3 栋": "东教三",
    "东区教学楼 2 栋": "东教二",
    "东区教学楼 1 栋": "东教一",
    "三栋 · 连续回折坡檐": "工三",
    "工二 · 十三跨双拱": "工二",
    "主楼 · 折脊": "工一主楼",
    "西院 · 矩形挑檐": "工一西院",
    "高部 · 回形通风屋顶": "理学园高部",
    "西院 · 设备井与挑檐": "理学园西院",
    "东院 · 连续折脊": "理学园东院",
    "医学园二栋 · 折面主楼与通高窗带": "医二",
    "医学园三栋 · 北院檐": "医三北",
    "医学园三栋 · 南院檐": "医三南",
    "一栋 · 东翼青瓦檐": "医一东翼",
    "一栋 · 西翼青瓦檐": "医一西翼",
}


def slopes(o, literary):
    mats = [clean(m.name) for m in o.data.materials]
    tile = mats.index("文学园 | 氧化铜面" if literary else "院楼屋面 / 绿釉脊瓦")
    out = []
    for f in o.data.polygons:
        if f.material_index != tile:
            continue
        pts = [o.data.vertices[i].co.copy() for i in f.vertices]
        assert len(pts) == 4 and f.normal.z > 0.9, (o.name, f.index, f.normal)
        if pts[0].z > pts[2].z:
            pts = pts[2:] + pts[:2]
        p, q, r, t = pts
        assert abs(q.z - p.z) < 0.001 and abs(t.z - r.z) < 0.001 and t.z > p.z + 0.4, (o.name, pts)
        out.append((f.index, pts))
    return out


def vent(o, planes, b, black, edge):
    # Isolate the old full-span horizontal slats, avoiding the smaller soffit elements.
    me = o.data
    ids = [i for i, m in enumerate(me.materials) if clean(m.name) == "18 | 层间阴影"]
    assert len(ids) == 1
    idx = ids[0]
    start = max(j for j, _ in planes)
    groups = {}
    discard = set()
    fs = me.polygons
    j = 0
    while j + 5 < start:
        if fs[j].material_index != idx:
            j += 1
            continue
        six = [fs[t] for t in range(j, j + 6)]
        if not all(f.material_index == idx and len(f.vertices) == 4 for f in six):
            j += 1
            continue
        vs = {i for f in six for i in f.vertices}
        if len(vs) != 8:
            j += 1
            continue
        coords = [me.vertices[i].co.copy() for i in vs]
        c = sum(coords, V()) / 8
        zlo = min(p.z for p in coords)
        zhi = max(p.z for p in coords)
        lower = [p for p in coords if p.z < zlo + 0.001]
        if len(lower) == 4 and zhi - zlo < 0.14:
            a = lower[0]
            lens = sorted([(p - a).length for p in lower])
            if lens[2] > 5.0 and 0.18 < lens[1] < 0.266:
                u = norm(min((p - a for p in lower), key=lambda q: abs(q.length - lens[2])))

                def score(info, *, c=c, u=u):
                    p, q, _r, _t = info[1]
                    axis = norm(q - p)
                    inside = Z.cross(axis)
                    return (
                        abs((c - p).dot(inside) - 2.96)
                        + abs((c - (p + q) * 0.5).dot(axis)) * 0.2
                        + 100 * (1 - abs(axis.dot(u)))
                    )

                n = min(range(len(planes)), key=lambda h: score(planes[h]))
                groups.setdefault(n, []).append((c, lens[2], j))
        j += 6
    assert len(groups) == len(planes), (o.name, len(groups), len(planes))
    for n, rows in groups.items():
        rows.sort(key=lambda r: r[0].z)
        assert len(rows) in (5, 6), (o.name, n, len(rows))
        p, q, _, _ = planes[n][1]
        u = norm(q - p)
        d = Z.cross(u)
        c0, L, _ = rows[0]
        c1 = rows[-1][0]
        assert abs((c0 - p).dot(d) - 2.96) < 0.75 and (c1 - c0).xy.length < 0.01, (
            o.name,
            n,
            c0,
            c1,
            (c0 - p).dot(d),
        )
        for c, _, j in rows:
            discard.update(range(j, j + 6))
        # Inclined blades. The outer edge folds down. Leave room for the existing uprights.
        span = c1.z - c0.z + 0.165
        count = round(span / 0.188) + 1
        for z in line(c0.z - 0.0825, c1.z + 0.0825, count):
            c = V((c0.x, c0.y, z))
            v = d * 0.226 + Z * 0.091
            w = norm(u.cross(v))
            b.block(black, c, u * (L - 0.17), v, w * 0.035)
            b.block(edge, c - v * 0.48 - Z * 0.022, u * (L - 0.18), d * 0.026, Z * 0.063)
        stats["blades"] += count
    return discard


def panel(o, alias):
    lit = alias.startswith(("文", "东教"))
    planes = slopes(o, lit)
    assert len(planes) >= 4
    old = mat(o, "立缝泛水" if lit else "檐口 / 瓦楞")
    shade = finish("檐下深灰百叶", "263137", 0.45, 0.36)
    bead = finish("折边阳极铝", "495558", 0.42, 0.42)
    border = finish("檐口下沿阴缝", "464640", 0.53, 0.27)
    offwhite = finish("檐下米白滴边", "ede5d3", 0.44, 0.21)
    hip = finish("灰绿披水", "749373", 0.39, 0.42)
    valley = finish("内天沟铝槽", "385246", 0.5, 0.34)
    b = Solid()
    discard = set()
    if not lit:
        discard = vent(o, planes, b, shade, bead)
    first = planes[0][0]
    idx = list(o.data.materials).index(old)
    drop(o, lambda f: f.index in discard or (f.material_index == idx and f.index > first))
    seams = 0
    gaps = 0
    for j, (p, q, r, t) in planes:
        L = (q - p).length
        u = norm(q - p)
        d = Z.cross(u)
        left = (t - p).dot(u)
        right = (r - p).dot(u)
        run = (t - p) - left * u
        D = run.length
        v = norm(run)
        N = norm(u.cross(v))
        assert D > 2.0 and abs((r - t).dot(v)) < 0.002 and right > left
        # Both high and low edges set the domain. A re-entrant corner extends past the eave.
        start = min(0.0, left)
        stop = max(L, right)
        n = max(2, round((stop - start) / (0.385 if lit else 0.328)))
        for k in range(n):
            x = start + (stop - start) * (k + 0.5) / n
            a = 0.0
            z = 1.0
            if left > 0.001:
                z = min(z, x / left)
            elif left < -0.001:
                a = max(a, x / left)
            if right > L + 0.001:
                a = max(a, (x - L) / (right - L))
            elif right < L - 0.001:
                z = min(z, (L - x) / (L - right))
            assert -0.001 <= a < z <= 1.001
            lo, hi = a * D + (0.105 if a > 0.00001 else 0.038), z * D - (0.114 if z < 0.99999 else 0.107)
            if hi - lo < 0.055:
                continue
            if x < 0 or x > L:
                gaps += 1
            c = p + x * u + v * ((lo + hi) * 0.5)
            # Narrow folded joint with a wider weather lip.
            b.block(old, c + 0.016 * N, u * 0.025, v * (hi - lo), 0.047 * N)
            b.block(hip, c + 0.043 * N, u * 0.042, v * (hi - lo + 0.008), 0.012 * N)
            seams += 1
        # At each join exactly one slope contributes its mitre cover.
        inset = left < 0
        cdir = norm(t - p)
        w = 0.246 if inset else 0.206
        b.beam(
            valley if inset else hip,
            p + Z * 0.039 - cdir * 0.018,
            t + Z * 0.039 - cdir * 0.048,
            w,
            0.091,
        )
        for sg in (-1, 1):
            # symmetric roll on the edge of the cap
            side = norm(Z.cross(cdir))
            of = Z * 0.089 + side * (sg * (w * 0.5 - 0.017))
            b.beam(old, p + of, t + of - cdir * 0.052, 0.034, 0.051)
        lip = 0.111 if lit else 0.128
        low = -0.336 if lit else -0.36
        for material, h, dist, th, dep in [
            (border, -0.039, lip, 0.042, 0.058),
            (offwhite, -0.151, lip + 0.008, 0.171, 0.064),
            (border, low + 0.041, lip - 0.008, 0.035, 0.047),
        ]:
            b.block(material, (p + q) * 0.5 - d * dist + Z * h, u * (L + 0.03), d * dep, Z * th)
        # Repeated cover joints on the fascia, set back from both mitres.
        count = round(L / 3.4)
        for k in range(1, count):
            b.block(
                offwhite,
                p + u * (k * L / count) - d * (lip + 0.04) - Z * 0.156,
                u * 0.033,
                d * 0.018,
                Z * 0.197,
            )
    stats["reentrant"] += gaps
    stats["seams"] += seams
    b.finish(o, alias + " · 坡缝、斜脊与檐口")


def roofs(s):
    stats.update(seams=0, reentrant=0, blades=0)
    for o in sources(s, " /  屋面与机房$"):
        for key, alias in ROOFS.items():
            if (key + "  /  屋面与机房") in o.name:
                print("ROOF", o.name, flush=True)
                panel(o, alias)
                break

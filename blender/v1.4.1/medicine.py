"""Boji lecture hall and the lakeside glazed recess. No photographic textures."""

from math import atan2, pi, tau

from geometry import Solid, drop, finish, line, mat, one


def hall(s):
    o = one(s, "讲学厅 · 四瓣天窗.*屋面")
    me = o.data
    assert len(me.polygons) == 25213
    glass = mat(o, "天窗乳白釉面")
    grey = mat(o, "四瓣钢灰色")
    metal = mat(o, "钛灰钢环")
    rail = mat(o, "十字玻璃脊")
    steel = mat(o, "拉丝银铝")
    edge = finish("圆厅深灰折边", "22292e", 0.434, 0.447)

    # Reuse the original polar samples, including the original rotation of the cross.
    def first(j):
        f = me.polygons[j]
        return me.vertices[f.vertices[0]].co.copy()

    outer = []
    inner = []
    j = 23205
    for k in range(352):
        assert me.polygons[j + 1].material_index == 4 and me.polygons[j + 2].material_index == 2
        outer.append(first(j))
        inner.append(first(j + 1))
        j += 4 + (6 if k % 4 == 0 else 0)
    assert j == 25141 and max(p.length for p in outer) < 20.0
    angle = atan2(outer[0].y, outer[0].x)
    assert abs(outer[0].xy.length - 12.1) < 0.001
    drop(o, lambda f: f.index >= 22851)
    b = Solid()
    # A continuous folded section closes both open lips of the old separate surface strips.
    n = len(outer)
    verts = []
    faces = []
    ids = []
    # Outer wall -> overhang -> top -> inner return -> underside.
    profile = [
        (0, 15.353),
        (0, 17.357),
        (-0.026, 17.357),
        (-0.026, 17.439),
        (0.064, 17.477),
        (0.939, 17.477),
        (1.021, 17.441),
        (1.021, 17.356),
        (1.0, 17.356),
        (1.0, 15.353),
    ]
    for a, z in profile:
        for p, q in zip(outer, inner):
            v = p + (q - p) * a
            verts.append((v.x, v.y, z))
    for h, m in enumerate((metal, edge, edge, grey, grey, grey, edge, edge, edge, metal)):
        t = (h + 1) % len(profile)
        for k in range(n):
            u = (k + 1) % n
            faces.append((h * n + k, h * n + u, t * n + u, t * n + k))
            ids.append(b.mats.setdefault(m, len(b.mats)))
    b.v = verts
    b.f = faces
    b.ids = ids
    b.units = 1
    # The white glazing and four equal arms sit in one plane.
    b.loft(glass, [(v.x, v.y, 15.358) for v in inner], [(v.x, v.y, 15.628) for v in inner])
    for k in range(0, n, 4):
        p, q = outer[k], inner[k]
        P = p.lerp(q, 0.057)
        Q = p.lerp(q, 0.948)
        P.z = Q.z = 17.481
        b.beam(steel, P, Q, 0.027, 0.024)

    def cross(m, w, d, z, h):
        outline = [
            (d, w),
            (w, w),
            (w, d),
            (-w, d),
            (-w, w),
            (-d, w),
            (-d, -w),
            (-w, -w),
            (-w, -d),
            (w, -d),
            (w, -w),
            (d, -w),
        ]
        b.loft(m, [(x, y, z) for x, y in outline], [(x, y, z + h) for x, y in outline])

    with b.at(a=angle):
        cross(edge, 0.245, 9.639, 15.617, 0.197)
        cross(rail, 0.155, 9.635, 15.804, 0.085)
        for t in range(4):
            with b.at(a=t * pi / 2):
                b.box(steel, 12.678, 0, 15.433, 1.19, 0.112, 0.134)
                b.box(edge, 15.604, 0, 15.563, 0.545, 0.659, 0.209)
                b.box(grey, 15.61, 0, 15.683, 0.563, 0.747, 0.056)
    # A dark raised curb around the opal annulus and a thin silver lining at the eave.
    b.ring(edge, 15.801, 15.928, 15.47, 0.405, 256)
    b.ring(metal, 15.768, 16.134, 15.862, 0.094, 256)
    b.ring(steel, 16.086, 16.144, 15.927, 0.043, 256)
    b.ring(edge, 13.849, 14.004, 15.423, 0.488, 256)
    b.ring(metal, 13.818, 14.024, 15.906, 0.077, 256)
    for k in range(56):
        with b.at(a=k * tau / 56):
            b.box(steel, 14.887, 0, 15.467, 1.808, 0.023, 0.025)
    b.finish(o, "博济广场 · 四瓣窗、十字脊及泛水")


def waterside(s):
    o = one(s, "临水廊檐 .*屋面")
    assert len(o.data.vertices) == 632
    b = Solid()
    steel = mat(o, "拉丝银铝")
    edge = mat(o, "深灰铝合金")
    seam = finish("临湖廊缝", "948f85", 0.72, 0.15)
    trim = finish("临水顶窗封边", "647b79", 0.37, 0.44)
    with b.at(752.0425, -6.519, 10.526):
        for sig in (-1, 1):
            b.box(edge, 0, 3.17 * sig, 0.129, 23.447, 0.103, 0.281)
            b.box(edge, sig * 11.52, 0, 0.129, 0.092, 6.433, 0.279)
            b.box(trim, 0, sig * 3.027, 0.338, 23.228, 0.223, 0.049)
            b.box(trim, sig * 11.381, 0, 0.353, 0.223, 6.332, 0.063)
            for x in line(-11.031, 11.031, 10):
                b.box(steel, x, sig * 3.437, 0.069, 0.145, 0.464, 0.148)
                b.box(steel, x, sig * 3.29, 0.171, 0.103, 0.164, 0.284)
        for x in line(-11.3815, 11.3815, 29)[1::2]:
            b.box(trim, x, 0, 0.213, 0.039, 6.118, 0.062)
        for y in line(-3.044, 3.044, 9)[1::2]:
            b.box(trim, 0, y, 0.238, 22.874, 0.036, 0.053)
        for x in line(-19.789, 19.214, 24):
            if abs(x) < 11.72:
                b.box(seam, x, 5.617, 0.003, 0.022, 4.801, 0.01)
                b.box(seam, x, -5.23, 0.003, 0.022, 4.022, 0.01)
            else:
                b.box(seam, x, 0.391, 0.003, 0.022, 15.31, 0.01)
    b.finish(o, "医一 · 临湖门厅天窗分格与压脚")

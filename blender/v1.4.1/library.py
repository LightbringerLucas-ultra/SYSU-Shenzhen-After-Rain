"""Library lantern, glazed hip caps and lightning strip (BV1mXNt6uE7R 22/107, BV1FV4y1m7ZZ 90)."""

from math import cos, pi, sin, sqrt, tau

from geometry import Solid, drop, finish, line, norm, one, rot
from mathutils import Vector as V


def library(s):
    o = one(s, "^攒尖、避雷带与采光天窗$")
    trim = one(s, "六面天窗的银灰盖条")
    navy, _blue, steel, glass, gold = list(o.data.materials)
    assert len(o.data.polygons) == 33390 and "鎏金" in gold.name and "裙房" in glass.name
    # Keep the six glazed planes and the hexagonal seat. Retire both previous grids.
    drop(o, lambda f: f.index >= 31322)
    foil = finish("顶冠青黑包边", "1f2b43", 0.28, 0.51)
    seam = finish("脊瓦底口", "1b304f", 0.43, 0.28)
    glaze = finish("脊瓦迎光面", "254271", 0.32, 0.28)
    bronze = finish("宝珠座阴线", "93602a", 0.36, 0.63)
    rib = finish("采光顶压板", "34455c", 0.26, 0.5)
    b = Solid()
    # Hexagon corner rails shared by adjacent faces. Single horizontal break.
    for k in range(6):
        with b.at(a=k * pi / 3):

            def p(t, f, shift=0):
                r = 10.76 * (1 - t) + 3 * t
                return (
                    V((0.5 * r * f, -sqrt(0.75) * r, 86.99 + 6.03 * t))
                    + V((0, -6.03, 7.76 * sqrt(0.75))).normalized() * shift
                )

            st = 0.395
            for f, w, t0, t1 in [
                (0.0, 0.176, 0.0, 1.0),
                (-0.643, 0.13, 0.0, st),
                (0.643, 0.13, 0.0, st),
            ]:
                b.beam(
                    foil, p(t0, f, 0.049), p(t1, f, 0.049), w, 0.185, V((0, -6.03, 7.76 * sqrt(0.75)))
                )
                b.beam(
                    rib,
                    p(t0, f, 0.146),
                    p(t1, f, 0.146),
                    w * 0.51,
                    0.029,
                    V((0, -6.03, 7.76 * sqrt(0.75))),
                )
            for f in (-1, 1):
                b.beam(
                    foil,
                    p(0.002, 0.716 * f, 0.124),
                    p(0.999, 0.966 * f, 0.124),
                    0.234,
                    0.283,
                    V((0, -6.03, 7.76 * sqrt(0.75))),
                )
            b.beam(
                foil,
                p(st, -1.0, 0.106),
                p(st, 1.0, 0.106),
                0.224,
                0.26,
                V((0, -6.03, 7.76 * sqrt(0.75))),
            )
            b.beam(
                rib,
                p(st, -0.97, 0.244),
                p(st, 0.97, 0.244),
                0.113,
                0.034,
                V((0, -6.03, 7.76 * sqrt(0.75))),
            )

            def hexedge(r, z):
                return V((r * 0.5, -r * sqrt(0.75), z))

            b.beam(foil, hexedge(10.97, 86.906), hexedge(3.024, 93.07), 0.368, 0.33)
            b.beam(rib, hexedge(11.136, 86.934), hexedge(3.116, 93.135), 0.224, 0.104)
            # Flared dark lower ring with a narrow bead. Neighbouring mitres meet on radial planes.
            for r1, r2, h0, h1, m in [
                (10.95, 11.11, 86.401, 86.69, foil),
                (11.11, 11.31, 86.69, 87.053, navy),
                (11.31, 11.364, 87.053, 87.12, foil),
            ]:

                def end(f, *, r1=r1, r2=r2, h0=h0, h1=h1):
                    return [
                        V((f * r / 2, -r * sqrt(0.75), z))
                        for r, z in [(r1 - 0.405, h0), (r1, h0), (r2, h1), (r2 - 0.405, h1)]
                    ]

                b.loft(m, end(-1), end(1))
    b.finish(trim, "图书馆 · 六面斜窗与挑边", True)
    # Gilded sill, turned neck and spherical finial. The previous sphere was vertically stretched.
    b = Solid()

    def lathe(m, prof, n):
        pts = [(r * cos(j * tau / n), r * sin(j * tau / n), z) for z, r in prof for j in range(n)]
        b.emit(
            m,
            pts,
            [tuple(reversed(range(n)))]
            + [
                (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                for i in range(len(prof) - 1)
                for j in range(n)
            ]
            + [tuple(range(len(pts) - n, len(pts)))],
        )

    lathe(
        gold,
        [
            (92.986, 3.206),
            (93.176, 3.206),
            (93.239, 2.84),
            (93.398, 2.84),
            (93.451, 2.533),
            (93.651, 2.533),
            (93.73, 2.196),
            (93.895, 2.196),
            (93.965, 1.922),
        ],
        6,
    )
    lathe(bronze, [(93.963, 1.362), (94.039, 1.362), (94.047, 1.26)], 24)
    lathe(
        gold,
        [
            (94.038, 1.269),
            (94.164, 1.269),
            (94.211, 0.723),
            (94.356, 0.513),
            (95.256, 0.467),
            (95.322, 0.598),
            (95.427, 0.598),
            (95.473, 0.407),
            (95.665, 0.378),
        ],
        48,
    )
    lathe(bronze, [(95.018, 0.481), (95.102, 0.498), (95.162, 0.487)], 48)
    r = 1.063
    lathe(
        gold, [(96.489 + r * sin(t), r * cos(t)) for t in line(-pi / 2 + 0.022, pi / 2 - 0.022, 36)], 64
    )
    b.cyl(gold, (0, 0, 97.541), (0, 0, 97.642), 0.042, 12, 0.02)
    b.finish(o, "图书馆 · 宝珠与层叠基座")
    # Chamfers taper towards the cap. Lay short overlapping courses on the actual sloping planes.
    b = Solid()
    w0 = 29.7 / sqrt(3) - 1.45
    w1 = 9.5 / sqrt(3)
    A = V((w0, -29.7, 66.33))
    B = rot((-w0, -29.7, 66.33), pi / 3)
    C = V((w1, -9.5, 86.60))
    normal = norm((B - A).cross(C - A))
    assert normal.z > 0
    for k in range(6):
        with b.at(a=k * pi / 3):

            def ends(t):
                l = A.lerp(C, t)
                r = B.lerp(C, t)
                u = norm(B - A)
                return l - u * 0.047, r + u * 0.047

            n = 72
            for j in range(n):
                a = j / n
                z = (j + 1) / n
                P, Q = ends(a)
                R, S = ends(z)
                # The bottom lap stands higher than the upper tail, leaving the horizontal shadow line.
                b.loft(
                    glaze,
                    [P - normal * 0.008, Q - normal * 0.008, Q + normal * 0.086, P + normal * 0.086],
                    [R - normal * 0.008, S - normal * 0.008, S + normal * 0.039, R + normal * 0.039],
                )
                b.beam(seam, P + 0.089 * normal, Q + 0.089 * normal, 0.025, 0.016, normal)
            # Thin transverse lightning conductor visible around the roof, on stand-offs.
            t = 0.366
            y = -29.7 + 20.2 * t
            z = 66.33 + 20.27 * t
            w = w0 + (w1 - w0) * t
            b.cyl(steel, (-w, y, z + 0.299), (w, y, z + 0.299), 0.021, 8)
            b.cyl(steel, (w, y, z + 0.299), rot((-w, y, z + 0.299), pi / 3), 0.021, 8)
            for x in line(-w + 0.42, w - 0.42, 18):
                b.cyl(steel, (x, y, z + 0.041), (x, y, z + 0.301), 0.018, 7)
                b.box(foil, x, y, z + 0.196, 0.124, 0.092, 0.061)
    b.finish(o, "图书馆 · 六道斜脊与横向避雷带")

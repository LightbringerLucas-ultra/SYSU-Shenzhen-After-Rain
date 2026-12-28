"""Close-grained drifts rolled over ceramic eaves."""

import random
from math import cos, pi, sin, sqrt, tau

from mathutils import Vector as V
from wintergeo import Geo, X, Z, bulb, lamp, polar


def rim(g, rng):
    from mathutils.noise import noise as perlin

    U = rng.uniform
    for j in range(-2, 3):
        off = j * 0.31

        def top(u):
            return max(0.356, 0.351 + sqrt(max(0.0, 0.1008**2 - (u * 0.971) ** 2)))

        # sweep a continuous snow roll; the underside hangs on the ceramic
        highres = abs(j) < 2
        N = 225 if highres else 69
        radial = 58 if highres else 22
        B = None
        for k in range(N + 1):
            u = k / N
            dx = (u - 0.5) * 0.31
            x = off + dx
            z0 = top(dx)
            amount = (
                0.018
                + 0.003 * sin(49 * x + 0.817)
                + 0.0019 * sin(93 * x)
                + 0.0011 * sin(231 * x - 1.141)
            )
            row = []
            for l in range(radial):
                a = tau * l / radial
                rr = 0.089 + sin(85 * x + sin(a)) * 0.0037 + sin(x * 194 + a * 3) * 0.0015
                y = -30.022 + rr * cos(a)
                offz = amount * (0.29 + sin(a)) + 0.017 * (1 + cos(a)) * 0.5 - 0.0025
                z = z0 + offz
                normal = V((0.0, cos(a), sin(a)))
                coord = V((x, y, z))
                n = (
                    0.0021 * perlin(coord * 91)
                    + 0.0014 * perlin(coord * 243)
                    + 0.00079 * perlin(coord * 620)
                )
                row.append(V((x, y, z + 66)) + normal * n)
            A = g.add(row)
            if k:
                g.bridge("snow", B, A, True)
            else:
                g.f("snow", reversed(A))
            B = A
        g.f("snow", B)
        if highres:
            for k in range(176):
                u = U(-0.148, 0.148)
                x = u + off
                z = 66 + top(u) + 0.006 + 0.0033 * sin(71 * x)
                y = -30.109 + 0.001 * sin(84 * x)
                r = U(0.00035, 0.00111)
                g.ball("snow", (x, y, z + U(-0.004, 0.005)), r, 5, r * 0.92)
        for side in [-1, 1]:
            for k in range(5):
                x = off + side * U(0.099, 0.149)
                q = V((x, -30.0995 + U(-0.004, 0.004), 66 + top(x - off) + 0.009))
                r = U(0.0017, 0.0057)
                dz = U(0.013, 0.053) * (0.873 if k == 1 else 0.594)
                g.tube(
                    "ice",
                    [q + Z * 0.009, q, q - Z * (0.31 * dz), q + X * 0.0005 - Z * dz],
                    [r * 0.681, r, r * 0.639, 0.0004],
                    11,
                )
                g.ball("ice", q + X * 0.0005 - Z * dz, 0.00069, 7, 0.0011)
    # practical festoon below the drip edge
    strand = []
    for j in range(-6, 7):
        v = V((j * 0.075 + 0.026, -29.921, 66.109 + 0.046 * cos((j + 0.21) * 0.52)))
        strand.append(v)
        g.rod("brass", v, v - Z * 0.011, 0.0041, 6)
        g.ball("light" if j % 3 else "pearl", v - Z * 0.016, 0.0068, 10, 0.009)
    g.tube("wire", strand, 0.00144, 6)


def crown(S):
    S.collection("❼  退台 · 玻璃穹顶与檐灯")
    C = S.c
    g = Geo()
    rng = random.Random(3512)
    for z, ad, offset, w, rise in [
        (40.54, 40.0, 0, 24.65, 6.26),
        (49.18, 34.56, pi / 6, 16.95, 6.28),
        (57.33, 29.62, 0, 12.0, 6.0),
    ]:
        for j in range(6):
            a = offset + j * tau / 6
            D = polar(a)
            F = polar(a - pi / 2)
            center = F * (ad + 0.355) + Z * z
            # The trim itself follows the original circular segment
            R = (w * w * 0.25 + rise * rise) / (2 * rise)
            pts = []
            n = round(w / 0.448)
            for k in range(n + 1):
                dx = w * (k / n - 0.5)
                t = R**2 - dx**2
                v = center + D * dx + Z * (sqrt(max(0, t)) + rise - R + 0.19)
                pts.append(v)
                if k % 5 == 0 or k == n:
                    g.rod("brass", v - F * 0.15, v, 0.017, 7)
                g.ball("light" if k % 4 else "pearl", v, 0.068, 5)
            g.tube("brass", pts, 0.039, 5)
            for u in (-0.392, 0.392):
                v = center + D * (w * u) + F * 0.683 + Z * 0.176
                lamp(
                    C, v, 105.0, 1.05, v + Z * 3.5 - F * 1.682, (1, 0.398, 0.118), "弓形窗 · 洗亮", 1.96
                )
    for j in range(6):
        a = j * tau / 6
        D = polar(a)
        F = polar(a - pi / 2)
        for side in (-1, 1):
            v = F * 45.14 + D * (13.753 * side)
            pos = [v + Z * (13.4 + 22.67 * k / 48.0) for k in range(49)]
            g.tube("wire", pos, 0.031, 5)
            for k, p in enumerate(pos):
                g.ball(bulb(rng), p, 0.069 if k % 5 else 0.099, 5)
            lamp(
                C,
                v + Z * 12.325 + F * 1.771,
                309,
                1.96,
                v + Z * 19,
                (1, 0.415, 0.168),
                "幕墙 · 竖线灯",
                1.23,
            )
    g.finish(C, S.p, "半月窗 · 檐下串灯")

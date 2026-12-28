"""Procedural conifers and physical Christmas lights for the campus."""

from math import cos, pi, sin, tau

from mathutils import Vector as V
from wintergeo import Geo, X, Z, bulb, lamp, polar


def frond(g, p, direction, w, roll, rng, sharp=1.0):
    # radial sprays made of bent, crossed ribbons and needle fans
    U = rng.uniform
    p = V(p)
    direction = V(direction)
    span = direction.length
    tangent = direction.normalized()
    A = tangent.cross(Z if abs(tangent.z) < 0.98 else X).normalized()
    side = A * cos(roll) + tangent.cross(A) * sin(roll)
    up = tangent.cross(side)
    height = up * w * 0.5
    N = max(5, int((5 + span * 17) * sharp))
    m = rng.choice(("pine", "pine", "fir", "point", "fir"))
    pts = [p + direction * (j / N) + height * ((j / N) ** 3) for j in range(N + 1)]
    left = None
    for j, q in enumerate(pts):
        u = j / N
        frac = (0.33 + 0.86 * sin(pi * (u * 0.79 + 0.11))) * (1.0 - 0.72 * u * u)
        sv = side * (w * frac * 0.51)
        pair = g.add((q - sv + up * w * 0.053, q + sv - up * w * 0.042, q + up * frac * w * 0.423))
        if j:
            g.f(m, (left[0], pair[0], pair[2], left[2]), True)
            g.f(m, (left[2], pair[2], pair[1], left[1]), True)
        left = pair
        if j == N:
            break
        for sign in [-1, 1]:
            r = q + sv * sign * 0.22
            direction2 = (
                side * sign * (w * frac * U(0.61, 1.17))
                + up * (w * U(-0.38, 0.41))
                + tangent * w * U(0.45, 1.23)
            )
            l = r + direction2
            g.f(
                rng.choice(("pine", "fir", "point", m, m)),
                g.add((r, l, q + sv * sign * 0.56 + tangent * w * 0.42 + up * w * 0.236)),
                True,
            )


def puff(g, p, q, r, h, rng, m="snow", steps=8, res=7):
    # melted, unequal snow lobes built up on the crown of the bough
    v = V(q) - V(p)
    a = v.cross(Z if abs(v.normalized().z) < 0.95 else X).normalized()
    phi = rng.random() * tau
    prev = None
    for j in range(steps + 1):
        u = j / steps
        size = (0.067 + 0.933 * sin(u * pi) ** 0.476) * rng.uniform(0.8, 1.16)
        center = V(p) + v * u + a * r * 0.16 * sin(phi + u * 7) + Z * (h * 0.19 * sin(u * 6 + phi))
        ring = []
        for k in range(res):
            ang = tau * k / res
            ring.append(
                center
                + size
                * (
                    a * (r * cos(ang) * rng.uniform(0.77, 1.16))
                    + Z * (h * (0.53 + sin(ang)) * rng.uniform(0.73, 1.13))
                )
            )
        row = g.add(ring)
        if j:
            g.bridge(m, row, prev)
        else:
            g.f(m, row)
        prev = row
    g.f(m, reversed(row))


def spray(g, p, d, w, rng, frost=True, detail=1.0):
    n = int(6 * detail)
    U = rng.uniform
    side = Z.cross(d).normalized()
    for j in range(n):
        u = j / n
        for sign in [-1, 1]:
            b = (
                side * sign * w * U(0.85, 1.37) * (1 - u * 0.52)
                + Z * w * U(-0.25, 0.57)
                + d * U(0.19, 0.38)
            )
            frond(g, p + d * u, b, w * U(0.24, 0.45), U(-1, 1), rng, detail)
    frond(g, p + d * 0.55, d * 0.54 + Z * w * 0.53, w * 0.436, 0.32, rng, detail)
    if frost and rng.random() > 0.245:
        puff(
            g,
            p + d * U(0.03, 0.24) + Z * w * 0.17,
            p + d * U(0.76, 1.03) + Z * w * 0.32,
            U(0.38, 0.77) * w,
            w * 0.264,
            rng,
            steps=6 if detail > 0.72 else 4,
        )
        if rng.random() < 0.41:
            puff(
                g,
                p + d * 0.31 + Z * w * 0.147,
                p + d * 0.59 + side * w * 0.949 + Z * w * 0.27,
                w * 0.297,
                w * 0.219,
                rng,
                steps=4,
                res=5,
            )


def tree(pal, coll, rng, detail=1.0, snow=True, star=True, ornaments=True):
    U = rng.uniform
    g = Geo()
    l = Geo()
    ball = Geo()
    g.rod("wood", (0, 0, 0), (0, 0, 5.9), 0.129, 11, 0.024)
    g.rod("brass", (0, 0, 0.11), (0, 0, 0.34), 0.398, 18, 0.35)

    # 6 metres to the leader, 3 m at the skirt
    def radius(t):
        return 1.465 * (1 - t) ** 0.806 + 0.053

    tiers = int(9 + 6 * detail)
    angle = U(0, tau)
    for j in range(tiers):
        t = j / tiers
        H = 0.764 + 5.05 * t
        count = round(7 + (5.8 - t * 6) * detail)
        angle += 2.4 + U(-0.27, 0.31)
        for k in range(count):
            a = angle + tau * (k + U(-0.227, 0.227)) / count
            A = polar(a)
            B = polar(a + pi * 0.5)
            start = Z * (H + U(-0.13, 0.09))
            r = radius(t) * U(0.864, 1.08)
            dy = r * U(-0.14, 0.14)
            dz = U(0.21, 0.397) * t - U(0.129, 0.34) * (1 - t)

            def branch(u):
                return (
                    start
                    + A * (r * u)
                    + B * (u * u * dy)
                    + Z * (dz * u + 0.148 * u**3 - 0.125 * sin(u * pi))
                )

            g.tube(
                "wood", [branch(j * 0.25) for j in range(5)], [0.046, 0.034, 0.018, 0.011, 0.0048], 5
            )
            w = U(0.117, 0.208) * (0.7 + 0.49 * (1.0 - t))
            m = int(3 + detail * 2.1)
            for b in range(m):
                u = 0.14 + 0.738 * b / m
                P = branch(u)
                Q = branch(u + 0.27)
                if b % 2 == 0:
                    spray(g, P, Q - P + Z * U(0.017, 0.18), w * 1.214, rng, snow, detail)
                for e in [-1, 1]:
                    frond(
                        g,
                        P,
                        Q - P + e * B * (w * U(0.96, 1.85)) + Z * U(-0.13, 0.16),
                        w * 0.583,
                        U(-1.0, 1.0),
                        rng,
                        detail,
                    )
                if b and snow and U(0, 1) < 0.366:
                    puff(g, P + Z * 0.04, Q + Z * 0.105, w * 0.81, w * 0.32, rng, steps=4, res=5)
            P = branch(0.74)
            spray(g, P, branch(1.099) - P + Z * 0.092, w, rng, snow, detail)
            if ornaments and j < tiers - 1 and U(0, 1) < 0.66:
                anchor = branch(U(0.863, 1.06))
                rad = U(0.047, 0.106) * (0.98 - 0.21 * t)
                base = anchor - Z * (rad + U(0.061, 0.19))
                col = rng.choice(("gold", "red", "red", "silk"))
                ball.rod("brass", anchor, base + Z * rad, 0.006, 4)
                ball.rod("brass", base + Z * (rad * 0.94), base + Z * (rad * 1.2), rad * 0.182, 5)
                ball.ball(col, base, rad, 10 if detail > 0.72 else 7)
    for k in range(16):
        p = Z * (5.43 + k * 0.029)
        frond(g, p, polar(k * 2.41) * U(0.066, 0.235) + Z * U(0.182, 0.304), 0.057, U(-1, 1), rng)
    if ornaments:
        a0 = U(0, tau)
        many = round(393 * detail + 177)
        path = []
        for j in range(many):
            u = j / (many - 1)
            e = 1 - (1 - u) ** 0.684
            a = a0 + e * tau * 8.63
            d = radius(e) * (0.965 + 0.058 * sin(a * 3.0 - 0.86) + U(-0.017, 0.021)) + 0.113
            P = polar(a) * d + Z * (0.61 + 5.32 * e + 0.118 * sin(3 * a + 0.266) + U(-0.032, 0.032))
            path.append(P)
            l.ball(bulb(rng), P, U(0.014, 0.029), 6 if detail > 0.69 else 4)
            if j % 4 == 0:
                q = P - polar(a) * U(0.173, 0.332) + Z * U(-0.216, 0.215)
                l.ball(bulb(rng), q, 0.032, 4)
        l.tube("wire", path, 0.0076, 4)
    if star:
        ball.rod("brass", (0, 0, 5.75), (0, 0, 6.24), 0.018, 6)
        ball.star((0, 0, 6.224), 0.372)
    return [
        m
        for m in [
            g.finish(coll, pal, "冷杉 · 枝条与挂雪"),
            ball.finish(coll, pal, "树饰 · 玻璃彩球与金星"),
            l.finish(coll, pal, "流萤 · 旋绕的灯串"),
        ]
        if m
    ]


def gifts(g, loc, f, angle, rng):
    U = rng.uniform
    # An insulated timber skirt keeps the wrapped parcels clear of wet snow.
    g.rod("wood", loc - Z * 0.007, loc + Z * (0.079 * f), 1.376 * f, 48, 1.376 * f)
    g.rod("brass", loc + Z * (0.061 * f), loc + Z * (0.089 * f), 1.385 * f, 48)
    g.rod("cedar", loc + Z * (0.084 * f), loc + Z * (0.102 * f), 1.377 * f, 48)
    for j in range(10):
        a = angle + j * tau / 10 + U(-0.026, 0.026)
        p = loc + Z * 0.102 * f + polar(a) * U(1.002, 1.073) * f
        ht = U(0.18, 0.414) * f
        w, d = U(0.302, 0.421) * f, U(0.238, 0.391) * f
        axis = a + U(-0.24, 0.24)
        col = rng.choice(("wrap", "wrap", "paper", "cedar"))
        ribbon = "silk" if col != "paper" else "wrap"
        g.box(col, p + Z * ht * 0.5, w, d, ht, axis)
        g.box(col, p + Z * ht, w + 0.02 * f, d + 0.02 * f, 0.076 * f, axis)
        g.box(ribbon, p + Z * (0.5 * ht + 0.02 * f), w + 0.023 * f, 0.059 * f, ht + 0.04 * f, axis)
        g.box(ribbon, p + Z * (0.5 * ht + 0.02 * f), 0.071 * f, d + 0.023 * f, ht + 0.04 * f, axis)
        for sign in (-1, 1):
            q = [
                p
                + Z * (ht + 0.041 * f)
                + polar(axis) * sign * f * 0.136 * sin(k * pi / 9)
                + Z * f * (0.079 * sin(2 * pi * k / 9) * sin(k * pi / 9) + 0.086 * sin(k * pi / 9))
                for k in range(10)
            ]
            g.tube(ribbon, q, 0.014 * f, 5)


def place(objects, loc, h, angle, coll, duplicate=False):
    for src in objects:
        if duplicate:
            ob = src.copy()
            coll.objects.link(ob)
        else:
            ob = src
        ob.location = loc
        ob.rotation_euler.z = angle
        ob.scale = (h / 6,) * 3


def treeglow(C, p, h, angle, mode=1):
    p = V(p)
    for j in range(4 if mode > 0 else 2):
        t = (0.19, 0.61, 0.248, 0.884)[j]
        loc = (
            p
            + polar(angle - pi / 2 + (-0.69, 0.65, 1.27, -0.37)[j]) * (h * 0.316 * (1 - t) + h * 0.018)
            + Z * (t * h)
        )
        lamp(C, loc, h * h * (1.04 if j < 3 else 0.38), h * 0.078, name="树灯 · 漫射")
    lamp(
        C,
        p + Z * (h * 0.46) + polar(angle - pi * 0.5) * h * 0.4,
        h * h * 1.72,
        h * 0.38,
        p + Z * h * 0.51,
        (1, 0.52, 0.191),
        "常绿枝 · 洗亮",
    )


def swag(g, rng, p, q, drop, spacing=0.196, size=0.035, fir=0.0, drip=False, frost=True):
    p = V(p)
    q = V(q)
    ab = q - p
    U = rng.uniform
    n = max(4, round(ab.length / spacing))
    a = ab.normalized()
    b = a.cross(Z if abs(a.z) < 0.941 else X).normalized()

    def pos(u):
        return p + ab * u - Z * (drop * 4 * u * (1 - u))

    path = [pos(k / n) for k in range(n + 1)]
    g.tube("wire" if not fir else "pine", path, max(size * 0.233, 0.414 * fir), 6)
    for k, where in enumerate(path[:-1]):
        scale = U(0.8, 1.28)
        g.ball(
            bulb(rng),
            where - Z * (size * 0.9 + fir * 0.762) + b * fir * U(-0.88, 0.88),
            size * scale,
            6,
            size * scale * 1.27,
        )
        if drip and 0 < k < n - 1 and (k % 2 == 0 or k % 3 == 0):
            l = U(0.13, 0.79) * drip * min(1.0, k / 2.0, (n - k) / 2.0)
            tip = where - Z * l
            g.rod("wire", where, tip, size * 0.156, 4)
            for j in range(1, max(2, round(l / spacing) + 1)):
                g.ball(bulb(rng), where - Z * (l * j / max(1, round(l / spacing))), size * 0.737, 4)
    if fir:
        for j in range(round(ab.length / fir * 3.41)):
            u = rng.random()
            ang = U(0, tau)
            where = pos(u)
            vec = (b * cos(ang) + Z * sin(ang)) * U(0.522, 1.32) + a * U(0.34, 1.69)
            end = where + vec * fir - a * max(0.0, vec.dot(a) * fir - ab.length * (1.0 - u))
            pp = (b * -sin(ang) + Z * cos(ang)) * fir * 0.56
            g.f(rng.choice(("pine", "fir", "point")), g.add([where - pp, end, where + pp]), True)
            if frost and sin(ang) > 0.576 and rng.random() < 0.46:
                g.ball("snow", end, fir * 0.415, 5, fir * 0.264)
            if j % 13 == 0:
                g.ball(
                    rng.choice(("red", "gold", "red")),
                    where + vec * (fir * 0.83) - Z * fir * 0.377,
                    fir * 0.584,
                    7,
                )


def lantern(g, p, r, angle=0):
    p = V(p)
    g.box("brass", p + Z * r * 0.26, r * 2.13, r * 2.13, r * 0.499, angle)
    g.box("wire", p + Z * r * 0.61, r * 1.96, r * 1.96, r * 0.22, angle)
    g.box("honey", p + Z * r * 1.786, r * 1.581, r * 1.581, 2.14 * r, angle)
    for k in range(4):
        a = p + polar(angle + pi * 0.25 + k * pi * 0.5) * r * 1.194
        g.rod("wire", a + Z * r * 0.7, a + Z * r * 3.1, r * 0.119, 5)
    g.box("wire", p + Z * r * 2.905, r * 2.19, r * 2.19, r * 0.204, angle)
    g.rod("brass", p + Z * r * 3, p + Z * r * 3.699, r * 1.573, 4, r * 0.414)
    g.ball("gold", p + Z * r * 3.7, r * 0.21, 6)


def wreath(g, p, r, angle, rng):
    p = V(p)
    D = polar(angle)
    N = polar(angle - pi / 2)
    points = [p + (Z * cos(j * tau / 12) + D * sin(j * tau / 12)) * r for j in range(13)]
    for a, b in zip(points, points[1:]):
        swag(g, rng, a, b, 0, r * 0.19, r * 0.041, r * 0.207, False, False)
    for sign in [-1, 1]:
        h = p - Z * 0.79 * r + N * 0.16 * r
        q = [
            h
            + D * sign * r * 0.39 * sin(k * pi / 10)
            + Z * r * 0.14 * sin(k * pi / 10) * sin(2 * pi * k / 10)
            + N * r * 0.09 * sin(k * pi / 10)
            for k in range(11)
        ]
        g.tube("wrap", q, 0.086 * r, 7)
        g.tube(
            "wrap",
            [h, h + (D * 0.12 * sign - Z * 0.29) * r, h + (D * 0.34 * sign - Z * 0.57) * r],
            0.064 * r,
            7,
        )
    g.ball("gold", h, r * 0.128, 8)

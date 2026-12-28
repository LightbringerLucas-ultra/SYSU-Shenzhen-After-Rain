"""Art direction by site. Author new collections only. Preserve camera data and timing."""

import random
from math import cos, pi, radians, sin, tau

import bpy
from fir import gifts, lantern, place, puff, spray, swag, tree, treeglow, wreath
from mathutils import Vector as V
from wintergeo import Geo, X, Y, Z, lamp, palette, polar


def ax(x, d, z):
    return V(((x - 10.75) * 0.5 + d * 0.8660254, -108 + (x - 10.75) * 0.8660254 - d * 0.5, z))


def sign(x, y, z):
    return ax(3, 245, -23.17) + x * polar(radians(43)) + y * polar(radians(133)) + Z * z


def arc(r, deg, z):
    return V((r * sin(radians(deg)), -108 + r * cos(radians(deg)), z))


def flightdata():
    return [(36.5 + i * 17.85, 20, 0.162, 23.5) for i in range(5)] + [
        (153 + i * 13.7, 14, 0.173, 26.9) for i in range(3)
    ]


def height(d):
    return -sum(min(n, max(0, (d - first) / 0.419)) * h for first, n, h, w in flightdata())


class Setting:
    def __init__(self, s, i):
        self.sc = s
        self.index = i
        self.root = bpy.data.collections.new("❄  雪中相山 · 圣诞季")
        s.collection.children.link(self.root)
        self.p = palette()
        self.instances = {}

    def collection(self, name):
        self.c = bpy.data.collections.new(name)
        self.root.children.link(self.c)

    def fir(
        self, p, h, angle=0, detail=0.652, seed=5, snow=True, star=True, deco=True, glow=1, gift=True
    ):
        p = V(p)
        key = (seed, detail, snow, star, deco)
        duplicate = key in self.instances
        if not duplicate:
            self.instances[key] = tree(
                self.p, self.c, random.Random(657 + seed), detail, snow, star, deco
            )
        place(self.instances[key], p, h, angle, self.c, duplicate)
        if glow >= 0 and deco:
            treeglow(self.c, p, h, angle, glow)
        if gift and deco:
            presents = Geo()
            gifts(presents, p, h / 6, angle, random.Random(498 + seed + int(h * 16)))
            presents.finish(self.c, self.p, "圣诞礼物 · 包装及缎带", 0.0037)


def drift(g, rng, x1, x2, y1, y2, level, step, amp, transform):
    nx = max(4, int((x2 - x1) / step))
    ny = max(4, int((y2 - y1) / step))
    prev = None
    for j in range(ny + 1):
        q = j / ny
        y = y1 + (y2 - y1) * q
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = x1 + (x2 - x1) * u
            low = min(min(u, 1 - u) * (x2 - x1), min(q, 1 - q) * (y2 - y1))
            h = level + amp * (
                sin(1.12 * x + 2 * y) * 0.118
                + cos(y * 3.4 - x * 0.52) * 0.072
                + cos(x * 3.04 + y * 5.29) * 0.065
                + 0.095 * sin(2 * x + 3.14 * y)
                + 0.034 * sin(x * 9.98 + y * 3)
                + rng.uniform(-0.043, 0.043)
                + 0.086 * sin(x * 0.807 - y * 0.911)
            )
            h -= max(0.0, 0.46 - low) ** 2
            row.append(transform(x, y, h))
        ring = g.add(row)
        if j:
            g.bridge("snow", prev, ring, True, False)
        prev = ring


def lawn(S):
    S.collection("❶  校名草坪 · 初雪")
    C = S.c
    rng = random.Random(221)
    U = rng.uniform
    g = Geo()
    drift(g, rng, -14.5, 14.5, -26, 3, 0.132, 0.147, 0.117, sign)
    for j in range(167):
        x = U(-6.42, 6.6)
        y = U(-17.53, -2.82)
        if abs(x) < 0.92 or rng.random() > 0.639:
            continue
        p = sign(x, y, U(0.093, 0.135))
        for k in range(rng.randrange(3, 9)):
            q = p + polar(U(0, tau)) * U(0.008, 0.163)
            g.ball("snow", q, U(0.028, 0.093), 6, U(0.016, 0.041))
            if k == 1:
                g.rod(
                    "pine",
                    q - Z * 0.032,
                    q + Z * U(0.017, 0.081) + polar(k * 1.63) * 0.03,
                    0.0023,
                    4,
                    0.0002,
                )
    for a, b, h, y in [
        (-3.876, -3.585, 1.576, 0),
        (-1.28, -0.321, 1.538, 0),
        (0.825, 1.851, 1.538, 0),
        (2.0, 2.342, 1.538, 0),
        (2.94, 3.19, 1.538, 0),
    ]:
        puff(g, sign(a, y, h), sign(b, y, h), 0.151, 0.038, rng, steps=20, res=13)
    for side in [-1, 1]:
        x = -2.393 + 0.383 * side
        for _ in range(28):
            t = U(-0.24, 0.24)
            g.ball(
                "snow",
                sign(x + t, U(-0.061, 0.062), 1.66 - t * t * 1.36),
                U(0.061, 0.105),
                7,
                U(0.019, 0.048),
            )
    # contour lights on enamel base and cast pools in raked snow
    for j in range(-5, 6):
        x = 0.884 * j
        g.box("brass", sign(x, -0.376, 0.196), 0.137, 0.1, 0.127, radians(43))
        g.box("light", sign(x, -0.379, 0.262), 0.117, 0.079, 0.013, radians(43))
        if j % 2 == 0:
            lamp(
                C,
                sign(x, -0.903, 0.249),
                4.0,
                0.247,
                sign(x, -0.29, 0.626),
                (1, 0.475, 0.163),
                "草坪 · 线性洗墙",
                2.87,
            )
    for i in [-1, 1]:
        for j in range(3):
            v = sign(i * (4.265 + j * 0.74), 0.83 * j - 0.867, 0.119)
            lantern(g, v, U(0.064, 0.102), 0.75)
            lamp(C, v + Z * 0.263, 4.9, 0.117, name="庭园灯 · 烛色")
    for x, y, z in [(-5.459, 6.42, 5.97), (4.88, 7.81, 3.936), (6.4, 5.89, 2.334)]:
        S.fir(
            sign(x, y, 0.003),
            z,
            radians(43),
            detail=0.845 if x < 0 else 0.586,
            seed=19 if x < 0 else 5,
            glow=1,
        )
    lamp(C, sign(-1.96, -3.67, 2.184), 18, 3.23, sign(-1, 0, 1), (1.0, 0.603, 0.313), "亮字 · 面光")
    g.finish(C, S.p, "装置 · 落雪与庭灯")


def plaza(S, far=False):
    S.collection("❷  相山广场 · 金色冷杉")
    rng = random.Random(1713)
    U = rng.uniform
    C = S.c
    g = Geo()
    for x, y, h in [
        (-6.589, -104.035, 9.46),
        (7.315, -104.75, 5.366),
        (10.64, -104.931, 3.337),
        (-11.42, -104.15, 3.957),
    ]:
        main = x == -6.589
        S.fir(
            (x, y, 0.094),
            h,
            radians(-8 if main else 8),
            detail=0.51 if far else 1.06 if main else 0.694,
            seed=7 if main else 5,
            glow=1 if main else 0,
            gift=False,
        )
    for a in [-108, -66, 62, 96, 118]:
        for r in [4.08] if a in [-66, 62] else [4.14, 4.91]:
            p = arc(r, a, 0.001)
            lantern(g, p, 0.153, radians(a))
            lamp(C, p + Z * 0.384, 12.62, 0.163, name="草地 · 手提灯")
    for j in range(24):
        a = j * 15 + 5.71
        p = arc(15.917, a, 0.002)
        lantern(g, p, 0.145, radians(-a))
        if j % 2 == 0:
            lamp(C, p + Z * 0.426, 21, 0.19, name="步行线 · 漫射")
    # snow rim over the central planting bed
    for j in range(165):
        a = j * 360 / 165
        r = U(1.58, 2.055)
        v = arc(r, a, U(0.191, 0.314))
        g.ball("snow", v, U(0.098, 0.24), 7, U(0.057, 0.147))
    for a, b in [(-24, 24), (56, 95), (-89, -52)]:
        for j in range(a, b, 4):
            x = arc(3.98, j, 0.09)
            y = arc(3.98, j + 5, 0.09)
            puff(g, x, y, 0.24, 0.123, rng, steps=5)
    lamp(
        C,
        (-4.39, -113.85, 2.89),
        272,
        2.481,
        (0, -108, 4.247),
        (1, 0.562, 0.277),
        "铜像 · 暖侧光",
        1.568,
    )
    lamp(
        C, (2.65, -106.65, 7.97), 249, 2.11, (0, -108, 5.09), (0.529, 0.731, 1.0), "铜像 · 轮廓", 1.735
    )
    lamp(C, (4.62, -114.19, 1.38), 39, 1.02, (0, -108, 2.33), (1, 0.48, 0.163), "碑文 · 洗亮", 1.13)
    for a in [0, 90, 180, 270]:
        p = arc(10.207, a, 0.094)
        for k in range(16):
            q = p + polar(k * 2.399) * U(0.055, 0.183)
            g.ball("snow", q + Z * U(0.03, 0.102), U(0.094, 0.186), 7, U(0.071, 0.158))
        g.ball("snow", p + Z * 0.202, 0.175, 8, 0.116)
    g.finish(C, S.p, "雪覆花坛与环形庭灯")


def colonnade(S, far=False):
    S.collection("❸  弧廊 · 松枝与流苏")
    rng = random.Random(406)
    C = S.c
    g = Geo()
    for st, en, num in [(-178, -13, 18), (13, 104.667, 10)]:
        for j in range(num + 1):
            a = st + (en - st) * j / num
            # The first southern outer bay is occupied by a second tower.
            # Fasten the festoons below the caps on individual radial returns.
            for r, wall in [(25.278, 25.65), (33.678, 33.28)] + (
                [] if far else [(27.122, 26.751), (31.79, 32.175)]
            ):
                if (r > 31 and a < -171) or (r in (27.122, 31.79) and a > 101):
                    continue
                inside = r in (27.122, 31.79)
                p = arc(r, a, 6.961)
                g.rod("brass", arc(wall, a, 6.961), p, 0.032, 7)
                g.rod("wire", arc(wall, a, 6.781), p, 0.018, 6)
                g.ball("brass", p, 0.054, 8)
                if j < num and not (inside and a > 94.0):
                    b = a + (en - st) / num
                    swag(
                        g,
                        rng,
                        p,
                        arc(r, b, 6.961),
                        0.553 if inside else 0.487,
                        0.212 if not far else 0.266,
                        0.039 if not far else 0.059,
                        0.082 if not far else 0.055,
                        0.749 if not inside else 0.381,
                        not inside,
                    )
            if j < num:
                b = a + (en - st) / num
                for r, wall in [(25.31, 25.53), (33.67, 33.391)]:
                    if r > 30 and a < -171:
                        continue
                    g.tube(
                        "snow",
                        [
                            arc(
                                r + 0.126 * (1 if r < 30 else -1),
                                a + (b - a) * k / 5,
                                12.756 + rng.uniform(0.011, 0.046),
                            )
                            for k in range(6)
                        ],
                        0.091,
                        7,
                    )
                    if not far or r < 26:
                        for angle in (a, b):
                            g.rod("brass", arc(wall, angle, 12.451), arc(r, angle, 12.451), 0.018, 6)
                        swag(g, rng, arc(r, a, 12.451), arc(r, b, 12.451), 0.056, 0.223, 0.032)
                if not far and -147 < a < -53:
                    swag(
                        g,
                        rng,
                        arc(27.122, a, 6.961),
                        arc(31.79, a, 6.961),
                        0.641,
                        0.178,
                        0.036,
                        0.09,
                        0.53,
                        False,
                    )
            if not far and -147 < a < -51:
                for r in [27.026, 31.904]:
                    direction = -radians(a) + (0 if r > 30 else pi)
                    if j % 2 == 0:
                        wreath(g, arc(r, a, 3.723), 0.463, direction, rng)
                        g.rod(
                            "brass",
                            arc(32.19 if r > 30 else 26.74, a, 4.186),
                            arc(r, a, 4.186),
                            0.024,
                            7,
                        )
                    p = arc(r + 0.191 * (1 if r < 30 else -1), a, 0.014)
                    lantern(g, p, 0.162, direction)
                    lamp(C, p + Z * 0.461, 17, 0.173, name="回廊 · 柱下灯")
            if j % 2 == 0:
                lamp(
                    C,
                    arc(24.73, a, 1.083),
                    166,
                    1.18,
                    arc(26.18, a, 5.377),
                    (1.0, 0.36, 0.119),
                    "回廊 · 砖柱上照",
                    1.02,
                )
                if not far:
                    lamp(C, arc(25.01, a, 6.852), 33, 0.219, name="廊前 · 漫射")
    g.finish(C, S.p, "双联拱 · 松枝挂饰")


def detail(S):
    S.collection("❹  瓦当与融雪 · 微距")
    C = S.c
    rng = random.Random(1340)
    U = rng.uniform
    g = Geo()
    import eaves

    eaves.rim(g, rng)
    # a little rimed slush at the edge of the thaw pool; the rack focus sees the yellow leaf
    for j in range(21):
        x = -0.652 + j * 0.064
        y = -123.671 + 0.098 * cos(x * 11.71) + 0.119 * sin(x * 2.75) + U(-0.06, 0.034)
        v = V((x, y, 0.0046))
        puff(g, v, v + X * 0.154 + Y * U(-0.041, 0.093), 0.119, 0.021, rng, steps=7, res=9)
        for k in range(7):
            g.ball(
                "rime",
                v - Y * U(0.07, 0.222) + X * U(-0.114, 0.134),
                U(0.004, 0.022),
                7,
                U(0.001, 0.009),
            )
    lamp(
        C,
        (-0.23, -30.277, 66.549),
        1.028,
        0.183,
        (0.003, -30.105, 66.357),
        (0.72, 0.851, 1.0),
        "月光 · 釉面",
        1.77,
    )
    lamp(
        C,
        (0.244, -30.247, 66.297),
        0.465,
        0.104,
        (0, -30.106, 66.336),
        (1, 0.451, 0.139),
        "暖边 · 瓦当",
        1.539,
    )
    lamp(
        C,
        (-0.466, -125.644, 0.373),
        1.28,
        0.255,
        (-0.141, -125.716, 0.001),
        (1, 0.545, 0.239),
        "枯叶 · 映像",
        1.709,
    )
    g.finish(C, S.p, "雪沿、冰凌和薄冰")


def atrium(S):
    S.collection("❺  阅览室 · 冬日暖灯")
    rng = random.Random(4561)
    C = S.c
    g = Geo()
    bare = -380.0
    # Place both timber skirts in the open bays behind the ring of twelve reading desks.
    S.fir((-10.043, -10.043, bare), 4.468, 0.351, 0.843, 48, False, True, True, 0, True)
    S.fir((-3.674, 13.71, bare), 5.148, -0.046, 0.728, 46, False, True, True, 0, True)
    S.fir((5.23, 13.659, bare), 3.627, 0.1, 0.556, 43, False, False, True, 0, True)
    for j in range(36):
        a = tau * j / 36
        b = tau * (j + 1) / 36
        K = Z * (bare + 12.268)
        P = polar(a) * 10.802 + K
        Q = polar(b) * 10.802 + K
        g.rod("brass", polar(a + 0.058) * 11.054 + Z * (bare + 12.796), P, 0.012, 6)
        swag(g, rng, P, Q, 0.237, 0.143, 0.025, 0.053, False, False)
        if j % 2 == 0:
            tether = rng.uniform(0.284, 0.779)
            q = P - Z * tether
            g.rod("brass", P, q, 0.0064, 5)
            if j % 6 == 0:
                g.star(q, 0.203, a - pi / 2)
            else:
                g.ball("gold" if j % 4 else "red", q, 0.136, 14)
        if j % 2 == 0:
            k = Z * (bare + 1.041)
            g.rod("brass", polar(a) * 5.787 + k, polar(a) * 6.066 + k, 0.011, 6)
            swag(
                g,
                rng,
                polar(a) * 6.066 + k,
                polar(a + tau / 18) * 6.066 + k,
                0.153,
                0.127,
                0.0128,
                0.063,
                False,
                False,
            )
    for j in range(6):
        a = tau * j / 6 + pi / 2
        P = polar(a) * 15.726 + Z * (bare + 8.413)
        g.rod("brass", P + Z * 0.788, polar(a) * 16.169 + Z * (bare + 9.201), 0.022, 7)
        wreath(g, P, 0.788, a - pi / 2, rng)
        lamp(C, P - polar(a) * 2.885, 34, 2.021, P, (1.0, 0.623, 0.355), "阅读厅 · 花环", 1.299)
    # lamp, books and a tabletop sprig kept in the shallow focus of shot 7
    p = V((0.298, -12.196, bare + 0.779))
    for k in range(4):
        spray(g, p, polar(k * 0.78 + 1.73) * 0.225 + Z * 0.042, 0.044, rng, False, 0.672)
    for k in range(6):
        u = p + V((rng.uniform(-0.022, 0.083), rng.uniform(-0.05, 0.029), rng.uniform(0.013, 0.029)))
        g.ball("red" if k % 2 else "gold", u, 0.017, 10)
    g.finish(C, S.p, "穹顶星光与松枝")


def stairs(S, far):
    S.collection("❻  百步梯 · 星灯步道")
    rng = random.Random(5290)
    C = S.c
    g = Geo()
    for side in [-1, 1]:
        ds = [27, 31.5] + [
            v
            for start, n, dh, w in flightdata()
            for v in [start, start + 0.419 * n * 0.5, start + 0.419 * n, start + 0.419 * n + 4.55]
        ]
        ds += list(range(121, 152, 5)) + [191.0, 196.0, 201.0]
        entries = (51.65, 84.827, 119.092) if side > 0 else ()
        ds = sorted(d for d in ds if not any(abs(d - q) < 2.82 for q in entries))
        ds = [d for j, d in enumerate(ds) if j == 0 or d - ds[j - 1] > 1.48]
        ds = sorted(
            [d for d in ds if all(abs(abs(q - d) - 2.82) > 1.42 for q in entries)]
            + [q + dx for q in entries for dx in (-2.82, 2.82)]
        )
        pts = []
        for j, d in enumerate(ds):
            x = side * (
                11.419 if d < 116.5 else 13.055 if d >= 145 else 11.419 + 1.636 * (d - 116.5) / 28.5
            )
            z = height(d)
            p = ax(x, d, z)
            g.rod("wire", p - Z * 0.114, p + Z * 0.929, 0.041, 8)
            g.rod("brass", p - Z * 0.031, p + Z * 0.104, 0.089, 8, 0.066)
            g.rod("brass", p + Z * 0.841, p + Z * 0.946, 0.065, 8)
            lantern(g, p + Z * 0.932, 0.124, radians(60))
            q = p + Z * 0.868
            if pts and all(not ds[j - 1] < crossing < d for crossing in entries):
                swag(
                    g,
                    rng,
                    pts[-1],
                    q,
                    0.237,
                    0.213 if not far else 0.293,
                    0.04 if not far else 0.058,
                    0.072 if not far else 0.029,
                )
            pts.append(q)
            if j % 2 == 0 or (not far and 92 < d < 159):
                lamp(C, p + Z * 1.237, 25.0, 0.116, name="步道 · 金色柱灯")
        # drifts along stone lips: leave the broad central stair treads cleared
        for start, n, dh, w in flightdata():
            for k in range(n):
                d = start + k * 0.419
                x = side * (w * 0.5 - 0.176)
                z = height(d)
                puff(
                    g,
                    ax(x - side * rng.uniform(0.43, 1.447), d + 0.238, z),
                    ax(x, d + 0.219, z),
                    0.179,
                    0.059,
                    rng,
                    steps=5,
                )
    # The three pavilion centres and soffits were measured independently.
    # The octagon's first corner points 7.5 degrees south of east.
    for j, (d, z) in enumerate([(51.650, 5.045), (84.827, -1.435), (119.092, -7.915)]):
        p = ax(22.96, d, z - 0.526)
        for k in range(8):
            if k in (3, 7):
                continue
            a = -pi / 24 + k * pi / 4
            edge = (polar(a + pi / 4) - polar(a)).normalized()
            facing = polar(a + pi / 8)
            q = polar(a) * 7.446 + p + edge * 0.719
            nxt = polar(a + pi / 4) * 7.446 + p - edge * 0.719
            for seat in (q, nxt):
                g.rod("brass", seat - facing * 0.366 + Z * 0.089, seat, 0.034, 8)
                g.rod("wire", seat - facing * 0.366 - Z * 0.09, seat, 0.019, 6)
                g.ball("brass", seat, 0.072, 8)
            swag(g, rng, q, nxt, 0.398, 0.228, 0.041 if not far else 0.062, 0.064, 0.812)
            if not far:
                for t in range(4):
                    v = q.lerp(nxt, (t + 0.5) / 4)
                    v -= Z * (0.398 * 4 * (t + 0.5) / 4 * (1 - (t + 0.5) / 4))
                    g.rod("brass", v, v - Z * 0.196, 0.012, 6)
                    g.ball("gold" if t % 2 else "red", v - Z * 0.26, 0.109, 7)
    for x, d, H, base in [
        (14.48, 132, 5.701, -16.255),
        (-14.13, 125.13, 6.42, -16.181),
        (13.75, 100.67, 4.51, -12.945),
        (-16.79, 89.314, 5.887, -9.705),
        (14.23, 65.68, 4.375, -6.465),
        (-14.41, 65.44, 4.13, -6.465),
        (14.77, 30.29, 6.215, 0.001),
    ]:
        S.fir(
            ax(x, d, base),
            H,
            radians(51),
            0.543 if not far else 0.412,
            103,
            True,
            d < 91,
            True,
            0,
            False,
        )
    g.finish(C, S.p, "拾级 · 流光与雪沿")


def build(s, i, frames):
    S = Setting(s, i)
    if i in (65, 50, 51, 0, 55):
        if i in (65, 0):
            lawn(S)
            detail(S)
            atrium(S)
        plaza(S, i not in (65, 0))
        colonnade(S, i not in (65, 0))
        stairs(S, i != 50)
        import eaves

        eaves.crown(S)
    elif i <= 18:
        import college

        college.build(S, i)
    print("Staging done", i, flush=True)

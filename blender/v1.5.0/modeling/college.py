"""Private winter production. Positions in the 18 source stages' local campus grids."""

import random
from math import cos, pi, radians, sin, tau

import bpy
from fir import lantern, swag, wreath
from mathutils import Vector as V
from wintergeo import Geo, X, Y, Z, lamp, polar


class Ent:
    def __init__(self, S, p, a=0, idx=1, wide=False):
        self.S = S
        self.C = S.c
        self.p = V(p)
        self.a = radians(a)
        self.x = polar(self.a)
        self.y = polar(self.a + pi / 2)
        self.g = Geo()
        self.rng = random.Random(116 + idx)
        self.wide = wide

    def at(self, x, y, z=0.0):
        return self.p + self.x * x + self.y * y + Z * z

    def pine(self, x, y, h, z=0, large=False, nogifts=False):
        self.S.fir(
            self.at(x, y, z),
            h,
            self.a,
            0.401 if self.wide else (0.891 if large else 0.683),
            52 if large else 73,
            True,
            True,
            True,
            0 if self.wide else 1,
            not (self.wide or nogifts),
        )

    def glow(self, x, y, z, power, radius=0.21, tint=(1.0, 0.423, 0.137)):
        lamp(self.C, self.at(x, y, z), power, radius, color=tint, name="廊灯 · 暖色反照")

    def light(self, x, y, z, power, radius, aim=(0.0, 0.0, 0.0), tint=(1.0, 0.44, 0.153), ang=1.36):
        lamp(self.C, self.at(x, y, z), power, radius, self.at(*aim), tint, "冬季照明 · 反射", ang)

    def gar(self, a, b, n=1, sag=0.443, deep=False, icicle=0.3, conifer=0.073):
        a, b = self.at(*a), self.at(*b)
        for j in range(n):
            p, q = a.lerp(b, j / n), a.lerp(b, (j + 1) / n)
            swag(
                self.g,
                self.rng,
                p,
                q,
                sag,
                0.333 if self.wide else 0.198,
                0.071 if self.wide else (0.044 if deep else 0.032),
                conifer,
                icicle,
                True,
            )

    def hung(self, points, sag=0.55, icicle=0.74, conifer=0.094, stand=0.31):
        """Each fixing uses its own facade return, in metres."""
        row = []
        for item in points:
            x, y, z = item[:3]
            w = self.at(x, y, z)
            u = self.at(x, y - (item[3] if len(item) > 3 else stand), z)
            r = 0.095 if self.wide else 0.07
            self.g.rod("brass", w + self.y * 0.007, w - self.y * 0.033, r * 1.42, 12)
            self.g.rod("wire", w - self.y * 0.027, u, r * 0.4, 10)
            self.g.ball("brass", u, r, 10)
            self.g.rod("wire", w - Z * 0.165, u + self.y * 0.057, r * 0.22, 8)
            row.append(u)
        for a, b in zip(row, row[1:]):
            swag(
                self.g,
                self.rng,
                a,
                b,
                sag,
                0.275 if self.wide else 0.167,
                0.058 if self.wide else 0.042,
                conifer,
                icicle,
                True,
            )

    def path(self, a, b, n=4, high=0.77, festoon=False, lower=True):
        a, b = self.at(*a), self.at(*b)
        self.route([a.lerp(b, j / n) for j in range(n + 1)], high, festoon, lower, True)

    def route(self, pts, high=1.38, festoon=True, lower=True, absolute=False):
        R = 0.163 if self.wide else 0.114
        n = len(pts) - 1
        prev = None
        for j, t in enumerate(pts):
            P = t if absolute else self.at(*t)
            if high > 0:
                self.g.rod(
                    "wire", P - Z * 0.085, P + Z * (high + 0.01), 0.049 if high < 1.2 else 0.075, 7
                )
                self.g.rod("brass", P, P + Z * 0.106, 0.131, 8, 0.087)
            Q = P + Z * high
            lantern(self.g, Q, R, self.a)
            if festoon and j:
                swag(
                    self.g,
                    self.rng,
                    prev,
                    Q,
                    0.208 if high < 1.1 else 0.397,
                    0.257,
                    0.047 if self.wide else 0.031,
                    0.035,
                )
            prev = Q
            if lower and (j % 2 == 0 or n <= 5):
                lamp(
                    self.C,
                    Q + Z * R * 2.053,
                    14.823 if high < 0.3 else 45.1 if high < 1.2 else 106,
                    0.176,
                    name="灯笼 · 点光",
                )

    def wash(self, xs, base=0.0, height=8.0, power=231, wall=0.0, offset=1.727):
        for x in xs:
            self.light(
                x, wall - offset, base + 0.346, power, 1.14, (x, wall + 0.27, base + height), ang=1.13
            )
            self.g.rod(
                "brass",
                self.at(x, wall - offset, base - 0.046),
                self.at(x, wall - offset, base + 0.115),
                0.147,
                8,
            )
            self.g.rod(
                "light",
                self.at(x, wall - offset, base + 0.115),
                self.at(x, wall - offset, base + 0.139),
                0.123,
                8,
            )

    def wreathe(self, x, y, z, r):
        wreath(self.g, self.at(x, y, z), r, self.a, self.rng)
        self.light(x, y - 1.877, z + 0.677, r * r * 73, 0.795, (x, y, z), ang=1.4)

    def close(self):
        self.g.finish(self.C, self.S.p, "节庆布置 · 门廊与庭园")


def config(S, i):
    if i == 1:
        e = Ent(S, (-13.2, -24.21, 0.033), -31.15, i, True)
        # Double row follows the promenade, tangent to the two long planter edges.
        e.pine(25.62, 2.80, 8.73, z=-0.001)
        e.pine(37.25, 2.02, 5.95, z=-0.001)
        e.route(
            [
                (2.68, -8.21),
                (5.74, -6.38),
                (8.73, -4.59),
                (12.25, -2.56),
                (16.50, -3.07),
                (20.82, -3.57),
                (25.14, -4.07),
                (29.46, -4.58),
                (33.78, -5.08),
                (38.10, -5.59),
            ],
            1.34,
        )
        e.route(
            [
                (0.94, -5.42),
                (3.96, -3.62),
                (6.93, -1.89),
                (11.41, 0.826),
                (15.61, 0.325),
                (19.92, -0.172),
                (24.24, -0.671),
                (28.56, -1.18),
                (32.88, -1.68),
                (37.20, -2.19),
            ],
            1.34,
        )
        e.light(18.0, -3.623, 9.341, 547, 11.731, (17.6, 0.776, 1.0), ang=2.38)
        m = Ent(S, (-9.0, -9.33, 0.044), 0, i, True)
        m.wash([-10, -4.0, 1.0, 7.0, 13.0, 19.0, 25.0], 0, 6.81, 253)
        m.close()
    if i == 2:
        # Centreline of the limestone voussoirs and the brick pier between the
        # crown (7.574) and the window sill (8.713). Normal to the actual wall.
        e = Ent(S, (-87.45378, -19.63361, 2.329), 141.50, i)
        e.pine(-6.02, -7.17, 6.61, z=-0.006, large=True)
        e.pine(5.55, -6.05, 4.51, z=-0.006)
        e.wash([-6.09, -3.472, 3.472, 6.09], -0.004, 7.93, 187, offset=4.76)
        for a in (-1, 1):
            e.path((a * 3.17, -5.482, -0.006), (a * 3.17, -10.25, -0.006), 3, 0.621, True)
        e.wreathe(0, -0.207, 8.161, 0.365)
        e.g.rod("brass", e.at(0, 0.012, 8.524), e.at(0, -0.221, 8.524), 0.019, 9)
        e.g.rod("wire", e.at(0, 0.005, 7.80), e.at(0, -0.221, 7.80), 0.014, 9)
        e.light(0, -7.46, 4.971, 611, 3.5, (0.0, 0.065, 4.6))
        e.light(4.67, -10.96, 15.49, 1054, 8.07, (0, 0, 15.78), (1, 0.663, 0.379), 1.53)
    if i == 3:
        e = Ent(S, (-27.8, 114.37, -16.51), 154.7, i, True)
        e.pine(2.527, 2.617, 8.961, z=0.123)
        e.pine(4.34, -5.728, 5.845, z=0.123)
        for j in range(16):
            a = j * pi / 8
            u = polar(a) * 12.501
            lantern(e.g, e.at(*u), 0.289, a)
            if j % 2 == 0:
                e.glow(u.x, u.y, 0.697, 78, 0.274)
        e.light(0, 1.013, 16.2, 987, 9.03, (0, 0, 0), ang=2.327)
    if i == 4:
        e = Ent(S, (8.7, -0.66, 0.036), 90.0, i, True)
        # Trees are on the paved forecourt, clear of the zebra crossing, the
        # named tree pits and bicycle rail. The two lighting runs follow the fall
        # of the kerbs. Break the near run at the T-junction, and end both before
        # the east crossing. No cable over the road or pedestrian ramps.
        e.pine(6.23, 0.30, 6.82, z=-0.012)
        e.pine(16.12, 0.27, 5.85, z=-0.012)
        e.wash(
            [2.1, 6.00, 10.70, 14.31, 17.82, 21.22, 24.21], -0.012, 10.28, 451, wall=7.99, offset=3.84
        )
        e.hung(
            [
                (1.94, 8.569, 11.10, 0.92),
                (6.46, 8.569, 11.10, 0.92),
                (10.78, 7.987, 11.10, 0.338),
                (14.69, 7.987, 11.10, 0.338),
                (19.86, 8.569, 11.10, 0.92),
                (23.15, 8.569, 11.10, 0.92),
            ],
            0.621,
            0.976,
            0.112,
        )
        e.light(4.995, -2.067, 12.48, 1866, 8.615, (8.045, 7.553, 13.52), (1, 0.689, 0.375), 1.446)
        slope = [
            (-47, 1.092),
            (-43, 0.954),
            (-39, 0.816),
            (-35, 0.677),
            (-31, 0.539),
            (-27, 0.400),
            (-23, 0.262),
            (-19, 0.137),
            (-15, 0.045),
            (-13, 0.020),
            (-11, 0.002),
            (-9, -0.003),
            (30, -0.003),
        ]

        def elev(x):
            for (a, z), (b, w) in zip(slope, slope[1:]):
                if a <= x <= b:
                    return z + (x - a) * (w - z) / (b - a)

        # Prefer the gap between adjacent trunks for each lantern post.
        e.route(
            [(x, -9.307, elev(x)) for x in [-46.5, -41.5, -36.5, -31.5, -26.0, -21.0, -16.45, -12.73]],
            1.66,
        )
        e.route([(x, -9.307, -0.003) for x in [4.55, 9.30, 14.05, 18.80, 23.55, 28.30]], 1.66)
        e.route(
            [
                (x, -22.78, elev(x))
                for x in [
                    -46.5,
                    -41.5,
                    -36.5,
                    -31.5,
                    -26.5,
                    -21.5,
                    -16.5,
                    -11.5,
                    -6.5,
                    -1.5,
                    3.5,
                    8.50,
                    13.5,
                    18.5,
                    23.5,
                    28.3,
                ]
            ],
            1.66,
        )
    if i == 5:
        e = Ent(S, (133.546, 66.59, 0.024), 0, i)
        e.pine(-7.061, -3.063, 5.97, large=True)
        e.pine(7.63, -2.86, 4.031)
        e.hung(
            [(-12, 0.727, 7.025), (-3.42, 0.728, 7.025), (8.985, 0.723, 7.025), (17.60, 0.723, 7.025)],
            0.883,
            0.86,
            0.111,
            0.417,
        )
        e.path((-3.42, -1.266), (-3.42, -5.615), 3, 0.61, True)
        e.path((3.81, -1.266), (3.81, -5.615), 3, 0.61, True)
        e.wash([-11.97, -8.87, -4.15, 5.75, 9.71, 17.53], 0, 6.18, 224, offset=1.37)
        e.light(-4.784, -7.54, 5.3, 497, 4.1, (0, 0, 2.76))
    if i == 6:
        e = Ent(S, (299.632, 11.183, 1.94), -12.68, i, True)
        e.pine(-15.293, -2.917, 8.214, z=-0.012)
        e.pine(14.35, -2.87, 7.167, z=-0.012)
        for sign in (-1, 1):
            e.path((sign * 4.33, -6.244, -0.012), (sign * 22.884, -6.244, -0.012), 4, 1.017, True)
        e.hung(
            [
                (x, y, 7.88)
                for x, y in [
                    (-23.52, -0.343),
                    (-14.304, -0.34),
                    (-4.99, -0.338),
                    (4.374, -0.334),
                    (13.635, -0.332),
                    (22.965, -0.33),
                ]
            ],
            0.861,
            1.092,
            0.115,
            0.361,
        )
        e.wash([-22.0, -18.0, -11.0, -6.0, 0.0, 6.0, 11.0, 18.0, 22.0], -0.012, 7, 414, wall=0.32)
        e.light(-2.0, -13.723, 15.343, 1267, 9.984, (0.613, 0, 8.0), ang=2.131)
    if i == 7:
        e = Ent(S, (464.819, 37.91, 0.025), 80.416, i)
        e.pine(-6.26, -4.18, 7.261, large=True)
        e.pine(6.56, -3.53, 4.769)
        e.wash([-10.273, -5.751, -4.045, 3.894, 7.161, 10.922], 0, 8.91, 373)
        # Stepped double-pier gate, inner pair only. Separate forward offsets
        # leave both the green wire and the hanging beads in front of brickwork.
        e.hung([(-3.29, 0.292, 16.004), (1.76, 0.020, 16.004)], 0.911, 1.342, 0.091, 0.333)
        for j in [-1, 1]:
            x = -0.755 + j * 1.691
            e.path(
                (x, -0.199 - (x + 0.755) * 0.054, 0.18),
                (x + 0.689, 13.997 - (x + 0.755) * 0.054, 0.18),
                5,
                0.812,
                True,
            )
        e.light(3.68, -10.424, 13.46, 1427, 7.99, (0, 0.214, 12.5), (1.0, 0.621, 0.327), 1.8)
    if i == 8:
        e = Ent(S, (82.0, 21.0, 0.02), 90.0, i)
        hall(e)
    if i == 9:
        e = Ent(S, (337.18, 25.621, 0.027), 0, i)
        e.pine(-7.105, -2.161, 6.352, large=True)
        e.pine(5.855, -2.477, 3.81)
        e.wash([-20.73, -13.54, -9.48, -1.6, 4.49, 10.42, 18.17], 0, 8.87, 267)
        e.hung(
            [(x, 1.067, 9.263) for x in [-20.76, -14.20, -9.54, -3.33, 3.45, 7.443, 14.456]],
            0.648,
            0.745,
            0.095,
            0.411,
        )
        e.wreathe(3.48, 0.875, 6.046, 0.621)
        e.g.rod("brass", e.at(3.48, 1.247, 6.67), e.at(3.48, 0.85, 6.67), 0.028, 9)
    if i == 10:
        e = Ent(S, (289.493, 91.461, 0.019), 180.0, i)
        e.pine(-4.096, -5.869, 3.90, z=0.006, large=True)
        e.pine(3.364, -4.77, 3.963, z=0.014)
        e.wash([-13.0, -9.0, -5.0, 6.0], 0.073, 6.67, 197, offset=2.35)
        e.wash([11.0], 0.009, 6.67, 197, offset=2.35)
        for j in range(4):
            z = 8.27 + 4.43 * j
            e.hung([(-2.239, -0.919, z), (4.431, -0.232, z)], 0.714, 0.793, 0.102, 0.343)
            e.light(0, 1.521, z - 0.4, 86, 2.82, (0, 3.55, z + 0.375))
        e.path((-0.504, -5.46, 0.016), (-0.503, -3.61, 0.016), 2, 0.112, False)
        e.light(3.17, -14.336, 14.479, 1829, 11.26, (0.6, 0.2, 13.0), (0.604, 0.753, 1.0), 2.054)
        e.light(-7.814, -7.673, 9.23, 915, 6.1, (-9.411, 0, 12.23), (1, 0.51, 0.243), 1.664)
        e.light(3.262, -3.087, 12.641, 472, 3.318, (4.415, 0, 15.875), (1, 0.53, 0.245), 1.361)
    if i in (11, 12):
        e = Ent(S, (433.0, -4.12, 0.029), 0, i, i == 11)
        # Use the gaps between the existing planters and the moped racks.
        for x, y, h in [
            (-27.56, -3.816, 5.48),
            (-13.17, -3.478, 6.736),
            (7.456, -3.701, 6.697),
            (21.557, -5.245, 4.751),
        ]:
            e.pine(x, y, h, large=x == 7.456, nogifts=True)
        e.wash([-31.538, -16.66, -5.531, 5.57, 16.61, 31.611], 0, 11.407, 502)
        # Each bay ends on its own pilaster. Leave the central door and cycle
        # racks accessible. All outer fixings sit on the two projecting returns.
        bays = [
            (-33.33, -0.823, -17.92, 0.315),
            (-15.11, 0.315, -6.916, 0.315),
            (-4.092, 0.315, 4.15, 0.315),
            (6.99, 0.315, 15.131, 0.315),
            (18.02, 0.315, 31.866, -1.02),
        ]
        for u, w, v, d in bays:
            e.hung([(u, w, 12.811, 0.424), (v, d, 12.811, 0.424)], (v - u) * 0.119, 0.868, 0.103)
        for sign in (-1, 1):
            e.path((4.87 * sign, -7.686, -0.005), (32.394 * sign, -7.686, -0.005), 6, 0.893, True)
        e.light(5.282, -15.377, 13.685, 2044, 13.411, (3, 0.737, 13.24), (1, 0.687, 0.416), 1.641)
    return e


def build(S, i):
    S.collection("❄  院楼 %02d · 暮色与暖灯" % i)
    if i <= 12:
        e = config(S, i)
    else:
        e = medical(S, i)
    e.close()


def hall(e):
    e.p = V((82.0, 20.7, 0.097))
    e.a = -pi / 2
    e.x = -Y
    e.y = X
    # The Engineering corridor has two rows of columns and a low ceiling.
    for j, x in enumerate([66.449 + 6.23075 * j for j in range(9)]):
        v = x - 82
        e.hung([(-2.143, v - 0.255, 3.904), (2.143, v - 0.255, 3.904)], 0.543, 0.502, 0.079, 0.243)
        e.light(0, v - 1.65, 4.181, 81.0, 2.72, (0.17, v + 0.52, 0.25), (1, 0.508, 0.225), 2.48)
        if j % 2:
            e.light(0, v - 1.256, 1.81, 19.0, 2.725, (0, v + 0.084, 4.32), (1, 0.458, 0.149), 2.44)
        for dx in [-1.614, 1.612]:
            P = e.at(dx, v - 0.336)
            lantern(e.g, P, 0.106)
            e.glow(dx, v - 0.422, 0.227, 3.618, 0.088)
            if j % 2 == 1:
                u = 2.311 if dx > 0 else -2.311
                e.wreathe(u, v - 0.445, 2.186, 0.326)
                e.g.rod("brass", e.at(u, v - 0.247, 2.512), e.at(u, v - 0.451, 2.512), 0.022, 9)
    e.S.fir(e.at(1.614, 11.83), 2.65, e.a, 0.714, 26, False, True, True, 0, True)
    e.S.fir(e.at(-1.589, 18.601), 2.811, e.a, 0.713, 24, False, True, True, 0, True)


def medical(S, i):
    if i in [13, 14]:
        e = Ent(S, (962.334, 14.496, -5.116), 0, i, i == 13)
        # Twenty-four bays of the lecture hall
        for j in range(24):
            a = j * tau / 24
            p = polar(a) * 24.179
            q = polar(a + tau / 24) * 24.179
            e.g.rod("brass", e.at(p.x, p.y, 12.318), e.at(p.x, p.y, 11.888), 0.038, 8)
            e.g.ball("brass", e.at(p.x, p.y, 11.91), 0.071, 8)
            e.gar((p.x, p.y, 11.91), (q.x, q.y, 11.91), 1, 0.647, True, 0.992, 0.097)
            v = polar(a) * 24.468
            e.light(v.x, v.y, 0.458, 350, 1.105, (p.x * 0.961, p.y * 0.961, 5.937), ang=1.28)
            if j not in (22, 23):
                lantern(e.g, e.at(v.x, v.y, 0.006), 0.163, a)
        e.pine(-30.831, 4.519, 6.35, large=i == 14)
        e.pine(-25.381, -16.562, 5.9)
        e.pine(-12.228, -24.331, 5.01)
        # The outside edge of the arc is offset from the hall centre. Trace
        # the pavers and leave a gap at the approach path and fan stair.
        for edge in [
            [
                (-174, 43.5),
                (-167, 43.7),
                (-160, 43.6),
                (-153, 43.5),
                (-146, 43.1),
                (-139, 42.7),
                (-135, 42.4),
            ],
            [
                (-125, 41.5),
                (-118, 40.8),
                (-111, 40.0),
                (-104, 39.1),
                (-97, 38.2),
                (-90, 37.2),
                (-83, 36.3),
                (-76, 35.3),
                (-69, 34.4),
            ],
        ]:
            curve = [polar(radians(a)) * (r - 0.81) for a, r in edge]
            e.route([(p.x, p.y, 0.002) for p in curve], 1.092)
        if i == 13:
            for ma in bpy.data.materials:
                if not ma.name.startswith("讲学厅 · 天窗乳白釉面") or not ma.node_tree:
                    continue
                b = next((n for n in ma.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b:
                    b.inputs["Emission Color"].default_value = (1, 0.483, 0.157, 1)
                    b.inputs["Emission Strength"].default_value = 0.873
                    ma.cycles.emission_sampling = "NONE"
            for j in range(84):
                a = tau * j / 84
                p = polar(a) * 24.106
                e.g.ball("pearl" if j % 4 == 0 else "light", e.at(p.x, p.y, 14.66), 0.091, 6)
        for j in range(19):
            a = (-0.54 + j * 0.053) * pi
            v = polar(a) * 49.14 + V((-18.437, -6.656, 0.0))
            e.light(v.x, v.y, 6.1, 428, 3.733, (v.x + 4.78 * cos(a), v.y + 4.78 * sin(a), 15.278))
    if i == 15:
        e = Ent(S, (893.286, -91.31, 0.022), -42.45, i)
        e.pine(-7.485, 1.92, 7.547, z=-0.048, large=True, nogifts=True)
        e.pine(6.158, 1.851, 5.073, z=-0.048, nogifts=True)
        # Keep the bridge, the ramp and the two Christmas tree silhouettes clear.
        # A line of matched bollards and free standing low lamps follows the bank.
        for x, y in [
            (-12, -3.2),
            (-7.5, -4.0),
            (-3, -4.7),
            (1.5, -5.4),
            (6, -6.0),
            (10.5, -6.6),
            (15, -7.2),
            (19.5, -7.7),
            (24, -8.1),
            (28.5, -8.5),
        ]:
            p = e.at(x, y + 0.652, -0.046)
            e.g.rod("brass", p - Z * 0.029, p + Z * 0.132, 0.18, 12, 0.161)
            lantern(e.g, p + Z * 0.13, 0.129, e.a - 0.147)
            e.glow(x, y + 0.65, 0.349, 12.74, 0.116)
        e.route([(-14.81, 11.58, 0.002), (-11.76, 10.86, 0.002), (-8.94, 10.10, 0.002)], 1.232)
        e.route(
            [
                (1.5, 8.43, 0.002),
                (6, 7.53, 0.002),
                (10.5, 6.73, 0.002),
                (15, 5.94, 0.002),
                (19.5, 5.23, 0.002),
                (24, 4.53, 0.002),
                (28.5, 3.75, 0.002),
            ],
            1.232,
        )
        for j in range(7):
            e.light(j * 7 - 20.0, 1.027, 0.747, 213, 1.55, (j * 7 - 20.0, 1.277, 4.73))
    if i == 16:
        e = Ent(S, (649.551, -14.13, 0.023), 0, i)
        e.pine(-4.283, -2.916, 6.449, large=True)
        e.pine(11.367, -3.181, 4.167)
        e.wash([-5.966, -1.0, 3.785, 8.01, 12.17, 16.326], 0, 6.13, 243)
        e.hung(
            [(x, 0.015, 8.26) for x in [-5.004, -0.686, 3.994, 8.32, 12.70, 17.011]],
            0.568,
            0.777,
            0.089,
            0.452,
        )
        e.route(
            [
                (-24.28, -25.048, -0.049),
                (-20.2, -24.95, -0.049),
                (-16.1, -24.906, -0.049),
                (-12.11, -24.81, -0.049),
                (-8.07, -24.71, -0.049),
                (-4.06, -24.601, -0.049),
            ],
            0.606,
        )
    if i == 17:
        e = Ent(S, (751.18, 59.406, 0.02), 0, i)
        e.pine(-10.076, -4.78, 7.977, large=True)
        e.pine(10.895, -4.954, 5.217)
        e.path((-5.93, -6.356), (-5.93, -17.674), 4, 0.816, True)
        e.path((5.93, -6.356), (5.93, -17.674), 4, 0.816, True)
        # Keep the school seal and the opening clear
        e.hung(
            [
                (x, y, 8.403, y + 0.838)
                for x, y in [
                    (-20.9, -0.414),
                    (-16.7, -0.195),
                    (-12.5, -0.402),
                    (-8.4, -0.195),
                    (-4.2, -0.411),
                    (0, -0.195),
                    (4.2, -0.4),
                    (8.4, -0.195),
                    (12.5, -0.409),
                    (16.7, -0.195),
                    (20.9, -0.397),
                ]
            ],
            0.418,
            0.534,
            0.086,
        )
        e.wash([-9.367, -4.731, 4.73, 9.386], 0, 6.572, 331, offset=2.292)
        e.wash([-12.38, 12.38], 0.003, 6.572, 262, offset=2.264)
        e.light(0, -7.463, 4.983, 383, 3.97, (0.0, 0.054, 5.443), (1.0, 0.701, 0.414), 1.57)
        for j in range(25):
            a = tau * j / 25
            p = polar(a) * 7.66 + V((-0.025, -37.416, 0.021))
            lantern(e.g, e.at(*p), 0.128, a)
            if j % 2 == 0:
                e.glow(p.x, p.y, 0.46, 12.523, 0.273)
    if i == 18:
        e = Ent(S, (838.0, -14.023, 0.021), 0, i, True)
        e.pine(-12.73, -3.654, 7.647)
        e.pine(11.857, -3.217, 6.273)
        e.wash(list(range(-19, 21, 5)), 0, 6.561, 271)
        e.hung(
            [
                (x, -0.092, 8.43)
                for x in [-20.67, -16.38, -12.15, -7.92, -3.68, 0.554, 4.789, 9.019, 13.245, 17.481]
            ],
            0.653,
            0.766,
            0.11,
            0.488,
        )
        # End the waterside line at the stone viewing terrace.
        e.route(
            [
                (-31.0, -24.99, -0.047),
                (-26.0, -25.29, -0.047),
                (-21.0, -25.79, -0.047),
                (-16.0, -26.09, -0.047),
                (-10.22, -26.768, -0.047),
                (-6.0, -27.49, -0.047),
                (-1.98, -28.42, -0.047),
            ],
            1.177,
        )
    return e

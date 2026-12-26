"""Engineering link roofs. Respect existing columns, masonry and passage clearances."""

from math import sqrt, tau

from geometry import Solid, drop, finish, line, mat, one


def cassette(b, x, y, z, w, d, h):
    light = finish("机柜浅灰", "c8cbd0", 0.36, 0.32)
    gray = finish("机柜侧栅", "6c7682", 0.39, 0.41)
    dark = finish("机柜阴影", "2e363c", 0.63, 0.21)
    with b.at(x, y, z):
        for sg in (-1, 1):
            b.box(gray, sg * w * 0.373, 0, 0.092, 0.106, d + 0.192, 0.19)
        b.box(light, 0, 0, h / 2 + 0.17, w, d, h)
        for sg in (-1, 1):
            b.box(dark, 0, sg * d * 0.5, 0.18 + 0.48 * h, w * 0.893, 0.031, h * 0.777)
            for j in range(1, 10):
                b.box(
                    gray,
                    0,
                    sg * (d * 0.5 + 0.018),
                    0.18 + h * (0.096 + 0.076 * j),
                    w * 0.907,
                    0.044,
                    h * 0.029,
                )
        b.box(gray, 0, 0, h + 0.173, w + 0.046, d + 0.038, 0.052)
        n = 2 if w > 1.66 else 1
        r = 0.392 * min(d, w / n)
        for j in range(n):
            x0 = (j + 0.5 - n * 0.5) * w / n
            with b.at(x0, 0, h + 0.194):
                b.cyl(dark, (0, 0, 0), (0, 0, 0.019), r, 24)
                b.ring(light, r * 0.989, r * 1.097, 0.004, 0.061, 24)
                b.cyl(gray, (0, 0, 0.013), (0, 0, 0.083), r * 0.218, 12)
                for k in range(5):
                    with b.at(a=k * tau / 5):
                        b.box(gray, r * 0.517, 0, 0.033, 0.653 * r, r * 0.16, 0.036)
                for k in range(-3, 4):
                    b.box(
                        light,
                        0,
                        k * r * 0.246,
                        0.073,
                        r * 2.06 * sqrt(1 - (0.246 * k) ** 2),
                        0.023,
                        0.021,
                    )


def bridge(s):
    for first, pat, n, alias in [
        (True, "跨路低翼 .*屋面", 32, "工三至工二"),
        (False, "折翼  /  屋面", 26, "工二至工一"),
    ]:
        o = one(s, pat)
        me = o.data
        assert len(me.vertices) == (4032 if first else 3536)
        L = me.vertices[1].co.x - 0.043
        D = me.vertices[2].co.y - 0.04
        z = me.vertices[4].co.z
        assert abs(L - (33.59 if first else 27.551)) < 0.002
        old = mat(o, "镀锌风管")
        # The roof slab is retained. Remove both repetitive fan rows and the solid parapets.
        drop(o, lambda f: f.index >= 6)
        b = Solid()
        edge = finish("连楼石墨铝框", "303741", 0.35, 0.46)
        glass = finish("连楼浅灰夹板", "88979e", 0.23, 0.42)
        tile = finish("连楼红陶端头", "963e38", 0.48, 0.18)
        dark = finish("连楼压槽", "52585c", 0.54, 0.24)
        cover = finish("设备挡板", "596676", 0.41, 0.22)
        riser = finish("泛水浅灰", "c1c1be", 0.49, 0.23)
        with b.at(z=z):
            for sign in [-1, 1]:
                b.box(dark, sign * (L - 0.117), 0, 0.295, 0.254, 2 * D - 0.381, 0.64)
                y = sign * (D - 0.19)
                b.box(edge, 0, y, 0.102, L * 2, 0.333, 0.228)
                b.box(edge, 0, y, 0.865, L * 2, 0.282, 0.106)
                step = 2 * L / n
                for tip in [-1, 1]:
                    b.box(edge, tip * (L - step * 0.248), y, 0.519, step * 0.503, 0.127, 0.624)
                for j in range(n):
                    x = -L + (j + 0.5) * step
                    # Uprights follow the pitch of the existing red vertical fins.
                    b.box(edge, x, y, 0.488, 0.299, 0.266, 0.727)
                    b.box(edge, x, y + sign * 0.107, 0.928, 0.519, 0.774, 0.099)
                    # Sloping terracotta cap above each old pilaster.
                    b.loft(
                        tile,
                        [
                            (x + dx, y - sign * 0.194, zz)
                            for dx, zz in [
                                (-0.255, 0.746),
                                (0.255, 0.746),
                                (0.255, 1.006),
                                (-0.255, 1.006),
                            ]
                        ],
                        [
                            (x + dx, y + sign * 1.495, zz)
                            for dx, zz in [
                                (-0.255, 0.748),
                                (0.255, 0.748),
                                (0.255, 0.808),
                                (-0.255, 0.808),
                            ]
                        ],
                    )
                    if j == n - 1:
                        continue
                    b.box(glass, x + step / 2, y, 0.517, step - 0.296, 0.067, 0.612)
                    b.box(edge, x + step / 2, y, 0.516, 0.057, 0.119, 0.631)
            for x in line(-L + 0.95, L - 0.95, round(L / 1.92)):
                b.box(riser, x, 0, 0.003, 0.028, 2 * D - 0.727, 0.009)
            for y in (-4.35, 4.35):
                b.box(dark, 0, y, 0.003, L * 2 - 0.624, 0.055, 0.012)
            # Image orientation: the long link goes from building 3 (-X) towards building 2 (+X).
            runs = (
                [(-25.4, 8.4), (0.22, 7.2), (22.9, 11.25)]
                if first
                else [(-18.6, 5.8), (-0.85, 6.4), (17.6, 6.1)]
            )
            for j, (x, w) in enumerate(runs):
                y = (-1 if first else 1) * 0.92
                for sgn in (-1, 1):
                    b.box(dark, x, y + sgn * 0.644, 0.078, w, 0.159, 0.171)
                b.box(cover, x, y, 0.636, w, 1.453, 0.931)
                b.box(old, x, y, 1.124, w + 0.052, 1.526, 0.085)
                for xx in line(x - w * 0.5 + 0.079, x + w * 0.5 - 0.079, round(w / 1.605) + 1):
                    b.box(edge, xx, y, 1.173, 0.047, 1.545, 0.031)
                    for sg in (-1, 1):
                        b.box(dark, xx, y + sg * 0.734, 0.657, 0.047, 0.036, 0.886)
                # Staggered pair / triple condensers along the two access spines.
                count = (3, 2, 2)[j] if first else (2, 2, 1)[j]
                for k in range(count):
                    cassette(b, x + (k - (count - 1) * 0.5) * 1.674, -y * 1.436, 0, 1.336, 1.218, 1.153)
                cassette(b, x + (0.956 + w / 2) * (-1 if j != 2 else 1), y, 0, 1.22, 1.44, 1.271)
            for sign in [-1, 1]:
                y = sign * 2.387
                b.box(old, 0, y, 0.317, 2 * L - 0.786, 0.316, 0.342)
                for x in line(-L + 0.688, L - 0.688, round(L * 0.766)):
                    b.box(dark, x, y, 0.092, 0.174, 0.459, 0.186)
                    b.box(riser, x, y, 0.49, 0.066, 0.376, 0.054)
        b.finish(o, alias + " · 连楼女儿墙与设备带")

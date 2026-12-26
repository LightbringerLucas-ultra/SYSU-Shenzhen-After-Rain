"""East teaching court and Humanities precinct. Geometry is local to each respective roof."""

from math import atan2, pi

from engineering import cassette
from geometry import Solid, X, Y, Z, finish, line, one
from mathutils import Vector as V


def annexe(s):
    o = one(s, "东区教学楼 1 栋  /  屋面")
    # Align to the southern end of the 20 m wide wing, not to the skewed map pixels.
    b = Solid()
    d = 16.42
    w = 19.686
    h = 6.215
    stone = finish("东教砂岩板", "d8c6b0", 0.67, 0.04)
    lip = finish("东教滴水线", "ede0ca", 0.51, 0.04)
    grout = finish("东教凹缝", "93877b", 0.79, 0.08)
    deck = finish("东教平顶面层", "bdbbb6", 0.72, 0.04)
    base = finish("东教勒脚", "aca397", 0.71, 0.04)
    frame = finish("东教栏杆", "48484b", 0.34, 0.5)
    black = finish("东教风口背板", "47443d", 0.65, 0.14)
    vent = finish("东教通风铝板", "bdae98", 0.47, 0.27)
    with b.at(-28.22, 173.53, 0, atan2(-44.93, 36.02)):
        # A low plinth is sunk into the granite plaza. The service wall abuts the existing wing.
        b.box(grout, (d + 0.52) * 0.5, 0, (h - 0.29) / 2, d - 0.52, w - 0.18, h + 0.13)
        b.box(base, (d + 0.46) * 0.5, 0, 0.196, d - 0.32, w + 0.055, 0.49)
        b.box(lip, (d + 0.46) * 0.5, 0, h - 0.178, d - 0.18, w + 0.175, 0.26)
        b.box(deck, (d + 0.49) * 0.5, 0, h - 0.074, d - 0.365, w + 0.063, 0.142)
        for site in [0, -1, 1]:
            if site == 0:
                cx, cy, L, ang = d, 0, w, pi * 0.5
            else:
                cx, cy, L, ang = (d + 0.59) / 2, site * w / 2, d - 0.59, pi if site == 1 else 0.0
            with b.at(cx, cy, 0, ang):
                # Two banks of recessed ventilation and a continuous stone head.
                n = 12 if site else 14
                pitch = L / n
                for j in range(n):
                    x = (j + 0.5) * pitch - L / 2
                    for t in range(6):
                        if ((site == 1 and 4 <= j < 8) or (site == -1 and 3 <= j < 9)) and 2 <= t < 5:
                            continue
                        b.box(stone, x, 0.033, 0.426 + (t + 0.5) * 0.923, pitch - 0.014, 0.125, 0.911)
                if site:
                    ng = 4 if site > 0 else 6
                    b.box(black, 0, 0.048, 3.656, ng * pitch, 0.092, 2.774)
                    for j in range(ng + 1):
                        b.box(vent, (j - ng * 0.5) * pitch, -0.011, 3.657, 0.066, 0.136, 2.783)
                    for z in line(2.334, 4.975, 21):
                        b.block(
                            vent,
                            (0, -0.009, z),
                            X * (ng * pitch - 0.025),
                            Y * 0.117 + Z * 0.076,
                            -Y * 0.022 + Z * 0.034,
                        )
                b.box(base, 0, 0.105, h + 0.069, L - 0.073, 0.213, 0.159)
                b.box(lip, 0, 0.105, h + 0.162, L - 0.052, 0.246, 0.06)
                for x in line(-L / 2 + 0.12, L / 2 - 0.12, round(L / 1.43) + 1):
                    b.box(frame, x, 0.118, h + 0.535, 0.044, 0.046, 0.737)
                for z in (0.403, 0.638, 0.881):
                    b.box(frame, 0, 0.123, h + z, L - 0.183, 0.043, 0.041)
        for i in range(1, 9):
            b.box(base, d * i / 9, 0, h - 0.001, 0.018, w - 0.392, 0.008)
        for y in line(-8, 8, 9):
            b.box(base, (d + 0.737) / 2, y, h - 0.001, d - 0.989, 0.016, 0.009)
        for j in range(5):
            cassette(b, 2.08 + 1.52 * j, -7.921, h, 1.14, 1.087, 1.192)
        with b.at(14.61, 8.05, h):
            b.box(black, 0, 0, 0.359, 2.567, 2.421, 0.74)
            b.box(deck, 0, 0, 0.776, 2.64, 2.493, 0.123)
            for j in range(4):
                b.box(frame, 0, 1.222, 0.152 + 0.157 * j, 2.58, 0.039, 0.041)
    b.finish(o, "东教一 · 砖塔旁平顶附楼")


def service_panels(s):
    # Surveyed end bay next to the elevated connection leading to the Humanities precinct.
    for e, alias, x0, x1, y, half, dz, skew, cols, rows in [
        ("教学楼 3 栋  /  屋面", "东教三", -25.642, -16.790, 62.13, 9.16, 25.629, -1.0, 4, 8),
        ("文学园 2 栋  /  屋面", "文二", 1.996, 18.463, -0.31, 5.486, 21.319, 0.33235, 8, 4),
    ]:
        o = one(s, e)
        mat1 = finish("采光盖板青灰", "8aa8ae", 0.246, 0.4)
        mat2 = finish("屋面分段盖板", "989b90", 0.49, 0.32)
        rail = finish("采光板压条", "bcc6bc", 0.33, 0.56)
        seal = finish("采光板密封条", "394b4a", 0.48, 0.23)
        b = Solid()

        def pt(t, u, z, *, x0=x0, x1=x1, alias=alias, half=half, skew=skew, y=y, dz=dz):
            # Roof beams fan slightly as they approach each fold. Match the surveyed skew.
            x = x0 + (x1 - x0) * t
            gain = (x + (34.494 if alias == "东教三" else 26.824)) / (
                48.674 if alias == "东教三" else 49.404
            )
            return V((x + u * half * skew * gain, y + u * half, dz + z))

        # Set panels just above the raised top flanges. Preserve the equipment below.
        for k in range(cols + 1):
            a = pt(k / cols, -1, 0.042)
            p = pt(k / cols, 1, 0.042)
            b.beam(rail, a, p, 0.119 if k % 2 == 0 else 0.076, 0.11)
        for j in range(rows + 1):
            u = j * 2 / rows - 1
            b.beam(rail, pt(0, u, 0.066), pt(1, u, 0.066), 0.082, 0.095)
        for k in range(cols):
            for j in range(rows):
                U = [j * 2 / rows - 1, (j + 1) * 2 / rows - 1]
                P = [pt((k + x) / cols, U[q], 0.039) for x, q in [(0, 0), (1, 0), (1, 1), (0, 1)]]
                c = sum(P, V()) / 4
                b.loft(seal, [p.lerp(c, 0.015) - 0.031 * Z for p in P], [p.lerp(c, 0.015) for p in P])
                b.loft(
                    mat1 if alias == "东教三" else mat2,
                    [p.lerp(c, 0.028) for p in P],
                    [p.lerp(c, 0.028) + 0.028 * Z for p in P],
                )
        b.finish(o, alias + " · 分跨屋面盖板")

"""Layered physical masks: local growth of feather ice, pressure lines and capillary air."""

import random
from math import cos, pi, sin

import cv2
import numpy as np
from lattice import blur, clip, cloud, save, setsize


def main():
    W, H = 3840, 3000
    setsize(W, H)
    r = random.Random(72284)
    U = r.uniform
    # 8 pixels / mm. Coordinates below in mm.
    feath = np.zeros((H, W), "uint8")
    bub = np.zeros_like(feath)
    fract = np.zeros_like(feath)

    def px(z):
        return (int(8 * (240 + z.real)), int(8 * (232 + z.imag)))

    def vec(a):
        return complex(cos(a), sin(a))

    def plot(img, A, B, w, tone):
        cv2.line(img, px(A), px(B), int(tone), max(1, round(w)), cv2.LINE_AA)

    def crack(A, B, weight=1.0, lum=0.8, deep=0):
        D = B - A
        length = abs(D)
        if length < 0.62:
            plot(fract, A, B, U(0.64, 1.54) * weight, 255 * lum)
            return
        C = A + 0.5 * D + 1j * D * U(-0.063, 0.063)
        crack(A, C, weight, lum, deep + 1)
        crack(C, B, weight * 0.975, lum * 0.983, deep + 1)
        if deep < 3 and length > 13 and r.random() < 0.44:
            crack(
                C,
                C + D * vec(r.choice([-1, 1]) * U(0.57, 1.51)) * U(0.093, 0.347),
                weight * 0.53,
                lum * 0.87,
                4,
            )

    def floe(z, a, length, brightness=1.0, w=1.0):
        # A stress fissure changes direction in short, straight pieces.
        while length > 0:
            L = min(length, U(1.1, 23.0))
            v = z + L * vec(a)
            crack(z, v, w, brightness)
            z = v
            length -= L
            w *= 0.974
            brightness *= 0.936
            a += U(-0.46, 0.412)

    for z, a, l in [
        (complex(17.0, -40.0), -1.201, 174),
        (complex(-12, -215), 0.9961, 143),
        (complex(180.0, -51), 3.61, 139),
        (complex(-138, -145), 0.216, 136),
        (complex(-133, -83), 0.114, 68),
        (complex(147, 77.0), -1.94, 150),
    ]:
        floe(z, a, l, 0.9, 1.73)
    for k in range(66):
        floe(complex(U(-188, 188), U(-201, 78)), U(-pi, pi), U(7.0, 75.0), U(0.2, 0.76), U(0.42, 1.08))

    def feather(C, a, length, base):
        bend = U(-0.97, 1.17)
        u = vec(a)
        count = max(9, round(length * 2.32))
        old = C
        for j in range(1, count + 1):
            t = j / count
            u = vec(a + bend * t)
            p = old + u * length / count
            plot(feath, old, p, 2.5 * (1 - t), base * U(0.8, 1.0))
            # The optical axis follows each patch, never a repeated snowflake.
            for sign in (-1, 1):
                if r.random() > 0.72:
                    continue
                theta = a + bend * t + sign * U(0.71, 1.048)
                d = length * 0.175 * (1 - t) ** 0.689 * U(0.123, 1.8) * (0.72 + 0.22 * sin(pi * t))
                B = p + vec(theta) * d
                plot(feath, p, B, U(0.42, 1.31), base * U(0.39, 1.0))
                if d > 1.1 and r.random() < 0.47:
                    for y in np.arange(0.22, 0.88, 0.174):
                        sub = p + y * (B - p)
                        k = vec(theta + sign * U(0.61, 0.97))
                        plot(
                            feath,
                            sub,
                            sub + k * d * U(0.12, 0.34) * (1.0 - y),
                            1.0,
                            base * U(0.44, 0.9),
                        )
            old = p

    for x, y, n, s in [
        (113.0, -47.0, 75, 1.0),
        (92.0, 13.0, 57, 0.846),
        (-64.0, -108.0, 76, 1.1),
        (-20.0, -163.0, 55, 0.88),
        (-119.0, -49.0, 39, 1.2),
        (-87, -187, 41, 0.86),
        (6, -89, 21, 0.69),
        (132, -147, 58, 1.04),
        (49, -11, 13, 0.77),
        (87.0, -118.0, 31, 0.853),
        (135.0, 82.0, 36, 1.1),
    ]:
        a = U(-pi, pi)
        for i in range(n):
            z = complex(x + r.gauss(0, 11.0), y + r.gauss(0, 9.6))
            feather(z, a + U(-0.62, 0.732), s * (3.0 + U(0, 1) ** 2 * 38), U(69, 201))
    for j in range(118):
        c = complex(U(-190, 190), U(-223, 92))
        feather(c, U(-pi, pi), U(2.0, 13.0), U(39.0, 168.0))

    # Micro-bubbles stretch and string out along the growth direction.
    def air(c, rad, g):
        center = px(c)
        rr = round(rad * 8)
        a1 = max(1, rr)
        a2 = max(1, round(rr * U(0.639, 0.996)))
        theta = U(0, 180)
        cv2.ellipse(bub, center, (a1, a2), theta, 0, 360, int(103 * g), -1, cv2.LINE_AA)
        cv2.ellipse(bub, center, (a1, a2), theta, 0, 360, int(206 * g), 1, cv2.LINE_AA)
        if rr >= 4:
            cv2.ellipse(
                bub, center, (a1, a2), theta, -theta + 194, -theta + 274, int(248 * g), 1, cv2.LINE_AA
            )

    for j in range(296):
        C = complex(U(-225, 225), U(-217, 112))
        phi = U(-pi, pi)
        s = U(0.41, 1.19)
        n = r.randint(9, 59)
        drift = U(0.081, 0.95)
        for k in range(n):
            c = C + vec(phi) * complex(drift * k, r.gauss(0, 3.0))
            air(c, (0.052 + 0.589 * r.random() ** 5.66) * s, U(0.26, 1.0))
        if j % 3 == 0:
            air(C, U(0.53, 1.52), U(0.66, 1.0))
    mark = blur(fract, 0.635).astype("f") / 255
    feathering = blur(feath, 0.6).astype("f") / 255
    silhouette = clip(
        0.45
        + 0.117 * cloud(428)
        + 0.075 * cloud(171, 1.7)
        + 0.053 * cloud(55, 0.55)
        + 0.039 * cloud(19)
        + 0.039 * cloud(3.0)
        + 0.055 * cloud(1.2)
    )
    milk = blur(feathering, 5.5)
    soot = clip(
        feathering * clip(0.31 + 0.51 * cloud(39) + 0.41 * cloud(5)) * 0.87 + milk * 0.29 + mark * 1.43
    )
    save(
        "cleavage",
        soot,
        blur(bub, 0.475).astype("f") / 255,
        clip(silhouette + 0.223 * milk + 0.117 * mark),
    )


if __name__ == "__main__":
    main()

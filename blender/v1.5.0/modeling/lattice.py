"""Build surface scalar fields at physical scale for the Cycles micro-shaders.
No screen-space imagery and no camera-projected textures."""

import random
from math import pi, sin

import cv2
import numpy as np
from botanical import half, texcoord, vein
from fieldio import folder, png

cv2.setNumThreads(4)

rng = np.random.default_rng(5420801)
H = W = 0


def setsize(w, h):
    global H, W
    H = h
    W = w


def cloud(span, elong=1.0, offset=0.0):
    a = rng.normal(0.0, 1.0, (max(3, round(H / span)), max(3, round(W / span / elong)))).astype("f")
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC) + offset


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def clip(a):
    return np.clip(a, 0.0, 1.0)


def save(name, *channels):
    a = np.stack([np.rint(clip(x) * 255).astype("uint8") for x in channels[::-1]], axis=2)
    # The physical +y axis points up in both the UV set and the object frame.
    png(folder / (name + ".png"), a[::-1], [16, 4])
    print("FIELD", name, W, H, flush=True)


def reticulate(spacing):
    sites = np.ones((H, W), np.uint8)
    y = rng.integers(H, size=int(H * W / spacing**2))
    x = rng.integers(W, size=len(y))
    sites[y, x] = 0
    dist, cell = cv2.distanceTransformWithLabels(sites, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ed = ((np.roll(cell, 1, axis=1) != cell) | (np.roll(cell, 1, axis=0) != cell)).astype("f")
    return blur(ed, 0.685)


def leaf():
    setsize(2520, 1434)
    r = random.Random(9074)
    U = r.uniform

    def pix(p):
        return tuple(int(round(x * (n - 1))) for x, n in zip(texcoord(*p), (W, H)))

    ribs = np.zeros((H, W), "uint8")

    def segment(p, q, w, v):
        cv2.line(ribs, pix(p), pix(q), int(v), max(1, round(w)), cv2.LINE_AA)

    for s in (-1, 1):
        for j in range(11):
            main = lambda t: vein(j, s, t)
            for k in range(14):
                t = (k + U(0.11, 0.89)) / 15
                x, y = main(t)
                sign = -1 if k % 2 else 1
                dx = sign * U(0.019, 0.055)
                dy = s * U(0.052, 0.185)
                for i in range(13):

                    def point(u):
                        return (
                            x + dx * u + 0.006 * sin(u * 5.9) * sin(pi * u),
                            y + dy * u**1.18 + 0.018 * sin(5 * u),
                        )

                    if i:
                        segment(point((i - 1) / 12), point(i / 12), 2.1 if i < 4 else 1, 99 - i * 4)
            for l in range(1, 53):
                segment(main((l - 1) / 52), main(l / 52), 5 * (1 - l / 57) + 1, 213 - l)
    for j in range(1, 221):
        segment(((j - 1) / 220, 0), (j / 220, 0), 20 * (1 - j / 224) + 2, 244)
    X = np.arange(W, dtype="f")[None, :] / W
    Y = np.arange(H, dtype="f")[:, None] / H
    extent = np.array([half(x) for x in X[0]], dtype="f")[None, :]
    edge = clip((np.abs(Y - 0.5) * 0.051 - extent + 0.00195) / 0.0025)
    sen = (
        cloud(324)
        + 0.49 * cloud(116)
        + 0.36 * cloud(43)
        + 0.188 * cloud(12)
        + 0.174 * cloud(3.3)
        + 0.061 * cloud(1)
    )
    rot = np.zeros_like(ribs)
    for k in range(574):
        x, y = r.randrange(W), r.randrange(H)
        big = r.random() ** 5
        w = 1 + int((10 if k < 490 else 29) * big)
        cv2.ellipse(
            rot,
            (x, y),
            (w, max(1, round(w * U(0.38, 1.13)))),
            U(0, 180),
            0,
            360,
            r.randrange(68, 231),
            -1,
            cv2.LINE_AA,
        )
    ware = rot.astype("f") / 255
    spotting = clip(
        0.88 * ware
        + 0.339 * blur(ware, 8)
        + clip((sen - 1.118) * 0.587)
        + edge * 0.892
        + 0.058 * cloud(1.6)
    )
    line = blur(ribs, 0.95).astype("f") / 255
    net = reticulate(13.3)
    ridge = clip(line + net * 0.26 + blur(line, 4.1) * 0.3)
    yellow = clip(0.572 + 0.14 * sen - 0.20 * edge + 0.057 * cloud(5, 1.31) + 0.085 * (1 - X))
    save("venation", ridge, spotting, yellow)


if __name__ == "__main__":
    leaf()

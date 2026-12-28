"""Object-space meniscus field, stored with the mesh and read in the moving leaf's frame."""

import cv2
import numpy as np
from botanical import xyh
from lattice import blur, clip, save, setsize


def build():
    w, h = 3072, 1920
    setsize(w, h)
    step = 0.000066
    mask = np.zeros((h, w), "uint8")
    wet = np.zeros_like(mask)

    def pos(x, y):
        return round(x / step + w / 2), round(y / step + h / 2)

    def cvt(p):
        return pos(*p[:2])

    border = [
        xyh(t, b)
        for b in (-1, 1)
        for t in np.linspace(0.0 if b < 0 else 1.0, 1.0 if b < 0 else 0.0, 641)
    ]
    cv2.fillPoly(mask, [np.array([cvt(p) for p in border])], 255)
    stem = [
        (-0.0635, -0.00253),
        (-0.0611, -0.00164),
        (-0.0537, -0.00073),
        (-0.0496, -0.00027),
        (-0.0448, 0),
    ]
    cv2.polylines(mask, [np.array([cvt(p) for p in stem])], False, 255, 15)
    for a in [
        *border,
        (-0.0611, -0.00164, 0.00114),
        (-0.0537, -0.00073, 0.000265),
        (-0.0496, -0.00027, 0.0007),
    ]:
        x, y, z = a
        cv2.circle(wet, cvt(a), 7, round((1.0 - clip((z - 0.00012) / 0.0031)) ** 1.6 * 255), -1)
    d = (
        cv2.distanceTransform(255 - mask, cv2.DIST_L2, 5) - cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    ) * step
    d = blur(d, 2.87)
    a = (
        blur(cv2.dilate(wet, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (95, 95))), 14).astype("f")
        / 255.0
    )
    lip = clip(np.exp(-abs(d) / 0.00145) * (0.104 + 0.896 * a))
    gap = np.exp(-abs(d) / 0.0023)
    tail = clip(0.5 + 0.41 * np.sin(abs(d) / 0.0016) * np.exp(-abs(d) / 0.0065))
    # A flat border guarantees that texture extension cannot pull a highlight
    # along the water beyond the tip of the stem.
    slope = clip((0.031 - np.maximum(d, 0)) / 0.016)
    slope = slope * slope * (3 - 2 * slope)
    save("contact", lip * slope, gap * slope, (tail - 0.5) * slope + 0.5)


if __name__ == "__main__":
    build()

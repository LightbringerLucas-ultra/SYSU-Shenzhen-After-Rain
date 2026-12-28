"""Thin sheet with a wind-sheltered cove for the leaf, attached to the actual puddle bank."""

import json
from math import cos, sin

import cv2
import mapbox_earcut as ear
import numpy as np
from fieldio import banks, folder, gray, store_mesh
from lattice import blur, clip, cloud, save, setsize
from scipy.interpolate import PchipInterpolator


def geometry():
    meta = json.loads((banks / "banks.json").read_text("utf8"))["65"]
    shore = gray(banks / "bank65.png")[::-1].copy()
    x0 = meta["origin"][0]
    y0 = meta["origin"][1] + 125.77
    w, h = meta["size"]
    size = (5092, 5526)
    W, H = size
    setsize(W, H)
    X = (np.arange(W, dtype="f") + 0.5)[None, :] * (w / W) + x0
    Y = (np.arange(H, dtype="f") + 0.5)[:, None] * (h / H) + y0
    depth = blur(
        cv2.resize(shore.astype("f") * (0.99 / 255), size, interpolation=cv2.INTER_CUBIC), 3.68
    )
    d = (
        0.195
        + 0.033 * cloud(252)
        + 0.016 * cloud(115)
        + 0.006 * cloud(33)
        + 0.0031 * cloud(13)
        + 0.0014 * cloud(3)
    )
    low = d - depth
    # Local ice line recedes around the bent petiole: no detached floes.
    sl = [
        (-0.39, 0.061),
        (-0.302, 0.018),
        (-0.25, 0.018),
        (-0.18, 0.001),
        (-0.14, -0.012),
        (-0.112, -0.032),
        (-0.088, -0.047),
        (-0.061, -0.0515),
        (-0.029, -0.056),
        (0.005, -0.048),
        (0.047, -0.014),
        (0.067, 0.054),
        (0.092, 0.059),
        (0.133, 0.094),
        (0.164, 0.119),
        (0.197, 0.109),
        (0.254, 0.04),
        (0.318, -0.014),
        (0.382, 0.062),
    ]
    ys = PchipInterpolator(*zip(*sl), extrapolate=True)(X).astype("f")

    def weight(p):
        v = clip(p)
        return v * v * (3.0 - 2.0 * v)

    feather = weight((0.365 - abs(X)) / 0.116) * weight((0.24 - Y) / 0.087)
    near = (
        ys
        - Y
        + 0.006 * cloud(52, 0.72)
        + 0.00326 * cloud(23, 0.83)
        + 0.00189 * cloud(8, 0.44)
        + 0.0007 * cloud(2.9)
    )
    source = low * (1.0 - feather) + near * feather
    mask = np.uint8((source > 0) & (depth > 0.0022))
    # Resolve one connected ice shelf. The perimeter and large opening use the actual occupied basin.
    n, L, T, cent = cv2.connectedComponentsWithStats(mask, 8)
    mask = (L == 1 + T[1:, 4].argmax()).astype("uint8")
    del L, source, near, low, depth
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    cc, hh = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    nmax = max(range(len(cc)), key=lambda j: cv2.contourArea(cc[j]))
    ids = [nmax] + [
        i
        for i in range(len(cc))
        if hh[0, i, 3] == nmax and cv2.contourArea(cc[i]) > 0.00021 * W / w * H / h
    ]
    paths = []
    edges = []
    starts = []
    a = 0
    for count, j in enumerate(ids):
        p = cc[j][:, 0, :].reshape(-1, 2).astype("f")
        # Closed curve smoothing before simplification removes sampling stair steps down to the sub-mm scale.
        for _ in range(3):
            p = 0.5 * p + 0.25 * (np.roll(p, 1, 0) + np.roll(p, -1, 0))
        p = cv2.approxPolyDP(p, 0.384, True)[:, 0, :]
        if (cv2.contourArea(p, oriented=True) > 0) != (count == 0):
            p = p[::-1]
        q = (p + 0.5) * [w / W, h / H] + [x0, y0]
        vec = (np.roll(q, -1, 0) - np.roll(q, 1, 0))[:, [1, 0]] * [1.0, -1.0]
        vec = vec / np.maximum(1.0e-9, np.linalg.norm(vec, axis=1)[:, None])
        paths.append(q)
        starts.append(vec)
        idx = np.arange(len(q)) + a
        a += len(q)
        edges.append(np.column_stack((idx, np.roll(idx, -1))))
    ends = np.cumsum([len(p) for p in paths], dtype="uint32")
    p = np.ascontiguousarray(np.vstack(paths), dtype="d")
    A = ear.triangulate_float64(p, ends).reshape(-1, 3)
    assert len(A) > 100
    store_mesh(
        folder / "shell.npz",
        xy=p.astype("f"),
        v=np.vstack(starts).astype("f"),
        tri=A.astype("i"),
        edge=np.vstack(edges).astype("i"),
        ends=ends,
    )
    # Measure distance to the wet lip in metres. Channel 2 preserves a rounded edge.
    field = np.zeros((H, W), "uint8")
    cv2.fillPoly(field, [np.rint((q - [x0, y0]) * [W / w, H / h] - 0.5).astype("i") for q in paths], 1)
    distance = cv2.distanceTransform(field, cv2.DIST_L2, 5) * (w / W)
    water = cv2.distanceTransform(1 - field, cv2.DIST_L2, 5) * (w / W)
    inner = distance - water
    save("bank", inner / 0.038 + 0.5, inner / 0.007 + 0.5, distance / 0.238)
    # Reject any geometry within the moving leaf and stem footprint.
    from botanical import xyh

    bound = []
    for t in np.linspace(0.0001, 0.9999, 55):
        for b in (-1, 0, 1):
            xx, yy, _ = xyh(t, b)
            x = xx * cos(0.115) - yy * sin(0.115) - 0.056
            y = xx * sin(0.115) + yy * cos(0.115) + 0.002
            bound.append(inner[int((y - y0) * H / h), int((x - x0) * W / w)])
    print("MESH", len(A), len(p), ends, "leaf clearance", -max(bound), flush=True)
    assert max(bound) < -0.006


if __name__ == "__main__":
    geometry()

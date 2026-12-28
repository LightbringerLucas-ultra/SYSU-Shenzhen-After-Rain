"""Author island and ice shelf geometry on the real outlines of the ponds.
Precompute locally. Mesh and a packed mask travel with each staged .blend."""

import json

import cv2
import mapbox_earcut
import numpy as np
from fieldio import banks, folder, gray, png, store_mesh

cv2.setNumThreads(3)


def bank(i):
    info = json.loads((banks / "banks.json").read_text("utf8"))[str(i)]
    bankdata = gray(banks / f"bank{i}.png")[::-1]
    depth = bankdata.astype("f") * (info["influence"] / 255)
    h, w = depth.shape
    ox, oy = info["origin"]
    u = info["size"][0] / w
    small = i == 65
    # Each bank has a world-fixed freeze front plus occasional wind-swept rafts.
    rng = np.random.default_rng(171345 + i)

    def cloud(m, stretch=1.0):
        hh = max(2, int(h * u / m) + 1)
        ww = max(2, int(w * u / m / stretch) + 1)
        return cv2.resize(
            rng.standard_normal((hh, ww), dtype=np.float32), (w, h), interpolation=cv2.INTER_CUBIC
        )

    X = (np.arange(w, dtype="f") + 0.5) * u + ox
    Y = (np.arange(h, dtype="f")[:, None] + 0.5) * u + oy
    if small:
        width = (
            0.285
            + 0.073 * cloud(0.27)
            + 0.032 * cloud(0.068)
            + 0.016 * cloud(0.029)
            + 0.006 * cloud(0.011)
            + 0.0029 * cloud(0.004)
        )
        # An open depression under the icicle and the windward face of the leaf.
        cup = ((X + 0.034) / 0.149) ** 2 + ((Y + 125.667) / 0.129) ** 2
        width = width - 0.082 * np.exp(-cup * 1.86)
        # Unbroken meniscus behind the near leaf. Leave the middle of the
        # reflecting pool open in the composition.
        width += np.exp(-(((Y + 125.849) / 0.147) ** 2)) * (
            0.078 + 0.033 * np.sin(57 * X) + 0.049 * np.sin(21 * X - 1)
        )
        width -= np.clip((Y + 125.59) * 10, 0, 1).clip(0, 1) * np.clip((-Y - 124.25) * 5, 0, 1) * 0.08
        low = 0.003
    else:
        width = (
            3.54
            + cloud(13.85) * 1.23
            + cloud(4.2) * 0.584
            + cloud(1.62) * 0.349
            + cloud(0.493) * 0.209
            + 0.093 * cloud(0.183)
        ).clip(1.32, 6.1)
        low = 0.063
    if i == 15:
        width += np.exp(-(((X - 631) / 16) ** 2) - ((Y + 52) / 12) ** 2) * 0.49
        width += np.exp(-(((X - 845) / 21) ** 2) - ((Y + 44) / 10) ** 2) * 0.62
    # Fast ice, plus broken sheets on the leeward side.
    field = width - depth
    covered = np.uint8(field >= 0)
    if not small:
        # Ice pans form short, irregular windrows. Cut small clear spaces between slabs.
        groups = np.zeros((h, w), "uint8")

        def patch(a, b, r, angle):
            t = rng.uniform(0.31, 0.82) * r
            d = rng.uniform(-0.62, 0.62) + angle
            angles = np.array([0, 0.78, 1.64, 2.19, 3.0, 4.09, 4.97, 5.69]) + rng.uniform(
                -0.208, 0.208, 8
            )
            rr = rng.uniform(0.67, 1.21, 8)
            x = r * np.cos(angles) * rr
            y = t * np.sin(angles) * rr
            xx = (a + x * np.cos(d) - y * np.sin(d) - ox) / u - 0.5
            yy = (b + y * np.cos(d) + x * np.sin(d) - oy) / u - 0.5
            p = np.rint(np.stack((xx, yy), 1)).astype("i")
            cv2.fillPoly(groups, [p], 1)
            cv2.polylines(groups, [p], True, 0, 1)

        yc, xc = np.nonzero((field < -0.64) & (field > -3.2))
        for j in rng.choice(len(yc), max(12, int(np.count_nonzero(covered) * u * u / 58))):
            a = X[xc[j]]
            b = Y[yc[j], 0]
            ang = rng.uniform(0, np.pi)
            r = rng.uniform(0.65, 2.05)
            for k in range(rng.integers(4, 14)):
                patch(
                    a + r * rng.normal(),
                    b + r * rng.normal() * 0.66,
                    r * (1 if k == 0 else rng.uniform(0.115, 0.67)),
                    ang,
                )
        if i in (15, 9):
            for a, b, r in [
                (862.1, -125.8, 2.61),
                (867.7, -125.3, 1.87),
                (867.3, -117.85, 1.45),
                (877.9, -126.52, 3.1),
                (884.2, -115.4, 2.94),
                (872.5, -108.28, 1.52),
                (888.58, -104.76, 1.88),
                (895.6, -119.06, 2.427),
                (635, -45.4, 1.41),
                (822.2, -59.7, 2.46),
                (841.5, -67.56, 2.18),
            ]:
                for k in range(18):
                    patch(
                        a + r * rng.normal() * 0.742,
                        b + r * rng.normal() * 0.49,
                        r * (0.872 if not k else rng.uniform(0.103, 0.481)),
                        -0.32,
                    )
        covered |= groups & np.uint8(field < -0.27)
    else:
        # Thin angular fragments at a receding edge, only centimetres across.
        ys, xs = np.nonzero((field < -0.006) & (field > -0.045))
        for k in rng.choice(len(ys), 307):
            a = rng.uniform(0, np.pi)
            r = rng.uniform(0.002, 0.019) / u
            p = np.array(
                [
                    (xs[k] + r * np.cos(a + j), ys[k] + r * 0.77 * np.sin(a + j))
                    for j in (0.0, 1.49, 2.84, 4.61, 5.7)
                ]
            )
            cv2.fillPoly(covered, [p.astype("i")], 1)
    # Keep the original contact edge with masonry and the submerged side of the water surface.
    covered[depth <= low] = 0

    def quarry(mask):
        cc, hh = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        verts = []
        faces = []
        edges = []
        start = 0
        n = 0
        links = hh[0]
        for j, c in enumerate(cc):
            if links[j, 3] >= 0 or abs(cv2.contourArea(c)) < (9.5 if small else 3.45):
                continue
            contours = [c]
            k = links[j, 2]
            while k >= 0:
                if cv2.contourArea(cc[k]) > 16:
                    contours.append(cc[k])
                k = links[k, 0]
            shapes = []
            for ci, cn in enumerate(contours):
                pts = cv2.approxPolyDP(cn, 0.74 if cv2.contourArea(cn) > 80 else 0.49, True)[:, 0]
                if len(pts) < 3:
                    continue
                # CCW exterior, CW holes.
                if (cv2.contourArea(pts, oriented=True) > 0) != (ci == 0):
                    pts = pts[::-1]
                shapes.append(pts)
            if not shapes:
                continue
            pts = np.ascontiguousarray(np.vstack(shapes), dtype=np.float64)
            ends = np.cumsum([len(sh) for sh in shapes], dtype="uint32")
            tri = mapbox_earcut.triangulate_float64(pts, ends).reshape(-1, 3).astype("i")
            if not len(tri):
                continue
            g = pts[tri]
            signed = (g[:, 1, 0] - g[:, 0, 0]) * (g[:, 2, 1] - g[:, 0, 1]) - (
                g[:, 2, 0] - g[:, 0, 0]
            ) * (g[:, 1, 1] - g[:, 0, 1])
            assert np.min(signed) >= 0
            # Use area-weighted level per separate fragment. The underside lies below
            # the original water, so Cycles never sees two co-planar reflective skins.
            z0 = info["z"] + (0.00052 if small else 0.0162) * (
                0.78 + 0.22 * min(1.0, np.sum(signed) * u * u / (0.007 if small else 12))
            ) * rng.uniform(0.89, 1.14)
            v = np.column_stack(((pts + 0.5) * u + [ox, oy], np.full(len(pts), z0)))
            verts.append(v)
            faces.append(tri + start)
            for loop in shapes:
                ids = np.arange(start, start + len(loop))
                edges.append(np.column_stack((ids, np.roll(ids, -1))))
                start += len(loop)
            n += 1
        return (
            np.vstack(verts).astype("f"),
            np.vstack(faces).astype("i"),
            np.vstack(edges).astype("i"),
            n,
        )

    v, f, e, n = quarry(covered)
    store_mesh(folder / f"sheet{i}.npz", compress=True, v=v, f=f, e=e)
    # packed RGB: distance from land, distance to ice edge, organic rime.
    rim = cv2.distanceTransform(covered, cv2.DIST_L2, cv2.DIST_MASK_5) * u
    shells = np.uint8(np.clip(255 * rim / (0.065 if small else 1.28), 0, 255))
    frost = np.clip(
        126
        + cloud(0.031 if small else 1.43) * 41
        + cloud(0.014 if small else 0.54) * 26
        + cloud(0.006 if small else 0.221) * 19,
        0,
        255,
    ).astype("uint8")
    png(
        folder / f"shore{i}.png",
        np.stack([np.where(covered > 0, frost, 0), shells, bankdata], axis=2)[::-1],
        [cv2.IMWRITE_PNG_COMPRESSION, 7],
    )
    print(
        "MESH",
        i,
        n,
        len(v),
        len(f),
        len(e),
        round(float(np.sum(covered) / np.sum(bankdata > 0)), 4),
        flush=True,
    )


if __name__ == "__main__":
    for i in [65, 15, 9, 4, 55]:
        bank(i)

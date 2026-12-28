"""Facade lighting. Index by the true centre of each pane, never the shading point."""

import numpy as np


def attribute(mesh, field, kind, domain, items):
    a = mesh.attributes.get(field) or mesh.attributes.new(name=field, type=kind, domain=domain)
    a.data.foreach_set(
        "vector" if kind == "FLOAT_VECTOR" else "value",
        np.ascontiguousarray(items.flatten(), np.float32),
    )


def panes(s, glass):
    total = 0
    for o in s.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        m = o.data
        ids = [idx for idx, ma in enumerate(m.materials) if ma and ma.name in glass]
        if not ids or not len(m.polygons) or m.attributes.get("窗内景"):
            continue

        def read(seq, key, n=1, d="i"):
            v = np.empty(len(seq) * n, d)
            seq.foreach_get(key, v)
            return v if n == 1 else v.reshape(-1, n)

        mask = np.isin(read(m.polygons, "material_index"), ids)
        polys = np.flatnonzero(mask)
        if not len(polys):
            continue
        first = read(m.polygons, "loop_start")
        count = np.diff(first, append=len(m.loops))
        belongs = np.repeat(mask, count)
        v = read(m.loops, "vertex_index")[belongs]
        c = np.cumsum(count[polys])
        base = np.r_[0, c[:-1]]
        p = read(m.vertices, "co", 3, "f")[v]
        W = np.asarray(o.matrix_world)
        p = p @ W[:3, :3].T + W[:3, 3]
        lower = np.minimum.reduceat(p, base, axis=0)
        upper = np.maximum.reduceat(p, base, axis=0)
        ext = upper - lower
        cen = (lower + upper) * 0.5
        # consecutive rooms, two to four bays share a light circuit
        X, Y, Z = np.floor((cen + [0.922, 3.874, 0.766]) / [4.41, 5.12, 3.83]).T
        frac = lambda u: u - np.floor(u)
        H = frac(np.sin(X * 83.726 + Y * 13.745 + Z * 51.958 + 2.406) * 31459.958)
        Q = frac(np.sin(X * 17.952 + Y * 68.215 + Z * 38.952) * 18213.7857)
        energy = (0.02 + 0.755 * H + 0.35 * Q) * (H > 0.58) + 0.002
        energy *= np.clip((ext[:, 2] - 0.019) * 9, 0, 1)
        if "门厅" in o.name or "入口" in o.name:
            energy = np.maximum(energy, 0.34 * Q)
        if "攒尖、避雷带与采光天窗" in o.name:
            energy = np.where(cen[:, 2] > 86.0, 1.526, energy)
        seed = np.zeros((len(m.polygons), 3), "f")
        seed[polys, :] = np.column_stack((energy, Q, H))
        attribute(m, "窗内景", "FLOAT_VECTOR", "FACE", seed)
        uv = np.zeros((len(m.loops), 3), "f")
        ind = np.repeat(np.arange(len(polys)), count[polys])
        local = (p - lower[ind]) / np.maximum(ext[ind], 0.0001)
        uv[belongs, 0] = np.where(ext[ind, 0] > ext[ind, 1], local[:, 0], local[:, 1])
        uv[belongs, 1] = local[:, 2]
        uv[belongs, 2] = np.clip(ext[ind, 2], 0.1, 4)
        attribute(m, "窗内景 · 局部坐标", "FLOAT_VECTOR", "CORNER", uv)
        total += len(polys)
        m.update()
    print("Pane atlas", total, flush=True)


def lit(t, power, color, h, name):
    from look import N, calc, mix, noise, put, scaled, smooth, vec

    def attr(k):
        a = N(t, "Attribute", attribute_name=k)
        b = N(t, "SeparateXYZ")
        put(t, b.inputs[0], a.outputs["Vector"])
        return tuple(b.outputs)

    e, q, seed = attr("窗内景")
    u, v, height = attr("窗内景 · 局部坐标")
    g = N(t, "NewGeometry")
    z = vec(t, "DOT_PRODUCT", g.outputs["Incoming"], (0, 0, 1.0))
    # parallax of suspended lighting, an opaque lower sill, linen curtains and blind slats
    y = calc(t, "ADD", v, scaled(t, z, -0.24))
    low = smooth(t, y, -0.06, 0.49, 0.23, 0.86)
    upper = smooth(t, y, 0.66, 0.94, 1.0, 0.52)
    border = calc(
        t, "MULTIPLY", smooth(t, u, 0.00, 0.095, 0.66, 1.0), smooth(t, u, 0.86, 1.0, 1.0, 0.62)
    )
    gradient = calc(t, "MULTIPLY", low, calc(t, "MULTIPLY", upper, border))
    drape = calc(t, "MULTIPLY", smooth(t, u, 0.02, 0.22, 1, 0.0), smooth(t, q, 0.49, 0.66))
    bars = smooth(t, calc(t, "FRACT", scaled(t, v, 22.0)), 0.58, 1.0, 0.88, 0.54)
    fabric = mix(t, (1, 1, 1, 1), bars, smooth(t, q, 0.19, 0.21, 1.0, 0.0))
    rim = calc(t, "ABSOLUTE", calc(t, "SUBTRACT", y, scaled(t, q, 0.087, 0.735)))
    tube = smooth(t, rim, 0.006, 0.039, 1.52, 0)
    tube = calc(t, "MULTIPLY", tube, smooth(t, q, 0.29, 0.54))
    pat = calc(t, "ADD", calc(t, "MULTIPLY", gradient, fabric), tube)
    pat = calc(t, "MULTIPLY", pat, scaled(t, drape, -0.56, 1.0))
    # mottled partitions, shelf shadows
    detail = noise(t, vec(t, "MULTIPLY", g.outputs["Position"], (1.55, 1.55, 0.702)), 1.3, 2)
    pat = calc(t, "MULTIPLY", pat, smooth(t, detail, 0.27, 0.71, 0.57, 1.17))
    abl = calc(t, "MULTIPLY", scaled(t, e, 0.86 + 0.12 * (h % 4)), pat)
    if any(k in name for k in ("玻璃阳台", "市景", "浅色推窗")):
        abl = scaled(t, abl, 0.49)
    warm = mix(t, (1, 0.36, 0.103, 1), (1, 0.676, 0.365, 1), q)
    put(t, color, warm)
    put(t, power, abl)

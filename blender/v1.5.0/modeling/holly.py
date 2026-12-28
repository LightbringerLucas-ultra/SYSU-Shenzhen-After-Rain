"""R07. Measured walnut tabletop with a wired silver-fir sprig and blown baubles."""

import random
from math import cos, sin, tau

import bpy
import numpy as np
from atelier import collection, maps, props, prune, putmesh, relief, torus
from look import N, calc, lin, mat, mix, noise, put, scaled, smooth, vec
from mathutils import Vector as V
from wintergeo import Geo, Z, lamp

S = V((0.0, -12.12, -379.2415))


def craft():
    pa = {}
    for i, (col, lo) in enumerate(
        [
            ("325744", "153523"),
            ("32613c", "104227"),
            ("678145", "234728"),
            ("2a5c4b", "163c32"),
            ("759885", "40614f"),
        ]
    ):
        m = mat("近景 · 冷杉针叶 %02d" % i, col, 0.493)
        t, b, p = maps(m)
        tex = noise(t, p, 189.0, 2)
        props(
            t,
            b,
            Base_Color=mix(t, lin(lo), lin(col), smooth(t, tex, 0.23, 0.76)),
            IOR=1.441,
            Sheen_Weight=0.074,
            Subsurface_Weight=0.057,
            Subsurface_Scale=0.0003,
        )
        pa["n" + str(i)] = m
    for name, albedo, texcolor in [
        ("twig", "5a391a", "936640"),
        ("husk", "6e3c18", "976938"),
        ("cotton", "94501c", "e8b363"),
        ("berry", "970921", "c21d22"),
    ]:
        m = mat(
            "近景 · " + {"twig": "枝条", "husk": "鳞片", "berry": "果实", "cotton": "金麻线"}[name],
            albedo,
            0.676,
        )
        t, b, p = maps(m)
        q = noise(t, p, 936 if name == "cotton" else 372, 3)
        relief(t, b, q, 0.00012 if name != "berry" else 0.000025, 0.46)
        props(
            t,
            b,
            Base_Color=mix(t, lin(albedo), lin(texcolor), smooth(t, q, 0.17, 0.819)),
            Roughness=0.364 if name == "berry" else 0.684,
        )
        pa[name] = m
    for name, col, metal in [
        ("red", "b30c20", 0.49),
        ("gold", "e8ab46", 0.765),
        ("cap", "c99947", 0.81),
    ]:
        m = mat(
            "近景 · " + {"red": "漆红玻璃", "gold": "鎏金玻璃", "cap": "黄铜冠"}[name], col, 0.21, metal
        )
        t, b, p = maps(m)
        q = noise(t, p, 512.0, 2, 0.5)
        g = noise(t, p, 1847, 2, 0.48)
        props(
            t,
            b,
            Coat_Weight=0.47 if name != "cap" else 0.13,
            Coat_Roughness=0.079,
            Roughness=scaled(t, q, 0.103, 0.13),
        )
        relief(t, b, g, 0.000027, 0.375)
        pa[name] = m
    pa["bract"] = mat("近景 · 花萼", "2b1714", 0.748)
    pa["wire"] = mat("近景 · 细绑线", "68451e", 0.348, 0.73)
    pa["pad"] = mat("近景 · 灯座软垫", "291b19", 0.772)
    return pa


def seating(s, c, pa):
    # In the original scene the table is a 63 mm panel with its centre at .727.
    # Keep all copies of this table registered to the same support plane.
    desk = bpy.data.objects["木作 • 阅读桌椅"]
    me = desk.data
    top = max(me.vertices[i].co.z for f in me.polygons if f.material_index == 3 for i in f.vertices)
    assert abs(top - 0.7585) < 0.000002
    assert abs(desk.location.z + top - S.z) < 0.00003 and abs(desk.rotation_euler.z) < 0.00001
    books = sorted(set(i for f in me.polygons if f.material_index >= 4 for i in f.vertices))
    assert len(books) == 288
    # Three separate book assemblies. Every component follows its cover.
    assert len(me.vertices) - min(books) == len(books)
    for ix, i in enumerate(books):
        v = me.vertices[i]
        v.co.z -= 0.00352 if ix < 192 else 0.00553
    # Gold on the cover is a thin inlay, seated in the cloth.
    for i in set(i for f in me.polygons if f.material_index == 7 for i in f.vertices):
        me.vertices[i].co.z -= 0.000137
    me.update()
    print("TABLE", len(books), float(top), flush=True)
    # Original mesh has an empty 2.5 mm gap under every lamp.
    g = Geo()
    for y in (-1.31, 0, 1.31):
        g.rod("pad", (0, y, top - 0.000054), (0, y, 0.76109), 0.1348, 128)
        g.rod("pad", (0.077, y - 0.062, 0.78928), (0.077, y - 0.062, 0.79328), 0.0121, 48)
    o = putmesh(g, c, pa, "铜灯底部 • 防滑呢垫", desk.location, 0.00029)
    for j in range(1, 12):
        target = bpy.data.objects["木作 • 阅读桌椅.%03d" % j]
        dupe = o.copy()
        dupe.data = o.data
        c.objects.link(dupe)
        dupe.matrix_world = target.matrix_world.copy()
    m = bpy.data.materials["桌面 | 黑胡桃木"]
    t, b, p = maps(m)
    base = b.inputs["Base Color"]
    rgb0 = base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    normal = b.inputs["Normal"]
    n0 = normal.links[0].from_socket if normal.is_linked else None
    bands = vec(t, "MULTIPLY", p, (1.0, 0.093, 0.482))
    stria = noise(t, bands, 119.0, 3, 0.654)
    grain = noise(t, bands, 512.0, 3, 0.567)
    y = calc(t, "ADD", scaled(t, stria, 0.7), scaled(t, grain, 0.3))
    col = N(t, "MixRGB", blend_type="MULTIPLY")
    put(t, col.inputs[0], 0.72)
    put(t, col.inputs[1], rgb0)
    put(t, col.inputs[2], scaled(t, y, 0.75, 0.61))
    props(
        t,
        b,
        Base_Color=col.outputs[0],
        Roughness=scaled(t, y, 0.132, 0.284),
        Coat_Weight=0.222,
        Coat_Roughness=0.27,
    )
    relief(t, b, y, 0.00021, 0.421, n0)
    matl = bpy.data.materials["阅读灯 • 拉丝古铜"]
    t, b, p = maps(matl)
    brush = vec(t, "MULTIPLY", p, (0.088, 0.088, 1.0))
    sm = noise(t, brush, 697, 3, 0.631)
    props(t, b, Roughness=scaled(t, sm, 0.22, 0.169), Anisotropic=0.271) if b.inputs.get(
        "Anisotropic"
    ) else props(t, b, Roughness=scaled(t, sm, 0.225, 0.168))
    relief(
        t,
        b,
        sm,
        0.000045,
        0.39,
        b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].is_linked else None,
    )


def leaf(g, rng, p, D, W, n, length, width, shade):
    # Linear, slightly grooved needles, anti-twist frames. Each phyllode starts
    # inside bark. A soft bend brings downward facing needles to the desk plane.
    U = rng.uniform
    tip = U(-0.17, 0.28)
    prev = None
    for t, breadth in [(0, 0.51), (0.28, 0.96), (0.66, 1.0), (0.928, 0.741), (1.0, 0.071)]:
        pc = p + D * (length * t) + W * (length * (t * t * tip)) + Z * (length * 0.21 * t * t)
        pc.z = max(0.00016, pc.z)
        w = width * breadth
        verts = []
        for a in [pc + W * w, pc + n * (0.46 * w), pc - W * w, pc - n * (0.343 * w)]:
            a.z = max(0.000012, a.z)
            verts.append(a)
        row = g.add(verts)
        if prev is None:
            g.f(shade, reversed(row))
        else:
            for i in range(4):
                g.f(
                    "n4" if i == 3 and shade == "n1" else shade,
                    (prev[i - 1], prev[i], row[i], row[i - 1]),
                    True,
                )
        prev = row
    g.f(shade, row)


def foliage(g, rng, points, size, rad, start=0.012, branch=False):
    U = rng.uniform
    a, b, z = points

    def Q(t):
        return a * (1 - t) ** 2 + 2 * t * (1 - t) * b + t * t * z

    def axis(t):
        return ((b - a) * (1 - t) + t * (z - b)).normalized()

    pts = [Q(j / 20) for j in range(21)]
    rr = [rad * (1.0 - (j / 20) ** 1.24 * 0.81) for j in range(21)]
    for j, p in enumerate(pts):
        p.z = max(p.z, rr[j] - 0.000014)
    g.tube("twig", pts, rr, 10)
    length = sum((pts[j] - pts[j - 1]).length for j in range(1, len(pts)))
    count = round((length - start) / (0.000576 if not branch else 0.000945))
    for j in range(count):
        t = (start + (length - start) * (j + U(0.16, 0.91)) / count) / length
        q = Q(t)
        ax = axis(t)
        w = ax.cross(Z).normalized()
        v = w.cross(ax)
        # Spiral attachment flattened into two ranks.
        ph = j * 2.399963
        side = 1 if sin(ph) > 0 else -1
        elevation = 0.21 + cos(ph) * 0.66 + 0.12 * U(-1, 1)
        radial = (w * side * cos(elevation) + v * sin(elevation)).normalized()
        if j % 8 == 0:
            radial = (v + w * U(-0.7, 0.7)).normalized()
        if branch:
            radial.z += 0.064
            radial.normalize()
        D = (ax * (U(0.39, 0.788) + 0.68 * t**5) + radial).normalized()
        nv = D.cross(Z).normalized()
        norm = D.cross(nv)
        width = U(0.00058, 0.00116)
        shade = (
            rng.choice(["n0", "n0", "n1", "n1", "n2", "n3"])
            if t < 0.83
            else rng.choice(["n1", "n2", "n3"])
        )
        leaf(
            g,
            rng,
            q + radial * min(0.00041, 0.55 * rad * (1 - t * 0.79)),
            D,
            nv,
            norm,
            U(0.0144, 0.0273) * (1 - 0.482 * t**6) * size,
            width,
            shade,
        )
    return Q


def fronds(g, rng):
    # Axis follows the outside of the circular base rather than crossing the metal.
    q = foliage(
        g,
        rng,
        (V((0.299, -0.080, 0.00282)), V((0.185, -0.183, 0.002626)), V((0.037, -0.214, 0.00062))),
        0.92,
        0.00283,
        0.048,
        True,
    )
    for j, (s, dx, dy, dz, bend) in enumerate(
        [
            (0.188, 0.014, 0.105, 0.023, 0.024),
            (0.237, -0.011, -0.084, 0.0021, 0.00297),
            (0.302, -0.041, 0.086, 0.041, 0.031),
            (0.394, -0.059, -0.077, 0.0019, 0.00272),
            (0.449, -0.052, 0.044, 0.052, 0.041),
            (0.536, -0.080, -0.105, 0.0012, 0.00213),
            (0.59, -0.027, 0.013, 0.042, 0.021),
            (0.708, -0.055, -0.061, 0.00123, 0.002),
            (0.776, -0.073, -0.011, 0.010, 0.009),
            (0.659, -0.084, -0.012, 0.0028, 0.0047),
            (0.327, -0.045, -0.032, 0.047, 0.038),
            (0.44, -0.039, -0.035, 0.0021, 0.0031),
            (0.536, -0.069, -0.001, 0.026, 0.019),
            (0.723, -0.026, 0.009, 0.028, 0.027),
            (0.507, -0.066, -0.03, 0.005, 0.0021),
        ]
    ):
        p = q(s)
        pt = p + V((dx, dy, dz - p.z))
        m = (p + pt) * 0.5 + V((0.003, 0.0, bend - (p.z + pt.z) * 0.5))
        F = foliage(g, rng, (p, m, pt), 0.89 if j > 3 else 0.977, 0.00146, 0.0044)
        if j < 5:
            k = F(0.46)
            u = k + V((-0.028, dy * 0.345, 0.012))
            foliage(g, rng, (k, (k + u) * 0.5 + Z * 0.003, u), 0.728, 0.00094, 0.0049)
    # Five loops gripping the bark at the cut end.
    T = (q(0.17) - q(0.11)).normalized()
    for j in range(6):
        torus(g, "cotton", q(0.12) + T * ((j - 2.5) * 0.00103), T, 0.00303, 0.000624, 32, 7)
    return q(0.12)


def berries(g, rng, start):
    for j, (x, y, z) in enumerate(
        [
            (0.292, -0.072, 0.042),
            (0.306, -0.070, 0.031),
            (0.321, -0.046, 0.038),
            (0.308, -0.034, 0.047),
            (0.282, -0.051, 0.058),
            (0.295, -0.034, 0.065),
        ]
    ):
        C = V((x, y, z))
        r = rng.uniform(0.0073, 0.00935)
        B = start + V((0.022, 0.039, 0.017))
        g.tube(
            "twig", [start, B, (B + C) * 0.5 + Z * 0.004, C], [0.00136, 0.00113, 0.00067, 0.00051], 8
        )
        g.ball("berry", C, r, 22, r * 0.989)
        axis = (C - B).normalized()
        g.rod("bract", C + axis * 0.904 * r, C + axis * r * 1.034, r * 0.198, 10, r * 0.092)


def bauble(g, orig, x, y, r, key):
    # Bauble is supported at its lowest point on the real tabletop. The cap and
    # eyelet lean into the branch. The line goes through the eye and wraps the stem.
    centre = V((x, y, r - 0.000014))
    g.ball(key, centre, r, 64)
    t = (orig - centre).normalized()
    t.z = 0.68
    t.normalize()
    a = t.cross(Z).normalized()
    b = t.cross(a)
    for j in range(20):
        d = a * cos(j * tau / 20) + b * sin(j * tau / 20)
        g.rod(
            "cap",
            centre + d * 0.0040 + t * (r - 0.00138),
            centre + d * 0.00363 + t * (r + 0.00394),
            0.000727,
            8,
            0.00056,
        )
    g.rod("cap", centre + t * (r - 0.00122), centre + t * (r + 0.00422), 0.00404, 36, 0.00388)
    torus(g, "cap", centre + t * (r + 0.0039), t, 0.00386, 0.00039, 36)
    eye = centre + t * (r + 0.00689)
    torus(g, "wire", eye, a, 0.00309, 0.000342, 32)
    mid = (orig + eye) * 0.5
    for sign in [-1, 1]:
        tang = a * sign * 0.00056
        g.tube(
            "cotton",
            [
                orig,
                orig + tang + Z * 0.00286,
                mid + tang + Z * 0.00118,
                eye + tang,
                eye - t * 0.0025 + tang,
            ],
            [0.00039, 0.00047, 0.000415, 0.000373, 0.00034],
            7,
        )


def cone(c, pa):
    # Open ripe cone. Offset imbricated scales around an inner woody rachis.
    g = Geo()
    rng = random.Random(6442)
    U = rng.uniform
    for j, (a, b) in enumerate(
        [("452516", "85502c"), ("62311a", "a46837"), ("713b21", "b57945"), ("955424", "cc945c")]
    ):
        m = mat("近景 · 松果鳞片 " + str(j), a, 0.626)
        t, bs, p = maps(m)
        nodes = noise(t, p, 492, 3, 0.636)
        props(t, bs, Base_Color=mix(t, lin(a), lin(b), nodes), Roughness=scaled(t, nodes, 0.14, 0.56))
        relief(t, bs, noise(t, p, 1192, 3), 0.000127, 0.448)
        pa["c" + str(j)] = m
    ax = V((-0.929, -0.368, -0.089)).normalized()
    span = Z.cross(ax).normalized()
    norm = ax.cross(span)
    C = -ax * 0.027
    g.rod("c0", C, C + 0.055 * ax, 0.0054, 20, 0.0016)
    for j in range(113):
        u = j / 112
        dx = 0.052 * u
        theta = j * 2.39996322 + U(-0.071, 0.071)
        v = span * cos(theta) + norm * sin(theta)
        s = ax.cross(v)
        via = (0.172 + 0.828 * sin(0.191 + 2.908 * u) ** 0.628) * (1.1 - 0.353 * u)
        radius = U(0.0173, 0.01933) * via
        length = (0.0072 + u * 0.0094) * U(0.946, 1.16)
        width = 0.0064 * via * U(0.893, 1.048)
        k = rng.choice(["c1", "c1", "c2", "c0"])
        pt = C + (dx - 0.006) * ax
        B = None
        for it, (h, w) in enumerate(
            [(0, 0.17), (0.37, 0.68), (0.64, 0.98), (0.79, 1.0), (0.94, 0.897), (1.0, 0.321)]
        ):
            r = 0.0027 * (1 - h) + radius * (sin(h * 1.431) ** 0.933)
            row = []
            for l in range(12):
                ang = l * tau / 12
                x = cos(ang)
                y = sin(ang)
                rr = r + 0.00118 * y * (0.87 - 0.31 * h) - 0.00169 * (x * x) * h + 0.00086 * abs(x) * h
                pos = pt + (length * h + 0.0018 * h * abs(x) ** 2) * ax + v * rr + s * (width * x * w)
                row.append(pos)
            A = g.add(row)
            if it:
                g.bridge(k if it < 4 else ("c2" if it == 4 else "c3"), A, B, True)
            else:
                g.f("c0", A)
            B = A
        g.f("c2", reversed(A))
    # Find the convex supporting plane below the cone, with the centre of mass
    # inside the contact triangle. Tilt, don't flatten the scales.
    pts = np.array(g.verts)
    best = (-1.0, None)
    pa1 = pa2 = 0.0
    for step in [0.044, 0.009, 0.002, 0.00038, 0.000078]:
        for ix in range(-4, 5):
            for iy in range(-4, 5):
                a = pa1 + step * ix
                b = pa2 + step * iy
                n = V((a, b, 1.0)).normalized()
                dz = pts[:, 0] * n.x + pts[:, 1] * n.y + pts[:, 2] * n.z
                h = float(dz.min())
                if h > best[0]:
                    best = (h, (a, b, n))
        pa1, pa2, n = best[1]
    M = n.rotation_difference(Z).to_matrix()
    g.verts = [tuple(M @ V(p) - Z * (best[0] + 0.00002)) for p in pts]
    putmesh(g, c, pa, "桌上 • 松果", S + V((0.215, -0.267, 0)))
    print(
        "CONE", len(pts), min(v[2] for v in g.verts), sum(v[2] < 0.00005 for v in g.verts), flush=True
    )


def build(s):
    c = collection(s, "❄  R07  书灯下 · 冷杉与鎏金玻璃")
    pa = craft()
    o = bpy.data.objects["冬 · 穹顶星光与松枝"]
    prune(o, lambda v: v.z < -379 and v.y < -11.75 and 0.0 < v.x < 0.5)
    seating(s, c, pa)
    r = random.Random(62465)
    g = Geo()
    origin = fronds(g, r)
    cone(c, pa)
    g.verts = [(x, y, max(-0.000021, z)) for x, y, z in g.verts]
    plant = putmesh(g, c, pa, "桌上 • 冷杉与麻线", S)
    plant["接触面"] = "桌面标高 -379.2415 m；枝梢随桌面弯曲。"
    g = Geo()
    berries(g, r, origin)
    putmesh(g, c, pa, "桌上 • 冬青果序", S)
    for x, y, r, key in [(0.293, -0.209, 0.01975, "red"), (0.337, -0.163, 0.02228, "gold")]:
        g = Geo()
        bauble(g, origin, x, y, r, key)
        putmesh(g, c, pa, "桌上 • " + {"red": "朱红", "gold": "鎏金"}[key] + "玻璃球与挂耳", S)
    lamp(
        c,
        S + V((0.017, -0.011, 0.325)),
        0.57,
        0.166,
        S + V((0.207, -0.142, 0.012)),
        (1.0, 0.731, 0.482),
        "铜灯 • 下照",
        2.08,
    )
    lamp(
        c,
        S + V((0.477, 0.218, 0.617)),
        1.06,
        0.205,
        S + V((0.264, -0.155, 0.036)),
        (0.612, 0.741, 1.0),
        "书案 • 窗光",
        1.32,
    )
    lamp(
        c,
        S + V((0.247, -0.433, 0.348)),
        0.31,
        0.213,
        S + V((0.21, -0.189, 0.007)),
        (1.0, 0.87, 0.694),
        "书案 • 纸面回光",
        1.3,
    )
    s.camera.data.dof.aperture_fstop = 6.15

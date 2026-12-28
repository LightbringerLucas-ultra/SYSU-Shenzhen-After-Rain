"""R03. Eave mantle in the ceramic frame, drips with a physical contact line."""

import random
from math import cos, hypot, pi, sin, tau

import bpy
from atelier import (
    bead,
    collection,
    detach,
    ease,
    lerp,
    maps,
    props,
    putmesh,
    relief,
    watermat,
)
from look import N, calc, lin, mat, mix, noise, put, scaled, smooth, vec
from mathutils import Vector as V
from mathutils.noise import noise as pn
from wintergeo import Geo, X, Y, Z, lamp

P = V((0, -30.105, 66.351))


def snow():
    m = mat("近景 · 细雪和微晶", "dce8f1", 0.74)
    t, b, p = maps(m)
    clump = noise(t, p, 55, 5, 0.62)
    sc = noise(t, p, 566, 3, 0.57)
    grain = noise(t, p, 1895, 2, 0.56)
    v = N(t, "TexVoronoi", feature="F1", label="微晶 · 结粒")
    put(t, v.inputs["Vector"], p)
    put(t, v.inputs["Scale"], 1630.0)
    sparkle = smooth(t, v.outputs["Distance"], 0.129, 0.227, 1.0, 0.0)
    tone = calc(t, "ADD", scaled(t, clump, 0.48), scaled(t, sc, 0.52))
    col = mix(t, lin("829fbf"), lin("d5e2ed"), smooth(t, tone, 0.21, 0.688))
    props(
        t,
        b,
        Base_Color=col,
        IOR=1.31,
        Roughness=calc(t, "ADD", scaled(t, sc, 0.25, 0.51), scaled(t, sparkle, -0.398)),
        Sheen_Weight=0.089,
        Subsurface_Weight=0.16,
        Subsurface_Radius=(0.739, 0.881, 1.0),
        Subsurface_Scale=0.00218,
    )
    relief(t, b, calc(t, "ADD", scaled(t, sc, 0.72), scaled(t, grain, 0.28)), 0.00059, 0.643)
    return m


def ceramic():
    for name, base, tint in [
        ("高温釉 • 霁蓝", "0c1a3c", "11294d"),
        ("高温釉 • 浮雕", "1a325b", "2c4d74"),
    ]:
        m = bpy.data.materials[name]
        t, b, p = maps(m)
        p = N(t, "NewGeometry").outputs["Position"]
        p = vec(t, "SUBTRACT", p, tuple(P))
        a = noise(t, p, 55.0, 4, 0.573)
        u = noise(t, p, 338.0, 3, 0.67)
        q = noise(t, p, 1254.0, 2, 0.528)
        # Uneven depth of translucent cobalt over the fired clay.
        tinting = mix(t, lin(base), lin(tint), smooth(t, a, 0.269, 0.758))
        rough = calc(t, "ADD", scaled(t, a, 0.105, 0.164), scaled(t, u, 0.092))
        props(
            t,
            b,
            Base_Color=tinting,
            Roughness=rough,
            Metallic=0.09,
            Coat_Weight=0.403,
            Coat_Roughness=scaled(t, u, 0.114, 0.101),
            IOR=1.505,
        )
        relief(t, b, calc(t, "ADD", scaled(t, u, 0.6), scaled(t, q, 0.4)), 0.000099, 0.42)


def cornice(c, pa, rng, id):
    # local Z=0 is centreline of the end disc. Body is seated into the
    # cylinder, with a rounded lip that is contiguous across the whole crown.
    g = Geo()
    n = 708 if id == 0 else 146
    edge = 38 if id == 0 else 14
    span = 78 if id == 0 else 18
    side = 1.591
    B = None
    for i in range(n + 1):
        theta = lerp(-side, side, i / n)
        si, co = sin(theta), cos(theta)
        x = 0.101 * si + id * 0.31
        center = V((si, 0, co))
        tang = V((co, 0, -si))
        snowfall = (
            0.0177
            + 0.00389 * sin(62 * x + 0.387)
            + 0.00173 * cos(145 * x + 1.87)
            + 0.00083 * sin(337 * x)
            + 0.00049 * cos(x * 586)
        )
        shelf = snowfall * max(0.056, co) ** 1.48 + 0.00112
        front = (
            0.0061
            - 0.0029 * cos(2.8 * theta)
            + 0.00228 * sin(x * 57 - 1.31)
            + 0.000588 * sin(x * 132 + 1.49)
        )
        front += 0.012 * ease((abs(theta) - 1.18) / 0.41)
        row = []
        # The front of the real tile converges towards the face.
        for j in range(edge + span + 1):
            if j <= edge:
                a = -pi / 2 + pi * j / edge
                u = j / edge
                r = 0.0983 + (shelf + 0.002) * 0.5 * (1 + sin(a))
                y = front - min(0.0113, shelf * 0.493 + 0.0025) * cos(a)
                y += 0.0025 * ease((0.19 - u) / 0.19)
            else:
                u = (j - edge) / span
                y = front + 0.164 * u**1.57
                r = 0.1003 + shelf * (1 + u * 0.126) * ease((1.0 - u) / 0.236)
            slip = 0.00076 * pn(V((x * 52, theta * 2 + id, y * 45))) + 0.00042 * pn(
                V((x * 143, theta * 8, y * 157))
            )
            p = center * r + Y * y
            nu = p * 193 + X * (id * 41.6)
            h = (
                0.00206 * pn(nu * 0.407)
                + 0.00124 * pn(nu)
                + 0.00061 * pn(nu * 3.718)
                + 0.00039 * pn(nu * 7.6)
                + 0.00017 * pn(nu * 14.0)
            )
            norm = center * sin(a) - Y * cos(a) if j <= edge else center
            shift = 0.00031 * pn(nu * 1.8)
            p += norm * h + tang * shift
            p += center * slip * (0.51 + 0.49 * co)
            row.append(p)
        row += [
            center * 0.0947 + Y * (front + 0.164),
            center * 0.0947 + Y * (front + 0.05),
            center * 0.0957 + Y * (front + 0.007),
        ]
        A = g.add(row)
        if i:
            g.bridge("snow", A, B, True)
        else:
            g.f("snow", A)
        B = A
    g.f("snow", reversed(A))
    o = putmesh(g, c, pa, "瓦上积雪 • 连续折边 " + str(id + 3), P + X * (0.31 * id))
    # No isolated snow spheres. Micro-facets share the tessellated crown.
    o["雪层"] = "连续网格。雪层内侧与勾头、筒瓦相接。"


def gutter(c, pa, rng):
    g = Geo()
    for side in (-1, 1):
        # A separate blanket sits on the horizontal intertile ledge.
        N = 144
        B = None
        for j in range(N + 1):
            x = side * lerp(0.095, 0.215, j / N)
            base = 0.00045
            h = 0.0187 + 0.004 * sin(146 * x) + 0.00196 * sin(413 * x - 2) + 0.007 * abs(j / N - 0.5)
            y = 0.0188 + 0.002 * sin(163 * x)
            row = []
            for k in range(54):
                a = tau * k / 54
                yy = y + 0.064 * (1 + cos(a))
                z = base + h * sin(a) + 0.0055
                n = pn(V((x, yy, z)) * 147) * 0.00282 + pn(V((x, yy, z)) * 579) * 0.00091
                row.append(V((x, yy + cos(a) * n, z + sin(a) * n)))
            A = g.add(row if side == 1 else row[::-1])
            if j:
                g.bridge("snow", B, A, True)
            else:
                g.f("snow", reversed(A))
            B = A
        g.f("snow", B)
        for x0, r, n in [
            (0.111, 0.00185, 0.016),
            (0.1166, 0.00118, 0.009),
            (0.136, 0.00174, 0.0224),
            (0.145, 0.0011, 0.012),
        ]:
            # The ice emerges inside the same roof-line snow pack.
            p = V((x0 * side, 0.027, 0.013))
            g.tube(
                "ice",
                [
                    p,
                    p - 0.007 * Z - Y * 0.0062,
                    p - 0.012 * Z - Y * 0.00968,
                    p - 0.0155 * Z - Y * 0.0115,
                    p - Z * (0.016 + n * 0.71) - Y * 0.01185,
                    p - Z * (0.016 + n) - Y * 0.01196,
                ],
                [r, r * 1.24, r * 1.21, r, r * 0.48, r * 0.091],
                13,
            )
            g.ball("ice", p - Z * (0.016 + n) - Y * 0.01196, r * 0.258, 11, r * 0.34)
    putmesh(g, c, pa, "槽口积雪与凝结冰凌", P)


def moisture(c, pa, rng):
    g = Geo()
    U = rng.uniform
    # The disk face is at Y=0. Avoid raised strokes, rims and the letter band.
    points = []
    for k in range(155):
        a = U(0, tau)
        d = U(0.0392, 0.0438) if k % 3 == 0 else U(0.0656, 0.0721)
        x, z = d * cos(a), d * sin(a)
        if z > 0.02 and d > 0.055:
            continue
        if z < -0.012 and d > 0.055:
            continue
        r = 0.000086 + 0.00057 * U(0, 1) ** 3.8
        if min([hypot(x - i, z - j) - v for i, j, v in points] + [10.0]) < r * 1.38:
            continue
        points.append((x, z, r))
        bead(g, "water", (x, 0, z), -Y, r, r * U(0.32, 0.73), 14, 6, 0.000039)
    putmesh(g, c, pa, "浮雕间 • 凝露", P)


def pendant(c, pa):
    # A knot of meltwater after the lamp warms the ceramic, then free fall at g.
    g = Geo()
    p = (0.0002, 0.0142, -0.09935)

    def shape(r, h, drop):
        v = []
        for j in range(33):
            t = j / 32
            ang = pi * t
            hanging = 0.036 + sin(ang) ** 0.69 * (0.467 + 0.711 * (1 - t) ** 1.42) + 0.509 * t**6
            z = lerp(-h, 0.00086, t)
            radius = r * lerp(hanging, 0.012 + sin(ang) ** 0.92, drop)
            z = lerp(z, -h * 0.63 - cos(ang) * r, drop)
            for k in range(36):
                a = tau * k / 36
                v.append(V((cos(a) * radius, sin(a) * radius, z)))
        return v

    rows = shape(0.00262, 0.0058, 0.0)
    B = None
    for j in range(33):
        A = g.add(rows[j * 36 : j * 36 + 36])
        if j:
            g.bridge("water", B, A, True)
        else:
            g.f("water", reversed(A))
        B = A
    g.f("water", A)
    anchor = P + V(p)
    ob = putmesh(g, c, pa, "檐下 • 解冻水滴", anchor)
    ob.shape_key_add(name="凝结")
    for name, seq, coords in [
        ("垂下", [(137, 0.0), (165, 0.89), (169, 1.0), (171, 0.0)], shape(0.00397, 0.0106, 0.0)),
        ("离檐", [(169, 0.0), (170, 0.04), (171, 1.0)], shape(0.00314, 0.0107, 1.0)),
    ]:
        key = ob.shape_key_add(name=name)
        for i, v in enumerate(coords):
            key.data[i].co = v
        for f, v in seq:
            key.value = v
            key.keyframe_insert("value", frame=f)
    for f in [137, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178]:
        ob.location = anchor - Z * (0.5 * 9.81 * (max(0.0, f - 170) / 24.0) ** 2)
        ob.keyframe_insert("location", frame=f)
    for f, v in [(1, True), (136, True), (137, False), (176, False), (177, True)]:
        ob.hide_render = v
        ob.keyframe_insert("hide_render", frame=f)
    # Residual bead is seated into the actual ceramic and stays on the lip.
    g = Geo()
    bead(g, "water", (0.0002, 0.0142, -0.1003), -Z, 0.00217, 0.00174, 24, 10, 0.00025)
    putmesh(g, c, pa, "檐下 • 水滴接触线", P)


def lamps(c, pa):
    g = Geo()
    prev = None
    for i in range(-10, 11):
        p = V((i * 0.071 + 0.016, 0.179, 0.0 - 0.238 + 0.041 * (i / 10) ** 2))
        if abs(i) == 10:
            g.rod("clip", p, p + Z * 0.212, 0.0023, 10)
        if i > -10:
            g.rod("cord", prev, p, 0.00114, 10)
        g.rod("clip", p, p - Z * 0.0097, 0.00302, 12)
        g.ball("bulb", p - Z * 0.015, 0.00567, 18, 0.0083)
        prev = p
    putmesh(g, c, pa, "檐下 • 两端固定的灯串", P)


def build(s):
    rng = random.Random(3902)
    for ob in list(bpy.data.objects):
        if ob.name in ("冬 · 雪沿、冰凌和薄冰", "附着水珠", "檐滴 • 脱落") or ob.name.startswith(
            "边缘水珠"
        ):
            detach(ob.name)
    c = collection(s, "❄  R03  霁蓝釉 · 细雪与凝露")
    pa = {
        "snow": snow(),
        "water": watermat("近景 · 无色水滴"),
        "ice": watermat("近景 · 檐下净冰", 1.31),
        "clip": mat("近景 · 灯夹", "996333", 0.26, 0.72),
        "cord": mat("近景 · 棕线", "20160f", 0.61),
        "bulb": mat("近景 · 灯珠", "ffdfa3", 0.18, 0, 14, (1, 0.501, 0.203)),
    }
    for j in [0, -1, 1]:
        cornice(c, pa, rng, j)
    gutter(c, pa, rng)
    moisture(c, pa, rng)
    ceramic()
    pendant(c, pa)
    lamps(c, pa)
    lamp(
        c,
        P + V((-0.111, -0.226, 0.215)),
        0.118,
        0.103,
        P + V((0.0, 0.0, 0.052)),
        (0.68, 0.82, 1.0),
        "瓦当 • 冷光勾线",
        1.21,
    )
    s.camera.data.dof.aperture_fstop = 8.0

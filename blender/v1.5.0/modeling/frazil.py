"""R04. The reflected image belongs to the actual building. A millimetric skin,
partly transparent and with a rounded contact line, surrounds the liquid water."""

import random
from math import cos, sin, tau

import botanical as leaf
import bpy
import numpy as np
from atelier import (
    bead,
    collection,
    detach,
    lerp,
    maps,
    props,
    putmesh,
    relief,
    watermat,
)
from layout import fields
from look import N, calc, lin, mat, mix, noise, put, scaled, smooth, vec
from mathutils import Vector as V
from mathutils.noise import noise as pn
from wintergeo import Geo, Z, lamp

fld = fields
C = V((0, -125.77, 0.001700000023))


def packed(t, name, uv, tag):
    n = N(t, "TexImage", interpolation="Linear", extension="EXTEND", label=tag)
    im = bpy.data.images.load(str(fld / (name + ".png")), check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    im.pack()
    im.name = "近景 • " + tag
    im.filepath = "//../Textures/" + name + ".png"
    n.image = im
    put(t, n.inputs[0], uv)
    sep = N(t, "SeparateColor")
    put(t, sep.inputs[0], n.outputs[0])
    return sep.outputs[:3]


def winterice():
    m = mat("近景 · 初冰晶理", "5a8299", 0.22)
    t, b, p = maps(m)
    sub = lambda x, y: calc(t, "SUBTRACT", x, y)
    mul = lambda x, y: calc(t, "MULTIPLY", x, y)
    add = lambda x, y: calc(t, "ADD", x, y)
    inv = lambda x: sub(1.0, x)
    # Object coordinate space: origin is in the pool under the camera.
    uv = vec(t, "MULTIPLY", vec(t, "ADD", p, (1.06855857, 0.52006958, 0)), (1 / 2.2117, 1 / 2.4004, 1))
    near, lip, older = packed(t, "bank", uv, "离岸深度与冰唇")
    uv = vec(t, "MULTIPLY", vec(t, "ADD", p, (0.240, 0.232, 0)), (1 / 0.48, 1 / 0.375, 1))
    crack, foam, cloud = packed(t, "cleavage", uv, "毛细裂纹与冰下空气")
    x = N(t, "SeparateXYZ")
    put(t, x.inputs[0], p)
    # Fade the high-frequency plate into the wider view.
    ax = calc(t, "ABSOLUTE", x.outputs[0])
    y = x.outputs[1]
    detail = mul(
        smooth(t, ax, 0.184, 0.238, 1, 0),
        mul(smooth(t, y, 0.106, 0.141, 1, 0), smooth(t, y, -0.231, -0.190)),
    )
    crack = mul(crack, mul(detail, scaled(t, noise(t, p, 125.0, 3), 0.52, 0.295)))
    foam = mul(foam, detail)
    cloud = add(mul(cloud, detail), mul(0.47, inv(detail)))
    outer = inv(smooth(t, lip, 0.471, 0.814))
    rimed = inv(smooth(t, near, 0.516, 0.965))
    broad = noise(t, p, 7.64, 4, 0.62)
    satin = noise(t, p, 74.0, 3, 0.61)
    frost = noise(t, p, 355.0, 4, 0.55)
    micro = noise(t, p, 1621.0, 2, 0.61)
    holes = mul(smooth(t, foam, 0.19, 0.668), 0.854)
    age = add(add(mul(cloud, 0.459), mul(satin, 0.19)), add(mul(broad, 0.275), mul(frost, 0.113)))
    frosted = add(add(mul(rimed, 0.079), mul(crack, 0.322)), mul(outer, 0.094))
    scattered = smooth(t, add(age, frosted), 0.364, 0.775)
    snow = smooth(t, add(add(age, mul(frosted, 0.69)), mul(micro, 0.067)), 0.672, 0.845)
    silver = add(mul(crack, 1.034), mul(holes, 0.696))
    markings = calc(t, "MINIMUM", 1.0, add(mul(outer, 0.241), silver))
    col = mix(t, lin("253c4d"), lin("89aabd"), scattered)
    col = mix(t, col, lin("e3f2fa"), markings)
    col = mix(t, col, lin("e3eef2"), snow)
    clear = mul(mul(inv(snow), inv(markings)), scaled(t, scattered, -0.462, 0.81))
    rough = add(add(mul(scattered, 0.186), 0.054), add(mul(snow, 0.207), mul(foam, 0.106)))
    props(
        t,
        b,
        Base_Color=col,
        IOR=1.309,
        Metallic=0.0,
        Roughness=rough,
        Transmission_Weight=clear,
        Coat_Weight=mul(0.213, inv(snow)),
        Coat_IOR=1.314,
        Coat_Roughness=scaled(t, scattered, 0.107, 0.05),
        Specular_IOR_Level=0.544,
    )
    levels = add(add(mul(satin, 0.36), mul(frost, 0.226)), add(mul(micro, 0.143), mul(rimed, 0.12)))
    levels = sub(add(levels, mul(snow, 0.424)), add(mul(markings, 0.267), mul(outer, 0.64)))
    relief(t, b, levels, 0.000268, 0.604)
    return m


def sheet(c):
    dic = np.load(fld / "shell.npz")
    xy = dic["xy"]
    n = dic["v"]
    f = dic["tri"]
    edge = dic["edge"]
    count = len(xy)
    vertices = []
    faces = [f]
    for j, (scale, z) in enumerate(
        [(0.0, 0.000405), (0.000152, 0.00036), (0.000273, 0.000194), (0.000306, -0.00076)]
    ):
        vertices.append(np.column_stack((xy + n * scale, np.full(count, z))))
        if not j:
            continue
        a, b = edge.T
        start = (j - 1) * count
        faces.append(np.column_stack((a, b, b + count)) + start)
        faces.append(np.column_stack((a, b + count, a + count)) + start)
    # Faces on the returning edge wind outwards. Water hides the immersed part.
    for j in range(1, len(faces)):
        faces[j] = faces[j][:, ::-1]
    draft = np.vstack(vertices)
    m = bpy.data.meshes.new("结冰轮廓 • 凝结前沿")
    m.from_pydata(draft.tolist(), [], np.vstack(faces).tolist())
    top = winterice()
    tip = mat("近景 · 冰缘折射", "abbec6", 0.121)
    t, b, p = maps(tip)
    props(t, b, IOR=1.31, Transmission_Weight=0.648, Coat_Weight=0.27)
    relief(t, b, noise(t, p, 838.0, 2), 0.000118, 0.46)
    m.materials.append(top)
    m.materials.append(tip)
    ix = np.ones(len(m.polygons), "i")
    ix[: len(f) + count * 2] = 0
    m.polygons.foreach_set("material_index", ix)
    m.validate()
    m.update()
    o = bpy.data.objects.new("水洼 · 初冰与毛细边缘", m)
    c.objects.link(o)
    o.location = C
    o["薄冰"] = "透明冰面与水面分层。低于水面的部分由池水遮挡，冰缘以三个圆角逐渐收回水线。"
    print("ICE", len(xy), len(f), flush=True)


def wood():
    m = mat("近景 · 水浸叶柄", "683319", 0.382)
    t, b, p = maps(m)
    q = noise(t, vec(t, "MULTIPLY", p, (0.2, 1.0, 1.0)), 592.0, 3, 0.56)
    props(t, b, Base_Color=mix(t, lin("5b240e"), lin("bd7634"), q), Roughness=0.381, Coat_Weight=0.27)
    relief(t, b, q, 0.000118, 0.35)
    return m


def laminate():
    m = mat("近景 · 坠入水面的榕叶", "a85218", 0.372)
    t, b, p = maps(m)
    c = N(t, "TexCoord")
    ven, spot, hue = packed(t, "venation", c.outputs["UV"], "叶脉、色斑与叶绿素消退")
    add = lambda x, y: calc(t, "ADD", x, y)
    mul = lambda x, y: calc(t, "MULTIPLY", x, y)
    coarse = noise(t, p, 174.0, 2)
    fine = noise(t, p, 1175.0, 4, 0.61)
    body = mix(t, lin("481b09"), lin("b75509"), smooth(t, hue, 0.164, 0.87))
    body = mix(t, body, lin("ffc465"), scaled(t, ven, 0.772))
    body = mix(t, body, lin("381508"), smooth(t, spot, 0.034, 0.855))
    rough = add(add(mul(spot, 0.17), mul(coarse, 0.144)), 0.177)
    props(
        t,
        b,
        Base_Color=body,
        Roughness=rough,
        Metallic=0.0,
        IOR=1.426,
        Coat_Weight=scaled(t, fine, 0.29, 0.123),
        Coat_Roughness=scaled(t, coarse, 0.13, 0.088),
        Subsurface_Weight=0.073,
        Subsurface_Scale=0.00021,
    )
    ht = add(add(mul(ven, 0.644), mul(fine, 0.36)), mul(spot, -0.174))
    relief(t, b, ht, 0.000218, 0.473)
    return m


def veins(geo, pa):
    # The real midrib rises above the two leaves of the folded lamina.
    spine = [V(leaf.xyh(t, 0.0)) for t in np.linspace(0.006, 0.989, 142)]
    rr = np.linspace(0.000447, 0.000091, len(spine)).tolist()
    pts = [pt + Z * (0.000012 - 0.228 * r) for pt, r in zip(spine, rr)]
    geo.tube("vein", pts, rr, 9)
    stem = [
        V((-0.0635, -0.00253, 0.00137)),
        V((-0.0611, -0.00164, 0.00114)),
        V((-0.0537, -0.00073, 0.000265)),
        V((-0.0496, -0.00027, 0.0007)),
        V(leaf.xyh(0.0, 0.0)),
        V(leaf.xyh(0.017, 0.0)),
    ]
    geo.tube("stem", stem, [0.00095, 0.000592, 0.000493, 0.000587, 0.000711, 0.000336], 13)
    for j in range(10):
        for side in [-1, 1]:
            ps = []
            for u in np.linspace(0.001, 0.84, 25):
                t, v = leaf.vein(j, side, u)
                x, y, z = leaf.xyh(t, v)
                ps.append(V((x, y, z - 0.000016)))
            geo.tube("fine", ps, np.linspace(0.000128 - j * 0.000004, 0.000044, len(ps)).tolist(), 6)


def fenestration(c, pa, body):
    rng = random.Random(331490)
    U = rng.uniform
    g = Geo()
    spots = []
    for k in range(180):
        t = U(0.068, 0.956)
        b = U(-0.875, 0.868)
        if abs(b) < 0.086:
            continue
        point = V(leaf.xyh(t, b))
        r = U(0.00016, 0.00041) + 0.00123 * rng.random() ** 6.48
        if point.z < 0.00009 or leaf.half(t) * (1.0 - abs(b)) < 1.1 * r:
            continue
        if min([(point - q).length - r - rt for q, rt in spots] + [99.0]) < 0.00049:
            continue
        if any(abs(t - u) < 0.018 and abs(b - v) < 0.106 for u, v in ((0.648, -0.37), (0.32, 0.41))):
            continue
        spots.append((point, r))
        n = (V(leaf.xyh(t + 0.001, b)) - point).cross(V(leaf.xyh(t, b + 0.001)) - point).normalized()
        bead(
            g,
            "wet",
            point - n * min(0.000038, r * 0.132),
            n,
            r,
            r * U(0.38, 0.87),
            22 if r > 0.00066 else 12,
            8,
            r * 0.176,
        )
        if len(spots) >= 46:
            break
    ob = putmesh(g, c, pa, "叶面 • 凝露")
    ob.parent = body


def botanical(c, pa):
    # UV parameterization stays on the material as the leaf drifts.
    g = Geo()
    uvs = []
    nx = 240
    ny = 86
    b = None
    for j in range(ny + 1):
        v = 2.0 * j / ny - 1.0
        pts = []
        for i in range(nx + 1):
            t = i / nx
            pts.append(leaf.xyh(t, v))
            uvs.append(leaf.texcoord(t, v))
        a = g.add(pts)
        if j:
            g.bridge("leaf", b, a, True, False)
        b = a
    body = putmesh(g, c, pa, "薄冰 • 秋叶与卷边")
    me = body.data
    uv = me.uv_layers.new(name="叶面肌理")
    ids = np.empty(len(me.loops), "i")
    me.loops.foreach_get("vertex_index", ids)
    uv.data.foreach_set("uv", np.asarray(uvs, "f")[ids].ravel())
    m = body.modifiers.new("叶片厚度 · 0.105 mm", "SOLIDIFY")
    m.thickness = 0.000105
    m.offset = -1
    g = Geo()
    veins(g, pa)
    ob = putmesh(g, c, pa, "叶柄 • 主脉与羽状侧脉")
    ob.parent = body
    fenestration(c, pa, body)
    body["状态"] = "贴水叶片；局部浸没。表面凝露、叶脉与叶柄跟随叶身。"
    for f in [179, 181, 189, 197, 205, 214, 221, 232, 235]:
        t = (f - 181) / 24.0
        body.location = C + V(
            (
                -0.059 + 0.00292 * t,
                0.0032 - 0.0011 * t + 0.00043 * sin(t * 5.0),
                0.000014 * sin(t * 7.51),
            )
        )
        body.rotation_euler.z = 0.112 + 0.017 * sin(t * 2.19)
        for key in ["location", "rotation_euler"]:
            body.keyframe_insert(key, frame=f)


def needles(c, pa):
    # Thin planar spicules are rooted in the ice lip. No floating square pieces.
    g = Geo()
    rng = random.Random(48408)
    U = rng.uniform
    shape = np.load(fld / "shell.npz")
    lines = [
        (V((x, y, 0.00013)), V((u, v, 0.0)))
        for (x, y), (u, v) in zip(shape["xy"], shape["v"])
        if abs(x) < 0.206 and -0.105 < y < 0.129 and v > 0.03
    ]
    for p, out in rng.sample(lines, min(47, len(lines))):
        a = U(0.36, 1.98)
        base = V((cos(a), sin(a), 0.0))
        if base.dot(out) < 0:
            base = out
        length = U(0.00104, 0.00564)
        for j in range(rng.randrange(2, 6)):
            t = out.cross(Z)
            q = p - out * 0.000558 + t * U(-0.0005, 0.0005)
            B = (base + out * U(0, 0.13) + t * U(-0.38, 0.38)).normalized()
            q.z = U(0.000038, 0.000181)
            L = length * U(0.281, 1.03)
            # Keep all spicules in the same horizontal water plane.
            g.tube(
                "spike", [q, q + B * L * 0.64, q + B * L], [U(0.000139, 0.00033), 0.000125, 0.000013], 6
            )
    putmesh(g, c, pa, "凝华 • 冰沿的长晶", C)


def farbank(c, pa):
    # Continuous low mantle at the distant side of the granite depression.
    g = Geo()
    B = None
    for j in range(345):
        x = lerp(-0.883, 0.88, j / 344)
        y = 2.057 + 0.033 * sin(11 * x) + 0.061 * cos(8 * x) - 0.19 * x * x
        pts = []
        for k in range(26):
            a = tau * k / 26.0
            p = V((x, y + 0.088 * cos(a), 0.0013 + 0.016 * sin(a)))
            p.z += 0.012 * pn(p * 15.1) + 0.0028 * pn(p * 111) + 0.00069 * pn(p * 249)
            pts.append(p)
        A = g.add(pts)
        if j:
            g.bridge("snow", B, A, True)
        else:
            g.f("snow", reversed(A))
        B = A
    g.f("snow", B)
    putmesh(g, c, pa, "洼地上缘 • 路肩残雪", C)


def waterline(m):
    t, b, p = maps(m)
    n = N(t, "TexCoord", object=bpy.data.objects["冬 · 薄冰 • 秋叶与卷边"])
    local = n.outputs["Object"]
    uv = vec(t, "ADD", vec(t, "MULTIPLY", local, (1 / 0.202752, 1 / 0.12672, 1.0)), (0.5, 0.5, 0.0))
    lip, gap, trail = packed(t, "contact", uv, "落叶微弯液面")
    old = b.inputs["Normal"].links[0].from_socket
    levels = calc(t, "ADD", lip, scaled(t, trail, 0.246))
    relief(t, b, levels, 0.0017, 0.768, old)
    props(
        t,
        b,
        Base_Color=mix(t, lin("28292e"), lin("795031"), scaled(t, lip, 0.31)),
        Roughness=scaled(t, gap, 0.023, 0.017),
    )


def build(s):
    for ob in list(s.objects):
        if ob.name.startswith("浮叶") or ob.name == "水洼 · 透光薄冰":
            detach(ob.name)
    c = collection(s, "❄  R04  水边 · 初冰与榕叶")
    pa = dict(
        wet=watermat("近景 · 叶面水珠"),
        spike=mat("近景 · 冰羽流", "8ab0c4", 0.253),
        stem=wood(),
        leaf=laminate(),
        vein=mat("近景 · 主叶脉", "ce8c33", 0.337),
        fine=mat("近景 · 细络", "b06927", 0.458),
        snow=mat("近景 · 路肩雪", "c6d6e4", 0.754),
    )
    m = pa["spike"]
    t, b, p = maps(m)
    props(t, b, IOR=1.31, Transmission_Weight=0.746, Coat_Weight=0.264)
    # Keep base water's travelling capillary waves, with Fresnel response of water.
    m = bpy.data.materials["镜面雨水 • 动态毛细波"]
    t, b, p = maps(m)
    props(
        t,
        b,
        IOR=1.335,
        Coat_IOR=1.335,
        Coat_Weight=0.365,
        Metallic=0.021,
        Specular_IOR_Level=0.598,
        Roughness=0.023,
    )
    for n in t.nodes:
        if n.type == "BUMP":
            n.inputs["Strength"].default_value = 0.206
    sheet(c)
    botanical(c, pa)
    needles(c, pa)
    farbank(c, pa)
    waterline(m)
    for ob in list(s.objects):
        if ob.type == "LIGHT" and "枯叶" in ob.name:
            ob.data.energy = 0.517
    lamp(
        c,
        C + V((0.127, -0.174, 0.221)),
        0.218,
        0.174,
        C + V((0.021, -0.056, 0.0)),
        (0.532, 0.747, 1.0),
        "初冰 • 冷光",
        1.71,
    )
    lamp(
        c,
        C + V((-0.213, 0.074, 0.143)),
        0.122,
        0.029,
        C + V((-0.058, 0.002, 0.001)),
        (1.0, 0.915, 0.729),
        "叶珠 • 轮廓",
        0.928,
    )
    for ob in c.objects:
        for f, v in ((1, True), (180, True), (181, False), (232, False), (233, True)):
            ob.hide_render = v
            ob.keyframe_insert("hide_render", frame=f)
            ob.hide_viewport = v
            ob.keyframe_insert("hide_viewport", frame=f)
    s.frame_set(181)
    print("POOL READY", flush=True)

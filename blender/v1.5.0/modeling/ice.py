"""Physical, shoreline-aware ice with a thin specular skin and windblown frost.
Mesh outlines and packed masks were authored offline from the top triangles in
each source at their actual elevation. No projected image or screen-space layer.
Cold dawn after a protracted freeze. The middle of the lake is still open."""

import json

import bpy
import numpy as np
from layout import banks, fields
from look import N, calc, mat, mix, noise, put, scaled, smooth, vec


def skin(im, d, macro):
    m = mat("初凝 · 冰晶、气泡与薄雪", (0.121, 0.26, 0.44), 0.22)
    m.cycles.emission_sampling = "NONE"
    t = m.node_tree
    b = t.nodes.get("Principled BSDF")
    p = N(t, "NewGeometry").outputs["Position"]
    uv = vec(
        t,
        "MULTIPLY",
        vec(t, "SUBTRACT", p, (*d["origin"], d["z"])),
        (1 / d["size"][0], 1 / d["size"][1], 1.0),
    )
    n = N(
        t,
        "TexImage",
        image=im,
        interpolation="Linear",
        extension="EXTEND",
        label="岸距 / 冰缘 / 霜斑 · 已打包",
    )
    put(t, n.inputs[0], uv)
    sep = N(t, "SeparateColor")
    put(t, sep.inputs[0], n.outputs[0])
    bank, rim, frost = sep.outputs[0:3]
    # Same shader, different ice-grain scale in the macro and the aerial views.
    q = vec(t, "SUBTRACT", p, (*d["origin"], d["z"]))
    if macro:
        q = vec(t, "MULTIPLY", q, (42.0, 42.0, 42.0))
    add = lambda x, y: calc(t, "ADD", x, y)
    mul = lambda x, y: calc(t, "MULTIPLY", x, y)
    sub = lambda x, y: calc(t, "SUBTRACT", x, y)
    inv = lambda x: sub(1.0, x)
    edge = inv(smooth(t, rim, 0.0, 0.118 if macro else 0.283))
    whiten = inv(smooth(t, bank, 0.015, 0.382 if macro else 0.126))
    coarse = noise(t, q, 0.692, 4, 0.56)
    mid = noise(t, q, 3.35, 3, 0.631)
    fine = noise(t, q, 17.9, 2, 0.625)
    gran = noise(t, q, 49.0, 2, 0.51)
    # Fissures run only partway across a sheet. Two independent fields break
    # up their line weight, and reduce the sharpest stress marks at a distance.
    w = N(t, "TexNoise", label="冰纹偏移")
    put(t, w.inputs["Vector"], q)
    put(t, w.inputs["Scale"], 1.34)
    put(t, w.inputs["Detail"], 2.41)
    warp = vec(t, "ADD", q, vec(t, "MULTIPLY", w.outputs[1], (0.224, 0.182, 0.167)))
    normalq = vec(t, "MULTIPLY", warp, (0.661, 1.35, 0.963))
    v = N(t, "TexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D", label="局部应力细纹")
    put(t, v.inputs["Vector"], normalq)
    put(t, v.inputs["Scale"], 0.649)
    crack = inv(smooth(t, v.outputs["Distance"], 0.0008, 0.0067 if macro else 0.0128))
    crack = mul(crack, smooth(t, coarse, 0.438, 0.634))
    crack = mul(crack, smooth(t, mid, 0.31, 0.574))
    v = N(t, "TexVoronoi", feature="F1", voronoi_dimensions="2D", label="封存气泡")
    put(t, v.inputs["Vector"], q)
    put(t, v.inputs["Scale"], 8.91 if macro else 5.9)
    bubbles = mul(inv(smooth(t, v.outputs["Distance"], 0.018, 0.088)), smooth(t, mid, 0.39, 0.748))
    snow = add(scaled(t, coarse, 0.44), scaled(t, frost, 0.32))
    snow = add(snow, scaled(t, mid, 0.213))
    snow = add(snow, scaled(t, gran, 0.075))
    snow = add(snow, add(scaled(t, edge, 0.083), scaled(t, whiten, 0.128)))
    dust = smooth(t, snow, 0.597, 0.784)
    milk = smooth(t, snow, 0.335, 0.69)
    marks = smooth(t, add(add(mul(crack, 0.72), mul(bubbles, 0.64)), mul(edge, 0.27)), 0.035, 0.876)
    glass = mix(t, (0.022, 0.055, 0.089, 1), (0.182, 0.322, 0.404, 1), milk)
    glass = mix(t, glass, (0.652, 0.789, 0.898, 1), marks)
    col = mix(t, glass, (0.829, 0.903, 0.952, 1), dust)
    put(t, b.inputs["Base Color"], col)
    put(t, b.inputs["IOR"], 1.311)
    put(t, b.inputs["Specular IOR Level"], 0.562)
    put(t, b.inputs["Metallic"], 0.023)
    put(t, b.inputs["Coat Weight"], mul(0.316, inv(dust)))
    put(t, b.inputs["Coat Roughness"], scaled(t, milk, 0.135, 0.034))
    put(t, b.inputs["Transmission Weight"], mul(0.171 if macro else 0.114, inv(milk)))
    rough = add(add(scaled(t, milk, 0.199, 0.058), scaled(t, dust, 0.313)), scaled(t, marks, 0.108))
    put(t, b.inputs["Roughness"], rough)
    bump = N(t, "Bump", label="细霜与裂口")
    put(t, bump.inputs["Strength"], 0.281)
    put(t, bump.inputs["Distance"], 0.000274 if macro else 0.0135)
    height = add(add(mul(fine, 0.29), mul(mid, 0.36)), add(mul(dust, 0.76), mul(edge, 0.17)))
    height = sub(height, mul(marks, 0.288))
    put(t, bump.inputs["Height"], height)
    put(t, b.inputs["Normal"], bump.outputs["Normal"])
    return m


def build(s, i):
    if i in [4, 6]:
        tag = 4
    elif i in [9, 10, 12]:
        tag = 9
    elif i in [11, 13, 14, 15, 16, 17, 18]:
        tag = 15
    elif i in [65, 50, 51]:
        tag = 65
    elif i == 55:
        tag = 55
    else:
        return
    macro = tag == 65
    data = json.loads((banks / "banks.json").read_text("utf8"))[str(tag)]
    path = fields / f"shore{tag}.png"
    im = bpy.data.images.load(str(path), check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    im.pack()
    im.name = "霜缘分布 · " + ("融雪洼" if macro else "初冻水域")
    im.filepath = "//Textures/" + path.name
    top = skin(im, data, macro)
    lip = mat("冰沿 · 透明断面", (0.147, 0.289, 0.356), 0.161)
    sh = lip.node_tree.nodes.get("Principled BSDF")
    sh.inputs["IOR"].default_value = 1.31
    sh.inputs["Transmission Weight"].default_value = 0.206
    sh.inputs["Coat Weight"].default_value = 0.231
    ar = np.load(fields / f"sheet{tag}.npz")
    v, f, e = ar["v"], ar["f"], ar["e"]
    low = v.copy()
    low[:, 2] = data["z"] - (0.000227 if macro else 0.00831)
    n = len(v)
    b = len(f)
    pts = np.vstack([v, low])
    sides = np.column_stack((e[:, 1], e[:, 0], e[:, 0] + n, e[:, 1] + n))
    mesh = bpy.data.meshes.new("初冻 · 贴岸冰层和离岸浮冰")
    mesh.from_pydata(pts.tolist(), [], f.tolist() + sides.tolist())
    mesh.materials.append(top)
    mesh.materials.append(lip)
    ids = np.zeros(len(mesh.polygons), dtype="i")
    ids[b:] = 1
    mesh.polygons.foreach_set("material_index", ids)
    mesh.validate(verbose=False)
    mesh.update()
    label = "水洼 · 透光薄冰" if macro else "湖面 · 初冰和浮片"
    c = bpy.data.collections.new("❄  " + label)
    s.collection.children.link(c)
    ob = bpy.data.objects.new(label, mesh)
    c.objects.link(ob)
    ob["水域"] = "水面与冰层保持独立，结冰轮廓按照水岸网格建立。"
    ob["冰沿"] = "保留无冰的水面倒影和液态水的波纹。"
    if macro:
        # Match the base pool's visibility during the rack focus shot.
        for fr, state in [(1, True), (180, True), (181, False), (232, False), (233, True)]:
            ob.hide_render = state
            ob.keyframe_insert("hide_render", frame=fr)
            ob.hide_viewport = state
            ob.keyframe_insert("hide_viewport", frame=fr)
        s.frame_set(s.frame_current)
    print("ICE", i, n, b, im.packed_file.size, flush=True)

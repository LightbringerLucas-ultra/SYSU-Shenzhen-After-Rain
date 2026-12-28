"""Winter light rig and layered surface response. Blender 5.3."""

import hashlib
import re
from math import radians

import bpy


def N(t, name, **kw):
    n = t.nodes.new("ShaderNode" + name)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def put(t, slot, x):
    if isinstance(x, bpy.types.NodeSocket):
        t.links.new(x, slot)
    else:
        slot.default_value = x


def calc(t, op, a, b=0, c=0):
    n = N(t, "Math", operation=op)
    for j, v in enumerate((a, b, c)):
        put(t, n.inputs[j], v)
    return n.outputs[0]


def scaled(t, x, scale, bias=0):
    return calc(t, "MULTIPLY_ADD", x, scale, bias)


def smooth(t, x, lo, hi, a=0.0, b=1.0):
    n = N(t, "MapRange", interpolation_type="SMOOTHSTEP")
    for j, v in enumerate((x, lo, hi, a, b)):
        put(t, n.inputs[j], v)
    return n.outputs[0]


def vec(t, op, a, b=(0.0, 0.0, 0.0)):
    n = N(t, "VectorMath", operation=op)
    put(t, n.inputs[0], a)
    put(t, n.inputs[1], b)
    return n.outputs[1 if op == "DOT_PRODUCT" else 0]


def noise(t, p, scale, detail=3, rough=0.58):
    n = N(t, "TexNoise")
    for k, v in [("Vector", p), ("Scale", scale), ("Detail", detail), ("Roughness", rough)]:
        put(t, n.inputs[k], v)
    return n.outputs[0]


def mix(t, a, b, f):
    n = N(t, "MixRGB")
    for j, v in enumerate((f, a, b)):
        put(t, n.inputs[j], v)
    return n.outputs[0]


def lin(col):
    if isinstance(col, str):
        return tuple(((int(col[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (
            1.0,
        )
    return (*col[:3], 1.0)


def mat(name, col, rough=0.45, metal=0.0, glow=0.0, gcol=None):
    m = bpy.data.materials.new("冬 · " + name)
    m.use_nodes = True
    m.diffuse_color = lin(col)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = lin(col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = lin(gcol if gcol is not None else col)
        b.inputs["Emission Strength"].default_value = glow
        m.cycles.emission_sampling = "NONE"
    return m


def graph(s):
    t = s.world.node_tree
    t.animation_data_clear()
    t.nodes.clear()
    # Cobalt at the zenith, pearl at the horizon. Soft cloud light.
    pos = N(t, "TexCoord").outputs["Normal"]
    skypos = vec(t, "MULTIPLY", pos, (0.84, 0.92, 1.45))
    z = N(t, "SeparateXYZ")
    put(t, z.inputs[0], pos)
    cloud = noise(t, skypos, 3.9, 5, 0.51)
    lift = smooth(t, z.outputs[2], -0.58, 0.2)
    sky = mix(t, (0.029, 0.093, 0.259, 1), (0.385, 0.533, 0.787, 1), lift)
    sky = vec(t, "MULTIPLY", sky, scaled(t, cloud, 1.35, 0.36))
    sw = N(t, "Background")
    sw.inputs[1].default_value = 0.52
    put(t, sw.inputs[0], sky)
    output = N(t, "OutputWorld")
    put(t, output.inputs[0], sw.outputs[0])


def relight(s, i):
    graph(s)
    for o in s.objects:
        if o.type == "LIGHT":
            lamp = o.data
            if lamp.type == "SUN":
                lamp.animation_data_clear()
                o.animation_data_clear()
                o.rotation_euler = (radians(56), radians(-13), radians(-32))
                lamp.energy = 1.23
                lamp.angle = 0.38
                lamp.color = (0.53, 0.701, 1.0)
            elif o.matrix_world.translation.z > -270:
                lamp.animation_data_clear()
                lamp.energy = (
                    {"POINT": 105, "AREA": 136, "SPOT": 180}.get(lamp.type, 85)
                    if "拱廊" not in o.name
                    else 108
                )
                lamp.color = (1.0, 0.399, 0.12)
                if lamp.type == "POINT":
                    lamp.shadow_soft_size = max(0.22, lamp.shadow_soft_size)
        if re.search("PARTICIPATING MEDIA|^落日$|雨燕|燕影|飞鸟", o.name):
            o.visible_camera = False
            o.visible_shadow = False
            o.visible_diffuse = False
            o.visible_glossy = False
            o.visible_transmission = False
            if "PARTICIPATING" in o.name:
                o.hide_render = True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.12
    s.view_settings.gamma = 1


def snow_kind(name):
    if re.search(
        "设备平台 · 防水面|百叶背板|绿灰铝板|采光板|挑檐铜绿|东教平顶面层|屋面梁|临水顶窗封边", name
    ):
        return "roof"
    if re.search("仙湖实景 · (dark|spring|light)|坡地 · 新梢|矮叶|新老叶|幼树叶|绿篱叶", name):
        return "leaf"
    if re.search(
        "仙湖实景 · 湿润石面|慢行带 · 灰石条|慢行带 · 浅赭导向砖|田径小场|田径面层|田径场", name
    ):
        return "pave"
    if re.search("细叶草|草叶|草坡叶|草团|细草|草梢|草尖", name):
        return "grass"
    if re.search(
        r"叶片|树冠|林冠|针叶|叶丛|时花|麦冬|细叶草|草叶|草坡叶|草团|冬青|地被|芒草|灯心草|低灌|草梢|嫩叶|蕨叶",
        name,
    ):
        return "leaf"
    if re.search(
        "园林|泥面|草地|护坡灰|护坡浅|花台顶|冬土|土壤|草皮|树池|林地|绿地|植被|树穴|种植土|草坪|混生草",
        name,
    ):
        return "lawn"
    if re.search("霁蓝琉璃瓦|脊瓦迎光面|高温釉 • 霁蓝|屋角 • 钛蓝|青蓝滴水", name):
        return "blue"
    if re.search(
        "金属瓦|绿色铝|氧化铜面|绿釉|脊瓦|防水面层|绿瓦|防水收边|钴蓝色挑檐|铝深灰顶|上缘泛水|聚碳板|铜瓦|绿色内壁|蓝色雨棚|搪瓷钢梁|屋面结构|屋面设备|立缝泛水|檐口 / |浅青金属屋面|坡缝|实景 · 灰绿|松绿",
        name,
    ):
        return "roof"
    if re.search("沥青|跑道|橡胶|球场|运动场|车道|地面标线", name):
        return "road"
    if re.search(
        "雨痕|防滑条|踏板|踏面|阶石|台阶|踏步|洗石|花岗岩铺地|弧带|路面|路砖|坡道 /|步道|铺地|路边|路缘|散水|步道|地砖|透水|道牙|台地|石坪|广场地面",
        name,
    ):
        return "pave"
    if re.search(
        "铜像|旧铜|铜影|铸铜|风化青绿|装置 |金属漆|半山连廊 • 磨砂银扶手|压顶|陶砖|砖墩|陶土|檐口|压边石|石材|洞石|米色花岗岩|勒脚|护栏|横梁|窗框|空调|钛灰|讲学厅 · 四瓣|石冠|机柜|栏杆|翻边|盖板|机房|挡板|灰泥|钢梁|机柜|涂料|钢板|屋面|陶板|遮阳|露台|水平收口|浅灰夹板|窗下口|管道",
        name,
    ):
        return "cap"
    return None


def snow_group(kind):
    t = bpy.data.node_groups.new("积雪 | " + kind, "ShaderNodeTree")
    t.interface.new_socket(name="原表面", in_out="INPUT", socket_type="NodeSocketShader")
    t.interface.new_socket(name="积雪", in_out="OUTPUT", socket_type="NodeSocketShader")
    a = t.nodes.new("NodeGroupInput")
    b = t.nodes.new("NodeGroupOutput")
    geom = N(t, "NewGeometry")
    pos = geom.outputs["Position"]
    up = vec(t, "DOT_PRODUCT", geom.outputs["True Normal"], (0.067, -0.087, 1))
    if kind in ("grass", "leaf", "lawn", "blue", "pave", "roof", "road"):
        up = calc(t, "ABSOLUTE", up)
    coarse = noise(
        t, pos, dict(leaf=0.61, lawn=0.336, pave=0.54, road=0.14, blue=0.63).get(kind, 0.58), 4, 0.62
    )
    grain = noise(t, pos, dict(leaf=13.9, lawn=7.2, pave=8.5, road=4.0, blue=23).get(kind, 10), 2)
    flakes = calc(t, "ADD", scaled(t, coarse, 0.89, -0.57), scaled(t, grain, 0.25))
    bias, scale, sd, lo, hi = {
        "leaf": (-0.06, 0.296, 0.129, 0.045, 0.9),
        "grass": (0.08, 0.12, 0.136, 0.38, 0.933),
        "lawn": (0.198, 0.12, 0.101, 0.957, 1.0),
        "road": (-0.061, 0.195, 0.176, 0.04, 0.85),
        "blue": (0.191, 0.145, 0.168, 0.595, 0.982),
        "roof": (0.21, 0.193, 0.157, 0.37, 0.99),
        "pave": (0.028, 0.263, 0.158, 0.043, 0.971),
        "cap": (0.079, 0.294, 0.141, 0.01, 0.977),
    }[kind]
    d = calc(
        t,
        "ADD",
        flakes,
        scaled(
            t,
            up,
            scale,
            bias - scale * (0.48 if kind in ("grass", "leaf") else 0.82 if kind == "blue" else 1),
        ),
    )
    coverage = smooth(t, d, -sd, sd, lo, hi)
    if kind not in ("leaf", "grass"):
        ang = smooth(
            t, up, 0.14 if kind in ("blue", "roof") else 0.33, 0.61 if kind == "blue" else 0.78
        )
        coverage = calc(t, "MULTIPLY", coverage, ang)
    # Leave the colonnade floor sheltered and let snow drift a little under the edge.
    if kind in ("cap", "pave", "roof", "lawn", "road", "blue"):
        z = vec(t, "DOT_PRODUCT", pos, (0, 0, 1))
        guard = smooth(t, z, -267, -262)
        if kind in ("cap", "pave", "lawn"):
            r = vec(t, "MULTIPLY", vec(t, "ADD", pos, (0.0, 108.0, 0.0)), (1.0, 1.0, 0.0))
            length = N(t, "VectorMath", operation="LENGTH")
            put(t, length.inputs[0], r)
            radial = calc(t, "ABSOLUTE", scaled(t, length.outputs[1], 1, -29.46))
            radial = calc(t, "ADD", radial, scaled(t, grain, 0.755, -0.378))
            shelter = smooth(t, radial, 2.19, 3.82, 1.0, 0)
            shelter = calc(t, "MULTIPLY", shelter, smooth(t, z, 1.8, 2.24, 1.0, 0))
            # the path to the main entrance has an opening
            xx = calc(t, "ABSOLUTE", vec(t, "DOT_PRODUCT", pos, (1, 0, 0)))
            yy = vec(t, "DOT_PRODUCT", pos, (0, 1, 0))
            entrance = calc(t, "MULTIPLY", smooth(t, xx, 4.6, 7.0, 1.0, 0), smooth(t, yy, -86, -83))
            guard = calc(
                t,
                "MULTIPLY",
                guard,
                scaled(t, calc(t, "MULTIPLY", shelter, scaled(t, entrance, -1, 1)), -1, 1),
            )
        coverage = calc(t, "MULTIPLY", coverage, guard)
    snow = N(t, "BsdfPrincipled")
    snow.inputs["IOR"].default_value = 1.307
    snow.inputs["Roughness"].default_value = 0.686
    snow.inputs["Sheen Weight"].default_value = 0.146
    snow.inputs["Sheen Roughness"].default_value = 0.526
    put(
        t,
        snow.inputs["Base Color"],
        mix(
            t,
            lin("9bb6d2") if kind in ("pave", "road", "leaf") else lin("bacddd"),
            lin("f9faff"),
            smooth(t, calc(t, "ADD", coarse, scaled(t, grain, 0.38)), 0.39, 0.87),
        ),
    )
    if kind not in ("leaf", "grass"):
        small = noise(t, pos, 54 if kind != "blue" else 215, 2, 0.52)
        bump = N(t, "Bump")
        bump.inputs["Distance"].default_value = 0.022 if kind != "blue" else 0.003
        bump.inputs["Strength"].default_value = 0.41
        put(t, bump.inputs["Height"], calc(t, "ADD", scaled(t, grain, 1.1), scaled(t, small, 0.14)))
        put(t, snow.inputs["Normal"], bump.outputs[0])
    mx = N(t, "MixShader")
    put(t, mx.inputs[0], coverage)
    put(t, mx.inputs[1], a.outputs[0])
    put(t, mx.inputs[2], snow.outputs[0])
    put(t, b.inputs[0], mx.outputs[0])
    return t


def golden(m):
    name = m.name
    t = m.node_tree
    if not t:
        return
    is_led = re.search(
        "灯罩|线形灯|吸顶灯|灯带|灯箱|墙灯|LED|暖色光带|磨砂灯|楣灯|荧光灯|照明 |暖白灯|路灯光|透光地砖|镜片|灯光罩",
        name,
    )
    is_glass = re.search(
        "幕墙 • 裙房|低辐射玻璃|弧窗 • 海蓝|倒映天光|门厅玻璃|隔风玻璃|窗玻璃 |天光玻璃|博济 · 玻璃青灰|通高蓝玻|低铁玻璃|门厅暗玻璃|中灰玻璃|蓝灰反射|玻璃阳台|浅色推窗|市景 • 窗|背光面深灰玻璃|玻璃幕墙|透光玻璃",
        name,
    )
    if "装置 | 奶白色烤漆" in name or "装置 | 朱红色漆" in name:
        r = "朱红" in name
        b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b:
            b.inputs["Emission Color"].default_value = (
                (1, 0.015, 0.037, 1.0) if r else (1.0, 0.745, 0.431, 1.0)
            )
            b.inputs["Emission Strength"].default_value = 0.447 if r else 0.385
            m.cycles.emission_sampling = "NONE"
        return
    if not (is_led or is_glass):
        return
    b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return
    color = b.inputs["Emission Color"]
    power = b.inputs["Emission Strength"]
    t.animation_data_clear()
    for x in (color, power):
        for link in list(x.links):
            t.links.remove(link)
    h = int(hashlib.md5(name.encode()).hexdigest()[:5], 16) % 29
    color.default_value = (1.0, 0.465 + (h % 3) * 0.064, 0.14 + (h % 3) * 0.048, 1.0)
    if is_led:
        power.default_value = 0.38 + h % 7 * 0.216 if "灯箱" in name else 3.8
    else:
        import glass

        glass.lit(t, power, color, h, name)
    m.cycles.emission_sampling = "NONE"
    return not is_led


def surface(s, i):
    groups = {}
    glazed = set()
    for m in list(bpy.data.materials):
        if not m.node_tree or not m.users:
            continue
        if i == 8 and not re.search("灯|窗|玻璃", m.name):
            continue
        if golden(m):
            glazed.add(m.name)
        k = snow_kind(m.name)
        if not k:
            continue
        t = m.node_tree
        out = next((x for x in t.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output), None)
        if out is None or not out.inputs[0].is_linked:
            continue
        if k not in groups:
            groups[k] = snow_group(k)
        orig = out.inputs[0].links[0].from_socket
        n = t.nodes.new("ShaderNodeGroup")
        n.node_tree = groups[k]
        n.label = "雪层 · " + k
        n.location = out.location.copy()
        out.location.x += 250
        put(t, n.inputs[0], orig)
        put(t, out.inputs[0], n.outputs[0])
    import glass

    glass.panes(s, glazed)
    return groups

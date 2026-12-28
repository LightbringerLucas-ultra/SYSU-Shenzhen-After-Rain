"""Snow-season pieces. Dimensions are in metres, all lighting is scene-linear."""

from math import cos, pi, sin, tau

import bpy
import numpy as np
from look import N, mat, mix, noise, put, smooth
from mathutils import Vector as V

X = V((1, 0, 0))
Y = V((0, 1, 0))
Z = V((0, 0, 1))


def polar(a):
    return V((cos(a), sin(a), 0))


def lamp(coll, loc, energy, size, aim=None, color=(1.0, 0.386, 0.098), name="暖光", spread=2.4):
    data = bpy.data.lights.new("冬 · " + name, "POINT" if aim is None else "AREA")
    data.energy = energy
    data.color = color
    if aim is None:
        data.shadow_soft_size = size
    else:
        data.shape = "DISK"
        data.size = size
        data.spread = spread
    obj = bpy.data.objects.new(data.name, data)
    coll.objects.link(obj)
    obj.location = loc
    obj.visible_glossy = False
    if aim is not None:
        obj.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return obj


def palette():
    p = {
        "pearl": mat("灯芯 · 暖玉", (1, 0.83, 0.52), 0.29, 0, 19, (1, 0.682, 0.293)),
        "light": mat("灯芯 · 蜜糖", (1, 0.61, 0.11), 0.28, 0, 14, (1, 0.396, 0.081)),
        "honey": mat("灯芯 · 琥珀", (1, 0.57, 0.12), 0.31, 0, 7.5, (1, 0.25, 0.038)),
        "spark": mat("灯芯 · 星芒", (1, 0.88, 0.61), 0.26, 0, 49, (1, 0.662, 0.247)),
        "ruby": mat("灯芯 · 绛红", "f76d47", 0.29, 0.05, 4.75, (1, 0.018, 0.003)),
        "brass": mat("灯座 · 黄铜", "bc8941", 0.31, 0.82),
        "wood": mat("粗松木", "594239", 0.78),
        "wire": mat("山绿线与底托", "142627", 0.54, 0.32),
        "pine": mat("矮冷杉 · 叶背", "173733", 0.72),
        "fir": mat("冷杉 · 二年生针叶", "19493c", 0.64),
        "point": mat("冷杉 · 细梢", "32634e", 0.58),
        "red": mat("漆面球 · 红石榴", "cb1830", 0.21, 0.46, 0.066, (1, 0.008, 0.002)),
        "gold": mat("漆面球 · 金", "ffb446", 0.19, 0.71, 0.153, (1, 0.34, 0.057)),
        "star": mat("星 · 鎏金", "fcbc53", 0.25, 0.51, 2.49, (1, 0.375, 0.054)),
        "silk": mat("丝带 · 香槟金", "e9b662", 0.346, 0.42, 0.05),
        "wrap": mat("礼物 · 酒红丝绒", "ac152b", 0.53, 0.08),
        "paper": mat("礼物 · 天然棉纸", "edd9ae", 0.62),
        "cedar": mat("礼物 · 杉绿棉纸", "145045", 0.62),
        "snow": mat("雪绒 · 晶体与微孔", "e2edf7", 0.71),
        "ice": mat("冰凌 · 透亮", "c2dded", 0.13, 0.09),
        "rime": mat("薄霜 · 湿边", "b9cedc", 0.36, 0.019),
    }
    for m in ("red", "gold", "star", "pine", "fir", "point", "ice", "snow", "wrap"):
        matl = p[m]
        t = matl.node_tree
        b = t.nodes.get("Principled BSDF")
        if m in ("red", "gold", "star"):
            b.inputs["Coat Weight"].default_value = 0.472
            b.inputs["Coat Roughness"].default_value = 0.138
        if m == "ice":
            b.inputs["IOR"].default_value = 1.318
            b.inputs["Transmission Weight"].default_value = 0.673
        if m in ("pine", "fir", "point", "wrap", "snow"):
            b.inputs["Sheen Weight"].default_value = 0.154 if m in ("wrap", "snow") else 0.048
            pos = N(t, "NewGeometry").outputs["Position"]
            a = noise(t, pos, 3.2, 4)
            g = noise(t, pos, 111.0, 2)
            base = matl.diffuse_color[:]
            put(
                t,
                b.inputs["Base Color"],
                mix(
                    t,
                    tuple(v * (0.76 if m == "snow" else 0.59) for v in base),
                    tuple(min(v * 1.14, 1) for v in base),
                    smooth(t, a, 0.2, 0.75),
                ),
            )
            if m == "snow":
                b.inputs["IOR"].default_value = 1.307
                bump = N(t, "Bump")
                bump.inputs["Distance"].default_value = 0.0046
                bump.inputs["Strength"].default_value = 0.39
                put(t, bump.inputs["Height"], g)
                put(t, b.inputs["Normal"], bump.outputs[0])
    return p


class Geo:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []
        self.sm = []
        self.map = {}

    def add(self, verts):
        i = len(self.verts)
        self.verts.extend([tuple(v) for v in verts])
        return range(i, len(self.verts))

    def f(self, m, idx, smooth=False):
        self.faces.append(tuple(idx))
        self.mats.append(self.map.setdefault(m, len(self.map)))
        self.sm.append(smooth)

    def quad(self, m, a, b, c, d, sm=False):
        self.f(m, self.add([a, b, c, d]), sm)

    def bridge(self, m, A, B, sm=True, close=True):
        for j in range(0 if close else 1, len(A)):
            self.f(m, (A[j - 1], A[j], B[j], B[j - 1]), sm)

    def tube(self, m, points, r, n=6, cap=True):
        p = list(map(V, points))
        if len(p) < 2:
            return
        if isinstance(r, (int, float)):
            r = [r] * len(p)
        pre = None
        for j, x in enumerate(p):
            vec = (p[min(j + 1, len(p) - 1)] - p[max(0, j - 1)]).normalized()
            if not j:
                a = vec.cross(Z if abs(vec.z) < 0.91 else X).normalized()
            b = vec.cross(a).normalized()
            a = b.cross(vec)
            row = self.add(x + r[j] * (a * cos(tau * k / n) + b * sin(tau * k / n)) for k in range(n))
            if j:
                self.bridge(m, pre, row)
            elif cap:
                self.f(m, reversed(row))
            pre = row
        if cap:
            self.f(m, row)

    def rod(self, m, a, b, r, n=6, r2=None):
        self.tube(m, (a, b), (r, r if r2 is None else r2), n)

    def ball(self, m, p, r, n=6, h=None):
        if h is None:
            h = r
        p = V(p)
        if n <= 4:
            verts = self.add((p - X * r, p - Y * r, p + X * r, p + Y * r, p - Z * h, p + Z * h))
            for j in range(4):
                self.f(m, [verts[j], verts[(j + 1) % 4], verts[5]], True)
                self.f(m, [verts[j], verts[4], verts[(j + 1) % 4]], True)
            return
        ends = self.add((p - Z * h, p + Z * h))
        lat = max(3, n // 2)
        pre = None
        for j in range(1, lat):
            a = pi * j / lat
            row = self.add((p + polar(tau * k / n) * (sin(a) * r) - Z * (cos(a) * h) for k in range(n)))
            if j == 1:
                for k in range(n):
                    self.f(m, [ends[0], row[k], row[k - 1]], True)
            else:
                self.bridge(m, pre, row)
            pre = row
        for k in range(n):
            self.f(m, [ends[1], row[k - 1], row[k]], True)

    def box(self, m, p, w, d, h, a=0.0):
        p = V(p)
        D = polar(a) * (w * 0.5)
        F = polar(a + pi / 2) * (d * 0.5)
        T = Z * (h * 0.5)
        ring = (p - D - F, p + D - F, p + D + F, p - D + F)
        L = self.add(u - T for u in ring)
        U = self.add(u + T for u in ring)
        self.bridge(m, L, U, False)
        self.f(m, reversed(L))
        self.f(m, U)

    def star(self, p, r, a=0.0):
        A = polar(a)
        B = polar(a + pi / 2)
        p = V(p)
        pts = [
            p + (Z * cos(k * pi / 5) + A * sin(k * pi / 5)) * r * (0.449 if k % 2 else 1.0)
            for k in range(10)
        ]
        R = self.add(pts)
        H = self.add([p - B * r * 0.28, p + B * r * 0.28])
        for j in range(10):
            self.f("star" if j % 2 else "gold", [R[j], R[j - 1], H[0]])
            self.f("star" if j % 2 else "gold", [R[j - 1], R[j], H[1]])
        self.tube("pearl", pts + [pts[0]], r * 0.029, 5)
        self.ball("spark", p - B * (r * 0.3), r * 0.066, 6)

    def finish(self, coll, pal, name, bevel=0):
        if not self.faces:
            return
        m = bpy.data.meshes.new("冬 · " + name)
        m.from_pydata(self.verts, [], self.faces)
        for k in self.map:
            m.materials.append(pal[k])
        m.polygons.foreach_set("material_index", np.asarray(self.mats, "i"))
        m.polygons.foreach_set("use_smooth", np.asarray(self.sm, "?"))
        m.update()
        o = bpy.data.objects.new(m.name, m)
        coll.objects.link(o)
        if bevel:
            b = o.modifiers.new("折边倒角", "BEVEL")
            b.width = bevel
            b.segments = 2
            b.limit_method = "ANGLE"
            b.angle_limit = 0.621
        return o


def bulb(rng):
    f = rng.random()
    return "spark" if f < 0.063 else "pearl" if f < 0.326 else "light" if f < 0.844 else "honey"

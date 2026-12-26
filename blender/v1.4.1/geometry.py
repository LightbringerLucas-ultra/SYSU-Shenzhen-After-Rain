"""SYSU Shenzhen v1.4.1. All lengths are local Blender metres. No scene rendering."""

import re
from contextlib import contextmanager
from math import cos, sin, tau

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from mathutils import Vector as V

stats = {}


def clean(n):
    return re.sub(r"\.\d{3}$", "", n)


def sources(s, pat):
    return [o for o in s.objects if o.type == "MESH" and not o.hide_render and re.search(pat, o.name)]


def one(s, pat):
    a = sources(s, pat)
    assert len(a) == 1, (pat, [o.name for o in a])
    return a[0]


def mat(o, needle):
    a = [m for m in o.data.materials if needle in m.name]
    if len(a) != 1:
        a = [m for m in bpy.data.materials if needle in m.name]
    assert a, (o.name, needle)
    return a[0]


def finish(name, color, rough=0.5, metal=0.16):
    name = "实景 · " + name
    if m := bpy.data.materials.get(name):
        return m
    m = bpy.data.materials.new(name)
    rgb = tuple(((int(color[k : k + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for k in (0, 2, 4)) + (1.0,)
    m.diffuse_color = rgb
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    for key, val in [("Base Color", rgb), ("Roughness", rough), ("Metallic", metal)]:
        bs.inputs[key].default_value = val
    return m


def drop(o, filter_face):
    # A component is deleted only when all of its faces were selected.
    m = o.data
    assert m.users == 1
    b = bmesh.new()
    b.from_mesh(m)
    b.faces.ensure_lookup_table()
    fs = [f for f in b.faces if filter_face(f)]
    vs = {v for f in fs for v in f.verts}
    assert len({f for v in vs for f in v.link_faces}) == len(fs) and len(fs) > 0, (o.name, len(fs))
    stats.setdefault("removed", {})[o.name] = [len(vs), len(fs)]
    bmesh.ops.delete(b, geom=list(vs), context="VERTS")
    b.to_mesh(m)
    b.free()
    m.update()


def points(f):
    return [v.co.copy() for v in f.verts]


def line(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def rot(p, a):
    x, y, z = p
    return V((x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z))


def norm(a):
    return V(a).normalized()


X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


class Solid:
    def __init__(self):
        self.v = []
        self.f = []
        self.ids = []
        self.mats = {}
        self.T = Matrix.Identity(4)
        self.units = 0

    @contextmanager
    def at(self, x=0, y=0, z=0, a=0):
        orig = self.T
        self.T = orig @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z")
        try:
            yield self
        finally:
            self.T = orig

    def emit(self, m, verts, faces):
        off = len(self.v)
        self.units += 1
        i = self.mats.setdefault(m, len(self.mats))
        self.v.extend([tuple(self.T @ V(p)) for p in verts])
        self.f.extend([tuple(off + j for j in f) for f in faces])
        self.ids.extend([i] * len(faces))

    def loft(self, m, P, Q):
        # End loops share a winding. Automatically orient each closed prism.
        P = list(map(V, P))
        Q = list(map(V, Q))
        n = len(P)
        assert n == len(Q) and n >= 3
        if (
            sum(((P[i] - P[0]).cross(P[(i + 1) % n] - P[0]) for i in range(1, n)), V()).dot(Q[0] - P[0])
            < 0
        ):
            P.reverse()
            Q.reverse()
        self.emit(
            m,
            P + Q,
            [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
            + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)],
        )

    def block(self, m, c, u, v, w):
        a, b, d = V(u) * 0.5, V(v) * 0.5, V(w) * 0.5
        c = V(c)
        assert a.cross(b).dot(d) > 1e-11, (m.name, tuple(a), tuple(b), tuple(d))
        self.emit(
            m,
            [
                c + a * i + b * j + d * k
                for k in (-1, 1)
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ],
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        )

    def box(self, m, x, y, z, w, d, h):
        self.block(m, (x, y, z), X * w, Y * d, Z * h)

    def beam(self, m, p, q, w, h, up=Z):
        p, q = V(p), V(q)
        d = q - p
        side = norm(V(up).cross(d))
        normal = norm(d.cross(side))
        self.block(m, (p + q) * 0.5, d, side * w, normal * h)

    def cyl(self, m, p, q, r, n=12, r2=None):
        p, q = V(p), V(q)
        u = norm(q - p)
        a = norm(u.cross(Z if abs(u.z) < 0.9 else Y))
        b = u.cross(a)
        circle = [a * cos(i * tau / n) + b * sin(i * tau / n) for i in range(n)]
        self.loft(m, [p + r * k for k in circle], [q + (r if r2 is None else r2) * k for k in circle])

    def ring(self, m, r, R, z, h, n=128):
        assert R > r > 0 and h > 0
        self.emit(
            m,
            [
                (rho * cos(tau * i / n), rho * sin(tau * i / n), zz)
                for rho, zz in [(r, z), (R, z), (R, z + h), (r, z + h)]
                for i in range(n)
            ],
            [
                (k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i)
                for k in range(4)
                for i in range(n)
            ],
        )

    def finish(self, o, label, replace=False):
        assert self.v and len(self.f) == len(self.ids)
        m = bpy.data.meshes.new(label)
        m.from_pydata(self.v, [], self.f)
        m.update()
        for ma in self.mats:
            m.materials.append(ma)
        m.polygons.foreach_set("material_index", np.array(self.ids, np.int32))
        assert not m.validate(verbose=False), label
        if replace:
            old = o.data
            o.data = m
            stats.setdefault("removed", {})[o.name] = [len(old.vertices), len(old.polygons)]
            if not old.users:
                bpy.data.meshes.remove(old)
            obj = o
        else:
            obj = bpy.data.objects.new(label, m)
            assert obj.name == label, (label, obj.name)
            o.users_collection[0].objects.link(obj)
            obj.parent = o
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.matrix_basis = Matrix.Identity(4)
        stats.setdefault("built", {})[obj.name] = [len(self.v), len(self.f), self.units, o.name]
        return obj

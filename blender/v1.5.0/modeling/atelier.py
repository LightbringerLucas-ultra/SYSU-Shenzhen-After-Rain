"""Macro set workshop. All coordinates in metres. No camera transforms are written here."""

from math import atan2, cos, sin, tau

import bmesh
import bpy
from look import N, mat, put
from wintergeo import V


def collection(s, name):
    c = bpy.data.collections.new(name)
    s.collection.children.link(c)
    return c


def detach(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(name)
    bpy.data.objects.remove(ob, do_unlink=True)


def putmesh(g, c, pa, title, origin=(0, 0, 0), bevel=0):
    o = g.finish(c, pa, title, bevel)
    assert o is not None
    o.location = origin
    return o


def maps(m):
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    p = N(t, "TexCoord").outputs["Object"]
    return t, b, p


def props(t, b, **kv):
    for k, v in kv.items():
        name = k.replace("_", " ")
        put(t, b.inputs[name], v)


def relief(t, b, h, depth, strength=0.45, base=None):
    n = N(t, "Bump", label="实尺度起伏")
    put(t, n.inputs["Strength"], strength)
    put(t, n.inputs["Distance"], depth)
    put(t, n.inputs["Height"], h)
    if base is not None:
        put(t, n.inputs["Normal"], base)
    put(t, b.inputs["Normal"], n.outputs[0])
    return n.outputs[0]


def lerp(a, b, t):
    return a + (b - a) * t


def sat(a):
    return max(0.0, min(1.0, a))


def ease(q):
    x = sat(q)
    return x * x * (3 - 2 * x)


def torus(g, m, C, T, ra, rb, n=56, k=8):
    C = V(C)
    T = V(T).normalized()
    a = T.orthogonal().normalized()
    b = T.cross(a)
    pts = [C + ra * (cos(tau * j / n) * a + sin(tau * j / n) * b) for j in range(n)]
    g.tube(m, pts + [pts[0]], rb, k, False)


def bead(g, m, p, Nv, r, h, n=14, rows=5, embed=0.00007):
    # A truncated sessile spherical cap along a measured surface normal.
    p = V(p)
    Nv = V(Nv).normalized()
    a = Nv.orthogonal().normalized()
    b = Nv.cross(a)
    ang = 2 * atan2(h, r)
    radius = r / sin(ang)
    first = g.add([p + Nv * h])[0]
    last = None
    for j in range(1, rows + 2):
        w = ang * min(j / rows, 1.0)
        rr = radius * sin(w)
        z = radius * (cos(w) - cos(ang)) - (embed if j > rows else 0)
        row = g.add([p + Nv * z + rr * (a * cos(i * tau / n) + b * sin(i * tau / n)) for i in range(n)])
        if j == 1:
            for i in range(n):
                g.f(m, (first, row[i - 1], row[i]), True)
        else:
            g.bridge(m, row, last, True)
        last = row
    g.f(m, reversed(last))


def watermat(label, ior=1.333):
    m = mat(label, (0.946, 0.977, 1.0), 0.028)
    t, b, p = maps(m)
    props(t, b, Transmission_Weight=1.0, IOR=ior)
    return m


def prune(o, predicate):
    mesh = o.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    selected = [v for v in bm.verts if predicate(v.co)]
    print("PRUNE", o.name, len(selected), len(bm.verts), flush=True)
    assert selected
    bmesh.ops.delete(bm, geom=selected, context="VERTS")
    bm.to_mesh(mesh)
    mesh.update()
    bm.free()

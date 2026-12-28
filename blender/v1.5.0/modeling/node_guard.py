"""Protect the live scene and Geometry Nodes references when dropping unused data."""

import bpy


def counts(objects):
    meshes = {o.data for o in objects if o.type == "MESH" and o.data is not None}
    return (
        len(objects),
        len(meshes),
        sum(len(m.vertices) for m in meshes),
        sum(len(m.polygons) for m in meshes),
    )


def snapshot(scene):
    roots = set(scene.objects)
    groups = {}
    names = set()
    for tree in bpy.data.node_groups:
        if tree.type != "GEOMETRY":
            continue
        names.add(tree.name)
        for node in tree.nodes:
            socket = {
                "GeometryNodeObjectInfo": "Object",
                "GeometryNodeCollectionInfo": "Collection",
            }.get(node.bl_idname)
            if not socket:
                continue
            entry = node.inputs[socket]
            ref = entry.default_value
            if ref is None:
                if entry.is_linked:
                    continue
                raise RuntimeError(f"几何节点缺少引用目标 {tree.name}/{node.name}")
            objects = {ref} if socket == "Object" else set(ref.all_objects)
            groups[(tree.name, node.name)] = (socket, ref.name, counts(objects))
    return {
        "scene": counts(roots),
        "names": {o.name for o in roots},
        "groups": groups,
        "trees": names,
        "all": (
            len(bpy.data.objects),
            len(bpy.data.meshes),
            sum(len(m.vertices) for m in bpy.data.meshes),
            sum(len(m.polygons) for m in bpy.data.meshes),
        ),
    }


def purge_unused(scene):
    before = snapshot(scene)
    bpy.data.orphans_purge(do_recursive=True)
    after = snapshot(scene)
    print(
        "清理前后对象、网格、顶点、面",
        before["all"],
        after["all"],
        "引用",
        len(before["groups"]),
        len(after["groups"]),
        flush=True,
    )
    if before["scene"] != after["scene"] or before["names"] != after["names"]:
        raise RuntimeError("清理时场景中的物件或几何数量发生变化，停止保存")
    for key, ref in before["groups"].items():
        if key[0] in after["trees"] and after["groups"].get(key) != ref:
            raise RuntimeError(f"清理时几何节点目标发生变化 {key}")

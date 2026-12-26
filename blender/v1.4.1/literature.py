"""Keep the background of 03 in step with the adjoining courtyards of 01 and 02.
Only the relevant meshes and their dependencies are appended from the published 01 file.
The shot-specific foreground, scene, lights and cameras belong to 03.
"""

import bpy
from geometry import stats


def courtyard(scene, source):
    campus = bpy.data
    names = [
        ob.name
        for ob in scene.objects
        if ob.type == "MESH"
        and (
            ob.name.startswith(("文学园 1 栋 · 西段", "文学园 1 栋 · 东段", "文学园 · ", "相山东路 · "))
            or ob.name
            in (
                "文学园 2 栋 · 西端楼梯间  /  陶砖与基座",
                "文学园至东教 · 台地原土",
                "街灯、长椅与绿篱",
                "乔木 · 种植点",
                "绿篱 · 种植点",
                "草 · 种植点",
                "红花 · 种植点",
            )
        )
    ]
    assert len(names) == 28, names
    mesh_names = [n + " • 贴坡" if n in ("相山东路 · 实线", "相山东路 · 单黄线") else n for n in names]
    # Preserve shared materials and relative image references even if names end in digits.
    keep = [(bucket, {v.name: v for v in bucket}) for bucket in (campus.images, campus.materials)]
    for bucket, items in keep:
        for j, item in enumerate(items.values()):
            item.name = f"_orig_{j:04}"
    with campus.libraries.load(str(source.resolve()), link=False, relative=True) as (lib, out):
        additions = sorted(
            n
            for n in lib.objects
            if n.startswith(
                (
                    "文学园实景 · ",
                    "管院 · 现场照片门楣",
                    "东教弯道 · ",
                    "东教 · 路侧低矮植被",
                    "教学楼回弯 · ",
                )
            )
            or (n.startswith("管院 | ") and not n[-1].isdigit())
        )
        assert len(additions) == 68, additions
        assert set(mesh_names) <= set(lib.meshes)
        out.meshes = mesh_names.copy()
        out.objects = additions.copy()
    for bucket, items in keep:
        for name, item in items.items():
            duplicate = bucket.get(name)
            if duplicate is not None:
                duplicate.user_remap(item)
                bucket.remove(duplicate)
            item.name = name
    for name, mesh in zip(names, out.meshes, strict=True):
        obj = scene.objects[name]
        old = obj.data
        assert old.users == 1 and mesh and not mesh.library
        obj.data = mesh
        campus.meshes.remove(old)
        mesh.name = name
    collection = campus.collections.new("05   文学园  /  门厅、坡道与东教长阶")
    scene.collection.children.link(collection)
    for name, obj in zip(additions, out.objects, strict=True):
        assert obj and obj.type == "MESH" and not obj.library and obj.name == name, (name, obj)
        collection.objects.link(obj)
    # The new open staircase and arched entrance supersede these two early study models.
    retired = [
        o
        for o in scene.objects
        if o.name.startswith("文学园 1 栋 · 山墙穿堂")
        or o.name == "文学园至东教 · 分段长阶与左幅有盖通道"
    ]
    assert len(retired) == 6
    for obj in retired:
        obj.hide_render = True
        obj.hide_viewport = True
    for lib in list(campus.libraries):
        assert not lib.users_id
        campus.libraries.remove(lib)
    # Detach Blender's append-history references. No other .blend should be needed.
    for bucket in (
        campus.meshes,
        campus.materials,
        campus.node_groups,
        campus.collections,
        campus.objects,
    ):
        weak = [v for v in bucket if v.library_weak_reference]
        if weak:
            print("LOCALIZE", len(weak), weak[0].name, flush=True)
        for item in weak:
            name = item.name
            clone = item.copy()
            assert not clone.library_weak_reference
            item.user_remap(clone)
            bucket.remove(item)
            clone.name = name
    stats["synced"] = names
    stats["appended"] = additions
    stats["retired"] = [o.name for o in retired]
    bpy.context.view_layer.update()

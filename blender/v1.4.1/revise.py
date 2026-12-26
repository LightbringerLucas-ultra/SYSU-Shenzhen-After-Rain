"""Model-only revision for the public v1.4.0 Blender files.
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P revise.py -- INPUT_SCENES EMPTY_OUTPUT [01 02 ... 50 51 55 65]
Use a separate directory. Keep original Textures and Fonts beside the new scenes directory.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np
from east import annexe, service_panels
from engineering import bridge
from geometry import stats
from literature import courtyard
from medicine import hall, waterside

from library import library
from roof import roofs

CAMPUS = {50: "校园_02_", 51: "校园_09_", 55: "校园_09B_", 65: "校园_10-11_"}


def code(p):
    if p.name.startswith("院楼_"):
        return int(p.name.split("_")[1])
    return next((i for i, v in CAMPUS.items() if p.name.startswith(v)), None)


def geometry(s, i):
    if i in CAMPUS:
        library(s)
    if i not in (50, 51, 65):
        roofs(s)
    if i in (1, 2, 3, 55):
        annexe(s)
        service_panels(s)
    if i in (4, 5, 6, 7, 55):
        bridge(s)
    if i in (13, 14, 15, 16, 17, 18, 55):
        hall(s)
        waterside(s)


def assets(s):
    b = bpy.data
    assert (
        len(b.scenes) == 1
        and not b.libraries
        and not b.sounds
        and not s.sequence_editor
        and len(b.texts) == 1
        and b.texts[0].name == "请先读我"
    )
    paths = sorted(set(bpy.utils.blend_paths(absolute=False, packed=True)) - {""})
    assert all(p.startswith("//") and Path(bpy.path.abspath(p)).is_file() for p in paths), paths
    return paths


def fingerprint(m):
    h = hashlib.sha256()
    h.update(str((len(m.vertices), len(m.edges), len(m.loops), len(m.polygons))).encode())
    for prop, field, w, dtype in [
        ("position", "vector", 3, "f"),
        (".corner_vert", "value", 1, "i"),
        ("material_index", "value", 1, "i"),
    ]:
        if prop not in m.attributes:
            continue
        rows = m.attributes[prop].data
        a = np.empty(len(rows) * w, dtype)
        rows.foreach_get(field, a)
        if dtype == "f":
            assert np.isfinite(a).all()
        h.update(a)
    h.update(str([x.name if x else None for x in m.materials]).encode())
    return h.hexdigest()


def identity(s):
    return {o.name: fingerprint(o.data) for o in s.objects if o.type == "MESH"}


def cameras(s):
    c = s.camera
    assert c and c.type == "CAMERA"
    return [
        s.frame_start,
        s.frame_end,
        s.frame_current,
        s.render.fps,
        s.render.resolution_x,
        s.render.resolution_y,
        s.render.filepath,
        c.name,
        c.data.lens,
        *list(c.matrix_world.translation),
        *list(c.matrix_world.to_quaternion()),
    ]


def validate_new(s):
    quality = {}
    for name in stats["built"]:
        o = s.objects[name]
        me = o.data
        assert not o.hide_render and o.visible_camera and not o.hide_viewport, name
        assert len(me.vertices) == stats["built"][name][0]
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.normal_update()
        bad = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        smallest = min(f.calc_area() for f in bm.faces)
        vol = bm.calc_volume(signed=True)
        assert not bad and smallest > 1e-8 and vol > 0, (name, bad, smallest, vol)
        bm.free()
        quality[name] = [bad, smallest, vol]
    return quality


def process(p, out, i):
    stats.clear()
    assert not out.exists(), out
    bpy.ops.wm.open_mainfile(filepath=str(p.resolve()), load_ui=True, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    paths = assets(s)
    cam = cameras(s)
    print("OPENED", i, flush=True)
    old = identity(s)
    print("AUDITED", i, flush=True)
    note = bpy.data.texts[0]
    body = note.as_string()
    if "v1.4.0" not in body or "v1.4.1" in body:
        raise ValueError(f"Expected an original v1.4.0 scene: {p.name}")
    note.clear()
    note.write(
        body.replace("v1.4.0", "v1.4.1 · 航拍核对模型版")
        + "\n场景基于 v1.4.0，几何修订于原片完成之后。院楼、屋面及新增构件的细部尺寸为目视估算。"
    )
    if i == 3:
        courtyard(s, next(p.parent.glob("院楼_01_*.blend")))
    geometry(s, i)
    bpy.context.view_layer.update()
    new = identity(s)
    changed = {k for k in old if old[k] != new.get(k)}
    assert changed == set(stats["removed"]) | set(stats.get("synced", ())), changed
    assert set(new) - set(old) == (set(stats["built"]) - set(old)) | set(stats.get("appended", ()))
    cur_cam = cameras(s)
    assert cam[:8] == cur_cam[:8] and np.allclose(cam[8:], cur_cam[8:], atol=1e-6, rtol=1e-7), (
        cam,
        cur_cam,
    )
    assert paths == assets(s), set(paths) ^ set(assets(s))
    print("VALIDATING", i, flush=True)
    quality = validate_new(s)
    out.parent.mkdir(parents=True, exist_ok=True)
    print("MODEL", i, len(old), len(new), len(changed), len(quality), flush=True)
    if report := os.environ.get("SYSU_MODEL_REPORT"):
        q = Path(report)
        q.mkdir(exist_ok=True, parents=True)
        (q / f"{i:02}.json").write_text(
            json.dumps(
                {
                    "file": p.name,
                    "original": old,
                    "after": new,
                    "quality": quality,
                    "stats": stats,
                    "camera": cam,
                    "assets": paths,
                },
                ensure_ascii=False,
                indent=1,
            ),
            "utf8",
        )
    status = bpy.ops.wm.save_as_mainfile(
        filepath=str(out.resolve()), copy=True, compress=True, relative_remap=False, check_existing=False
    )
    if status != {"FINISHED"}:
        raise OSError(f"Could not save {out}")
    print("SAVED", i, out.stat().st_size, flush=True)


def main():
    if not bpy.app.background or "--" not in sys.argv:
        raise RuntimeError(__doc__)
    if not __debug__:
        raise RuntimeError("Enable Python assertions to run the model checks.")
    args = sys.argv[sys.argv.index("--") + 1 :]
    if len(args) < 2:
        raise ValueError(__doc__)
    src, dest, *ids = args
    src = Path(src).resolve(strict=True)
    dest = Path(dest).resolve()
    if src == dest:
        raise ValueError("Use a separate directory for the revised scenes.")
    files = {}
    for p in src.glob("*.blend"):
        i = code(p)
        if i is None:
            continue
        if i in files:
            raise ValueError(f"Duplicate scene {i}")
        files[i] = p
    work = list(map(int, ids)) if ids else sorted(files)
    if not work or len(work) != len(set(work)) or not set(work) <= set(files):
        raise ValueError(f"Available scene IDs in the input folder: {sorted(files)}")
    if 3 in work and 1 not in files:
        raise FileNotFoundError("03 requires the original 01 in the input folder.")
    for i in work:
        target = dest / files[i].name
        if target.exists():
            raise FileExistsError(target)
    for i in work:
        process(files[i], dest / files[i].name, i)


if __name__ == "__main__":
    main()

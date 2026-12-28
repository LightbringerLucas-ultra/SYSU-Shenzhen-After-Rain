"""Create native winter scenes. Geometry and lights are editable in Blender."""

import filecmp
import os
import sys
from pathlib import Path

import bpy
import decor
import numpy as np
from layout import load, newdir, paths, project
from look import relight, surface
from timeline import frames, ranges

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "制作文件" / "tools"))
from common_guard import (
    atomic_write_bytes,
    normalize_blend_rel,
    pid_temp_path,
    safe_filename,
)
from node_guard import purge_unused

stagedir = project / "场景"


def target(i):
    return stagedir / (
        "院楼_08_材料学院.blend"
        if i == 8
        else ("校园_01-08_相山雪夜.blend" if i == 65 else paths[i].name)
    )


def arrange(t):
    # position the connected graph with space for socket labels
    if not t:
        return
    sinks = [n for n in t.nodes if n.type in ("GROUP_OUTPUT", "OUTPUT_MATERIAL", "OUTPUT_WORLD")]
    if not sinks:
        return
    depths = {}
    todo = [(n, 0) for n in sinks]
    for repeat in range(88):
        if not todo:
            break
        more = []
        for n, d in todo:
            if depths.get(n, -1) >= d:
                continue
            depths[n] = d
            for inp in n.inputs:
                for link in inp.links:
                    more.append((link.from_node, d + 1))
        todo = more
    h = {}
    for n, d in sorted(depths.items(), key=lambda z: z[1]):
        if n.parent:
            continue
        size = max(300, len([x for x in n.inputs if x.enabled and not x.hide]) * 31 + 154)
        if n.type == "BSDF_PRINCIPLED":
            size = 845
        if n.type == "TEX_NOISE":
            size = 490
        n.location = (796 - d * 324, 380 - h.get(d, 0))
        h[d] = h.get(d, 0) + size


def prepare(i, fs, rec=False):
    print("PREPARE", i, flush=True)
    s = load(i)
    if s.get("built_winter_150"):
        raise ValueError("请使用未经冬季布景的原建筑工程")
    if i == 8:
        # isolate the aligned courtyard take from the older multi-scene source
        for sc in list(bpy.data.scenes):
            if sc != s:
                bpy.data.scenes.remove(sc)
        purge_unused(s)
        s.name = "院楼 08 · 材料学院"
    s.frame_set(fs[0])
    relight(s, i)
    surface(s, i)
    decor.build(s, i, fs)
    s["built_winter_150"] = 1
    import ice

    ice.build(s, i)
    if rec:
        for t in bpy.data.node_groups:
            if t.name.startswith("积雪"):
                arrange(t)
        for m in bpy.data.materials:
            if m.node_tree and (
                m.name.startswith("冬 · ")
                or any(
                    n.type == "ATTRIBUTE" and n.attribute_name == "窗内景" for n in m.node_tree.nodes
                )
            ):
                arrange(m.node_tree)
        arrange(s.world.node_tree)
    return s


def camera(s):
    dg = bpy.context.evaluated_depsgraph_get()
    c = s.camera.evaluated_get(dg)
    r = s.render
    proj = c.calc_matrix_camera(
        dg, x=r.resolution_x, y=r.resolution_y, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y
    )
    w = c.matrix_world.copy()
    d = c.data
    return dict(
        name=c.name,
        world=np.array(w).tolist(),
        proj=np.array(proj).tolist(),
        lens=float(d.lens),
        focus=float(d.dof.focus_distance),
        fstop=float(d.dof.aperture_fstop),
        blur=float(r.motion_blur_shutter),
        enabled=d.dof.use_dof,
    )


def save(s, i, fs):
    stagedir.mkdir(parents=True, exist_ok=True)
    for im in list(bpy.data.images) + list(bpy.data.fonts):
        if getattr(im, "packed_file", None):
            continue
        if not getattr(im, "filepath", None) or im.filepath.startswith("<"):
            continue
        path = Path(bpy.path.abspath(normalize_blend_rel(im.filepath))).resolve()
        if not path.is_file():
            alt = (
                newdir.parent
                / ("Fonts" if isinstance(im, bpy.types.VectorFont) else "Textures")
                / path.name
            )
            if alt.is_file():
                path = alt
            elif not im.users or getattr(im, "packed_file", None):
                continue
            else:
                raise ValueError(("missing", im.name, path))
        kind = "Fonts" if isinstance(im, bpy.types.VectorFont) else "Textures"
        dest = project / kind / safe_filename(path.name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.is_file():
            atomic_write_bytes(dest, path.read_bytes())
        elif not filecmp.cmp(path, dest, shallow=False):
            raise ValueError("贴图或字体重名且内容不同 " + path.name)
        im.filepath = "//../" + kind + "/" + dest.name
    s.render.filepath = "//../Rendered/s%02d_" % i
    s.frame_start = min(fs)
    s.frame_end = max(fs)
    s.frame_set(fs[(len(fs) - 1) // 2] if i != 65 else 344)
    if i == 65:
        s.name = "校园 01–08、10–11 · 相山雪夜"
    if i == 8:
        for m in list(s.timeline_markers):
            if m.frame < fs[0] or m.frame > fs[-1]:
                s.timeline_markers.remove(m)
    s["冬季布景"] = "雪层、松枝、灯光与建筑窗景为场景内容。动态降雪与空气透视在片后按相机和深度合成。"
    s["本片使用帧"] = "、".join(str(a) + "–" + str(b) for a, b in ranges(i))
    for c in bpy.data.cameras:
        c.show_limits = False

    bpy.context.preferences.filepaths.save_version = 0
    path = stagedir / safe_filename(target(i).name)
    if path.exists():
        raise FileExistsError(path)
    temporary = pid_temp_path(path, "tmp.blend")
    try:
        result = bpy.ops.wm.save_as_mainfile(
            filepath=str(temporary), compress=True, relative_remap=False, copy=True
        )
        if "FINISHED" not in result or temporary.stat().st_size < 128:
            raise RuntimeError("场景未完整保存")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    print("STAGED", i, path.name, path.stat().st_size, flush=True)


def engage(s, width, samples, blur=False, fmt="PNG"):
    # Keep the scene render settings without starting a GPU job.
    r = s.render
    c = s.cycles
    c.device = "GPU"
    c.denoising_use_gpu = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    if hasattr(c, "denoising_quality"):
        c.denoising_quality = "HIGH"
    c.denoising_prefilter = "ACCURATE"
    c.samples = samples
    c.adaptive_min_samples = min(28, max(4, samples // 4))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.011 if samples > 64 else 0.03
    c.seed = 1773
    c.use_animated_seed = False
    c.max_bounces = 5
    c.diffuse_bounces = 2
    c.glossy_bounces = 3
    c.sample_clamp_indirect = 4.0
    r.use_persistent_data = False
    r.use_motion_blur = blur
    r.use_compositing = False
    r.use_sequencer = False
    r.resolution_percentage = 100
    r.resolution_x = width
    r.resolution_y = round(width * 16 / 9)
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "MULTI_LAYER_IMAGE" if fmt == "OPEN_EXR_MULTILAYER" else "IMAGE"
    r.image_settings.file_format = fmt
    r.image_settings.color_depth = "16"
    r.image_settings.color_mode = "RGBA" if fmt != "PNG" else "RGB"
    r.image_settings.compression = 9
    s.view_layers[0].use_pass_z = fmt != "PNG"
    if fmt != "PNG":
        r.image_settings.exr_codec = "ZIP"
    r.film_transparent = False


def closeups(s):
    import enamel
    import frazil
    import glass_focus
    import holly

    # Read the unmodified depth-of-field curves before inserting any new keys.
    reference = {}
    for a, b in ((137, 232), (385, 448)):
        for f in range(a, b + 1):
            s.frame_set(f)
            reference[str(f)] = camera(s)
    for key, module, f in (("tile", enamel, 137), ("pool", frazil, 181), ("desk", holly, 385)):
        s.frame_set(f)
        module.build(s)
        glass_focus.focus(s, key, reference)
    for m in bpy.data.materials:
        if m.node_tree and m.name.startswith("冬 · 近景"):
            arrange(m.node_tree)
    purge_unused(s)
    s.frame_set(344)
    s["近景修订"] = "R03 釉瓦霜沿和滴水，R04 霜花薄冰与落叶，R07 阅览灯下的冷杉枝。"


def build(i):
    fs = [f for j, f in frames if j == i]
    s = prepare(i, fs, True)
    engage(s, 1440, 192, True, fmt="OPEN_EXR_MULTILAYER")
    if i == 65:
        closeups(s)
    save(s, i, fs)

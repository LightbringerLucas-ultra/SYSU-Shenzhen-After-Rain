import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import os

from timeline import filename, info

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from common_guard import atomic_write_json, pid_temp_path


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


def engage(s, width, samples, blur=False, fmt="PNG"):
    if not spec["cpu"]:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "OPTIX"
        p.refresh_devices()
        for d in p.devices:
            d.use = d.type == "OPTIX"
        print("GPU", [(d.name, d.type) for d in p.devices if d.use], flush=True)
        assert any(d.use for d in p.devices)
    r = s.render
    c = s.cycles
    c.device = "CPU" if spec["cpu"] else "GPU"
    c.denoising_use_gpu = not spec["cpu"]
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


def rig(s, i, width, samples, threshold):
    engage(s, width, samples, True, fmt="OPEN_EXR_MULTILAYER")
    if len(s.view_layers) > 1:
        for v in list(s.view_layers)[1:]:
            v.use = False
    layer = s.view_layers[0]
    for key in dir(layer):
        if key.startswith("use_pass_"):
            try:
                setattr(layer, key, key in ("use_pass_combined", "use_pass_z"))
            except:
                pass
    cy = layer.cycles
    for name in (
        "denoising_store_passes",
        "use_pass_debug_sample_count",
        "use_pass_shadow_catcher",
        "use_pass_volume_direct",
        "use_pass_volume_indirect",
    ):
        if hasattr(cy, name):
            setattr(cy, name, False)
    c = s.cycles
    c.max_bounces = 6
    c.diffuse_bounces = 2
    c.transparent_max_bounces = max(c.transparent_max_bounces, 8)
    c.adaptive_min_samples = min(48, max(6, samples // 4))
    c.adaptive_threshold = threshold
    c.use_light_tree = True
    c.use_animated_seed = False
    s.render.use_file_extension = True
    s.render.image_settings.exr_codec = "PIZ"
    s.render.use_overwrite = True
    s.render.use_placeholder = False


def main(spec):
    bpy.ops.wm.open_mainfile(filepath=spec["scene"], load_ui=False, use_scripts=False)
    s = bpy.context.scene
    i = spec["id"]
    a = spec["a"]
    b = spec["b"]
    folder = Path(spec["folder"])
    quick = spec["draft"]
    macro = info[i, a][0] in (3, 4, 7)
    rig(
        s,
        i,
        432 if quick else (2160 if macro else 1350),
        16 if quick else (320 if macro else 160),
        0.026 if quick else (0.00535 if macro else 0.0105),
    )
    if quick:
        s.cycles.adaptive_min_samples = 4
    begin, end = info[i, a][1:]
    if "first" not in spec:
        import blender_preflight as auditor

        sys.argv = ["blender", "--", "--mode", "render", "--report", str(folder / "preflight.json")]
        if auditor.main():
            raise RuntimeError("场景未通过预检")
        cameras = {}
        for f in range(max(a - 1, begin), min(b + 1, end) + 1):
            s.frame_set(f)
            cameras[str(f)] = camera(s)
        atomic_write_json(folder / "motion.json", cameras)
        print("相机", len(cameras), s.name, flush=True)
        return
    if spec["check"] or not json.loads((folder / "preflight.json").read_text("utf8"))["ok"]:
        raise RuntimeError("请先检查场景")
    scratch = Path(spec["scratch"])
    first, last = spec["first"], spec["last"]
    if not a <= first <= last <= b or last - first >= 24:
        raise ValueError("单批帧数无效")
    s.frame_start = begin
    s.frame_end = end
    s.frame_step = 1
    for frame in range(first, last + 1):
        s.frame_set(frame)
        dest = scratch / (filename(i, frame) + ".exr")
        tmp = pid_temp_path(dest, "tmp.exr")
        s.render.filepath = str(tmp)
        try:
            if "FINISHED" not in bpy.ops.render.render(write_still=True) or tmp.stat().st_size <= 16000:
                raise RuntimeError("EXR 生成失败")
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)


spec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text("utf8"))
main(spec)

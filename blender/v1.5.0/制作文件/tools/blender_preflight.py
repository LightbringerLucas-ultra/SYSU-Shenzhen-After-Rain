"""Blender 5.3.0 Scene Preflight & Packaging Safety Auditor.

Run inside Blender background mode:
  blender -b --factory-startup --disable-autoexec scene.blend --python tools/blender_preflight.py -- \
    --mode render --report qc/preflight.json

Catches recurring project bugs BEFORE expensive renders or public packaging:
1. Missing external textures/fonts or absolute/backslash paths (model141/v1.3.0/work font loss)
2. Cycles use_persistent_data=True in long batch render mode (v1.0/v1.1 2.5x-7x slowdown)
3. Emission-heavy shaders with Light Tree / emission sampling enabled (schools_r4 OOM crash)
4. Volume-only atmospheric containers accidentally linked to Surface port (schools_r4 #55 black mask)
5. Geometry Nodes ObjectInfo/CollectionInfo targets at risk from orphans_purge (v1.4.0 s10 tree loss)
6. Motion-blur boundary keyframes clamped to CONSTANT extrapolation (schools_r4 R11 sharp edge frames)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_guard import atomic_write_text, normalize_blend_rel


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Blender scene preflight auditor")
    p.add_argument("--mode", choices=("render", "matte", "public"), default="render")
    p.add_argument("--report", help="Optional JSON output path")
    p.add_argument("--strict-warnings", action="store_true", help="Exit non-zero on warnings too")
    return p.parse_args(argv)


def check_external_assets(mode: str) -> tuple[list[str], list[str], dict[str, int]]:
    errors: list[str] = []
    warnings: list[str] = []
    stats = {"images": 0, "packed_images": 0, "fonts": 0}

    for im in bpy.data.images:
        if im.source not in {"FILE", "SEQUENCE"}:
            continue
        stats["images"] += 1
        if im.packed_file is not None:
            stats["packed_images"] += 1
            continue
        raw = im.filepath or ""
        if "\\" in raw:
            warnings.append(f"image_backslash_path:{im.name}:{raw}")
        abs_p = Path(bpy.path.abspath(normalize_blend_rel(raw))).resolve()
        if not abs_p.is_file():
            errors.append(f"missing_image:{im.name}:{raw}")
        if mode == "public" and not raw.replace("\\", "/").startswith("//"):
            errors.append(f"non_relative_public_image:{im.name}:{raw}")

    for ft in bpy.data.fonts:
        raw = ft.filepath or ""
        if raw in {"", "<builtin>"}:
            continue
        stats["fonts"] += 1
        if ft.packed_file is not None:
            continue
        abs_p = Path(bpy.path.abspath(normalize_blend_rel(raw))).resolve()
        if not abs_p.is_file():
            errors.append(f"missing_font:{ft.name}:{raw}")
        if mode == "public":
            if "kaiti" in raw.lower() or "windows/fonts" in raw.replace("\\", "/").lower():
                errors.append(f"system_font_in_public:{ft.name}:{raw}")
            if not raw.replace("\\", "/").startswith("//"):
                errors.append(f"non_relative_public_font:{ft.name}:{raw}")

    return errors, warnings, stats


def check_cycles_and_shaders(scene: bpy.types.Scene, mode: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if scene.render.engine == "CYCLES":
        if mode in {"render", "matte"} and scene.render.use_persistent_data:
            errors.append("cycles_use_persistent_data_enabled: causes 2.5x-7x degradation in Blender 5.3 OptiX")
        if mode == "matte" and getattr(scene.cycles, "use_light_tree", False):
            errors.append("matte_light_tree_enabled: set scene.cycles.use_light_tree=False to prevent OOM")

    emission_sampling_risks: list[str] = []
    volume_surface_risks: list[str] = []
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        out_nodes = [n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]
        for out in out_nodes:
            surf = out.inputs.get("Surface")
            vol = out.inputs.get("Volume")
            if surf and surf.is_linked and vol and vol.is_linked:
                if any(k in mat.name for k in ("薄霭", "雾", "Fog", "Mist", "Volume", "Atmosphere")):
                    volume_surface_risks.append(mat.name)
            if mode == "matte" and surf and surf.is_linked:
                from_node = surf.links[0].from_node
                if from_node.type == "EMISSION":
                    es = getattr(mat.cycles, "emission_sampling", "AUTO")
                    if es != "NONE":
                        emission_sampling_risks.append(f"{mat.name}({es})")

    if emission_sampling_risks:
        errors.append(f"matte_emission_sampling_not_none:{len(emission_sampling_risks)}:{emission_sampling_risks[:5]}")
    if volume_surface_risks:
        warnings.append(f"atmosphere_material_has_surface_link:{volume_surface_risks[:5]}")
    return errors, warnings


def check_geometry_node_refs() -> tuple[list[str], dict[str, int]]:
    warnings: list[str] = []
    ref_objects: set[str] = set()
    ref_collections: set[str] = set()
    missing_targets: list[str] = []

    for ng in bpy.data.node_groups:
        if ng.type != "GEOMETRY":
            continue
        for node in ng.nodes:
            if node.bl_idname == "GeometryNodeObjectInfo":
                tgt = node.inputs["Object"].default_value
                if tgt is None:
                    missing_targets.append(f"{ng.name}.{node.name}:NoneObject")
                else:
                    ref_objects.add(tgt.name)
            elif node.bl_idname == "GeometryNodeCollectionInfo":
                tgt = node.inputs["Collection"].default_value
                if tgt is None:
                    missing_targets.append(f"{ng.name}.{node.name}:NoneCollection")
                else:
                    ref_collections.add(tgt.name)

    if missing_targets:
        warnings.append(f"gn_null_targets:{len(missing_targets)}:{missing_targets[:5]}")
    return warnings, {
        "gn_referenced_objects": len(ref_objects),
        "gn_referenced_collections": len(ref_collections),
    }


def check_camera_motion_blur(scene: bpy.types.Scene) -> list[str]:
    warnings: list[str] = []
    cam = scene.camera
    if not cam:
        return ["no_active_camera"]
    if not scene.render.use_motion_blur:
        return warnings
    ad = cam.animation_data
    if not ad or not ad.action:
        return warnings

    fcurves = []
    if hasattr(ad.action, "fcurves"):
        fcurves = list(ad.action.fcurves)
    elif hasattr(ad.action, "layers"):
        for layer in ad.action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    fcurves.extend(cb.fcurves)

    boundary_clamped = 0
    for fc in fcurves:
        if fc.data_path not in {"location", "rotation_euler", "rotation_quaternion"}:
            continue
        if len(fc.keyframe_points) < 2:
            continue
        k_first = fc.keyframe_points[0].co.x
        k_last = fc.keyframe_points[-1].co.x
        if fc.extrapolation == "CONSTANT" and (
            abs(k_first - scene.frame_start) < 0.01 or abs(k_last - scene.frame_end) < 0.01
        ):
            boundary_clamped += 1

    if boundary_clamped:
        warnings.append(
            f"camera_motion_blur_boundary_constant_extrapolation:{boundary_clamped}_fcurves "
            "(extend keyframes >=1 frame past shot start/end or use LINEAR extrapolation)"
        )
    return warnings


def main() -> int:
    args = parse_args()
    scene = bpy.context.scene
    errors: list[str] = []
    warnings: list[str] = []

    e1, w1, asset_stats = check_external_assets(args.mode)
    e2, w2 = check_cycles_and_shaders(scene, args.mode)
    w3, gn_stats = check_geometry_node_refs()
    w4 = check_camera_motion_blur(scene)

    errors.extend(e1 + e2)
    warnings.extend(w1 + w2 + w3 + w4)

    if args.mode == "public":
        if len(bpy.data.scenes) != 1:
            warnings.append(f"multiple_scenes_in_public:{len(bpy.data.scenes)}")
        if len(bpy.data.texts) > 0:
            warnings.append(f"embedded_text_blocks_in_public:{[t.name for t in bpy.data.texts]}")

    report: dict[str, Any] = {
        "blend": bpy.data.filepath,
        "scene": scene.name,
        "mode": args.mode,
        "frame_range": [scene.frame_start, scene.frame_end],
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "assets": asset_stats,
        "geometry_nodes": gn_stats,
        "ok": len(errors) == 0 and (not args.strict_warnings or len(warnings) == 0),
        "errors": errors,
        "warnings": warnings,
    }

    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(rp, text)
    print(text, flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

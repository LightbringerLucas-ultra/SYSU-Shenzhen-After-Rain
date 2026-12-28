"""Render a checked scene in bounded Blender processes. Only publish complete EXRs."""

from __future__ import annotations

import json
import os
import subprocess as sp
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
tools = here.parent / "tools"
sys.path.insert(0, str(tools))
from common_guard import (
    atomic_write_json,
    clamp_depth_for_float16,
    pid_temp_path,
    verify_image_file,
)
from render_supervisor import build_parser, run_supervisor, wait_for_ac_power


def blender_args(blender, spec):
    return [
        str(blender),
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "-P",
        str(here / "src/blender_render.py"),
        "--",
        str(spec),
    ]


def checked_exr(source, dest):
    import numpy as np
    import OpenEXR

    def passes(im):
        return {name: ch.pixels for k in range(len(im.parts)) for name, ch in im.channels(k).items()}

    temporary = pid_temp_path(dest, "tmp.exr")
    try:
        with OpenEXR.File(str(source)) as im:
            layers = passes(im)
            z = next(a for name, a in layers.items() if name.endswith("Depth.Z"))
            rgb = next(a for name, a in layers.items() if name.endswith("Combined"))
            if rgb.shape[:2] != z.shape or np.isnan(z).any() or not np.isfinite(rgb).all():
                raise ValueError("缺失或无效的深度和颜色通道")
            # Blender writes Z as float32 even in half-RGBA multilayer output.
            np.minimum(z, clamp_depth_for_float16(65504.0), out=z)
            for k in range(len(im.parts)):
                im.header(k).pop("File", None)
            im.write(str(temporary))
        if not verify_image_file(temporary)[0]:
            raise ValueError("EXR 写盘未完成")
        with OpenEXR.File(str(temporary)) as im:
            data = passes(im)
            assert np.array_equal(z, next(a for name, a in data.items() if name.endswith("Depth.Z")))
            assert np.array_equal(rgb, next(a for name, a in data.items() if name.endswith("Combined")))
        os.replace(temporary, dest)
        source.unlink()
    finally:
        temporary.unlink(missing_ok=True)


def worker(blender, spec, first, last):
    data = json.loads(spec.read_text(encoding="utf-8"))
    if not data["a"] <= first <= last <= data["b"] or last - first >= 24:
        raise ValueError("无效的帧范围")
    root = spec.parent
    raw = root / (".batch-" + str(os.getpid()))
    raw.mkdir(exist_ok=False)
    run = raw / "request.json"
    atomic_write_json(run, dict(data, first=first, last=last, scratch=str(raw)))
    try:
        wait_for_ac_power(20, True)
        sp.run(blender_args(blender, run), check=True)
    finally:
        # Preserve completed frames if Blender exits before the end of a batch.
        for frame in range(first, last + 1):
            name = f"s{data['id']:02d}_{frame:04d}.exr"
            plate = raw / name
            if plate.is_file():
                checked_exr(plate, root / "EXR" / name)
        run.unlink(missing_ok=True)
        if not any(raw.iterdir()):
            raw.rmdir()


def render(blender, spec, data):
    if not data["check"]:
        wait_for_ac_power(20, True)
    # The full shot's camera matrices stay together, even when frames are split between workers.
    sp.run(blender_args(blender, spec), check=True)
    if data["check"]:
        return
    cmd = [
        sys.executable,
        "-X",
        "utf8",
        "-u",
        "-B",
        str(Path(__file__).resolve()),
        str(blender),
        str(spec),
    ]
    escaped = sp.list2cmdline(cmd).replace("{", "{{").replace("}", "}}")
    args = build_parser().parse_args(
        [
            "--state",
            str(spec.parent / "progress.json"),
            "--output-dir",
            str(spec.parent / "EXR"),
            "--pattern",
            "s%02d_{frame:04d}.exr" % data["id"],
            "--start",
            str(data["a"]),
            "--end",
            str(data["b"]),
            "--batch-size",
            "12",
            "--require-ac",
            "--max-stalls",
            "2",
            "--cmd-template",
            escaped + " {start} {end}",
        ]
    )
    if run_supervisor(args):
        raise RuntimeError("渲染未完成，请查看 progress.json")


if __name__ == "__main__":
    worker(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

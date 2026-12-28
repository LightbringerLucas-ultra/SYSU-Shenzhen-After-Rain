"""从可编辑的场景重制一帧或整镜。输出放在指定的新目录。"""

import argparse
import json
import os
import shutil
import subprocess as sp
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / "src"))
import guarded_batch
from common_guard import (
    atomic_write_bytes,
    atomic_write_json,
    ffmpeg_bt709_in_args,
    ffmpeg_bt709_out_args,
    ffmpeg_bt709_vf_prefix,
    pid_temp_path,
    sha256_file,
)
from timeline import filename, info


def movie_command(temp):
    # BGR samples from the compositor are full range. State this conversion
    # explicitly so the tag lock never squeezes the levels twice.
    vf = (
        ffmpeg_bt709_vf_prefix()
        + ",scale=in_range=full:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv444p"
    )
    return [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-video_size",
        "1080x1920",
        "-framerate",
        "48",
        *ffmpeg_bt709_in_args(),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "0",
        "-threads",
        "6",
        "-g",
        "16",
        "-pix_fmt",
        "yuv444p",
        *ffmpeg_bt709_out_args(),
        "-video_track_timescale",
        "24000",
        "-movflags",
        "+faststart",
        str(temp),
    ]


def locate(choice):
    if choice:
        return Path(choice).expanduser().resolve()
    folder = Path(os.environ.get("LOCALAPPDATA", ""))
    candidate = folder / "Programs/Blender/blender-5.3.0-windows-x64/blender.exe"
    if candidate.is_file():
        return candidate
    alt = Path(os.environ.get("PROGRAMFILES", "")) / "Blender Foundation/Blender 5.3/blender.exe"
    if alt.is_file():
        return alt
    f = shutil.which("blender")
    if f:
        return Path(f)
    raise RuntimeError("请用 --blender 指定 Blender 5.3 的可执行文件")


def composite(d, opts):
    # Keep projection matrices and depth in register even after a local camera edit.
    import cv2
    import finish
    import numpy as np
    import snowfall
    import trimming

    i = d["id"]
    folder = Path(d["folder"])
    lo = d["a"]
    hi = d["b"]
    mapping = json.loads((folder / "motion.json").read_text("utf8"))
    snowfall.shot = lambda x: mapping
    cp = Path(d["ocio"])
    if not os.getenv("BLENDER_OCIO") and cp.is_file():
        os.environ["BLENDER_OCIO"] = str(cp)
    output = folder / "PNG"
    output.mkdir(exist_ok=True)
    encode = None
    if opts.movie:
        target = folder / ("R%02d.mov" % d["k"])
        temp = pid_temp_path(target, "tmp.mov")
        encode = sp.Popen(movie_command(temp), stdin=sp.PIPE)
    try:
        for f in range(lo, hi + 1):
            name = filename(i, f)
            rgb, z = finish.read(folder / "EXR" / (name + ".exr"))
            im = finish.look(
                rgb,
                z,
                i,
                f,
                intensity=opts.snow,
                glow=opts.glow,
                exposure=opts.exposure,
                outw=2160 if opts.native else 1080,
            )
            a = np.ascontiguousarray(np.rint(im[:, :, ::-1] * 65535.0).astype(np.uint16))
            if opts.titles:
                a = trimming.overlay(a, i, f)
            atomic_write_bytes(output / (name + ".png"), cv2.imencode(".png", a, [16, 2])[1].tobytes())
            if encode:
                frame = cv2.convertScaleAbs(a, alpha=1 / 257.0).tobytes()
                encode.stdin.write(frame)
                encode.stdin.write(frame)
            print("合成", name, flush=True)
    finally:
        if encode:
            encode.stdin.close()
            if encode.wait():
                raise RuntimeError("FFmpeg 写入失败")
    if encode:
        os.replace(temp, target)
    print("完成", folder)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("shot", type=int, choices=range(1, 31), metavar="镜号", help="按镜头表输入 1 至 30")
    p.add_argument("out", type=Path, help="输出在新目录")
    p.add_argument("--frame", type=int, help="指定原场景帧号，只制作该帧")
    p.add_argument("--native", action="store_true", help="近景按原始 2160 × 3840 输出 PNG")
    p.add_argument("--titles", action="store_true", help="把成片题字叠入生成的 PNG")
    p.add_argument("--movie", action="store_true", help="同时输出剪辑工程所用的 48 fps 无题字 MOV")
    p.add_argument("--draft", action="store_true", help="小尺寸快速试光，勿作正式素材")
    p.add_argument("--cpu", action="store_true", help="使用 CPU 渲染，默认使用 NVIDIA OptiX")
    p.add_argument("--check", action="store_true", help="只读取工程，核对相机，跳过绘制")
    p.add_argument("--blender", help="Blender 5.3 的可执行文件路径")
    p.add_argument("--snow", type=float, default=1.0, help="落雪强度系数")
    p.add_argument("--glow", type=float, default=1.0, help="灯光光晕系数")
    p.add_argument("--exposure", type=float, default=0.0, help="曝光补偿，单位为挡")
    p.add_argument("--resume", action="store_true", help="用相同场景和设置继续上次中断的输出")
    opts = p.parse_args()
    if opts.native and (opts.draft or opts.shot not in (3, 4, 7) or opts.movie or opts.titles):
        p.error("--native 仅适用于 3、4、7 号镜头的原尺寸无题字 PNG。")
    if opts.movie and (opts.frame is not None or opts.titles or opts.draft):
        p.error("--movie 用于完整的无题字镜头")
    if opts.movie and not shutil.which("ffmpeg"):
        p.error("找不到 FFmpeg")
    rows = json.loads((here / "shots.json").read_text("utf8"))
    d = rows[opts.shot - 1]
    i = d["id"]
    if opts.frame is not None:
        if not d["a"] <= opts.frame <= d["b"] or info.get((i, opts.frame), (-1,))[0] != opts.shot:
            p.error("所选帧不在这个镜头内")
        d["a"] = d["b"] = opts.frame
    blender = locate(opts.blender)
    if not blender.is_file():
        p.error("找不到 Blender")
    source = here.parents[1] / "Blender工程/场景" / d["blend"]
    if not source.is_file():
        p.error("找不到场景文件 " + source.name)
    spec = opts.out.resolve() / "shot.json"
    d.update(
        scene=str(source),
        folder=str(opts.out.resolve()),
        draft=opts.draft,
        cpu=opts.cpu,
        check=opts.check,
        ocio=str(blender.parent / "5.3/datafiles/colormanagement/config.ocio"),
        model_sha256=sha256_file(source),
    )
    if opts.resume:
        if not spec.is_file() or json.loads(spec.read_text("utf8")) != d:
            p.error("仅可在场景、帧段和渲染设置均一致时续跑")
        if (opts.out / ("R%02d.mov" % opts.shot)).is_file():
            p.error("已有完成的剪辑文件，请保留原文件并使用新的输出目录")
    elif opts.out.exists() and (not opts.out.is_dir() or any(opts.out.iterdir())):
        p.error("请指定新的输出目录或使用 --resume 继续未完成的任务")
    opts.out.mkdir(parents=True, exist_ok=True)
    if not opts.resume:
        atomic_write_json(spec, d)
    guarded_batch.render(blender, spec, d)
    if not opts.check:
        composite(d, opts)


if __name__ == "__main__":
    main()

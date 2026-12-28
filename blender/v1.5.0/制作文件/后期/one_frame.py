"""把场景线性 EXR 和 Z 深度合成为雪景的单帧，输出 16 位 sRGB PNG。"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import cv2
import finish
import numpy as np
import timeline
import trimming

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common_guard import atomic_write_bytes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scene", type=int, help="场景编号")
    parser.add_argument("frame", type=int, help="原工程帧号")
    parser.add_argument("exr", type=Path)
    parser.add_argument("png", type=Path)
    parser.add_argument(
        "--native", action="store_true", help="按 2160 × 3840 的近景底图尺寸输出，不缩小"
    )
    parser.add_argument("--titles", action="store_true")
    parser.add_argument("--snow", type=float, default=1.0)
    parser.add_argument("--glow", type=float, default=1.0)
    parser.add_argument("--exposure", type=float, default=0.0)
    args = parser.parse_args()
    if not (args.scene, args.frame) in timeline.info:
        parser.error("该帧未用于本片，请查镜头表。")
    if args.png.suffix.lower() != ".png":
        parser.error("请指定输出 PNG 文件名。")
    im, z = finish.read(args.exr)
    if args.native and (args.titles or z.shape != (3840, 2160)):
        parser.error("--native 需要 2160 × 3840 的无题字底图。")
    x = finish.look(
        im,
        z,
        args.scene,
        args.frame,
        intensity=args.snow,
        glow=args.glow,
        exposure=args.exposure,
        outw=2160 if args.native else 1080,
    )
    bgr = np.ascontiguousarray(np.rint(x[:, :, ::-1] * 65535).astype(np.uint16))
    if args.titles:
        bgr = trimming.overlay(bgr, args.scene, args.frame)
    args.png.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(args.png, cv2.imencode(".png", bgr, [16, 3])[1].tobytes())
    print("完成", args.png.name)


if __name__ == "__main__":
    main()

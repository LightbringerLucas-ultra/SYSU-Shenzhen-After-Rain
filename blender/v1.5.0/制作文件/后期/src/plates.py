"""Scene-linear plates, rectangular Z, power-matched Blender view."""

import functools
import os
import sys
from pathlib import Path

import numpy as np
from layout import root

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import cv2
import OpenEXR
from common_guard import atomic_write_bytes, clamp_depth_for_float16, safe_filename


def readplate(path):
    if path.suffix == ".jxl":
        import imagecodecs

        a = (
            imagecodecs.jpegxl_decode(path.read_bytes(), numthreads=3)
            .view("float16")
            .astype(np.float32)
        )
        return np.ascontiguousarray(a[:, :, :3]), np.ascontiguousarray(
            np.minimum(a[:, :, 3], clamp_depth_for_float16(65504.0))
        )
    with OpenEXR.File(str(path)) as im:
        rgb = depth = None
        for k in range(len(im.parts)):
            for name, ch in im.channels(k).items():
                if name.endswith("Combined"):
                    rgb = ch.pixels[:, :, :3].astype(np.float32)
                elif name.endswith("Depth.Z"):
                    depth = ch.pixels.astype(np.float32)
        if depth is None or rgb is None:
            raise ValueError(("missing passes", path))
        return rgb, np.minimum(depth, clamp_depth_for_float16(65504.0))


def config_path():
    if os.environ.get("BLENDER_OCIO"):
        return Path(os.environ["BLENDER_OCIO"])
    if os.name == "nt":
        return (
            Path(os.environ["LOCALAPPDATA"])
            / "Programs/Blender/blender-5.3.0-windows-x64/5.3/datafiles/colormanagement/config.ocio"
        )
    raise FileNotFoundError("请用环境变量 BLENDER_OCIO 指定 Blender 5.3 的 config.ocio")


@functools.lru_cache(None)
def proc(look):
    import PyOpenColorIO as ocio

    config = ocio.Config.CreateFromFile(str(config_path()))
    color = config.getColorSpace("scene_linear").getName()
    agx = ocio.DisplayViewTransform(src=color, display="sRGB", view="AgX")
    if look:
        t = ocio.LookTransform(src=color, dst=color, looks=look)
        agx = ocio.GroupTransform([t, agx])
    return config.getProcessor(agx).getDefaultCPUProcessor()


def tone(im, exposure=0.12, look="AgX - Medium High Contrast"):
    x = np.ascontiguousarray(im * (2.0**exposure), dtype="f")
    proc(look).applyRGB(x)
    return x


def write_preview(p, a, width=540):
    if width and a.shape[1] != width:
        a = cv2.resize(a, (width, round(width * 16 / 9)), interpolation=cv2.INTER_AREA)
    atomic_write_bytes(
        p,
        cv2.imencode(
            ".jpg",
            np.clip(np.round(a[:, :, ::-1] * 255), 0, 255).astype("uint8"),
            [cv2.IMWRITE_JPEG_QUALITY, 96],
        )[1].tobytes(),
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        f = root / name
        rgb, z = readplate(f)
        print(f.name, rgb.shape, np.round(np.percentile(z, [1, 5, 50, 95, 99]), 3))
        write_preview(root / "proof" / safe_filename(f.stem + "_agx.jpg"), tone(rgb))

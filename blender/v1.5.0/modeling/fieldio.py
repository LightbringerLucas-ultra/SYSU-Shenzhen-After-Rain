"""Base maps are read-only. Generated meshes and masks go to the selected directory."""

import io
import os
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "制作文件" / "tools"))
from common_guard import atomic_write_bytes

banks = Path(__file__).resolve().parent / "banks"
folder = Path(os.environ["SYSU_FIELD_OUTPUT"]).resolve()


def gray(path):
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(path.name)
    return image


def png(path, image, params):
    ok, data = cv2.imencode(".png", image, params)
    if not ok:
        raise RuntimeError(path.name)
    atomic_write_bytes(path, data.tobytes())
    return True


def store_mesh(destination, *, compress=False, **arrays):
    data = io.BytesIO()
    writer = np.savez_compressed if compress else np.savez
    writer(data, **arrays)
    atomic_write_bytes(destination, data.getvalue())

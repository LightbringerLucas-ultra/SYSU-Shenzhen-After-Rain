"""Capture the page with several samples per frame and add them up in linear light (motion blur + 2x supersampling).
usage: render.py <workdir> <from> <to> [lo hi jobs]   -> <workdir>/out/o_####.png, 1080x1920"""

import os
import subprocess as sp
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import shutil

import cv2
import numpy as np

sys.path.insert(0, str(ROOT.parent / "tools"))
import json

from common_guard import atomic_write_bytes, chromium_deterministic_gpu_args

NODE = shutil.which("node") or "node"
x = np.arange(256) / 255.0
LIN = np.round(np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * 65535).astype("u2")


def enc(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def merge(args):
    raw, out, n, k = args
    cv2.setNumThreads(1)
    acc = np.zeros((1920, 1080, 3), "f4")
    for j in range(k):
        f = raw / f"f_{n:04d}_{j:02d}.png"
        im = cv2.imdecode(np.frombuffer(f.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        assert im is not None and im.shape == (3840, 2160, 3), f
        acc += cv2.resize(LIN[im], (1080, 1920), interpolation=cv2.INTER_AREA)
        f.unlink()
    v = enc(acc / k / 65535.0) * 255
    r = np.random.default_rng(n)
    v += (
        r.random(v.shape[:2] + (1,), "f4") + r.random(v.shape[:2] + (1,), "f4") - 1
    ) * 0.75  # one-level dither keeps the dark gradients free of steps
    atomic_write_bytes(
        out / f"o_{n:04d}.png",
        cv2.imencode(".png", np.clip(np.round(v), 0, 255).astype("u1"), [16, 1])[1].tobytes(),
    )
    (raw / f"f_{n:04d}.ok").unlink()
    return n


def main(work, a, b, lo=2, hi=16, jobs=8):
    work = Path(work)
    raw, out = work / "raw", work / "out"
    raw.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    if any(raw.iterdir()):
        raise RuntimeError("请选择一个新的临时输出文件夹。")
    env = dict(os.environ, SYSU_CHROMIUM_FLAGS=json.dumps(chromium_deterministic_gpu_args()))
    t0 = time.time()
    P = [
        sp.Popen(
            [
                NODE,
                str(ROOT / "src/shoot.cjs"),
                str(raw),
                "frames",
                str(a),
                str(b),
                str(jobs),
                str(i),
                str(lo),
                str(hi),
            ],
            stdout=sp.PIPE,
            stderr=sp.STDOUT,
            env=env,
        )
        for i in range(jobs)
    ]
    todo = set(range(a, b))
    fut = []
    with ProcessPoolExecutor(max(jobs + 1, 4)) as ex:
        while todo:
            alive = any(p.poll() is None for p in P)
            for f in list(raw.glob("f_*.ok")):
                n = int(f.stem[2:])
                if n in todo:
                    try:
                        k = int(f.read_text())
                    except ValueError:
                        continue
                    todo.discard(n)
                    fut.append(ex.submit(merge, (raw, out, n, k)))
            bad = [p for p in P if p.poll() not in (None, 0)]
            if bad:
                for p in P:
                    p.kill()
                raise SystemExit(bad[0].stdout.read().decode("utf8", "replace")[-1500:])
            if not alive and todo and not list(raw.glob("f_*.ok")):
                raise SystemExit(f"missing frames {sorted(todo)[:8]}")
            time.sleep(0.15)
        done = [f.result() for f in fut]
    ks = [
        r[1]
        for p in P
        for l in p.stdout.read().decode("utf8", "replace").splitlines()
        if l.startswith("[[")
        for r in __import__("json").loads(l)
    ]
    print(
        len(done),
        "frames",
        sum(ks),
        "samples in %.0f s" % (time.time() - t0),
        "samples per frame %.1f, most %d" % (np.mean(ks), max(ks)),
    )


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))

"""Generate the cold-water geometry, frost masks and leaf details without Blender."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="新的冰面数据目录")
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        parser.error("请指定新的冰面数据目录")
    dest.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, SYSU_FIELD_OUTPUT=str(dest), PYTHONDONTWRITEBYTECODE="1")
    # Each pass reinitializes its own seeded random stream.
    for filename in ("floes.py", "lattice.py", "freeze_line.py", "crystals.py", "tension.py"):
        script = Path(__file__).resolve().with_name(filename)
        subprocess.run([sys.executable, "-X", "utf8", "-u", "-B", str(script)], env=env, check=True)
    required = ["bank.png", "shell.npz", "cleavage.png", "venation.png", "contact.png"]
    for n in (4, 9, 15, 55, 65):
        required.extend([f"shore{n}.png", f"sheet{n}.npz"])
    for name in required:
        if not (dest / name).is_file() or not (dest / name).stat().st_size:
            raise RuntimeError("缺少 " + name)
    print("完成", len(required), "份冰面与近景数据", dest)


if __name__ == "__main__":
    main()

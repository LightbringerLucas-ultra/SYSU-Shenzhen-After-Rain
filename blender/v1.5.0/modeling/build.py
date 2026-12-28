"""Run from Blender 5.3 in background mode. See README.md for sample commands."""

import sys
from pathlib import Path


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import layout

    layout.configure()
    import stage

    for i in layout.ids:
        stage.build(i)
    print("完成", len(layout.ids), "个场景", layout.project, flush=True)


if __name__ == "__main__":
    main()

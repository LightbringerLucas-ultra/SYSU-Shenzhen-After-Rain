"""Read-only sources and a separate build directory for the winter scenes."""

import argparse
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
banks = here / "banks"


def index(p):
    k = p.name.split("_")[1]
    if p.stem.startswith("校园"):
        return {"02": 50, "09": 51, "09B": 55, "10-11": 65}.get(k)
    return int(k) if k.isdigit() else None


def configure():
    global fields, project, newdir, paths, ids
    cli = argparse.ArgumentParser(description="由原建筑场景重建雪景，保存到新目录")
    cli.add_argument("--source", type=Path, required=True, help="含场景、贴图和字体的 v1.4.1 目录")
    cli.add_argument("--fields", type=Path, required=True, help="prepare.py 生成的冰面与叶片数据目录")
    cli.add_argument("--out", type=Path, required=True, help="新的输出目录")
    cli.add_argument("--legacy", type=Path, help="仅场景 8 需 v1.3.0 原工程")
    cli.add_argument("--ids", nargs="+", type=int, help="按场景号选择，默认处理可用的全部场景")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["--help"])
    fields, project = args.fields.resolve(), args.out.resolve()
    newdir = args.source.resolve() / "场景"
    if not newdir.is_dir():
        cli.error("请将 --source 指向 v1.4.1 的场景目录的上一级")
    if project.exists() and (not project.is_dir() or any(project.iterdir())):
        cli.error("请指定空目录或新目录作为输出")
    if not (fields / "contact.png").is_file():
        cli.error("请先运行 prepare.py 生成冰面数据")
    if project.is_relative_to(newdir) or project.is_relative_to(fields):
        cli.error("请将输出和输入文件分开")
    paths = {}
    for p in newdir.glob("*.blend"):
        if not p.name.startswith(("院楼_", "校园_")):
            continue
        k = index(p)
        if k is not None:
            if k in paths:
                cli.error(f"场景号 {k} 存在多个源文件")
            paths[k] = p
    if args.legacy:
        if not args.legacy.is_file() or args.legacy.suffix != ".blend":
            cli.error("--legacy 需要 v1.3.0 的 .blend 文件")
        paths[8] = args.legacy.resolve()
    ids = list(dict.fromkeys(args.ids or sorted(paths)))
    if not ids:
        cli.error("未找到可重建的 Blender 文件")
    for k in ids:
        if k == 8 and not args.legacy:
            cli.error("场景 8 需要 --legacy 指向 v1.3.0 的 .blend 文件")
        if k not in paths or k not in (*range(1, 19), 50, 51, 55, 65):
            cli.error(f"未找到场景 {k}，请检查已解压的 v1.4.1 模型包")
    project.mkdir(exist_ok=True, parents=True)


def load(i):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths[i]), load_ui=False, use_scripts=False)
    c = bpy.context
    if i == 8:
        c.window.scene = next(s for s in bpy.data.scenes if s.name.startswith("04"))
    return c.scene

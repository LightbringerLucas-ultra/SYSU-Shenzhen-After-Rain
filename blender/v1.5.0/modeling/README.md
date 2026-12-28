# 从原校园模型重建雪夜布景

如果只想查看或修改现成场景，从 [v1.5.0 发布页](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/tag/v1.5.0)下载对应模型包，用 Blender 5.3.0 打开即可。本目录适合修改积雪、灯饰、冰面等生成规则，再从较早版本的建筑重新布景。

[下载与剪辑](../../../docs/v1.5.0/README.md)　·　[镜号与场景号](../../../docs/v1.5.0/shots.md)　·　[重渲与合成](../README.md)

## 准备输入

1. 获取本仓库的 v1.5.0 源码，进入 `blender/v1.5.0/modeling`。请保留相邻的 `制作文件/tools` 目录。以下命令在 `modeling` 内运行，示例使用 PowerShell、64 位 Python 3.14 和 Blender 5.3.0。
2. 从 [v1.4.1](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/tag/v1.4.1) 下载所需的模型包。把各包解压到同一个父目录，保留 `场景`、`Textures` 和 `Fonts` 相邻的结构。示例将这三个目录的上一级称为 `D:/SYSU/原建筑`。
3. 只在重建场景 8 时，另行解压 [v1.3.0](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/tag/v1.3.0) 的完整 Blender 工程，用 `--legacy` 指向其中的 `中山大学深圳校区3D建模.blend`。原片在此处使用工学园架空层机位。
4. 为生成的冰面数据和新模型各准备一个独立的空目录。也可由脚本创建。路径请按实际位置修改。

## 生成冰面与落叶数据

```powershell
python -X utf8 -u -m pip install -r requirements.txt
python -X utf8 -u prepare.py "D:/SYSU/冰面数据"
```

[banks](banks/) 保存从原建筑场景的水面三角形得到的五组岸线距离数据。[prepare.py](prepare.py) 分别生成湖岸冰面、冰缘、叶脉、裂纹和落叶与水面接触处的网格及遮罩。共 15 个文件。多栋院楼共享同一水域，可以复用同一份数据。

## 生成 Blender 场景

把 Blender 可执行文件加入命令行搜索路径，或将 `blender` 替换为它的完整路径。先从一个场景开始，检查输出位置与资源。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P build.py -- --source "D:/SYSU/原建筑" --fields "D:/SYSU/冰面数据" --out "D:/SYSU/相山单场景" --ids 65
```

在输出目录打开 `场景/校园_01-08_相山雪夜.blend`，定位第 153、181、385 帧查看瓦沿、冰面与桌面。`--ids` 接受一个或多个**场景号**。例如 `--ids 1 2 4 7` 生成四处灯饰修订涉及的院楼。命令中的独立 `--` 用于分隔 Blender 参数和建模脚本参数。

| 场景号 | 输入 |
| --- | --- |
| 50、51、55、65 | v1.4.1 校园包，分别为百步梯、图书馆俯瞰、全景和相山主场景 |
| 1–7、9–12 | v1.4.1 院楼 01–12 包 |
| 13–18 | v1.4.1 院楼 13–18 包 |
| 8 | v1.3.0 完整工程 |

不传 `--ids` 时，脚本按已提供的场景生成。重建全部 22 个场景时，请先合并三个 v1.4.1 包，再传入 v1.3.0 原工程。示例命令如下。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P build.py -- --source "D:/SYSU/原建筑" --fields "D:/SYSU/冰面数据" --out "D:/SYSU/雪夜重建/Blender工程" --legacy "D:/SYSU/原始工程/中山大学深圳校区3D建模.blend"
```

脚本读取旧场景，另存模型并复制资源。已含文件的输出目录会被拒绝。默认场景设置为 Cycles，保存过程无需开始渲染。若要重渲镜头，把制作包的 `制作文件` 放到新建 `Blender工程` 旁，按[后期说明](../README.md)继续。请在单独的工作目录里测试，保留下载的原版模型。

[几何节点检查](node_guard.py)会在清理孤立数据前后核对场景物件、网格、顶点、面和几何节点引用。新场景关闭了持久化渲染缓存。

## 从哪里修改

| 想调整的部分 | 源文件 |
| --- | --- |
| 场景装配、帧段和贴图路径 | [build.py](build.py)、[stage.py](stage.py)、[layout.py](layout.py) |
| 冷蓝色环境、屋面落雪与窗内暖光 | [look.py](look.py)、[glass.py](glass.py) |
| 圣诞树、花环、灯串与道路位置 | [fir.py](fir.py)、[decor.py](decor.py)、[college.py](college.py) |
| 近岸初冰、薄冰和结霜 | [floes.py](floes.py)、[ice.py](ice.py)、[freeze_line.py](freeze_line.py)、[crystals.py](crystals.py) |
| 校徽雪沿、水滴、落叶和阅览桌 | [enamel.py](enamel.py)、[frazil.py](frazil.py)、[holly.py](holly.py) |
| 三段近景的焦点与光圈 | [glass_focus.py](glass_focus.py) |

建筑与水岸的位置沿用原模型的世界坐标。移动建筑或修改水岸轮廓后，要同步核对灯饰支撑点与冰缘。重建的工程会保存本机 Blender 版本与文件信息，二进制校验值仅适用于发布页提供的成品。

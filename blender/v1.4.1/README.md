# 用 Blender 从 v1.4.0 生成 v1.4.1 外景模型

现成的 `.blend` 和所需素材见 [v1.4.1 发布页](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/tag/v1.4.1)。只打开模型无需运行脚本。

## 重建

1. 下载需要的 [v1.4.0 原版工程](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/tag/v1.4.0) 分包并完整解压。下文用 `original` 表示内含 `场景`、`Textures` 和 `Fonts` 的目录。
2. 创建独立的输出目录 `revised`，将原版 `Textures` 和 `Fonts` 两个目录原样复制到里面。保留它们和输出的 `场景` 同级。
3. 在仓库根目录用 Blender 5.3.0 运行下列命令。把路径替换为本机对应目录。

```shell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/v1.4.1/revise.py -- "original/场景" "revised/场景"
```

入口检查原版场景名称、拓扑和材质槽。请使用未经改动的 v1.4.0 下载包。程序只保存新工程，目标文件已存在时会退出。默认处理输入目录中所有匹配的外景文件，跳过封面。命令末尾可追加一个或多个编号，例如 `03 55`。

| 编号 | 场景 |
| --- | --- |
| `01`–`07`、`09`–`18` | 对应同编号院楼。处理 `03` 时需同时保留原版 `01`，用于同步文学园几何。生成后的理学院文件可以独立使用。 |
| `50` | 校园 02 · 百步梯 |
| `51` | 校园 09 · 图书馆俯瞰 |
| `55` | 校园 09B · 全景 |
| `65` | 校园 10–11 · 日落与灯火 |

## 脚本结构

| 文件 | 修改范围 |
| --- | --- |
| [revise.py](revise.py) | 打开原版，按场景调用建模函数，检查输入版本、拓扑、相机和素材路径，另存副本 |
| [geometry.py](geometry.py) | 闭合截面、梁、板件、圆环与材质工具 |
| [library.py](library.py) | 图书馆六面天窗、宝珠、斜脊与避雷带 |
| [roof.py](roof.py) | 按坡面边界排列立缝，识别内凹角，放置檐口和百叶 |
| [east.py](east.py) | 砖塔旁附楼与两组屋面盖板 |
| [literature.py](literature.py) | 将近景的文学园网格、种植点、场地台阶同步至理学院背景 |
| [engineering.py](engineering.py) | 工学园连楼女儿墙、设备及管道 |
| [medicine.py](medicine.py) | 医学园讲学厅四瓣窗和一栋临湖门厅 |

可将环境变量 `SYSU_MODEL_REPORT` 设为单独的输出目录，保存每个场景修改前后的网格摘要、变更对象、相机参数及检查结果。各报告的 `after` 记录网格顶点、拓扑数量、面顶点顺序、材质槽和面材质索引的摘要。手动生成的 Blender 文件因保存元数据和压缩方式不同，文件哈希可能不同。发布页的 SHA-256 清单用于核对下载的原始附件。

[场景、航拍时间点和建模精度说明](../../docs/v1.4.1/)

# 雪夜圣诞 · 建模、片头与后期制作

[下载指南](../../docs/v1.5.0/README.md)　·　[31 段镜头表](../../docs/v1.5.0/shots.md)　·　[近景与模型核验](../../docs/v1.5.0/checks.md)

<p align="center">
  <img src="../../preview/v150-opening.jpg" width="32%" alt="圣诞鲸鱼画出图书馆">
  <img src="../../preview/v150-road.jpg" width="32%" alt="电子与通信工程学院外的双侧灯带">
  <img src="../../preview/v150-ending.jpg" width="32%" alt="相山灯火与圣诞题字">
</p>

[从原建筑重建雪景](modeling/README.md)可修改雪层、灯饰和初冰的生成规则。以下流程用于改片头、调色或重渲镜头。可编辑的建筑和积雪保存在三个模型包的 `.blend` 中。要运行以下示例，先下载 **[Production 制作包 · 79.1 MB](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/download/v1.5.0/SYSU-Shenzhen-3D-v1.5.0-Production.zip)**。该包包括代码和配套的片头转场画面、题字图像、字体及 Windows x64 落雪动态库。

| 目标 | 所需附件 |
| --- | --- |
| 修改片头对话、动画和转场 | 制作包 |
| 从 Blender 场景重做一个镜头 | 制作包和对应的[校园包](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/download/v1.5.0/SYSU-Shenzhen-3D-v1.5.0-Blender-Part1-Campus.zip)、[院楼 01–12 包](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/download/v1.5.0/SYSU-Shenzhen-3D-v1.5.0-Blender-Part2-Schools01-12.zip)或[院楼 13–18 包](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/releases/download/v1.5.0/SYSU-Shenzhen-3D-v1.5.0-Blender-Part3-Schools13-18.zip)，按镜头选一个模型包 |
| 在时间线上改字幕和剪辑 | [全部三个 Edit 包](../../docs/v1.5.0/README.md#剪辑工程)，直接打开 `雪夜圣诞_剪辑.blend` |
| 用原相机给已有的多层 EXR 加雪、调色 | 制作包与自行渲染的 EXR |

## 准备制作目录

1. 在一个新的工作目录里解压 Production 和需要的模型包。若要逐文件校验原始附件，请在合并代码前完成。
2. [下载 v1.5.0 源码](https://github.com/LightbringerLucas-ultra/SYSU-Shenzhen-After-Rain/archive/refs/tags/v1.5.0.zip)，解压后将 `blender/v1.5.0/制作文件` 合并到刚解压的工程目录。选择使用源码包中的同名脚本，保留原有素材。`tools`、`后期` 与 `片头` 应当并排。下面的命令都使用这一版脚本。
3. 若仅查看模型、成片或剪辑，不需要替换任何文件。原始 ZIP 中留存了影片制作时的脚本。仓库版增加了渲染前检查、短批调度、交流供电检查、断点续跑和临时文件写入保护。长批渲染请使用仓库版，避免旧脚本的持久化缓存造成降速。

合并后的目录结构如下。

```text
中山大学深圳校区_雪夜圣诞_v1.5.0/
├── Blender工程/
│   ├── 场景/
│   ├── Fonts/
│   ├── Textures/
│   └── 剪辑/
│       ├── 雪夜圣诞_剪辑.blend
│       └── Media/
└── 制作文件/
    ├── tools/
    ├── 后期/
    │   ├── render_shot.py
    │   ├── one_frame.py
    │   ├── camera/
    │   ├── src/
    │   └── type/
    └── 片头/
        ├── film/
        └── src/
```

## 重做一帧或整镜

以下示例在 Windows x64、Blender 5.3.0、64 位 Python 3.14 下使用。切换到解压后的 `制作文件/后期`，安装[依赖](制作文件/后期/requirements.txt)。每次运行请指定新的输出目录。脚本默认使用 NVIDIA OptiX，使用 CPU 时加 `--cpu`。Blender 安装在其他位置时加 `--blender` 并传入可执行文件路径。

```powershell
python -X utf8 -u -m pip install -r requirements.txt
python -X utf8 -u render_shot.py 4 核对相机 --check --native
python -X utf8 -u render_shot.py 4 冰面试光 --frame 181 --draft
python -X utf8 -u render_shot.py 24 农学院试光 --frame 904 --draft --titles
```

三条 `render_shot.py` 命令依次用于 R04 的相机检查、R04 第一帧的小尺寸试光、R24 农业与生物技术学院的带题字试光。`--check` 只读取工程和相机。正式输出时去掉 `--draft`。需要完整镜头的无题字 MOV 时，请先让命令行能找到 FFmpeg。

```powershell
python -X utf8 -u render_shot.py 4 冰面原图 --frame 181 --native
python -X utf8 -u render_shot.py 24 新镜24 --movie
```

[render_shot.py](制作文件/后期/render_shot.py) 根据[镜头配置](制作文件/后期/shots.json)加载场景，使用[Blender 脚本](制作文件/后期/src/blender_render.py)读取当前相机，输出 `motion.json`、带 Z 深度的 EXR 和合成后的 16 位 PNG。`--movie` 额外生成供剪辑工程使用的 48 fps MOV。在剪辑工程的副本里替换对应条带的源文件，保留原有文字和装饰轨。

- `--native` 适用于 R03、R04、R07，输出 2160 × 3840 的无题字 PNG。它与 `--draft`、`--titles`、`--movie` 互斥。
- `--titles` 把题字合入 PNG。`--movie` 只用于完整的无题字镜头。
- `--snow 0.7` 减弱飘雪，`--glow 0.8` 减弱光晕，`--exposure -0.2` 降低曝光。室内镜头本身不落雪。

### 继续未完成的镜头

每次正式渲染前，[调度脚本](制作文件/后期/guarded_batch.py)读取相机，使用 [Blender 预检](制作文件/tools/blender_preflight.py)确认资源，并关闭持久化缓存。[分批执行器](制作文件/tools/render_supervisor.py)在每批前检查交流供电，每批最多 12 帧。可以在输出目录的 `preflight.json` 和 `progress.json` 中查看结果。场景文件、帧段和渲染设定保持不变时，可在原命令末尾加 `--resume`。例如中途停止了 R24 的输出，可以执行以下命令。

```powershell
python -X utf8 -u render_shot.py 24 新镜24 --movie --resume
```

续跑时会检查已有 EXR，跳过已经完整写入的底图，再用当前合成参数生成 PNG 或 MOV。请先确认上次的渲染进程已退出。更换过贴图、灯光或模型时请另选新的输出目录。仓库脚本导出的替换 MOV 使用固定 48 fps、BT.709 有限范围。下载包中的原剪辑素材仍保留制作时的 RGB 编码。

### 已经有 EXR

[one_frame.py](制作文件/后期/one_frame.py) 的前两个参数是场景号和场景帧。下例使用上面“冰面原图”产生的文件。它按随包相机数据合成。调整过运镜时请使用 `render_shot.py` 重新读取相机。

```powershell
python -X utf8 -u one_frame.py 65 181 冰面原图/EXR/s65_0181.exr 冰面.png --native
```

如脚本找不到色彩配置，将 `BLENDER_OCIO` 环境变量设为 Blender 安装目录下的 `5.3/datafiles/colormanagement/config.ocio`。落雪相关代码见 [snowfall.py](制作文件/后期/src/snowfall.py) 和 [flakes.c](制作文件/后期/src/flakes.c)，调色见 [finish.py](制作文件/后期/src/finish.py)，题字见 [trimming.py](制作文件/后期/src/trimming.py)。

## 改圣诞片头

进入 `制作文件/片头`，使用上面的 Python 环境并安装 Node.js。以下命令安装 Playwright 和 Chromium，然后单独生成第 398 帧。

```powershell
npm install playwright
npx playwright install chromium
python -X utf8 -u src/render.py 片头试帧 398 399 3 30 1
```

结果在 `片头试帧/out/o_0398.png`。片头的编号为 0 至 559，结束参数不包含在输出范围内。需要全部 560 帧时，把 `398 399` 改成 `0 560`，并使用新的输出目录。

- [timeline.json](制作文件/片头/src/timeline.json) 记录对话、打字和按钮动作的时间。改变字数时请同步调整打字时序。
- [page.html](制作文件/片头/src/page.html) 控制页面排版。[scene.js](制作文件/片头/src/scene.js) 控制鲸鱼、帽子、灯饰、飘雪与红心转场。
- [shoot.cjs](制作文件/片头/src/shoot.cjs) 离线捕获画面，[render.py](制作文件/片头/src/render.py) 合成运动模糊。`film` 目录提供转场所需的草坪画面。原项目使用 Windows 字体 Segoe UI 与微软雅黑，字体或浏览器环境变化会影响排版。

片头脚本输出画面。同步声音保留在剪辑工程的混音中，改动动画节奏后需在时间线上重新核对同步。

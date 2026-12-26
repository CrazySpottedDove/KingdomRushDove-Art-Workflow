# 星书法师 · 三向行走

![三向行走实际成片](walk.gif)

上排放大看步态，下排按约 65 像素高显示。每向两步一轮。下载仓库后直接打开 [result/index.html](result/index.html)。把左侧的四个关键姿势与右侧的 H3 选帧对照，切换脚线和慢放检查脚跟、裙摆、书和龙尾。

| 阶段 | 示例文件 |
| --- | --- |
| 设定和方向提示词 | [character.json](character.json) 内的 `look`、`video.look` 和 `video.motion`，另见 [KR 绘图提示词](../../skills/kingdomrushdove-art/references/prompts.md) |
| 造型与姿势 | [第二版战斗母稿](master.png)、[横向板](boards/side.png)、[正面板](boards/front.png)、[背面板](boards/back.png)、[三向 12 格与两张补充引导](art/) |
| 最终游戏画面 | [36 张透明帧](result/frames/)、[三向动图](walk.gif)、[离线播放器](result/index.html) |
| 图集与时间 | [透明图集](result/dusk_starbook.png)、[坐标表](result/dusk_starbook.lua)、[动作表](result/animations.lua)、[画布和时序清单](result/manifest.json) |
| 制作记录 | [三段 H3 的提示词、种子、引导和选帧号](result/takes.json) |

## 从已选帧重建

按[仓库首页](../../README.md)安装工具后，在仓库根目录执行。`result` 已包含重建所需的全部帧图和选择记录，无需运行推理。可换任意新的输出目录。

```bash
doveart build examples/starbook/character.json work/starbook --replay examples/starbook/result
doveart check-loops work/starbook
doveart walk-gif work/starbook work/starbook.gif
doveart release work/starbook work/starbook_pc --desktop-only
```

| 方向 | 动画键后缀 | 帧图编号 | 每张逻辑帧 | 原视频规格 |
| --- | --- | --- | --- | --- |
| 横向 | `walkingRightLeft` | 0002–0013 | 2 | 768 × 768，39 帧 |
| 正面 | `walkingDown` | 0014–0025 | 2 | 672 × 768，22 帧 |
| 背面 | `walkingUp` | 0026–0037 | 2 | 672 × 768，22 帧 |

三向按侧面的小步走对齐，每轮两步，共 24 个逻辑帧（0.8 秒）。换脚时双脚贴近，头顶保持平稳，靠脚跟交替和裙边的起落读出步子。发梢轻轻收放，腰后的龙尾单独跟随。

横向在原片第 36 帧后接第 0 帧。展开播放器中的「查看循环接缝」，点末张 `#0013`，按右箭头进入首张 `#0002`。本版接缝像素差相对其他相邻画面的中位数，横向为 0.88 倍、正面 1.05 倍、背面 0.81 倍。[如何检查和重选](../../docs/workflow.md#检查循环接缝)。

正面另用了两张上一版 H3 原片里双脚靠近的过渡帧作为引导，分别是[右脚在前](art/front_close_right.png)和[左脚在前](art/front_close_left.png)。四格预演保留原板，便于对照。

`dusk_starbook` 只是这个示例的帧名前缀。新建角色时用 `--name` 自行指定。这个工程只演示三向步行，实际接入需要根据目标角色补齐其他动作。按[实操手册](../../docs/workflow.md)可重新生成原视频，或从文字设定创建自己的角色。

本例含 MiniMax H3 生成后抽取的动画画面。[模型声明](NOTICE)和[使用范围](../../NOTICE.md)。

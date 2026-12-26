# 星书法师 · 三向行走

![三向行走实际成片](walk.gif)

上排放大看步态，下排按约 65 像素高显示。每向两步一轮。下载仓库后直接打开 [result/index.html](result/index.html)。把左侧的四个关键姿势与右侧的 H3 选帧对照，切换脚线和慢放检查脚跟、裙摆、书和龙尾。

| 阶段 | 示例文件 |
| --- | --- |
| 设定和方向提示词 | [character.json](character.json) 内的 `look`、`video.look` 和 `video.motion`，另见 [KR 绘图提示词](../../skills/kingdomrushdove-art/references/prompts.md) |
| 造型与姿势 | [第二版战斗母稿](master.png)、[横向板](boards/side.png)、[正面板](boards/front.png)、[背面板](boards/back.png)、[对齐后的 12 格](art/) |
| 最终游戏画面 | [36 张透明帧](result/frames/)、[三向动图](walk.gif)、[离线播放器](result/index.html) |
| 图集与时间 | [透明图集](result/dusk_starbook.png)、[坐标表](result/dusk_starbook.lua)、[动作表](result/animations.lua)、[画布和时序清单](result/manifest.json) |
| 制作记录 | [三段 H3 的提示词、种子、引导和选帧号](result/takes.json) |

## 从已选帧重建

按[仓库首页](../../README.md)安装工具后，在仓库根目录执行。`result` 已包含重建所需的全部帧图和选择记录，无需运行推理。可换任意新的输出目录。

```bash
doveart build examples/starbook/character.json work/starbook --replay examples/starbook/result
doveart walk-gif work/starbook work/starbook.gif
doveart release work/starbook work/starbook_pc --desktop-only
```

| 方向 | 动画键后缀 | 帧图编号 | 每张逻辑帧 | 原视频规格 |
| --- | --- | --- | --- | --- |
| 横向 | `walkingRightLeft` | 0002–0013 | 2 | 768 × 768，39 帧 |
| 正面 | `walkingDown` | 0014–0025 | 2 | 672 × 768，39 帧 |
| 背面 | `walkingUp` | 0026–0037 | 2 | 672 × 768，22 帧 |

三向都以短步直行，每轮两步，共 24 个逻辑帧（0.8 秒）。背面按正面的脚跟交替和头部起伏挑帧。并排看第 6 张和第 12 张，两向都刚换脚。上身保持直立。看背面第 4–5 张和第 10–11 张，裙边随迈步展开，发梢向两侧弹开再收拢，腰后的龙尾独立起落。

`dusk_starbook` 只是这个示例的帧名前缀。新建角色时用 `--name` 自行指定。这个工程只演示三向步行，实际接入需要根据目标角色补齐其他动作。按[实操手册](../../docs/workflow.md)可重新生成原视频，或从文字设定创建自己的角色。

本例含 MiniMax H3 生成后抽取的动画画面。[模型声明](NOTICE)和[使用范围](../../NOTICE.md)。

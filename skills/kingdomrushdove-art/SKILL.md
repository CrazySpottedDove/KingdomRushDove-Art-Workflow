---
name: kingdomrushdove-art
description: 为 KingdomRushDove 从文字或参考图设计原创 KR 战场小人，用图像模型制作母稿和三向走姿，用 MiniMax H3 制作动画，选帧、抠像并打包 PNG、Lua、DDS、ASTC 图集。用于从零创建角色、维护现有动作或排查滑步、变脸和特效错时。可在空目录开始，无需游戏、现成插件或原版素材。
---

# KingdomRushDove 角色美术

先确认用户要交付到母稿、姿势、动画、图集或实际接入的哪一步。在用户的工作区保留已有修改。首次制作从一句设定开始。没有游戏项目、设定图、旧角色或旧动画表也能开始。已有项目时才读取其本地约定和已有素材。

## 起步

**先站稳，再动起来。** 单独设计能承重的待机姿势。原地攻击、施法、互动从待机起势，发力后顺势收回同一待机。移动要按实际位移检查支撑脚，原地要检查鞋底和重心。滑稽动作也要有受力、惯性和落点。常态按每秒 15 张画选帧，发力等短促关键段可用每秒 30 张。交付前按[落脚与收势](references/motion.md#落脚与收势)检查连续动作。

**要求一致的动作必须[整组重做](references/motion.md#整组重做)。** 任一成员需要重做，先列全同组成员，再用同一套动作约束重新生成、选帧和验收全组。三向行走的侧、正、背缺一不可，三向冲刺另成一组。只有用户明确指定局部试验时才单独出片，标为试片，不能当作整组完成。

**三向移动必须像同一个动作换了机位。** 行走、冲刺等各自共用一套步态。出姿势前先定支撑顺序、重心和随动，三向提示词沿用同一描述。按[三向验收](references/motion.md#三向走路)并排核对关键姿势和最终选帧。任一方向改变了步态、身体倾角或明暗层次，先修正再交付。

配套的 [工作流仓库](https://github.com/CrazySpottedDove/KingdomRushDove-Art-Workflow) 自带三向行走工程和 H3 成片。用户只想看结果时，打开仓库里的 `examples/starbook/result/index.html`。安装本 Skill 后仍需按[操作手册](https://github.com/CrazySpottedDove/KingdomRushDove-Art-Workflow/blob/main/docs/workflow.md)单独安装命令行。CLI 可在任意工作目录使用。纯出图阶段也可以直接使用本技能的提示词。

1. 记录身份、轮廓、衣装、物件、正背面差异、战场高度和动作。在设定中写角色自身的左右手，镜头位置单独写。无参考时先列关键选择，设计已经明确时直接执行。制作人形三向行走用 `doveart init 工作目录 --name 英文代号 --three-views --look "英文设定"`。工具会创建 `character.json`、`prompts/` 和 `boards/`。
2. 阅读[造型与验收](references/art.md)和 [KR 提示词](references/prompts.md)。用 imagegen 或用户指定的图像工具，按 `prompts/master.txt` 画一张透明全身战斗母稿，保存为工程里的 `master.png`。普通人形保留干净的空白脸和团块手。缩到目标尺寸检查衣摆、发型、持物、双色分界与可读性。保留参考顺序和实际提示词。
3. 以通过的母稿为身份参考，用 `prompts/side.txt`、`front.txt`、`back.txt` 独立出三张透明 2×2 关键姿势板，保存在 `boards/`。读[动作与选帧](references/motion.md)。按每个朝向调用 `doveart board`，用 `check` 和 `preview` 检查脚点、头高、交错顺序和部件分离。已有稿也可用 `split`、`fit` 分步对齐。
4. 确认母稿、姿势和时点后再做动画。检查 `character.json` 中的 `look`、背面造型、`video.motion`、引导位置和色底。按[模型与部署](https://github.com/CrazySpottedDove/KingdomRushDove-Art-Workflow/blob/main/docs/models.md)启动本机服务。每个朝向先 `plan` 核对输入图、节点图和提示词，再 `render`。本地已有无损序列时可按计划 `ingest`。首次试片直接给用户看 `raw --mp4` 完整原速片和逐张校验的 PNG 包。
5. 用 `contact` 找到实际换重和动作接缝，用 `take` 以严格递增的原片编号抽帧。用 `build` 导出离线对照页、单帧、图集和静态 Lua。先按战场比例和正常速度播放，再放大、慢放、逐帧查看。已有选帧成品可以 `build --replay` 离线重建。用 `doveart check-loops 成片目录` 复核循环，在播放器展开「查看循环接缝」，逐帧走过末张到首张。遇到警告先按[动作与选帧](references/motion.md)重选过渡。等时长的三向行走可用 `walk-gif` 导出原速对照。区分四张关键姿势预演、H3 原片与最终游戏时序。
6. 按[素材与交付](references/dove.md)检查脚线、命中、特效挂点和切换。`release --desktop-only` 产出桌面包。安装 astcenc 后用 `release` 同时产出移动包。仅写新的暂存目录。用户要求实际接入时再查目标插件和授权范围，按键合并。

保留工程与原画。可切板、无损复用静区、还原合成、按统一标尺整理帧图。不要用程序绘制、镜像凑帧、拉伸或插值冒充新的姿势。用户只要图时在相应阶段交付。没有接入请求时只做离线验收。发布前单独核实原图、衍生成果和模型输出的分发授权。

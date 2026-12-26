# 从角色设定到 Dove 行走图集

这里有两条入口。想先跑通全流程，用仓库自带的[星书法师](../examples/starbook/character.json)，从第 1 节直接跳到第 3 节。要画自己的角色，按第 2 节先做四张走姿。维护老角色时另看第 7 节。

## 1　安装工具

在仓库根目录用 Bash 执行。工具的虚拟环境与 H3 服务环境分开。检查、切板、预演、规划、导入已有 PNG 和打包图集都能在 CPU 上完成。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
doveart --help
python -m unittest discover -s tests -v
```

需要 Python 3.11 或更新版本。预览 MP4 需要 FFmpeg、libx264 和 ffprobe。对照游戏动画表需要 LuaJIT。压缩出包还需 astcenc 和本体源码。每次尝试用新目录，保留通过的母稿、工程和原视频。

## 2　画自己的角色

1. 先写清角色在战场里的身份、大小、持物、移动方式和必要动作。找两三个同屏单位作比例参照。只画这次要用的动作。普通人形先确认留白脸、团块手、头身比例、配色和服装剪影。
2. 将[母稿提示词](../skills/kingdomrushdove-art/references/prompts.md)交给图像模型。保留一张有透明通道的全身 PNG，先缩到战场尺寸看辨识度。母稿通过再生成同一角色的关键姿势。保留参考图、实际输入顺序和原始提示词。
3. 横走用 2 × 2 透明整板，每格四周留空。按行放近脚落地、远脚经过、远脚落地、近脚经过。保持同一视角、身高和脚线。角色有长发和龙尾时，标清发梢、尾根各自连到哪里。道具与身体间要有清晰的负空间。见[造型检查表](../skills/kingdomrushdove-art/references/art.md)。

下面用已提供的横向整板演练。换图时修改 `board` 和 `--look`，在 `character.json` 里按角色需要调整尺寸、锚点、时序和动作描述。

```bash
board=examples/starbook/boards/side.png
doveart init work/apprentice --name apprentice \
  --look "A tiny horned mage with a blank face, a white and gold dress, a white dragon tail and a floating navy book."
project=work/apprentice/character.json
doveart split "$board" work/cells --columns 2 \
  --poses contact pass_far opposite pass_near
doveart fit "$project" work/cells/contact.png contact --height 92 --offset 3 0
```

第一张的 `fit` 命令会打印 `--scale`。整板使用同一个系数，避免每张按高度重新缩放，抹去迈步时的起伏。这张横向板用 `92 / 496`。另外两张整板各有自己的绘制尺寸。

```bash
scale=$(python -c 'print(92/496)')
for pose in pass_far opposite pass_near; do
  doveart fit "$project" "work/cells/$pose.png" "$pose" --scale "$scale" --offset 3 0
done
doveart check "$project"
doveart preview "$project" work/apprentice.html
```

`init` 只建横向骨架。制作三向时，按[完整工程](../examples/starbook/character.json)补全 `poses`、`actions` 和 `storyboards`，再按各向的姿势名切板。该工程的画布为 192 × 168，脚底锚点为 `[0.5, 0.25]`。以下数值仅适用于随附的三张整板。

| 整板 | 四格的名字前缀 | 同板比例 | 对齐偏移 X、Y | 动作 |
| --- | --- | --- | --- | --- |
| [横向](../examples/starbook/boards/side.png) | `side_` | 92 / 496 | 3, 0 | `walkingRightLeft` |
| [正面](../examples/starbook/boards/front.png) | `front_` | 92 / 529 | 5, 0 | `walkingDown` |
| [背面](../examples/starbook/boards/back.png) | `back_` | 92 / 553 | -6, 0 | `walkingUp` |

每向的后缀按行依次为 `right_contact`、`left_pass`、`left_contact`、`right_pass`。脚的名称以角色自身为准。`fit` 按不透明区域外接框的底边对齐。遇到拖地披风、低垂尾巴或跳起的双脚，应用 `--offset` 以真实支撑点为准。核准前逐格对照脚线。

## 3　预演和规划三向镜头

从这里开始统一使用仓库示例。新工程自行替换 `project` 和动作名。`work/` 是忽略提交的本地目录。

```bash
project=examples/starbook/character.json
doveart check "$project"
doveart preview "$project" work/starbook_poses.html
doveart plan "$project" walkingRightLeft work/jobs/starbook_side01
doveart plan "$project" walkingDown      work/jobs/starbook_front01
doveart plan "$project" walkingUp        work/jobs/starbook_back01
```

- 打开 `work/starbook_poses.html`。每向四张关键姿势从逻辑帧 0、6、12、18 起播，共 24 帧，按每秒 30 帧看一轮 0.8 秒的节奏。侧面看裙摆遮挡与小步幅，背面看金腰带上下的发梢、尾根与书是否分离。
- 每个任务的 `input/` 保存带色底的引导图。`job.json` 保存尺寸、动作时序、种子、引导时点和输入摘要。`prompt.txt` 是实际提示词，`api.json` 是 ComfyUI 的 API 节点图。检查描述是否对应当前朝向，尤其是手、书和尾巴在画面哪一侧。
- 本例每向有 39 个视频帧，从 0 数到 38。第 0、9、19、29、38 帧依次引导，末尾复用首姿势。H3 的视频时间与 Dove 的动作时间分别记录。角色在固定镜头里原地交替迈两步。参见[动作说明](../skills/kingdomrushdove-art/references/motion.md)。

## 4　先看完整输出

按[部署手册](models.md)在独立终端启动本机 ComfyUI。工具终端设置相同的 `DOVE_H3_HOME`，默认部署时可以省略。确认姿势与提示词后依次生成。已有同一镜头的无损序列时见下方导入方法。

```bash
for view in side front back; do
  run="work/jobs/starbook_${view}01"
  doveart render "$project" "$run" --timeout 3600 || break
  doveart raw "$project" "$run" "work/raw/$view" --mp4 || break
  doveart contact "$project" "$run" "work/$view.png" || break
done
```

打开 `work/raw/back/starbook_back01.mp4` 查看完整绿底视频。共 39 帧，24 fps，约 1.625 秒。MP4 为静音压缩预览。**同目录 ZIP 保存每一张无损 PNG**，逐张与视频记录核验字节，`raw.json` 列出文件名、来源和摘要。不需要 MP4 时去掉 `--mp4`。`work/back.png` 是全帧编号图，星号标出引导位置。

同一任务已完成时，`render` 只核对原帧。超时可对保留 `prompt_id.txt` 的同一任务再次运行 `render`。重做镜头时改工程中的描述、引导或种子，重新 `plan` 到新名字。输出名在服务缓存中也必须唯一。不要就地改任务文件或任意重命名任务目录。

**可选的手动导入**　将另一次同配置解码出的 PNG 序列单独放在 `work/decoded_back/`，保持单一前缀、等宽连续编号、相同尺寸和帧数。以下命令替代这个镜头的 `render`，后续把任务路径改为 `work/jobs/import_back01`。导入记录会标记为 `manual`，不验证外部图像的生成过程。

```bash
doveart plan "$project" walkingUp work/jobs/import_back01
doveart ingest "$project" work/jobs/import_back01 work/decoded_back
doveart raw "$project" work/jobs/import_back01 work/raw/import_back
```

## 5　按步态挑帧

先看两次落脚、两次交错，再选过渡。一段视频取一个完整周期，避免同时取相同的首尾姿势。下列编号来自随附工程的一次实测，**从 0 开始**。硬件、环境或随机种子变化都可能改变步点。请根据本次的编号图和实际播放修改选择。

```bash
doveart take "$project" work/jobs/starbook_side01 work/takes/side \
  --frames 0 5 7 10 13 15 19 21 23 26 28 31
doveart take "$project" work/jobs/starbook_front01 work/takes/front \
  --frames 0 6 9 11 13 15 19 22 26 30 32 35
doveart take "$project" work/jobs/starbook_back01 work/takes/back \
  --frames 0 3 5 6 10 15 19 21 22 23 27 32
doveart build "$project" work/review \
  --take work/takes/side --take work/takes/front --take work/takes/back
```

`take` 从无损序列读取实际画面，按固定画幅抠底并还原到透明画布。每段的 `take.json` 保留原帧号、引导、提示词、画面摘要和相邻差异。`next_mae` 较大时查看对应两幅和循环接缝，结合运动决定是否换帧。

打开 `work/review/index.html`，左侧看关键姿势或原画，右侧看选帧。按真实速度、原比例、慢速和单步分别检查。看支撑脚是否滑动、两腿是否突然变色、衣摆覆盖和头身比例是否稳定、发尾与龙尾是否黏合、书是否闪烁。可把 `#walkingUp` 加在地址末尾直接看背向。要比较另一次选帧，换新输出目录并在 `build` 末尾追加 `--compare work/takes/back_alt`。备选仅参与预览。两个版本的画布、角色和游戏时序保持相同。

## 6　验收与暂存

`work/review/frames/` 中有 36 张 192 × 168 的 RGBA 图。本次循环每向 12 张，每张停 2 个游戏逻辑帧。`dusk_starbook.png` 和 `dusk_starbook.lua` 是无损图集与坐标。`manifest.json` 写明画布、裁切、帧顺序、锚点和校验信息。`animations.lua` 只含三个行走动作。`build` 会从图集反切复原每张原尺寸图，逐像素比对。

```bash
doveart check "$project" --lua work/review/animations.lua
doveart release work/review work/stage --engine "$HOME/KingdomRushDove" --block 8x8
```

`release` 用提供的本体目录里的 `scripts/compile_image_atlas.lua` 编译索引，复核 BIN、ABIN 和纹理解码，向新的 `work/stage/` 写入 `assets/images/`、`data/animations.lua` 和 `checks.json`。桌面为 BC3/DDS，安卓默认 ASTC 8×8。纹理压缩有损，仍需看实际效果。暂存目录放在本体和构建目录外。只制作样片时可止于离线预览。正式接入前查看[接入说明](../skills/kingdomrushdove-art/references/dove.md)，核对整角动作、图集注册、锚点、速度和命中，按键合并动画表。工具不会自动安装。

## 7　维护已有动作

1. 找原始透明逐帧稿、图集的原始画布信息和可信静态 Lua 表。按实际播放顺序列出 `numbers` 与 `ticks`，不要用文件排序推测动作。用 `source` 表示直接使用原画的动作，用 `video` 加 `reference` 表示有全套旧画且希望重做的动作。字段见[工程格式](project.md)。
2. `doveart check old/character.json --lua old/animations.lua` 逐逻辑帧比对。`doveart build old/character.json work/before --originals` 检查完整旧版。指定 `--take` 并搭配 `--keep-originals` 可暂时保留其余已有动作。只有四张关键姿势的新角色没有整套旧画，先用 `preview` 查看。
3. 已确认的静区可用 [lock_layers.py](../scripts/lock_layers.py) 原位合成。`stack out.png rear.png body.png front.png` 从后到前叠放同尺寸透明层。`patch out.png base.png edited.png mask.png` 仅在纯白区域替换 RGBA，纯黑保留原画，遮罩为纯黑白单通道图。先确认所有图层已对齐。单独的盾光、法术和命中层用 `effects` 工程保持各自的比例与锚点。
4. 检查攻击接触、效果首帧和伤害触发是否一致。循环重复看接缝，单次动作看最后停姿。检查切形态、反放和受击打断。保留原稿与每次任务目录，直到能够用选帧记录重建已验收结果。

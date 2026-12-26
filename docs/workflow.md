# 从一句设定到可交付的 Dove 图集

只看效果时打开 [三向动图](../examples/starbook/walk.gif)，或下载仓库后双击 `examples/starbook/result/index.html`。要亲手跑通，先安装工具，然后选一个起点。

| 手上有什么 | 从哪里开始 | 额外准备 |
| --- | --- | --- |
| 只有文字设定 | 第 2 节，用提示词画母稿和三张走姿板 | 图像模型或画师 |
| 已画好的透明走姿板 | 第 2 节先建工程，再到第 3 节切板 | 无 |
| 想用示例试 H3 | 第 4 节，选示例工程 | 第 5 节下载模型 |
| 同一镜头的全套视频帧 | 第 4 节规划，再用第 5 节的导入 | 连续编号的 PNG |
| 只想复现已发布的图集 | 第 1 节 | 无 |

## 1　安装和离线重建

以下命令使用 Linux 或 WSL 的 Bash，在仓库根目录执行。需要能创建虚拟环境的 Python 3.11 或更高版本。命令中的 `work` 是本次练习新建的输出目录，可以改名。工具会保护已存在的工作成果，重做时选一个新路径。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
doveart --help
python -m unittest discover -s tests -v
```

下面是可选的离线练习。只使用随仓库提供的工程、透明原帧和选帧记录。安装依赖后无需联网、GPU 或游戏文件。

```bash
doveart build examples/starbook/character.json work/offline --replay examples/starbook/result
doveart walk-gif work/offline work/offline.gif
doveart release work/offline work/offline_pc --desktop-only
```

打开 `work/offline/index.html`，检查三向动作。`work/offline` 中的 PNG 和 Lua 是重建的无损图集与动画表，`work/offline_pc` 中是压缩纹理和二进制索引。要自己生成新动作，继续往下走。

## 2　从文字到战场母稿

本例的造型设定是一位白发双角的小法师，穿白金裙，腰后长出卷起的白色龙尾，身边悬浮一本深蓝星书。她在战场上约 65 像素高，只做三向行走。新角色换掉 `--look` 里的英文外观描述和 `unit` 代号即可。用字母开头的英文代号，后续命令在同一终端继续执行。

```bash
unit=hero
root="work/$unit"
project="$root/character.json"
doveart init "$root" --name "$unit" --three-views \
  --look "A tiny mage with white hair, two white horns, a blank peach face, a white capelet and a gold-edged scalloped white dress. One thick white dragon tail curls up from the lower back. An open navy spellbook with a gold star floats beside her left shoulder."
```

`init` 创建 `character.json`、`boards/` 和 `prompts/`。它写出四份可直接复制的绘图提示词。绘图环节使用能输出透明 PNG 的图像模型或由画师完成。没有参考图也能从文字开始。想先用现成图练习，跳到第 3 节。

1. **战斗母稿**　把 `prompts/master.txt` 交给图像模型。有身份参考时一起附上，并注明要保留的衣装、道具与配色。只要一个完整的透明小人，保存为 `master.png`，放在工程的 `character.json` 旁。缩到战场尺寸，先看剪影、头身比、空白脸和团块手，再看衣长和道具位置。参照[示例母稿](../examples/starbook/master.png)与[造型检查表](../skills/kingdomrushdove-art/references/art.md)。
2. **三个方向**　确认母稿后，每次附同一张母稿，分别使用 `prompts/side.txt`、`front.txt` 和 `back.txt`。每次生成一张 2 × 2 透明整板，存为 `boards/side.png`、`boards/front.png`、`boards/back.png`。四格按行依次为角色自己的右脚落地、左脚经过、左脚落地、右脚经过。每格四周留透明间隔，物件也要完整。查看[可直接使用的 KR 提示词](../skills/kingdomrushdove-art/references/prompts.md)。
3. **复核动作**　同一板上镜头、光源和标尺一致。看横向时检查衣摆遮挡与两腿的肤色。正面和背面要读得出重心换边、上身起伏和衣摆跟随。背向白发止于腰带上方，独立的龙尾从腰后伸出。书在角色自身左侧，正视时出现在画面右边，背视时在画面左边。保留通过的原始整板、输入顺序与实际提示词。

## 3　切板和脚底对齐

已有自己的三张整板时，直接用下面的 `board` 命令。如果还没画图，先用这一条命令复制示例图到刚建好的**空**工程。

```bash
cp -n examples/starbook/master.png "$root/"
cp -n examples/starbook/boards/*.png "$root/boards/"
```

三向分别定标。`--height 92` 用第一格估算缩放系数，整板四格共用，保留角色迈步时的自然起伏。`--offset X Y` 单位为原画布像素，正值向右、向下。下面的比例和偏移只适用于示例的三张板，新图从 `--height 92 --offset 0 0` 开始。

```bash
doveart board "$project" side  "$root/boards/side.png"  --scale 92/496 --offset 3 0
doveart board "$project" front "$root/boards/front.png" --scale 92/529 --offset 5 0
doveart board "$project" back  "$root/boards/back.png"  --scale 92/553 --offset -6 0
```

检查 `art/` 下的 12 张透明 PNG。`--scale` 接受分数或小数。示例按各向选定的基准身高锁定标尺，和用第一格自动测量可能相差一个像素。支撑脚的脚底应落在锚点线上。若拖尾或披风低于脚底，或四格需要单独校正，可用 `doveart split --help` 与 `doveart fit --help` 分格处理，仍沿用整板比例。

编辑 `character.json`，在各动作的 `video.motion` 写清步态和时间。在 `video.look` 中可单独写该方向能看见的部件，覆盖通用的 `look`。例如背向只描述后脑、后衣摆、尾根和翻开的书页。参照[完整示例工程](../examples/starbook/character.json)和[字段说明](project.md)。

## 4　按游戏时钟看关键姿势，再规划生成

延续自己的工程时保留之前的 `project` 和 `unit`。**只跑仓库示例时**才执行下面两行。

```bash
unit=starbook
project=examples/starbook/character.json
```

任务名要在本地 H3 缓存里唯一。新一轮修改把 `01` 换成 `02` 即可。

```bash
tag="${unit}_01"
work="work/$tag"
job="$work/jobs/$tag"
doveart check "$project"
doveart preview "$project" "$work/poses.html"
doveart plan "$project" walkingRightLeft "${job}_side"
doveart plan "$project" walkingDown      "${job}_front"
doveart plan "$project" walkingUp        "${job}_back"
```

- 打开 `poses.html`。示例四个姿势从逻辑帧 0、6、12、18 起播。一轮共 24 帧，按每秒 30 个逻辑帧播放为 0.8 秒。四格预演用于检查姿态、朝向和脚线。
- 每个任务中的 `input/` 是色底引导图。`job.json` 记录镜头尺寸、游戏时序、种子和引导位置，`prompt.txt` 是实际提示词，`api.json` 是 ComfyUI 节点图。生成前确认角色和背景色不冲突，漂浮物与身体之间留有空隙。
- 默认视频引导在第 0、9、19、29、38 帧，最后重复第一姿势。H3 的源片时长和游戏播放时长可以不同。碰到上身僵住、换脚突然跳变，试着只保留两次落脚和结尾，或只约束首尾。本例正面使用第 0、5、11、16、21 帧引导。换脚时两腿分得太开，就从前一条原片选出双脚靠拢的两张透明帧，保留相同脚点，在 `poses` 里登记为 `front_close_right` 和 `front_close_left`，再用它们引导第 5 和 16 帧。背面在第 0、11、21 帧采用两脚靠近的姿势，缩小脚跟高差，保留裙边和发梢的轻微起落。三向都走两步，以侧向为准控制步幅和头部起伏。每次只重做有问题的方向。详见[动作与选帧](../skills/kingdomrushdove-art/references/motion.md)。

## 5　生成并查看 H3 原片

只在需要新视频时安装 H3。在仓库根目录另开一个终端，按[模型清单和部署手册](models.md)准备 Python 3.12、NVIDIA 环境及下载工具。下面的第一条命令会安装服务并下载约 36.44 GB 的模型。已部署可直接启动。缓存会自动创建，使用自定义 `DOVE_H3_HOME` 时请在两个终端保持一致。

```bash
bash scripts/setup.sh hf
bash scripts/serve.sh
```

等本地服务就绪，返回保留了 `project`、`work` 和 `job` 的工具终端。MP4 预览需要 FFmpeg、libx264 和 ffprobe，只导出无损包可去掉 `--mp4`。一次提交一个方向。

```bash
for view in side front back; do
  run="${job}_$view"
  doveart render "$project" "$run" --timeout 3600 || break
  doveart raw "$project" "$run" "$work/raw/$view" --mp4 || break
  doveart contact "$project" "$run" "$work/$view.png" || break
done
```

先看 `raw/back/` 里的完整绿底 MP4。示例横向 39 帧，正面和背面各 22 帧。源片每秒 24 帧，时长分别为 1.625 秒和约 0.92 秒。**同目录 ZIP 保存每一张无损 PNG**，逐张核验字节，`raw.json` 列出来源和摘要。返回上层看 `back.png` 全帧编号图，星号标出引导帧。先判断原片是否有完整的两步、换重心和回到起点，再选帧。

已经完成的 `render` 再次执行只核对原片。查询超时可保留 `prompt_id.txt` 重跑相同命令。若要换种子、动作或引导，改工程后用新任务名重新 `plan`，保留前一次的选帧作对照。不要手改任务文件或重命名已规划的任务目录。

### 已有视频帧时导入

如果有同一配置、同一镜头解码出的 PNG，在空目录下放置单一前缀、等宽连续编号、相同画幅与帧数的图片。例如 `work/decoded_back/`。用下面的命令代替该方向的 `render`，接着正常运行 `raw`、`contact` 和 `take`。记录中的 `manual` 表示外部导入，无法验证其生成过程。

```bash
doveart ingest "$project" "${job}_back" work/decoded_back
```

## 6　按步态选帧并制作图集

先定两次落脚、两次经过，再补中间过渡。不要把相同的首尾姿势都选进循环。编号从 **0** 开始。下面是仓库成片实际使用的选择。自己生成时需根据这一轮编号图修改，换模型版本、硬件或随机种子都可能改变步点。

```bash
doveart take "$project" "${job}_side" "$work/takes/side" \
  --frames 0 5 7 10 13 15 19 21 25 28 32 36
doveart take "$project" "${job}_front" "$work/takes/front" \
  --frames 0 3 4 5 10 11 12 13 15 16 19 20
doveart take "$project" "${job}_back" "$work/takes/back" \
  --frames 0 2 4 6 9 10 12 13 14 16 19 20
doveart build "$project" "$work/review" \
  --take "$work/takes/side" --take "$work/takes/front" --take "$work/takes/back"
```

`take` 抠掉色底，把选中的真实画面还原到统一的透明画布。每段的 `take.json` 记录原帧号、引导、提示词、画面摘要和相邻差异。`next_mae` 较大时注意对应画面和循环接缝。

打开 `review/index.html` 看左边的关键姿势与右边的成片。先用真实速度和游戏比例判断重心、步幅与姿态，再慢放检查脚底滑动、衣摆穿插、发梢和尾巴黏连、书本闪烁。地址末尾加 `#walkingUp` 直达背向。比较新旧版本可在另一次 `build` 中追加 `--compare` 和备选的选帧目录，备选只进入预览。两者需使用相同画布和游戏时序。

`review/frames/` 保存透明帧。`build` 会从图集按坐标裁出每张画，还原原尺寸并逐像素比对。`manifest.json` 记录画布、锚点、裁切、顺序和校验信息。`takes.json` 汇总选帧。保留工程和成片文件夹就能像第 1 节一样离线重建，重新挑帧还需保留原片与对应的任务记录。

### 检查循环接缝

在 `review/index.html` 展开**查看循环接缝**，并排看末两张与头两张。点末张，再按右箭头越过接缝。先看脚是否沿原方向落地，再看头、裙摆、发梢、尾尖和持物有没有突然反向。打开连续移动，留意支撑脚是否打滑。

```bash
doveart check-loops "$work/review"
```

这个命令从透明图集重新取画，按游戏时序计算，不依赖 H3 或原视频。它也能检查旧版输出。每个标有 `loop: true` 的动作单独比较，发现异常时返回非零状态。指标解释见[接缝检查](project.md#循环接缝)。

- **跳变**　打开原片编号图，找落脚前缺失的过渡。横向示例曾经从视频帧 31 直接回到 0。把最后四张从 23、26、28、31 调成 25、28、32、36 后，接缝像素差从 28.93 降到 12.63。完整看一轮，确认跳变没有被移到前一拍。
- **停顿或突然反向**　检查是否重复选了首尾引导，或一张画停留过久。先保持游戏时长，从同一原片重新选帧。只看画面相似度容易选到停住的两张。
- **重选**　换一个新的 `take` 目录，只重做问题方向，和其他已通过的选帧一起重新 `build`。试片和对照页会保留警告，方便逐帧核对。缺少过渡时再调整引导重新生成。

### 导出三向对比动图

三个行走动作的逻辑时长相同时，可以导出首页同款的循环 GIF。工具按游戏时钟对齐三个方向，合并连续重复的画面，用同一脚点同时显示放大图和战场尺寸。

```bash
doveart walk-gif "$work/review" "$work/walk.gif"
```

默认使用内置字体和英文方向名，无需字体包。追加 `--font` 和一个支持中文的 TTF、OTF 或 TTC 文件路径可读取工程与动作的标题。示例使用 Noto Sans CJK Medium。不同字体只影响标注。

## 7　交付给游戏项目

桌面版只需已安装的工具。下面的命令生成桌面 DDS、BIN、动画表和校验记录。

```bash
doveart release "$work/review" "$work/desktop" --desktop-only
```

同时需要安卓包时安装 `astcenc` 并确保命令可用，另选新的输出目录。需要额外核对动画表时安装 LuaJIT，仅对可信的本地表执行最后一条命令。

```bash
doveart release "$work/review" "$work/stage" --block 8x8
doveart check "$project" --lua "$work/review/animations.lua"
```

打包前 `release` 会从图集重新检查循环。遇到警告会停止，不写出包。确认确实要保留刻意停顿或突然变向后，可在这次 `release` 命令后加 `--allow-loop-warnings`，警告仍记入 `checks.json`。

`release` 自带二进制索引写入与读取验证，导出 `assets/images/`、`data/animations.lua` 和 `checks.json`。纹理压缩有损，桌面使用 BC3，安卓使用 ASTC 8×8。暂存目录可交给接入人员。工具不启动游戏、不安装资源。示例只含行走，正式使用前按[接入检查](../skills/kingdomrushdove-art/references/dove.md)核对目标角色需要的其他动作，按键合并动画表。

## 8　维护已有动作

1. 找原始透明逐帧稿、图集的原始画布信息和可信静态 Lua 表。按实际播放顺序列出 `numbers` 与 `ticks`，不要用文件排序推测动作。用 `source` 表示直接使用原画的动作，用 `video` 加 `reference` 表示有全套旧画且希望重做的动作。字段见[工程格式](project.md)。
2. `doveart check old/character.json --lua old/animations.lua` 逐逻辑帧比对。`doveart build old/character.json work/before --originals` 检查完整旧版。指定 `--take` 并搭配 `--keep-originals` 可暂时保留其余已有动作。只有四张关键姿势的新角色没有整套旧画，先用 `preview` 查看。
3. 已确认的静区可用 [lock_layers.py](../scripts/lock_layers.py) 原位合成。`stack out.png rear.png body.png front.png` 从后到前叠放同尺寸透明层。`patch out.png base.png edited.png mask.png` 仅在纯白区域替换 RGBA，纯黑保留原画，遮罩为纯黑白单通道图。先确认所有图层已对齐。单独的盾光、法术和命中层用 `effects` 工程保持各自的比例与锚点。
4. 检查攻击接触、效果首帧和伤害触发是否一致。循环重复看接缝，单次动作看最后停姿。检查切形态、反放和受击打断。保留原稿与每次任务目录，直到能够用选帧记录重建已验收结果。

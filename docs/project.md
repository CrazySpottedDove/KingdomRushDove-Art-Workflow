# character.json 工程字段

[三向行走完整文件](../examples/starbook/character.json) 可以直接运行。新角色用 `doveart init` 创建初稿。视频编号、动作时钟和图集帧号各有含义。以示例的背面行走为例，视频第 11 帧被选作第 7 张图，图集帧名为 `dusk_starbook_0032`，从逻辑帧 12 开始显示两帧。

## 画布和身份

| 字段 | 约定 |
| --- | --- |
| `name` | 角色代号和默认帧名前缀。角色名、动作名、姿势名、任务名和最终动画名均由英文字母或下划线开头，后面可加数字，总长最多 76 个字符。 |
| `title`、`start` | 可选。预览页标题和起始动作名。默认从第一个动作开始。 |
| `size` | `[宽, 高]`，单位为原始 PNG 像素。每个维度为 4 到 4096 的整数。全套保持一致。 |
| `anchor` | 归一化 `[x, y]`。X 从左向右，Y 从底向上。在 PNG 中，脚点坐标为 `(宽 × x, 高 × (1 - y))`。示例的脚点为 (96, 126)。 |
| `ref_scale` | 原画到战场显示的比例。示例用 `0.7111111283`，92 像素高的剪影约显示 65 像素。 |
| `fps` | 可省略。Dove 动画时钟固定为每秒 30 个逻辑帧。 |
| `look` | 生成视频时共用的英文造型描述。写清服装、色块、手和持物。背面可用 `video.look` 单独替换。 |
| `poses` | 姿势名到 PNG 相对路径的映射。每张均须为同画布、非空、四边留透明余量的 RGBA 图。路径以工程文件所在目录为根。 |
| `actions` | 动作名到动作配置的映射。动作表至少列一项。 |
| `storyboards` | 可选。按动作名放 `[[起始逻辑帧, 姿势名], …]`，从 0 严格递增，每项落在一张画的起点。仅用于视频动作的预演与对照。 |

## 动作和时序

每个动作选择一种来源。`video` 用于重做动画。`source` 用于指定完整的透明原画。`reuse` 直接共用另一动作的画和时间。下面的片段可以放到示例工程的 `actions` 中，演示纯原画和反放。

```json
{
  "step": {
    "title": "迈步",
    "numbers": [101, 102, 103],
    "ticks": [2, 3, 2],
    "source": ["side_right_contact", "side_left_pass", "side_left_contact"]
  },
  "returnStep": {
    "title": "收回",
    "reuse": "step",
    "reverse": true
  }
}
```

- `numbers` 是 0 到 9999 的图集编号。最终帧名为前缀、下划线和四位补零编号。`ticks` 与其等长，每个值是 1 到 3600 的整数。`[2, 3, 2]` 会把上例展开为 `[101, 101, 102, 102, 102, 103, 103]`。视频动作的编号不可重复。相同帧名必须对应相同图像。
- `source` 按 `numbers` 逐张给出姿势名。`video` 动作可另给等长的 `reference` 作为原版对照。在 `--originals` 或 `--keep-originals` 下可取这些完整原画。`storyboards` 只提供关键姿势，不能补齐缺失的原画。
- `reuse` 只指向直接来源，不可嵌套。`reverse` 同时反转画序和每张的持续时间。共用动作不重复写 `numbers`、`ticks`、`source`、`video` 或 `locks`。反放只用于已确认可倒放的动作。
- `prefix` 覆盖直接来源的帧名前缀。`animation` 单独覆盖输出动画键，默认 `角色名_动作名`。`title` 为界面显示名。`form` 区分形态，`group` 让切换形态时保持同类动作。`note` 可记录检查重点。
- `loop` 为布尔值，控制预览循环及视频首尾约束。`velocity` 以 `[横向, 纵向]` 表示预览每秒的移动像素，向右、向下为正。`hit` 是从 0 开始的命中逻辑帧，必须对齐一幅画开始显示的时刻。它们用于预览与核对。游戏的循环、伤害和速度仍需在模板或行为脚本中设置。
- `locks` 用图集编号字符串映射到原姿势名，例如 `{"26":"back_right_contact"}` 会直接保留第 26 号原画。`take --frames` 按顺序只列未锁定画面的视频编号。每个视频动作至少保留一张视频取画。

## H3 镜头

一个 `video` 描述一段连续的固定镜头。用 [KR 提示词指南](../skills/kingdomrushdove-art/references/prompts.md) 分别准备美术造型和运动。下列片段可放入示例横向动作的 `video`。实际录制参数以完整工程为准。

```json
{
  "length": 39,
  "scale": 6,
  "seed": 695202,
  "steps": 4,
  "guides": [
    [0, "side_right_contact"],
    [9, "side_left_pass"],
    [19, "side_left_contact"],
    [29, "side_right_pass"],
    [38, "side_right_contact"]
  ],
  "motion": "She walks in place facing right, taking two short alternating steps in {duration} seconds. Her feet skim the ground. The tail follows her hips."
}
```

| 字段 | 约定 |
| --- | --- |
| `length` | 每秒 24 帧。当前 H3 流程使用 `17k + 5` 帧，22 至 3600 之间，如 22、39、56。 |
| `guides` | `[视频帧号, 姿势名]` 列表。从 0 严格递增至 `length - 1`。循环时首末姿势名相同。首末图进入图生视频节点，中段用 `MiniMaxH3AddGuide`。 |
| `scale`、`rect` | 放大倍数为 1 至 16 的整数。默认按各姿势包围盒算共用裁切。可手填 `[左, 上, 宽, 高]`，必须在画布内并留边。放大后宽高均为 32 的倍数且不超过 4096。 |
| `seed`、`steps` | 非负整数种子小于 2 的 63 次方。默认 4 步并启用 Turbo LoRA。其他步数为 1 至 60，关闭该 LoRA，需另行评估质量和资源占用。 |
| `motion`、`look` | `motion` 必填，`{duration}` 替换为视频秒数。`look` 覆盖顶层造型描述，适合背面、翻盾和变身。自定义顶层 `prompt_template` 可引用 `{look}`、`{motion}`、`{duration}`、`{key}`。 |
| `key` | `green` 为默认色底，绿色角色试用 `blue`。规划时检查主色与色底冲突。 |
| `grade`、`violet_fx` | 默认均不启用。`grade` 仅接受 `"despill"`，用于减弱透明边缘的绿色溢色。`violet_fx` 为保留紫色特效的可选开关。二者只适用于绿底。 |

## 阴影和独立特效

已有稿若包含脚下半透明阴影，在顶层 `shadows` 用姿势名映射同尺寸的 RGBA 阴影文件，图层中不能有不透明像素。规划时从引导图中分离。还原时先找 `reference` 同位置的阴影，没有整套 `reference` 时可用 `video.shadow` 指定一个已登记阴影的姿势。`video.clip_shadow` 为真时，裁去阴影透明度高于对应原画的部分。

特效层使用顶层 `effects` 指向工程内另一个 JSON，主动作的 `effect` 指向特效动作名。特效工程要有独立的 `name`，不得使用视频或嵌套特效。两边总逻辑时长要一致，可以用不同的画布、比例和帧数。`build` 输出独立图集，并把动画键写入同一份 Lua。预览可以开关特效检查挂点。

## 复查与归档

- 每个 `plan` 绑定当前动作、工程公共字段、实际引用的画和阴影。修改这些内容后另建任务。`storyboards` 可单独调整预演，不影响视频引导图。
- `render` 记录 ComfyUI 提交编号、历史和原帧摘要。`raw` 导出全量 PNG 包，可同时生成 MP4。`contact` 用星号标引导帧。`take` 按升序选真实画面，检查边界和重复。`build` 对照选帧记录并校验透明图集能够逐像素还原。
- 只对自己信任的本地静态 Lua 表运行 `check --lua`。支持 `frames`、`ranges` 或 `from` 加 `to`。导出始终写扁平 `frames`，确保停帧时长可逐项复核。
- `build --replay` 从成片目录的 `takes.json` 和 `frames/` 重建。当前工程的动作参数、输入画面摘要和选帧文件必须与记录一致。使用 `release --desktop-only` 可独立导出桌面 DDS 和 KRAB v1 二进制索引。安卓另需 `astcenc`，使用 `release --block 8x8` 同时导出两端纹理、索引与校验记录。
- 保留工程、原稿、任务、原帧、选帧和最终清单。只留 MP4 会丢失原始像素。完整命令见[实操手册](workflow.md)。

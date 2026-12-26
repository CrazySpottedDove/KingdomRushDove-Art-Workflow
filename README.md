# KingdomRushDove 角色美术工作流

从一句角色设定或一张服装参考开始，画出战场小人，再用本地 MiniMax H3 生成动作。用 Dove 的画布、脚底锚点和 30 帧时序选画，导出逐帧 PNG、离线对照页、图集与静态 Lua。已有角色可以从原始逐帧稿和动画表开始。

**[复制 KR 美术提示词](skills/kingdomrushdove-art/references/prompts.md)**　·　[从零制作](docs/workflow.md)　·　[模型下载与部署](docs/models.md)　·　[工程字段](docs/project.md)　·　[Codex Skill](skills/kingdomrushdove-art/SKILL.md)

## 看一眼画风

<img align="right" src="examples/starbook/master.png" width="236" alt="白角、白金衣裙、龙尾和浮空星书的战斗母稿">

星书法师是示例用的临时代号。这里只做横向、正面和背面行走。图中是第二版战斗母稿和确认造型用的关键姿势。H3 动画由读者在本地生成。

- 先把母稿缩到战场小人大小。这位法师脸上留空，手只保留团形。轮廓与大片明暗比小装饰更容易读。
- 保留白金斜摆裙的覆盖范围。走动时让脚贴地掠过，靠遮挡读出近脚和远脚，两条腿用同一基色。
- 长发从头顶垂落，龙尾从腰后伸出。背面让发梢收在金腰带上方，尾巴向右卷。书在左侧露出书页。

<br clear="right">

| 朝向与整板 | 右脚落地 | 左脚经过 | 左脚落地 | 右脚经过 |
| --- | --- | --- | --- | --- |
| [横向](examples/starbook/boards/side.png) | <img src="examples/starbook/art/side_right_contact.png" alt="横向第1格" width="152"> | <img src="examples/starbook/art/side_left_pass.png" alt="横向第2格" width="152"> | <img src="examples/starbook/art/side_left_contact.png" alt="横向第3格" width="152"> | <img src="examples/starbook/art/side_right_pass.png" alt="横向第4格" width="152"> |
| [正面](examples/starbook/boards/front.png) | <img src="examples/starbook/art/front_right_contact.png" alt="正面第1格" width="152"> | <img src="examples/starbook/art/front_left_pass.png" alt="正面第2格" width="152"> | <img src="examples/starbook/art/front_left_contact.png" alt="正面第3格" width="152"> | <img src="examples/starbook/art/front_right_pass.png" alt="正面第4格" width="152"> |
| [背面](examples/starbook/boards/back.png) | <img src="examples/starbook/art/back_right_contact.png" alt="背面第1格" width="152"> | <img src="examples/starbook/art/back_left_pass.png" alt="背面第2格" width="152"> | <img src="examples/starbook/art/back_left_contact.png" alt="背面第3格" width="152"> | <img src="examples/starbook/art/back_right_pass.png" alt="背面第4格" width="152"> |

左右脚以角色自身为准。整板用于练习切图，表内是同一批画对齐到 192 × 168 画布的版本。[工程文件](examples/starbook/character.json) 记录了画布、动作时序、每段的英文描述、种子和引导位置。

## 先在本地看关键姿势

在 Linux 或 WSL 的仓库根目录执行。Python 3.11 以上即可检查、预览和规划镜头，这一步无需模型、显卡或游戏。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
project=examples/starbook/character.json
doveart check "$project"
doveart preview "$project" work/poses.html
doveart plan "$project" walkingUp work/back_try01
```

用浏览器打开 `work/poses.html`。每向四张，按游戏时钟循环。先在原比例看动作，再切到放大和慢速检查。`work/back_try01/` 里有可检查的绿底输入、`prompt.txt`、`job.json` 和 ComfyUI API 节点图 `api.json`。再次规划请换新目录。

## 做出真正的动画

1. [从文字或参考图出稿](skills/kingdomrushdove-art/references/prompts.md)，再用 [造型检查表](skills/kingdomrushdove-art/references/art.md) 核对脸、服装、光照和道具。示例已有母稿，可从预演开始。
2. [本地部署 H3](docs/models.md)，按 [实操手册](docs/workflow.md) 跑 `render`，先用 `raw` 保存未经选帧和抠像的原片。用 `contact` 检查全部视频原帧，再用 `take` 挑一整轮。生成视频为每秒 24 帧，角色每轮播放多少逻辑帧由工程决定。
3. 用 `build` 对照关键姿势、已有原画和实际选帧。检查逐帧 PNG 能否从图集无损还原，核对命中时点、脚线和独立特效。整角验收后可用 `release` 和本体编译器暂存 DDS、ASTC、BIN、ABIN。

工具只写指定的工作目录，不会替你将样片装入本体。`doveart --help` 列出子命令。跑离线测试用 `python -m unittest discover -s tests -v`。

## 在 Codex 中使用

从这个仓库把 [完整 Skill 目录](skills/kingdomrushdove-art) 复制到目标项目的 `.agents/skills/`，或安装到个人技能目录。已有同名技能时先对比版本。以下命令安装到还没有同名技能的个人目录。

```bash
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
test ! -e "$skills_dir/kingdomrushdove-art" && cp -R skills/kingdomrushdove-art "$skills_dir/"
```

新会话中可以这样说。

> 用 $kingdomrushdove-art 为我的 Dove 插件制作一个原创战场角色。先按同屏尺寸对照衣装和母稿，再给我看三向走姿。确认后用 H3 出离线动画和图集，保留原画与全部视频原帧。

Skill 提供出图和验收步骤。CLI 另行安装。仅画关键姿势时无需部署 H3。仓库不包含权重、私人参考图、H3 输出、游戏本体或其他插件资源。模型和软件的出处与适用条款见 [使用说明](NOTICE.md)。

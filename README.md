# KingdomRushDove 角色美术工作流

从一句设定出发，画 KR 战场小人、生成三向动作、逐帧检查、导出透明图集和游戏动画表。**可以在空目录开始，无需游戏源码、现有插件或任何项目素材。**

[从零画一个角色](docs/workflow.md)　·　[KR 绘图提示词](skills/kingdomrushdove-art/references/prompts.md)　·　[模型下载](docs/models.md)　·　[工程字段](docs/project.md)　·　[Codex Skill](skills/kingdomrushdove-art/SKILL.md)

## 成片 · 星书法师

![MiniMax H3 实际选帧，横向、正面和背面各 12 张，上排放大，下排为预估战场尺寸](examples/starbook/walk.gif)

[打开示例目录](examples/starbook)　·　[36 张透明帧](examples/starbook/result/frames)　·　[透明图集](examples/starbook/result/dusk_starbook.png)　·　[图集坐标](examples/starbook/result/dusk_starbook.lua)　·　[动画表](examples/starbook/result/animations.lua)　·　[选帧记录](examples/starbook/result/takes.json)

这是从 MiniMax H3 实际生成的三段视频中选出的画面。每向 12 张，按每秒 30 个逻辑帧播放，一轮 0.8 秒。下载后双击 `examples/starbook/result/index.html` 即可离线对照关键姿势和成片，支持原比例、慢放、逐帧、移动和切换底色。展开「查看循环接缝」可对照末两张和头两张。直接查看无需安装任何软件包。

## 先跑通一次

以下命令使用 Linux 或 WSL、Python 3.11+。已经下载并解压仓库时，直接在仓库根目录从第三行开始。

```bash
git clone https://github.com/CrazySpottedDove/KingdomRushDove-Art-Workflow.git
cd KingdomRushDove-Art-Workflow
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
doveart build examples/starbook/character.json work/review --replay examples/starbook/result
doveart walk-gif work/review work/walk.gif
doveart release work/review work/desktop --desktop-only
```

这三条 `doveart` 命令从 36 张透明帧和选帧记录重建播放器、PNG 图集与 Lua，导出三向 GIF，再生成桌面 DDS、BIN 和校验记录。打开 `work/review/index.html` 查看结果。安装后可断网执行，无需 GPU、H3 或本体编译器。工具保护已存在的输出，再试一次请换一个目录名。

## 换成自己的角色

```bash
doveart init work/hero --name hero --three-views \
  --look "A white-haired mage with two white horns, a white and gold dress, one curled dragon tail and a floating navy spellbook."
```

修改 `--look` 即可换成自己的外观设定。打开 `work/hero/prompts/master.txt`，交给支持透明 PNG 的图像模型。确认造型后用母稿和另三份提示词画走姿。完整命令见[从零制作手册](docs/workflow.md)。

| 要做什么 | 用什么 | 得到什么 |
| --- | --- | --- |
| 确定造型和三向走姿 | `init` 生成提示词，图像模型或画师出图 | 透明母稿、三张 2×2 关键姿势板 |
| 切板并对齐 | `board`、`check`、`preview` | 12 张关键姿势和预演网页 |
| 做出连续动画 | `plan`、`render`、`raw`，需[本地 H3](docs/models.md) | 引导图、节点图、提示词、无损原片与可选 MP4 |
| 挑出游戏用帧 | `contact`、`take`、`build`、`walk-gif` | 带编号全帧图、透明帧、离线对照、动图、PNG 图集和 Lua |
| [检查循环接缝](docs/workflow.md#检查循环接缝) | `doveart check-loops examples/starbook/result` | 检查首尾跳变、停顿、重心移动和速度方向，交付时自动复查 |
| 压缩并交付 | `release`，安卓另装 astcenc | PC 的 DDS/BIN、安卓的 ASTC/ABIN、校验清单 |

已有透明原稿或无损序列也可以从中间开始。`doveart --help` 列出命令，`python -m unittest discover -s tests -v` 运行离线测试。权重、输入参考照片和绿底原片不在仓库内。[资源与使用范围](NOTICE.md)。

## 母稿与关键姿势

<img align="right" src="examples/starbook/master.png" width="236" alt="白角、白金衣裙、龙尾和浮空星书的战斗母稿">

星书法师是示例用的临时代号。这里只做横向、正面和背面行走。图中是第二版战斗母稿和确认造型用的关键姿势。三段成片可在上方直接查看。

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

## 在 Codex 中使用

需要 Codex 辅助时，从这个仓库把 [完整 Skill 目录](skills/kingdomrushdove-art) 安装到个人技能目录。已有同名技能时先对比版本。以下命令安装到还没有同名技能的个人目录。

```bash
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
test ! -e "$skills_dir/kingdomrushdove-art" && cp -R skills/kingdomrushdove-art "$skills_dir/"
```

新会话中可以这样说。

> 用 $kingdomrushdove-art 从一句设定开始制作一个原创战场角色。先按同屏尺寸对照衣装和母稿，再给我看三向走姿。确认后用 H3 出离线动画和图集，保留原画与全部视频原帧。

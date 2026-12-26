# 先把战场小人的造型定准

只有文字设定也能开工。先写一个短句说明身份、外轮廓、主配色、持物和动作，在 `init` 的 `--look` 里写英文描述。用 `prompts/master.txt` 生成第一张战斗母稿，缩到战场尺寸确认后再做动作。手头有图时，按下面的分工使用。

## 分清三张图各自能改什么

1. 同游戏、同体态、同视角的战斗帧决定头身比、俯角、描边、脸和手的简化程度。优先选两张真正显示在道路上的小人。先核对原画布、锚点和显示比例，别拿图鉴放大的五官当成战场画法。
2. 用户的角色图决定身份和服装。逐项写明发型、角、耳朵、尾巴、领口、披肩、袖口、腰带、前后衣摆、鞋、持物的颜色、数量与位置。把「必须保留」与「缩小后可以合并」分开。衣长、鞋型、露出的肢体范围和道具轮廓会改变辨识度，不能借简化之名改款。参考没画到的地方标为推定。
3. 已通过的战斗母稿决定所有动作的造型。以后只改姿态和确实会动的部件。记录角色自身左右手，画面左右另写。图鉴、通知、头像可按各自任务增加细节，不能把这些细节反灌到小人。

## 下笔前

按顺序查看原图，把同屏小人放在风格位，设定图放在身份位。下面模块用于普通的无脸人形。按实际素材填入方括号，删去不适用项。若已确认的角色有面具、发光眼缝或特殊标记，逐项保留已核定的例外。

```text
Draw ONE complete tiny in-game battlefield unit on real transparency. Images 1 and 2 define the actual on-map unit style, camera, head-to-body ratio, outline weight, and level of simplification at [height] pixels. Image 3 defines this character's identity, exact costume, pose and props. Keep [list of invariant shapes and color blocks]. Preserve the front and back hem lengths, layer order, footwear, and prop placement. Do not add armor, trim, jewelry, shoes or a new robe.

Slightly elevated three-quarter view facing [direction]. One absolutely blank, featureless skin-color face plane with a single shadow below the hair. No eyes, eyebrows, nose, mouth, cheek marks or blush. Tiny solid mitten shapes continuous with the forearms. No separated fingers, knuckles or palm creases. Compact limbs. Bold dark outer contours, few internal seams, one base and one broad hard shadow per material. Use large clear shapes and clean negative spaces. Both feet and the complete silhouette fit within clear transparent margins. No scene, text, ground, shadow or spell effect.
```

## 过稿时真正要看什么

- 并排放原设定、候选、同阵营战场单位。先按计划显示高度放人物，再放大检查。尚未定比例时明确写出试放高度。检查靠轮廓和彩块能否认出同一个人，查看脸是否留空、手是否仍是一块、发型和衣片是否被添换。特征过小可合并成清楚的色块，说明做了哪些取舍。
- 在同一脚线上并排看母稿、落脚和经过姿势。检查露出的肢体高度与面积，裙摆不能因换步改款。近腿、远腿用同一种肤色，只有在真实遮挡处加窄幅投影。用前后遮挡和脚距区分承重脚。
- 对同色且相接的部件，写明生长位置、轮廓和运动来源。例如白色龙尾从腰后伸出，受骨盆带动，尾尖延迟。白色长发由头顶垂落，跟随头部。后视检查发梢与尾根分界，尾尖消失、发束代替尾巴或尾巴改从头部生长均返修。
- 检查背后是否误连道具，透明边是否有白底、绿边或半截脚。缩图检查和深浅背景切换只用于预览。保留透明大图、带顺序的输入路径、实际提示词、选定版本、未决问题。
- 五官、手指或服装跑偏时，回到原设定和战斗帧，逐项校对后重画。失败稿不要作为下一轮风格参考。用户只要参考图时到这里交付，等确认再做关键姿势。

## 动作与局部修正

用同一母稿和同一标尺。固定部件可直接复用原像素。裙甲后面的腿、披风和被遮挡的区域要补齐接缝。转身、重心起伏、倒地或遮挡变化过大时整段画全身。手臂带动肩甲就一起改，不能把固定头部强贴在转动的身上。

仓库的 `scripts/lock_layers.py stack 输出 后层 运动层 前层` 从后到前原位叠图。`patch 输出 原格 完整候选 二值遮罩` 在白区复制候选的全部 RGBA，黑区逐像素保留原格。遮罩覆盖新旧轮廓、抗锯齿和露出的底层。先把新部件与干净底图合成完整候选，直接拿透明肢体替换会擦掉底层。固定区域在同坐标比较，不能只靠提示词承诺「保持不变」。

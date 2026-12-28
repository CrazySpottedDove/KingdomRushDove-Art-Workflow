# 可直接提交的 KR 战场小人提示词

先把「我想要王国保卫战风格」拆成可以对照的形状。KR 图鉴、战场单位、技能头像的画法各不相同。这里专门做 KingdomRushDove 道路上的普通人形单位。定稿前读 [造型验收](art.md)。

## A　从文字做第一张战斗母稿

先填完人物表。没有图时也可独立试这一段。输入里的星书法师是本仓库唯一示例。做其他角色时替换第二段的职业、轮廓、衣装、手持和配色。角色身份未确认前不要扩展剧情或技能。

```text
Draw ONE tiny original Kingdom Rush–style IN-GAME BATTLEFIELD UNIT, a hand-inked 2D sprite seen on the road from a slightly elevated three-quarter view, facing screen right. Show the complete figure as if drawn for a 60–65 pixel character on a busy map, enlarged for the transparent master PNG. Very compact and sturdy, around 2.2 heads tall excluding horns. Head and hair form the largest simple mass. Short little torso, stubby legs, two planted feet. Clear asymmetrical silhouette, dark warm near-black outer stroke thicker than the sparse interior lines, big flat color blocks with one crisp, broad cool shadow per material. No fine texture or soft gradients.

An adult white-haired mage with exactly two short upturned white horns above her heavy blunt bangs. Three large white hair locks flow down behind her. A single thick white dragon tail emerges from the small of her back, sweeps out low toward screen left and curls up into a tapered tip. Separate its outline from the descending hair with a clear gap. The tiny scalloped shoulder capelet is white, with a small white bow at the neck, long plain white sleeves and a narrow pale gold belt. An opaque white front skirt with a low diagonal hem falls naturally over the legs with ONE scalloped gold piping line. Longer white side and rear panels fall behind the legs. Keep the small bare feet in the same warm peach as the face. Her right mitten rests by her chin, her left mitten is tucked at the waist. At screen right a single compact navy book floats open at shoulder height across a clear sliver of air. Ivory pages, one plain four-point gold star on the outer cover. Keep the book as the sole dark color mass.

The face under the bangs is ONE completely blank flat peach plane, visible but unmarked, with just the cast shadow of the fringe. Absolutely no eyes, dots, eyebrows, lashes, nose, mouth, cheek marks or blush. Hands are two tiny solid rounded mitten shapes, no finger separations or palm lines. Both legs share the same light local skin color. A narrow warm contact shadow under the hem is enough. Separate legs through silhouette, overlap and line weight. No dark stocking on either leg. Keep all costume layers as specified. No armor, added jewelry, boots or floor-length front robe. No portrait framing, pixel grid, environment, ground shadow, spell effects, caption or panel. Show every horn, foot, the full book and tail inside clean transparent margins, real RGBA transparency.
```

### 有用户设定图时

排好两张获准使用的同屏小人和一张用户设定。把下面这一段放在最前面，并将人物表替换成对应角色的细节。若只有一张设定图，写清楚它只提供身份和衣装，删掉多余的图片编号。

```text
Images 1 and 2 are actual on-map unit sprites. Use ONLY their graphic language: the angle from above, the exact amount of simplification, the blank face, the tiny single-shape hands, head size, contour weight and broad flat shadows. Image 3 defines the new character's identity, exact clothing, pose, palette and props. Preserve its neckline, sleeve length, waist height, front and rear hem lengths and footwear exactly. Do not borrow any equipment or costume design from images 1 and 2. Reduce ornament into readable shapes while keeping the outfit's silhouette intact.
```

## B　从母稿到三向关键姿势

三向共用一段具体的动作描述，写明哪只脚先落地、何时换重、身体倾角、手臂与持物位置、头髋起伏和发梢衣摆的滞后。每个机位仅补充屏幕方向、透视与遮挡。姿势板和 H3 都沿用这一约束，按角色替换下文示例中的步态和造型。

```text
Show the same movement from a different camera angle. Preserve the support sequence, relative timing, stride, torso lean, head and hip motion, arm action, grip and follow-through. Account for foreshortening and occlusion. Keep the same lighting and contrast across views, with readable shadow shapes on the character that follow the overlapping forms.
```

图片输入只有已通过的 `master.png`。背面可再附正面板来对齐头身比。每次用下面的共用段和**一个方向段**，独立出一张透明板。四格顺序固定为左上、右上、左下、右下。每格一人，每人一本书。提示词里的左右手以人物自身为准，screen left / right 单独指屏幕方向。

```text
Create an evenly spaced 2 by 2 sheet of FOUR different walk-cycle KEY POSES of the exact same tiny in-game unit from image 1. Keep the approved model's proportions, camera elevation, very bold ink contour, simple angular shadow shapes, plain featureless face, solid mitten hands, two white horns, broad hair locks, bow, narrow belt, white scalloped high-low dress, curled white dragon tail low behind the waist and one separate floating open book. Keep the same scale, ground plane and centered hip position in every cell. Read left to right across the first row, then the second. The poses are the two foot contacts and two passing poses of ONE two-step walk. Keep a grounded, short step. The body rises only slightly at each pass. Both bare legs have the SAME warm pale peach base in the same daylight. Darken only the tiny area directly under the hem or behind an actual overlap. Shape and occlusion distinguish feet. No full-leg shadow, gray leg, dark tights or shoes. No new accessories, hands with fingers or facial details. Entire silhouette and book within each cell. Wide transparent gutters, no overlap, grid lines, numbers, floor, scenery, glow or labels. Actual transparent PNG.
```

### 横向 walkingRightLeft

```text
All four figures face screen RIGHT from the same slightly elevated three-quarter angle. The book floats to screen right. The dragon tail leaves her lower back and curves out on the left beneath the long hair. Keep a crescent of air between its tip and the hair. Match the idle hem height. Only the same two tiny ankles and rounded feet show below the dress. At contact put one foot directly under each end of the belt. On a pass they almost overlap with just a lifting heel. The nearer leg is her right leg. Top left: right heel forward to screen right touching down, left toes behind pushing off. Top right: right foot planted under the hip, left toes skimming BEHIND the planted ankle. Bottom left: opposite contact, left heel forward to screen right, right foot trailing to screen left. Bottom right: left foot planted, right foot gliding IN FRONT just clear of the floor. Keep her right mitten near the chin and the left at the waist. The same light peach is visible on both sides of the stride.
```

### 正面 walkingDown

```text
All four figures face directly TOWARD the viewer, seen from just above. The book remains on screen RIGHT, the low white dragon tail peeks out on screen left below the hair. Keep the two feet on separate parallel tracks. Top left: screen-left foot forward and a little lower on the page, screen-right foot behind. Top right: screen-left foot supports her, screen-right foot lifts and passes. Bottom left: screen-right foot is now forward and lower, screen-left heel lifts. Bottom right: screen-right foot supports her and screen-left foot passes. Keep the face smooth and completely empty. Never turn either sole flat towards the viewer.
```

### 背面 walkingUp

```text
All four figures walk AWAY, directly from behind and slightly above. Show the backs of the two white horns and three broad hair locks. Both hands are hidden in front of her body. Her back skirt is ONE continuous white bell with a thin scalloped gold line above two short bare peach ankles. One thick white dragon tail is rooted low behind her belt. It curves across the skirt to screen RIGHT with the tip turned up. End the three downward hair locks at the waist with a complete dark outer contour. Let a sliver of the belt or back of the skirt show between hair and tail. Give the low tail its own outline, including a distinct upper edge. The fullest lock must never flow into the rising tail tip. On screen LEFT the book shows two clean ivory pages edged in navy. Top left: screen-right foot reaches forward, slightly higher on the page, left heel trails. Top right: screen-right foot supports her, left heel lifts through the pass. Bottom left: screen-left foot reaches forward and higher, right heel trails. Bottom right: screen-left foot supports her and right heel lifts through the pass. No face, visible hands, divided trouser legs or extra tail.
```

## C　只修错处

仅在发生相应问题时选用。把需要定位的那张图放在第一个输入位，已确认母稿放在第二个输入位。检查返图的服装、笔触和其他格是否被带改。需要固定像素时按 [原位合成](art.md) 处理。

- 五官回来了。`Restore the bare skin plane directly under the fringe. Remove every facial mark and expression. Keep only the broad cast shadow of the hair. Do not cover the face with a mask.`
- 手指过细。`Reduce each visible hand to one small solid mitten, continuous with the forearm. Remove internal strokes, thumb lines, finger gaps and knuckles.`
- 服装改款。`Restore the exact neckline, white capelet, narrow belt, short scalloped front hem and longer rear layers from image 2. Keep the bare feet. Do not redesign the clothes.`
- 前后腿像穿了两种袜子。`Both shins and both insteps receive the same soft daylight. Restore the warm light peach skin of image 2 on the entire gray leg in every cell. Only the actual area of overlap may have a narrow warm contact shadow. Preserve the exact silhouettes and foot order.`

- 横向走成大跨步。先等比比对母稿与落脚姿势。这个角色试放到 65 像素高，母稿从脚底到裙下最高的肤色约 8.5 像素。若走路突然到 14 像素，需要检查剪裁和步幅。`Keep the identical long sloping hem at its resting height. Only small ankles and round feet peek out, as in image 2. Take short low steps. At a pass, the ankles overlap and the toes skim the ground. Do not lift or open the skirt. Keep the upper body, floating book and dragon tail intact.`
- 背面龙尾和长发连起来。`Restore the single low white dragon tail from image 2. Its base is at the lower back. It curves out sideways over the skirt into a raised tip. Preserve the separate contour of the long hair descending from the scalp. Keep the two shapes distinct at their overlap. Do not add scales, spikes, ribbons or extra tails.`

## 落脚与收势提示词

依动作选用，写明哪只脚承重、道具受力方向及终态。用实际移速按[落脚与收势](motion.md#落脚与收势)复核成片。

待机与原地出手

> Begin and finish in the same balanced ready stance. Keep the weight over the supporting feet and the soles planted in the same spots throughout the wind-up, impact, follow-through and recovery. Settle naturally before the cut. No sliding or snapping back. Let the outfit and prop follow with a short delay.

行走与跑步

> Center the body as on a treadmill. During stance the supporting foot travels back relative to the hips to cancel forward travel over the ground. Roll from contact to toe-off, then lift and swing the free foot through. Keep the same cadence, stride and weight transfers in every view. No skating or lateral drift.

滑稽失衡

> Show the cause of the imbalance, the weight shift, a visible catch step or brace, and a stable landing. Exaggerate the reaction and delayed prop motion while respecting gravity, grip and planted contact points.

## D　让 H3 产生运动

返修先按[整组重做](motion.md#整组重做)列齐所有机位。逐份核对共用动作描述。循环动作要明确末段如何延续到开头，支撑脚、重心、手持物和随动物跨接缝时的方向和速度应自然延续，避免临近尾帧突然归位或重复停顿。首尾引导图相同仍须检查接缝前后的实际运动。

H3 读取已经画好的首尾与中间姿势。把不随时间变的设定写进 `look`，各向的 `video.motion` 复用 B 节确定的动作和相对节奏，分别写明镜头与可见部件。用 `doveart plan` 对照三份 `prompt.txt` 和引导图，检查同一相位是否由同一侧承重。

```text
Facing screen right in a slightly elevated three-quarter view, she walks in place through exactly one two-step cycle over {duration} seconds. Her right foot lands ahead, the knee softens, the left heel lifts and passes behind it. Halfway through the left foot plants in front. The right knee then passes in front and the right foot reaches the opening contact. Both legs retain the same warm skin tone, separated by the ink contour at crossings. The hips rise a little on each pass and stay centered. Hair tips follow the head. The dragon tail follows the hips independently and its curled tip traces a low arc on screen left. The gold-trimmed skirt stays low. One open book floats beside her shoulder with a small delayed bob. The face remains blank.
```

背向如果自动转身，单独覆盖 `walkingUp.video.look`，仅描述镜头能看到的部件。书在画面左侧，露出书页。龙尾留在画面右侧，尾尖沿低弧摆动。不要把正面的五官、领结、封面星纹也带进背面描述。下面是可直接使用的外形段。

```text
Seen from behind, two small white horns rise above the mage's white hair. Three pointed locks of hair hang straight down from the head, ending in a complete dark outline just above the waist. Below them a single thick white dragon tail starts at the lower back over the white and gold skirt, sweeps out to screen right and curls upward into a pointed tip. The tail has its own bold dark outline, separate from the hair above. Two short peach heels under the scalloped hem. An open book with ivory pages floats in a clear gap to screen left.
```

提示词只提供方向。模型会多走几步，也可能交换道具或长出眼睛。逐格从真实视频挑出一轮，按最终尺寸播放后再决定是否重跑。

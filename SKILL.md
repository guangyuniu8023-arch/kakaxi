---
name: split-motion-poster
description: 一张照片做成3:4上下分栏的电影海报，上半保留原图，下半做水平拖影冷灰雾气效果
---


严格 50/50 分界、上半与裁切后的 top.png 逐像素一致、下半只做水平方向模糊——这三点是这个工具的全部执念。

![示例海报](examples/demo-poster.jpg)

> 上面这张是完整跑一遍的结果（输入为 [NASA 宇航员 Eileen Collins 的公共领域照片](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.astronaut)，见 [demo-source.jpg](examples/demo-source.jpg)；下半使用脚本的离线拖影）。

---

## 目录

- [玩法介绍](#玩法介绍)
- [输入要求](#输入要求)
- [输出规格](#输出规格)
- [依赖与配置](#依赖与配置)
- [使用方法](#使用方法)
- [参数说明](#参数说明)
- [调参速查](#调参速查)
- [工作原理](#工作原理)
- [已知限制](#已知限制)
- [在 WorkBuddy 里作为 Skill 使用](#在-workbuddy-里作为-skill-使用)
- [English](#english)
- [License](#license)

---

## 玩法介绍

合成在本地完成。下半的拖影可由脚本生成，也可使用图生图模型。

**可选图生图**：把主体揉进水平运动模糊里。这件事提示词能表达，但每次跑的结果都不稳定。

**代码的活儿（`compose.py`）**：

| 代码保证的事 | 为什么不能交给模型 |
|---|---|
| 分界线精确落在 y=1024，像素级平直 | 模型永远画不出一条数学意义上的水平线 |
| 上半原图一个像素不改 | 任何重绘都会改动五官、衣纹、光线 |
| 下半脸部与上半位置/大小一一对应 | 模型会改景别、改构图 |
| 冷灰高级灰调色、暗部不死黑、亮部不过曝 | 需要可复现的数值曲线，不是"感觉" |
| 边缘雾吃掉背景残留的家具、窗框、第二个头 | 模型经常留下半个椅背 |
| 白色细衬线、宽字距、标题位置可调 | 模型生文字必乱码 |
| 胶片颗粒、水平光带、柔光、暗角 | 逐项可控、有种子可复现 |

离线模式的下半层也使用同一张输入，不调用模型。

所以它比"写一段很长的提示词"更稳定：**同一张输入 + 同一个种子 = 同一张海报**，只有模糊层是模型每次重新演绎的。

两种典型用法：

1. **人像海报**——博主头像、写真、活动物料，做成上下分栏的情绪海报。
2. **场景/静物**——把一张照片的"静"与"动"并置，上半写实、下半抽象，很适合作封面。

---

## 输入要求

一张图就够，但取景决定了成败。脚本取的是**上方 3:2**，所以：

| 项目 | 推荐 | 会出问题 |
|---|---|---|
| 主体 | 单人/单主体，面部或轮廓清晰 | 多人抢镜、主体被裁掉一半 |
| 取景 | **头肩完整入画**，头顶留一点空间，下方切在胸口/腰部 | 脸部特写（3:2 会从眼睛处切断），全身远景（脸太小，拖影后认不出） |
| 比例 | 竖图 3:4 ~ 2:3，或横图 3:2 | 极端长图（如 9:16 手机截图）会裁掉大量内容 |
| 分辨率 | 长边 ≥ 1500px | 低于 800px 放大后发糊 |
| 背景 | 相对干净、纯色墙、虚化环境 | 背景有文字、招牌、logo（上半会原样保留并放大） |
| 光线 | 有明确方向光更好（下半的暖色轮廓光有依据） | 完全平光、正面闪光 |
| 画面文字 | 无 | 有文字会被上半原封不动保留，且下半可能出现"半截字"的拖影 |

`make_top.py` 会打印 `crop_box`，先看一眼：若下沿切到脸，可增大 `--y0`，将取景窗口下移。头顶已经被切掉时，应上移窗口或更换原图。

---

## 输出规格

- 画布 **1536 × 2048**，严格 3:4。
- 分界线在 **y = 1024**，上下各 50%，平直、无渐变、无重叠、无错位。
- 上半：原图上方 3:2 板块放大到 1536×1024，仅做放大补偿锐化（`UnsharpMask` radius 2.2 / 50% / threshold 3），**不重绘、不调色**。
- 下半：本地水平拖影或图生图结果，经过右下角修补（仅图生图，可跳过）→ 位移对齐 → 冷灰雾融合 → 调色 → 柔光/暗角/颗粒/水平光带 → 排版。
- 排版：居中大标题 + 细短横线、左下 2–3 行说明 + 细短横线、右下 2–3 词副标，白色细衬线、宽字距。
- 附带输出 `poster_seam.png`：分界处 100% 放大的对比条，专门用来看上下有没有错位。

---

## 依赖与配置

```bash
Python >= 3.8
pip install -r requirements.txt
```

`requirements.txt` 只有三个包：

```
Pillow>=9.2     # 图像读写、缩放、字体绘制
numpy>=1.21     # 调色、雾、光带的矩阵运算
scipy>=1.7      # gaussian_filter，雾化与颗粒的基础
```

**字体**：排版用衬线体。脚本会自动按顺序探测

| 平台 | 探测路径 |
|---|---|
| Windows | `C:\Windows\Fonts\times.ttf` → `georgia.ttf` |
| macOS | `/System/Library/Fonts/Supplemental/Times New Roman.ttf` |
| Linux | DejaVu Serif → Noto Serif |

找不到会直接报错退出，这时用 `--font /path/to/serif.ttf` 指定。中文标题请指定含中文字形的字体。想要"高级感"更强，推荐 Bodoni 72、Didot、Playfair Display 这类高对比衬线，字距在代码里已经放宽（每字符 +14px）。

**图生图模型**：不绑定任何一家。脚本只吃图片，所以任何能"保持人物一致 + 只做水平模糊"的模型都行——SDXL/SD3 的 ControlNet + 方向性运动模糊、Flux 类编辑模型、商业 API 都可以。提示词模板在 [`references/prompt.md`](references/prompt.md)。

---

## 使用方法

### 1. 裁出上半板块

```bash
python scripts/make_top.py --image photo.jpg --out poster
```

产出 `poster/top.png`（1536×1024）。这张同时是下一步图生图的输入图。

```
{
  "source_size": [1080, 1441],
  "crop_box": [0, 0, 1080, 720],
  "panel_size": [1536, 1024]
}
```

`crop_box` 是实际取景范围，先确认它没切到脸。

### 2. 选择拖影来源

**本地生成（默认）**：直接执行下一步，省略 `--bottom`。脚本沿水平方向叠加长、短两种拖影，无需账号或模型。

**使用图生图**：

把 `poster/top.png` 送进你的图生图模型，尺寸 1536×1024，高质量。提示词用 [`references/prompt.md`](references/prompt.md) 的主模板，把 `{…}` 换成这个人的具体描述（脸、发型、配饰、服装），并保留这几句不要改：

- `same position, same size, same crop, chest-up. Do not zoom in or out.`
- `Horizontal blur only - no vertical blur, no radial blur`
- `Do not add any text, letters, typography, logo or watermark.`

结果存成 `poster/bottom.png`。

### 3. 合成

```bash
python scripts/compose.py \
  --top poster/top.png \
  --out poster/poster.png \
  --title "STILL WATERS" \
  --caption "A STUDY|IN SLOW|LIGHT" \
  --side "THE LONG|EXPOSURE"
```

如需使用第 2 步生成的模型图，追加 `--bottom poster/bottom.png`。两种模式均产出 `poster/poster.png` 和 `poster/poster_seam.png`。

### 4. 校验（别跳过）

看 `poster_seam.png`，逐项确认：

1. 分界是否正中、平直，上下没有错位重叠。
2. 下半的头/肩是否与上半大致衔接（偏了就用 `--dx / --dy` 微调）。
3. 下半背景是否还有可辨识的家具、窗框、第二个人。
4. 标题有没有压到眼睛、鼻子、嘴（压到胸口、项链、衣服是允许且好看的）。
5. 没有中文乱码、水印、畸形肢体。

---

## 参数说明

### `scripts/make_top.py`

| 参数 | 默认 | 说明 |
|---|---|---|
| `--image` | 必填 | 原图路径 |
| `--out` | `.` | 输出目录 |
| `--y0` | `0` | 裁切窗口纵向起点（px），用来逃避切脸 |
| `--bias` | `0.5` | 宽图横向裁切重心，0=最左 1=最右 |

宽图（比 3:2 更宽）保留全高、横向取 3:2；竖图和方图保留全宽、从顶部取 3:2。

### `scripts/compose.py`

| 参数 | 默认 | 说明 |
|---|---|---|
| `--top` | 必填 | 上半板块，也是离线拖影的输入 |
| `--bottom` | 可选 | 1536×1024 的图生图结果，省略时从上半板块生成水平拖影 |
| `--out` | `poster.png` | 输出路径 |
| `--dx` / `--dy` | `0` | 下半层位移（负 dx=左移，正 dy=下移） |
| `--title` | `ALMOST STILL` | 居中大标题 |
| `--caption` | `IN THE HUSH\|OF MOVING\|LIGHT` | 左下 2–3 行，`\|` 分行 |
| `--side` | `A QUIETER\|SUN` | 右下 2–3 词，`\|` 分行 |
| `--title-size` | `64` | 起始字号，超宽会自动缩小 |
| `--title-y` | `730` | 标题**相对下半层顶部**的绝对偏移（不是增量！） |
| `--cap-y` | `744` | 左右小字的纵向位置 |
| `--margin` | `128` | 左右边距 |
| `--font` | 自动 | 衬线字体路径 |
| `--no-clean` | 关 | 跳过右下角水印修补 |
| `--seed` | `21` | 雾与颗粒的随机种子 |

---

## 调参速查

| 现象 | 调整 |
|---|---|
| 下半人物偏右 100px | `--dx -100` |
| 下半人物偏低 | `--dy -60` |
| 标题压到下巴/嘴 | `--title-y` 加 40~80 |
| 标题太长顶到两侧小字 | 会自动缩字号；也可 `--title-size 56` |
| 左右小字贴边太紧 | `--margin 150` |
| 背景残留家具/窗框 | 重生成更干净的底图；现有的边缘雾已能吃掉大部分 |
| 下半明显变大或变小 | **重生成**，别用缩放硬补；在提示词里强化 `same size, same crop, chest-up, do not zoom out` |
| 几乎没有拖影 | 重生成，把提示词里的 `EXTREME` 换成 `violent, very long horizontal smear` |
| 出现竖模糊/放射模糊 | 重生成，加 `only horizontal, no vertical, no zoom blur` |

**关于 `--dx / --dy`**：这里没有自动配准，是刻意的。模糊破坏了互相关需要的高频对应，低频特征又会随缩放单调漂移——我试过梯度特征和低频特征两套自动对齐，在拖影图上都不可靠。看 `poster_seam.png` 手动推一次，通常就对齐了，比任何自动算法快。

---

## 工作原理

```
photo.jpg
   │
   ├─ make_top.py ──► top.png (1536×1024)  ── 原图裁切，上半部分
   │                        │
   │                        └─► [img2img] ──► bottom.png  拖影层
   │
   └─ compose.py ──► poster.png (1536×2048)
         1. 清右下角模型水印（镜像补块 + 羽化；图像干净时使用 --no-clean）
         2. 位移对齐 + 两侧镜像补边
         3. 冷灰雾按椭圆权重融合边缘，顺带吃掉残留道具
         4. 去饱和 → 冷调 → S 曲线 → 抬黑位；暖色轮廓光的色相单独保回来
         5. 柔光 → 暗角 → 胶片颗粒 → 四条水平光带
         6. Times 系细衬线排版（宽字距、自动缩字号）
         7. 上半 + 下半拼接，输出 poster.png 与 poster_seam.png
```

第 4 步有个细节值得说：整体去饱和会把暖橙轮廓光一起打死，所以先把 `R−B` 的暖色分量和亮度算出来，调色完成后按权重加回去——冷调不变，但轮廓那道金光留住了。

---

## 已知限制

- **水印修补是定点的**。`compose.py` 在右下角（约 `1260,890`–`1536,1024`）镜像补一块来盖模型 logo。底图干净或模型不在那儿打水印，就加 `--no-clean`；打在别处则要自己挪补丁或裁掉。
- **分界线是真实的不连续，这是设计**。上下两半是同一取景，所以原图头顶有留白时，下半也从头顶上方开始——分界正下方会出现一段雾带。这是参考版式的本来面貌，不是错位，别用 `--dy` 去"修"。
- **上半不做调色**。原图偏暖、下半偏冷，就得到冷暖分栏。这是有意的，没有给上半调色的开关。
- **不支持多人**。下半的拖影会把第二个人物糊成一团。

---

## 在 WorkBuddy 里作为 Skill 使用

`SKILL.md` 是这个工具的 agent 入口（WorkBuddy skill 格式），装了之后直接说"把这张图做成上下分栏海报"就会走完整流程。

```bash
# 在下载的仓库根目录执行
mkdir -p ~/.workbuddy/skills/split-motion-poster
cp -R SKILL.md LICENSE requirements.txt scripts references examples ~/.workbuddy/skills/split-motion-poster/
```

在别的环境里，两个脚本是自包含的，`SKILL.md` 可以忽略。

---

## English

**Turn one photo into a 3:4 split-panel cinematic poster.** The top half is your original frame, untouched. The bottom half is the same subject dissolved into horizontal motion blur and cold gray fog, with serif typography on top.

The split is pixel-exact at 50%, the top half is never regenerated, and the blur is strictly horizontal. The optional image model can supply the blur layer — everything numerical (grading, fog, grain, light bands, type layout, watermark patch) is deterministic Python.

```bash
pip install -r requirements.txt

python scripts/make_top.py --image photo.jpg --out poster      # 1. crop the top panel
# 2. optionally run poster/top.png through an img2img model at 1536x1024
#    prompt template: references/prompt.md
python scripts/compose.py --top poster/top.png \
  --out poster/poster.png  # 3. add --bottom poster/bottom.png for the model version
```

Best results with head-and-shoulders framing, a quiet background, and at least 1500px on the long edge. Full docs above (in Chinese), including parameter tables and the calibration cheat sheet.

---

## License

[MIT](LICENSE) — 随便用、随便改、随便商用、随便分发，保留版权声明即可。

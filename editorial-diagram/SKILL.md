---
name: editorial-diagram
description: >-
  Draws explanatory technical diagrams (flow, mechanism, data-structure, timeline, layered system overview) as SVG + @2x PNG in a warm editorial style: white canvas, warm beige panels, one accent (orange by default), soft group tints, sans-serif labels, rounded cards, concrete example rows instead of abstract boxes — the look of Anthropic's engineering-article figures such as "Building always-on agents" (2026-11). Can also turn a finished figure into a seamlessly looping animated GIF / MP4 where packets carry data along the connectors, rows appear and states flip.
  Use when the user wants a diagram, 配图, 动图 or 动态流程图 in this style: says 暖调 / 编辑风 / always-on 那种图 / Anthropic 那种配图 / editorial diagram / animated diagram / 让这张图动起来 / 和之前那组图一个风格, or asks to redraw an existing figure to match it. For dark-theme or multi-colour category diagrams, deployment topologies and full call graphs use baoyu-diagram or draw.io instead; for painted or AI-generated illustrations use an image-generation skill.
metadata:
  author: xkcoding
  version: "0.1.0"
---

# editorial-diagram — 暖调编辑风示意图

产物是一个 SVG 加一张 @2x PNG；需要时再加一张无缝循环的 GIF（可选 MP4）。风格取自 Anthropic《Building always-on agents》（2026-11）里的 8 张配图。`examples/timers.svg` 是照着其中一张复刻的，可以用来对照原图；`examples/osmosis-sync.svg` 是同一风格的中文图。

## 这个风格靠什么成立

这六条决定了图像不像，改图时先对照它们。

1. **只有一个强调色，分组靠淡底色或色阶。** 强调色默认是橙色 `#d55e00`，只用在三处：这张图讲的那个东西、正在讲的那条流程、需要读者注意的状态。一张图里通常只有 1 个橙色节点，最多 2 个。焦点按这张图在上下文里要讲什么来定。没有主角的图（几层、几个域并列的总览）不放橙色节点，橙色改给分组或层的标题当路标，整张图不能只剩黑白米。2–3 个并列的分组各用一个低饱和底色，有先后的分组用米色色阶；强调色的色相可以随投放地换。判断方法见「色板 → 按上下文选色」。色池之外没有颜色：想再区分更多类别时，改用面板、虚线或灰度。
2. **层级靠表面区分，不靠颜色。**
   - 白底黑框：参与者或组件（Run、Worker）
   - 白底橙框、橙色名字：焦点组件
   - 浅橙底橙框，外面套一圈淡橙色光晕：动画里"当前这一步"的组件
   - 米色面板、无边框：存储、容器、上下文。标题和类型名写在同一行，标题橙色粗体，类型名灰色，比如「Event inbox  Database table」
   - 淡底色面板或卡片（鼠尾草、雾蓝、陶土粉）：2–3 个并列的分组，比如泳道、业务域；米色色阶：有先后的分组，比如从接入层到数据层
   - 面板里的白色行卡、浅灰描边：一条条记录
   - 浅灰框、灰字：没走到的分支，或不选的选项
   - 虚线：可选、异步、延后、被丢弃的东西。灰色虚线表示被丢弃，橙色虚线表示等待用户确认或唤醒
3. **用真实样例，不画空框。** 存储里放 2–4 行具体数据，比如时间、内容、状态。状态列右对齐：进行中的用橙色粗体，已完成的用灰色。「去重」「批处理」这类机制，读者看例子就能懂，不用再写说明。
4. **每个节点写两行。** 第一行是名字，粗体，英文不超过 3 个词、中文不超过 6 个字；第二行是角色，灰色常规体，说明它是什么，比如「Background service」「数据库表」。英文只首词大写，不全大写，结尾不加句号。
5. **连线讲故事。** 步骤标签写成「编号 + 动词短语」，比如「1. Write the event」，粗体，颜色跟线一致。标签放在线旁边，太长就折成两行，不要缩小字号。主线用橙色，交接和返回用黑色。线走直角折线，拐角做 10px 圆角（用 `scripts/route.py` 按途经点生成，不手写）。
6. **克制。** 图上不写标题，标题交给正文的图注；不加网格、阴影、渐变。只有在「需要自己搭 / 平台内置」这类二分时才画一行图例。图标只用两种：橙色线性小图标（时钟之类），以及实心黑色人形，表示用户。

## 适合画什么

2026-12 用同一套样式画了 7 个业务场景来找边界，结论如下（「适合」指画出来读者一眼能看懂，不是画不画得出来）：

| 场景 | 判断 | 依据 |
|---|---|---|
| 一条流程加一两张带样例行的表（订单超时取消、支付回调幂等、检索问答链路） | 适合 | 一个焦点、4–6 步，样例行把机制讲清楚 |
| 随时间变化的量（流量曲线、上下文用量） | 适合 | 两三条线可以靠实线、虚线、橙色区分；再多就需要第二种颜色 |
| 时序图（5 条生命线、十几条消息） | 适合 | 生命线用 `guide` 虚线，阶段用米色面板分段 |
| 分层架构全景（四层、按业务域分组、二十几个服务） | 适合 | 只画分层、分组和一个焦点域，不画调用线；调用关系交给链路图分别讲 |
| 泳道系统概览（约 10 个节点、9 条线） | 上限附近 | 还能读，但要靠绕线避让；再多就拆成几张 |
| 全量服务调用拓扑 | 不适合 | 连线只能挤在节点之间的走廊里，分不清主线；去处：拆成链路图，或用 draw.io |
| 部署与网络拓扑（可用区、子网、安全组） | 不适合 | 分区靠第二种颜色或图标区分，这个风格只能写成文字；去处：baoyu-diagram、draw.io |
| 字段很多的 ER 图 / 类图、参与方很多的时序图 | 不适合 | 表格只放几行样例；去处：Mermaid |

一张清单式的大图，通常可以拆成「一张总览 + 每条链路一张」，原文就是这么做的。

## 目录里有什么

| 文件 | 何时加载 |
|---|---|
| `scripts/preflight.sh` | 第一次画图前跑一次，见「第一次画图前」 |
| `assets/template.svg` | 每张图都从这里起手，`<style>` 和 `<defs>` 原样保留 |
| [references/components.md](references/components.md) | 写某个组件（表格面板、票据卡片、泳道、时序图、分层全景、扇出与汇总、连线、图表、图例）前查它的尺寸和写法 |
| `scripts/route.py` | 画折线时：按途经点生成带圆角的 path，见 components.md「连线」 |
| `scripts/palette.py` | 交付前校验配色；一组图记录配色；换强调色。见「色板 → 配色工具」 |
| `examples/timers.svg` | 对照原图校准：改样式表之前，先确认改完后这张图还和原图一致 |
| `examples/osmosis-sync.svg`、`examples/overview.svg` | 中文图起手：流程加表格面板；泳道系统总览 |
| `examples/layered-overview.svg`、`examples/palette.json` | 没有焦点的图起手：分层全景，三个业务域用底色，层名用强调色；`palette.json` 是它的配色记录，格式照它写 |
| `scripts/animate.py` | 做动图时：校验时间线、出关键帧拼图、合成 GIF / MP4，见「动图」 |
| [references/animation.md](references/animation.md) | 写动图的时间线前：字段、每个动作的参数、警告的含义、命令 |
| `examples/*.anim.json` | 两张中文示例的时间线：osmosis-sync 讲数据怎么流动（入队、扫读、合并、计数），overview 照原文动图的编排；时长都由 `retime` 分配 |

## 色板

样式表 `assets/template.svg` 是唯一定义颜色的地方，数值是从原图像素取的。

| 用途 | 色值 |
|---|---|
| 画布 | `#ffffff` |
| 面板（米色） | `#f1efe8` |
| 强调色（橙） | `#d55e00` |
| 墨色：黑框、正文、黑色箭头 | `#1f1f1e` |
| 行卡描边、弱化框 | `#dddbd2` |
| 弱化行底色 | `#faf9f5` |
| 行内分隔线 | `#e9e7df` |
| 次要文字：角色、类型名 | `#666664` |
| 表头 | `#55554f` |
| 淡化文字、灰色虚线 | `#9c9a92` |
| 光晕（橙色淡化） | `#f3cfb3` |
| 人形高亮（动图里轮到用户） | `#b85205` |
| 激活节点底色、面积图填充 | `#fdf1e8` / `#fcefe5` |

中性色和橙色一族取自原图像素；下面的分组底色、色阶和另两族强调色是 2026-12 用户在对比页里选定的（同一张泳道图、同一张分层图按七种方案渲染后挑选）。文中说「橙色」都指强调色，整组图换了强调色就跟着换。

**分组底色**：给 2–3 个并列的分组用。只上底色，描边和文字仍是墨色。

| 名字 | 底色 | 卡片描边 | 同色系标题 | class |
|---|---|---|---|---|
| 鼠尾草 | `#e6ebdf` | `#cfd8c4` | `#55664a` | `panel-sage` / `card-sage` / `head-sage` |
| 雾蓝 | `#e3e9ef` | `#c9d4df` | `#4d6275` | `panel-mist` / `card-mist` / `head-mist` |
| 陶土粉 | `#f1e5e1` | `#e2cdc6` | `#8a5546` | `panel-clay` / `card-clay` / `head-clay` |

`panel-*` 用在泳道、层这类面板上，`card-*` 用在面板里的分组卡片上（比如分层全景里的业务域），`head-*` 是标题的字色。

**色阶**：给有先后或高低的分组用，由浅到深：`tier-1` `#f6f4ef`、`tier-2` `#f1efe8`（就是米色面板）、`tier-3` `#ebe8de`、`tier-4` `#e5e1d4`。

**标题用强调色**：`head-accent`，和 `lane-head` 写在一起：`class="lane-head head-accent"`。

**三族强调色**：一组图只用一族，换色时 5 个值一起换（`palette.py accent`）。

| 名字 | 强调 | 光晕 | 激活底色 | 面积填充 | 人形高亮 |
|---|---|---|---|---|---|
| 橙（默认） | `#d55e00` | `#f3cfb3` | `#fdf1e8` | `#fcefe5` | `#b85205` |
| 石板蓝 | `#2f5d8a` | `#c7d6e6` | `#edf2f8` | `#ecf1f7` | `#244a70` |
| 橄榄 | `#6b7a2e` | `#d9dfc0` | `#f3f5ea` | `#f2f4e8` | `#56621f` |

### 按上下文选色

色池是固定的，不在色池里的颜色不用；用哪些手段、给哪个分组配哪个色，按下面的顺序判断：

| 先看 | 情况 | 做法 |
|---|---|---|
| 有没有焦点 | 有（焦点节点、用强调色画的主线、等人确认的分组、进行中的状态，有一样就算） | 强调色给焦点和主线。标题用墨色；分组上了底色时，也可以用同色系标题 `head-*`，但不能用 `head-accent` |
| | 没有 | 节点和连线都保持中性，分组或层的标题用 `lane-head head-accent`。整张图不能只剩黑白米 |
| 分组 | 2–3 个并列、彼此平等（泳道、业务域） | 每组一个底色。上了底色的面板或卡片写 `data-group="<分组名>"` |
| | 超过 3 个并列 | 都不上底色 |
| | 有先后或高低（接入层到数据层、阶段 1 到 3） | 色阶，由浅到深。同一张图里不和 `panel-*` 混用；色阶面板里放 `card-*` 可以 |
| | 没有分组 | 只用米色面板 |
| 投放地 | 有自己的主色，或用户要求换色 | 整组图换成色池里最接近的强调色；都不接近就保持橙色，并告诉用户 |
| | 要打印、放进 PDF、灰度阅读 | 分组用色阶，不用底色 |
| 一组图 | 同目录已经有 `palette.json` | 先读它：强调色、每个分组的底色都照记录用 |

石板蓝的光晕在雾蓝底色上很淡：石板蓝的焦点正好落在雾蓝分组里时，焦点只剩描边能认出来（2026-12 实测；橙色焦点落在陶土粉里没有这个问题）。`check` 会就这种情况给出警告，可以给那个分组换个底色。

### 配色工具

```bash
P="${CLAUDE_SKILL_DIR}/scripts/palette.py"
python3 "$P" check  <name>.svg [--series diagram/palette.json]   # 交付前跑；只读，问题一次报全
python3 "$P" record <name>.svg                                   # 一组图每交付一张就记一次，写到图同目录的 palette.json
python3 "$P" accent <name>.svg slate                             # 整套换强调色（默认原地改写，-o 另存）
python3 "$P" list                                                # 色池
```

- `check` 报错就改图重跑，直到通过；警告可以接受，也可以照提示改。一组图的第一张还没有 `palette.json`，`check --series` 只给一条警告，通过后 `record` 生成它。
- 图里用到的 class 都要在这张图自己的 `<style>` 里有规则：给旧图加底色、色阶这些新 class 之前，先把它的 `<style>` 换成模板现在的样式表，否则面板会渲染成黑块（`check` 会报）。
- `record` 冲突时拒绝写入，说明这张图和前面几张的配色不一致：改图，不改记录。记录里最多 3 个分组有底色，后来出现的分组在这组图里都不上底色。
- 强调色最好在画第一张之前定下来。已经画了几张再换：对每一张跑 `accent`，再把 `palette.json` 里的 `"accent"` 改成新名字，然后每张重跑 `check --series`。

## 字号与尺寸

坐标统一按 1x 写，PNG 按 2x 导出。

- 节点名字 13px/700，角色 11px；面板标题 13px/700 橙色，类型名 11px 灰色
- 表头 11px/700，单元格 11px；步骤标签 10.5px/700；注释 10px；面板里的大数字（如时间）16px/700 橙色
- 普通节点约 110–180 × 58，圆角 10；面板圆角 12；行卡高 34–40，圆角 7
- 节点描边 2，行卡 1.5，橙色主线 2.5，黑色线 2
- 节点之间留 40–60px，用来放步骤标签；画布四周留白至少 24px
- 估算宽度时：中文每字 1.0em；英文小写和数字约 0.55em、大写约 0.7em（Inter，2026-12 实测）；另外两边各留 16px 内边距

## 第一次画图前（检查一次）

PNG 由 `rsvg-convert`（librsvg）渲染；原图的英文字体是 Inter；动图还要 `ffmpeg` 合成。都由用户决定装不装，**不要自己动手装**。

```bash
sh "${CLAUDE_SKILL_DIR}/scripts/preflight.sh"
```

输出三行：`renderer=`、`font=`、`ffmpeg=`。

- `renderer=missing`：用 AskUserQuestion 问一次，给出安装命令，用户选了才执行。
  - macOS：`brew install librsvg`
  - Debian / Ubuntu：`sudo apt install librsvg2-bin`
  - 用户不装，就只能交付 SVG，流程第 4 步的看图检查也做不了，要如实告诉用户。
- `font=installed` 或 `font=skipped`：直接开始画，不提字体的事。
- `font=missing`：用 AskUserQuestion 问一次，附一句「影响：英文会用 Helvetica Neue，和原图字形略有差别；中文不受影响」。给三个选项：
  1. **用 Homebrew 装**：`brew install --cask font-inter`（macOS，Inter 4.x，SIL OFL 开源授权，装到 `~/Library/Fonts`）。用户选了才执行。
  2. **自己装**：给出官网 https://rsms.me/inter/ ，用户装好后告诉你，你再检查一遍。Linux 用发行版的包管理器装 Inter，或者从官网下载。
  3. **不装，用 Helvetica Neue**：执行 `mkdir -p ~/.config/editorial-diagram && touch ~/.config/editorial-diagram/skip-inter`，以后就不再问了。告诉用户：想重新被问到，删掉这个文件就行。
- 装完 Inter 后：有 `fc-cache` 就先跑 `fc-cache -f`，再跑一遍检查脚本。还是 `font=missing`，说明渲染器看不到这个字体：如实告诉用户，用回退字体继续画，不要反复重装。
- `ffmpeg=missing`：只影响动图的最后一步（合成 GIF / MP4）。静态图、时间线检查、关键帧预览都不需要它，照常做。要出动图时用 AskUserQuestion 问一次，用户选了才执行：
  - macOS：`brew install ffmpeg`
  - Debian / Ubuntu：`sudo apt install ffmpeg`
  - 用户不装，就交付静态图和关键帧拼图，说明动图没有合成。

## 先定形态：静态图还是动图

用户已经说明形态（「动图」「静态图」「和之前那组一样」）就照做，不问。没说明时，动笔前用 AskUserQuestion 问一次：

- 一张图：两个选项——「静态图」与「动图（同时交付静态图）」。推荐的放第一个，标「推荐」，描述里写一句从上下文得出的理由。
- 一次要配几张图：一个多选问题，逐张列出「图名 · 推荐形态 · 理由」，让用户勾选哪几张做成动图。AskUserQuestion 一个问题最多 4 个选项：图多于 4 张时，把建议保持静态的几张连同理由写进问题正文，选项只放动图候选。
- 检查脚本报 `ffmpeg=missing` 时，动图选项里写明要先装 ffmpeg。

推荐时可以用的事实：

- 原文 8 张配图里做成动图的 4 张，讲的都是随时间推进的过程（一次运行的时间线、上下文随时间增长、五个组件怎么配合、托管方案的流程）；保持静态的 4 张讲的是单个组件的结构（记忆、定时器、收件箱、发件箱）。
- 代价：同一张图，静态 @2x PNG 约 104KB，GIF 约 0.4–1.3MB（2026-12 实测本 skill 的示例，时长按注意力分配后一轮 15–40 秒）；动图还要多写时间线、看关键帧、合成。
- 去向：GIF 放进 PDF 或打印只显示第一帧；博客、公众号、GitHub README、Obsidian 里会动。

## 流程

1. **先想清楚这张图只讲哪一件事：** 焦点是谁，主线是哪几步。焦点不止一个就拆成几张图。原文 8 张图，每张只讲一个组件。
2. 复制 `assets/template.svg`，`<style>` 和 `<defs>` 原样保留，清掉演示内容。组件的写法查 [references/components.md](references/components.md)；折线用 `scripts/route.py` 生成。版式相近的可以从 `examples/` 里拿一张起手。
3. 上色只用样式表里的 class，不要在元素上直接写 `fill` / `stroke` 颜色。唯一的例外是图标上的小实心三角。用哪些颜色按「色板 → 按上下文选色」判断；同一组图先读同目录的 `palette.json`。想用色池之外的颜色时，先回去看原则 1。
4. 按下面的方法渲染 PNG，然后**用 Read 打开 PNG 看一遍**：文字有没有出框或压到线，标签和箭头有没有打架，橙色是不是只落在焦点上（没有焦点时只落在标题上）。有问题就改 SVG 重新渲染，直到干净为止。不看图就交付，十有八九会有文字压线。
5. 跑 `palette.py check`（同一组图加 `--series`），通过后交付 `<name>.svg` 和 `<name>@2x.png`，默认保存在输入文件同目录下的 `diagram/`；同一组图每交付一张就 `palette.py record` 一次。要放进 Obsidian 笔记、走 CDN 的话，交给 md-image-rehost，带 `--lossless`。

## 渲染

```bash
rsvg-convert -z 2 <name>.svg -o <name>@2x.png
```

没装 Inter 时，英文按模板里的字体列表落到 Helvetica Neue，中文落到冬青黑体或苹方。

## 动图

**先静后动。** 静态图按上面的流程画好、渲染、看过，再给要动的元素加 `id`（节点包成 `<g id="n-…">`，连线、行、状态文字、步骤标签各自带 id；只加 id 不改别的，静态渲染逐像素不变），然后在旁边写 `<name>.anim.json`。静态图的橙色焦点会和动图里移动的焦点抢眼：静态版的焦点选最能代表全图的那一个，动图开始时用 `initial` 把它换回普通样式（`examples/overview.anim.json` 就这样撤掉了收件箱的高亮），让移动的焦点成为画面里唯一的高亮。时间线的字段、每个动作的参数、警告的含义见 [references/animation.md](references/animation.md)。

**动作对应含义。** 先想每一拍在讲什么，再挑动作；挑不出对应的含义，这个动作就不该出现：

| 想表达 | 用 |
|---|---|
| 现在轮到这个组件、这个人 | `focus`（节点或人形都行） |
| 这条通路正在传输、往哪个方向 | `flow`（流动虚线） |
| 什么数据从哪到哪 | `packet`（带内容的药丸，或圆点） |
| 谁在逐条读这些记录 | `scan` |
| 还挂着、等人处理 | `wait`（常放 `ambient`） |
| 存储里多了 / 少了一条 | `appear` / `vanish` |
| 状态变了、产出在累积 | `flip` / `count` |
| 框随数据长高、东西挪位置、连接第一次建立 | `tween` / `move` / `draw` |

每一拍必须写一句 `note`。拍可以声明属于第几步，当前步骤的标签保持原样，其余变淡。

**看关键帧，再合成。** 模型看不了 GIF，靠关键帧拼图核对：

```bash
A="${CLAUDE_SKILL_DIR}/scripts/animate.py"
python3 "$A" retime  <name>.svg <name>.anim.json -o <name>.anim.json   # 按注意力分配每拍时长
python3 "$A" check   <name>.svg <name>.anim.json     # 校验、重叠与节奏警告、首尾是否接得上
python3 "$A" preview <name>.svg <name>.anim.json     # 每拍一帧的拼图，帧下印着 note
python3 "$A" render  <name>.svg <name>.anim.json     # 合成 <name>.gif；--mp4 另出视频
```

用 Read 打开拼图，逐拍对照 note：画面讲的是不是这一拍说的事、文字有没有出框、数据包有没有压住东西。`check` 报的警告带时刻，用 `preview --at <秒>` 出那一刻的单帧看。都干净了再 `render`。

**时长按观众的注意力分配，不照搬原文的节奏。** 原文动图（2026-12 实测：120 帧、每帧 5/100 秒、6 秒一循环）一拍 0.5–1.5 秒，用户看过按这个节奏做的动图，反馈偏快：不少变化在视线移过去之前就结束了。观众每移一次视线约 0.3 秒、认出变化约 0.2 秒，一闪而过的字按每秒 4 个读，同时运动的东西跟不过 2 个。时间线先按想讲的顺序写个大概，再跑 `retime` 让脚本按这些规律分配每拍时长，`check` 会指出太快的动作和太短的拍。依据和规则见 [references/animation.md](references/animation.md) 的「时长怎么定」。

**交付。** 默认 GIF（无限循环），和 SVG、@2x PNG 放在一起；要视频就加 MP4。走 md-image-rehost 发到 CDN 时用 `--keep-gif` 保留动画（bucket 要把 `.gif` 排除在原图保护之外，否则样式会把 GIF 压成单帧）。

## 技术事实

- librsvg 支持 `<style>` 里的 class 选择器，也支持 `<tspan>` 上的 class；不支持 CSS `var()`。所以颜色直接写在样式表里，不用变量。（librsvg 2.61，2026-12 实测）
- baoyu-diagram 的 `main.ts` 底层同样是 librsvg（经 sharp）。2026-12 实测，三张示例用它和用 `rsvg-convert -z 2` 出图逐像素相同，所以不需要它。
- `fc-list` / `fc-match` 的结果不代表 `rsvg-convert` 实际用的字体。2026-12 在 macOS 上实测：没装 Inter 时，`fc-match Inter` 给出冬青黑体，`rsvg-convert` 实际用的是 Helvetica。所以检查脚本用实际渲染来判断。
- 箭头 marker 用 `markerUnits="userSpaceOnUse"`，这样箭头大小不随线宽变化。线的终点停在目标边框外 6–8px，箭头尖正好贴到边框。
- 文本居中用 `text-anchor="middle"`；同一行里「标题 + 类型名」用两个 `<tspan>`，类型名带 `dx="10"`。
- 样式表优先于元素上的表现属性：给 `class="halo"`（样式表里有 `opacity: .55`）的元素写 `opacity="0"` 无效。动画脚本因此一律在元素外套 `<g opacity>` 控制透明度。（librsvg 2.61，2026-12 实测）
- GIF 的帧时长是整数个 1/100 秒：20fps 每帧 5、25fps 每帧 4；30fps 会 3 和 4 交替，播放不匀。所以动图只收 20 / 25fps。（ffmpeg 8.0.1，2026-12 实测）

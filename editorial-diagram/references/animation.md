# 动图：时间线格式

写时间线、看 `check` 的报错和警告、调渲染参数时读这份。何时做动图、先静后动的顺序见 SKILL.md 的「动图」一节。

## 文件

- 静态图 `<name>.svg` 照常画好、渲染、看过之后，再在旁边写 `<name>.anim.json`。
- 动画要动的元素都要有 `id`：节点包成 `<g id="n-…">`（里面是 rect 和名字 text），连线、行、状态文字、步骤标签各自带 id。只加 id 不改别的，静态渲染逐像素不变。
- 静态图画的是哪个状态由你决定（通常是最能说明问题的那个）；动画的起点 = 静态图 + `initial` 覆盖，用 `initial` 把还没发生的事"撤回"。

## 顶层字段

| 字段 | 必填 | 含义 |
|---|---|---|
| `beats` | 是 | 拍的列表，按顺序首尾相接 |
| `fps` | 否 | 20（默认）或 25。GIF 的帧时长是整数个 1/100 秒，其它帧率播放会不匀 |
| `pace` | 否 | 所有时长（拍、动作的 `at` / `dur`、`hold`、`reset`）统一乘以它，默认 1。只用来表达整体偏好（比如用户就是想慢一点）；合不合适先看下面的「时长怎么定」 |
| `initial` | 否 | 起点相对静态图的改动：`{"<id>": {"show": false, "text": "…", "class": "…", "dx": 0, "dy": 0, "<数值属性>": 数值}}` |
| `steps` | 否 | 步骤 → 这一步的标签 id 列表：`{"1": ["lb-1"], "2": ["lb-2a", "lb-2b"]}` |
| `ambient` | 否 | 贯穿整个循环的瞬时动作（常见：`wait` 一个等人确认的虚线框） |
| `hold` | 否 | 最后一拍之后停在终态的秒数，默认 0.8 |
| `reset` | 否 | 从终态退回起点的秒数，默认 0.6；为 0 时首尾接不上，`check` 会报错 |

## 拍

```json
{"note": "osmosis 每小时提两个 PR，队列长出两行", "dur": 1.7, "step": 1, "actions": [ … ]}
```

- `note` 必填：一句话说清这一拍在讲什么。关键帧拼图把它印在帧下面，用来核对画面是否忠于图的含义。
- `dur`：秒，至少 0.05。先按想讲的顺序写个大概，再用 `retime` 按观众的注意力分配（见「时长怎么定」）。
- `step`：这一拍属于第几步（在 `steps` 里登记过的键）。当前步骤的标签保持原样，其余变淡到 0.35；不写则全部原样。
- `actions`：这一拍里的动作。每个动作的 `at` / `dur` 相对本拍开头，缺省是整拍；`at + dur` 不能超出本拍。

## 起点与循环

- 循环 = 所有拍 + `hold` + `reset`。`reset` 段把所有持久变化退回起点，所以最后一帧和第一帧相同；`check` 会比较两帧，不同就报出第一个不同的元素。
- `appear` 的目标如果没在 `initial` 里写 `show`，起点自动是隐藏的（appear 的意思就是之前不在）；`draw` 的目标起点自动是没画出来的。

## check 会拒绝的情况

所有问题一次报全，任何一条存在就不渲染：

- `fps` 不是 20 / 25；出现未知的顶层字段。
- 拍缺 `note`；`dur` 不是数字或小于 0.05；`step` 没有在 `steps` 里登记。
- 动作名不在语汇里；目标 id 不在 SVG 里；目标类型不对（`flow` / `draw` / `packet` 要 path，`flip` / `count` 要单行 text，`focus` 要含 rect）。
- 路径用了 A / S / T 命令（只支持 M L H V Q C Z，含相对写法）。
- `tween` 的属性不在可动列表里，或元素上没有这个数值属性；`count` 的 `from` / `to` 不是整数或 `to ≤ from`。
- 动作的 `at + dur` 超出本拍；`ambient` 里放了持久动作。
- `initial` 里有不认识的字段，或给非单行 text 设 `text`。

## 完整示例

一张最小的图：Run 把消息写进 Outbox，第二行出现，状态从「待发送」翻成「已发送」。

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 200">
  <style>
    text { font-family: 'Inter', 'Helvetica Neue', 'PingFang SC', sans-serif; fill: #1f1f1e; }
    .bg { fill: #ffffff; } .panel { fill: #f1efe8; }
    .node { fill: #ffffff; stroke: #1f1f1e; stroke-width: 2; }
    .row { fill: #ffffff; stroke: #dddbd2; stroke-width: 1.5; }
    .flow-accent { fill: none; stroke: #d55e00; stroke-width: 2.5; }
    .name { font-size: 13px; font-weight: 700; } .role { font-size: 11px; fill: #666664; }
    .cell { font-size: 11px; } .step { font-size: 10.5px; font-weight: 700; fill: #d55e00; }
    .status-on { font-size: 11px; font-weight: 700; fill: #d55e00; } .status-off { font-size: 11px; fill: #9c9a92; }
    .panel-title { font-size: 13px; font-weight: 700; fill: #d55e00; }
  </style>
  <defs><marker id="head-accent" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#d55e00"/></marker></defs>
  <rect class="bg" width="100%" height="100%"/>
  <g id="n-run"><rect class="node" x="24" y="60" width="130" height="58" rx="10"/>
    <text class="name" x="89" y="85" text-anchor="middle">Run</text><text class="role" x="89" y="103" text-anchor="middle">The agent loop</text></g>
  <path id="e-write" class="flow-accent" d="M160,89 H232" marker-end="url(#head-accent)"/>
  <text id="lb-1" class="step" x="196" y="78" text-anchor="middle">1. Write</text>
  <rect class="panel" x="240" y="30" width="256" height="140" rx="12"/>
  <text class="panel-title" x="260" y="58">Outbox</text>
  <rect class="row" x="256" y="72" width="224" height="34" rx="7"/>
  <text class="cell" x="272" y="94">09:00 日报</text><text class="status-off" x="464" y="94" text-anchor="end">已发送</text>
  <g id="row-2"><rect class="row" x="256" y="114" width="224" height="34" rx="7"/>
    <text class="cell" x="272" y="136">14:10 提醒</text><text id="st-2" class="status-off" x="464" y="136" text-anchor="end">已发送</text></g>
</svg>
```

```json
{
  "fps": 20,
  "initial": {"st-2": {"text": "待发送", "class": "status-on"}},
  "steps": {"1": ["lb-1"]},
  "beats": [
    {"note": "Run 开始处理", "dur": 0.8, "actions": [{"do": "focus", "id": "n-run"}]},
    {"note": "Run 把提醒写进 Outbox，多了一行", "dur": 1.2, "step": 1, "actions": [
      {"do": "flow", "id": "e-write"},
      {"do": "packet", "path": "e-write"},
      {"do": "appear", "id": "row-2", "from": "above", "at": 0.7, "dur": 0.4}
    ]},
    {"note": "发出后状态翻成已发送", "dur": 1.0, "actions": [
      {"do": "flip", "id": "st-2", "text": "已发送", "class": "status-off", "at": 0.3, "dur": 0.4}
    ]}
  ],
  "hold": 0.8,
  "reset": 0.6
}
```

## 动作

每个动作都对应图里的一种含义。先想这一拍在讲什么，再挑动作；挑不出对应的含义，就说明这个动作不该出现。

**瞬时动作**只在自己的时间窗里有效果，窗口一过就恢复成静态图的样子：

| 动作 | 含义 | 参数 | 效果 |
|---|---|---|---|
| `focus` | 现在轮到这个组件（或这个人） | `id`：节点组（g，含 rect 和名字 text）、rect，或人形组（含 `class="glyph"` 的元素） | 节点：浅橙底、橙框、外圈光晕，名字变橙；人形：人形变深橙（`glyph-active`），名字变橙，不加光晕。首尾各 0.25 秒淡入淡出 |
| `flow` | 这条通路正在传输，方向就是数据流向 | `id`：path | 实线变成流动的虚线（本来就是虚线的沿用自己的虚线）；首尾各 0.2 秒和实线交叉淡化 |
| `packet` | 什么数据从哪到哪 | `path`：path 的 id，或 `route`：内联的 d；`label`（可选）：药丸里的字 | 有 label 是橙框药丸，没有是圆点（光晕 + 一圈白边 + 实心橙点，照原文）；前 10% 淡入、后 15% 淡出 |
| `scan` | 谁在逐条读这些记录 | `ids`：行的 id 列表 | 窗口均分给每一行，依次浅橙高亮；没有 rect 的行按文字范围补一个高亮框 |
| `wait` | 还挂着，等人处理 | `id`：虚线框（或节点） | 虚线框的虚线持续流动；不是虚线的节点用光晕缓慢呼吸。常放进 `ambient` |

**持久动作**在窗口里从当前值过渡到目标值，之后一直保持，直到循环末尾的 `reset`：

| 动作 | 含义 | 参数 |
|---|---|---|
| `draw` | 一条连接第一次建立 | `id`：path。起点自动是没画出来的；画完箭头才出现 |
| `appear` | 存储里多了一条、出现了一样东西 | `id`；`from`：`fade`（默认）/ `above` / `below` / `left` / `right`（从哪边滑入 10px）。起点自动隐藏 |
| `vanish` | 一样东西被移走、丢弃 | `id`；`to`：同上 |
| `flip` | 状态或文字变了 | `id`：单行 text；`text` 和 / 或 `class`。新旧两份交叉淡化 |
| `count` | 产出在累积 | `id`：单行 text；`from`、`to`：整数；`format`：含 `{n}`，例如 `"新剪藏 {n} 篇"`；`class`（可选）。这个元素第一次被计数、`initial` 又没给文字时，开头自动显示 `from`（SVG 里写的是终值） |
| `tween` | 尺寸或位置随数据变化（框随行数长高） | `id`；`to`：`{"height": 102}`，可用 x、y、width、height、cx、cy、r、rx、x1、y1、x2、y2 |
| `move` | 一样东西从一处挪到另一处 | `id`；`dx`、`dy` |

示例（对应 `examples/osmosis-sync.svg` 里的 id）：

```json
{"do": "focus", "id": "n-src"}
```

```json
{"do": "flow", "id": "e-src"}
```

```json
{"do": "packet", "path": "e-pull"}
```

```json
{"do": "packet", "route": "M158,129 H190 Q200,129 200,139 V198 Q200,208 210,208 H222", "label": "PR #512"}
```

```json
{"do": "scan", "ids": ["row-511", "row-512", "row-513"]}
```

```json
{"do": "wait", "id": "ask-514"}
```

```json
{"do": "draw", "id": "e-pick"}
```

```json
{"do": "appear", "id": "row-512", "from": "above"}
```

```json
{"do": "vanish", "id": "row-510", "to": "below"}
```

```json
{"do": "flip", "id": "st-511", "text": "已合并", "class": "status-off"}
```

```json
{"do": "count", "id": "clip-count", "from": 0, "to": 3, "format": "新剪藏 {n} 篇"}
```

```json
{"do": "tween", "id": "grp-pending", "to": {"height": 102}}
```

```json
{"do": "move", "id": "row-514", "dx": 20, "dy": 0}
```

## 时长怎么定

动图不是越快越利落：观众要先把视线移过去，才看得到那里的变化。按原文的节奏（一拍 0.5–1.5 秒、数据包 0.35–0.7 秒）编排，2026-12 用户看过反馈偏快——不少变化在视线到达之前就结束了。所以时长由这一拍里**要看的事有多少、在哪里**来定，不是统一乘一个倍数。

依据（2026-12 查的文献，取保守值）：

| 事实 | 数据 | 用法 |
|---|---|---|
| 视线移到一个新位置 | 注意脱离约 0.1s，眼跳潜伏期约 0.14–0.24s | 每个新位置记 0.3s（`ATTN_SHIFT`），再加 0.2s 认出变化 |
| 中央加旁中央视野 | 约 2°，屏幕上约 60px（1x） | 离当前视线不到 60px、或在同一个组里的变化，不用移视线 |
| 中文阅读速度 | 年轻成人约 270–315 字/分钟 | 一闪而过的字（数据包上的）按每秒 4 个字或词读完；留在画面上的字循环里随时能读，不计 |
| 同时追踪运动物体 | 纯追踪约 4 个（慢速时可多，快速时只剩 1 个） | 边追踪边理解内容，同一时刻运动的数据包不超过 2 个 |
| 平稳追随的速度 | 超过约 30°/s 才需要补偿眼跳 | 本 skill 的数据包远低于这个速度，快慢问题不在速度，在时长 |

由此得到的规则（都在 `scripts/animate.py` 里，`check` 检查、`retime` 分配）：

- 每个动作的最低时长：数据包 0.8s 且速度不超过 400px/s；`focus` 0.8s；`appear` / `vanish` / `flip` / `tween` / `move` 0.4s；`count` 1.0s；`scan` 每行 0.4s；`draw` 0.5s 且不超过 500px/s。
- 一拍的长度：模拟一位观众按变化出现的先后一件件看——同一时刻、同一位置的几个变化算一件；数据包看清从哪到哪即可（至少 0.8s），看完视线停在它的终点；新变化出现时观众积压超过 0.3s，就把它往后推。最后一件处理完再留 0.6s 看清结果。
- 终态停留：至少 1.5s，节点多就按每个 0.2s，让观众把全图扫一遍。

**用法：** 先按想讲的顺序写时间线（时长写个大概），跑 `retime` 让脚本分配，再跑 `check` 和 `preview` 看。`retime` 只会变长：只推后观众来不及看的变化，原本够宽的间隔不动，跨几件事的强调（`focus` / `flow` / `wait`）跟着延长，数据包和状态变化只补到最低时长，不会被拖慢。

**一轮的总长**由要看的事有多少决定。2026-12 本 skill 的例子：overview（4 拍、19 件事）17s；agentic-rag 的问答时序图（14 条消息）39s。一轮超过半分钟，通常说明这张图讲的事太多，可以拆成两张（比如时序图拆成 search 和 fetch 两段）。

## 重叠与警告

`check`、`preview`、`render` 都会逐帧算一遍数据包的位置，用估算的文字框（中文 1.0em、大写 0.70em、其余 0.56em，粗体 ×1.04，2026-12 对 Inter 实测误差在 ±10% 内，偏大）和节点框判断相交。

- **压住步骤标签**：不报警告，自动让路——数据包经过时，`steps` 里登记的标签跟着数据包的淡入淡出降到 0.25，离开后恢复。没登记进 `steps` 的标签不会让路，会按下面的「压住文字」报出来。
- 药丸的中心只在「起点后半个药丸宽」到「终点前半个药丸宽」之间走，所以不会压住连线两端的节点；圆点走全程。

警告不阻止渲染，但每条都要看一眼，确认是有意为之还是该改：

| 代码 | 含义 | 常见改法 |
|---|---|---|
| `short_edge` | 连线比药丸短，放不下带内容的数据包 | 去掉 `label` 改成圆点；或者换一条更长的 `route` |
| `packet_over_text` | 数据包在某段时间压住了一段文字（非步骤标签） | 把标签登记进 `steps` 让它自动让路；换 `route` 绕开；或者挪一下文字 |
| `packet_over_node` | 数据包压住了一个节点或行卡 | 让 `route` 停在节点或表格的边缘，再用 `appear` 让新行出现；或者改成圆点 |
| `too_fast` | 某个动作短于它的最低时长，观众视线还没到它就结束了 | 跑 `retime`，或者把这个动作的 `dur` 改到提示的值 |
| `beat_too_short` | 这一拍要看的事比它的时长多 | 跑 `retime`；事情实在太多就拆成两拍 |
| `too_many_moving` | 同一时刻运动的数据包超过 2 个 | 错开它们的 `at` |
| `hold_too_short` | 终态停留不够把全图扫一遍 | 加大 `hold`，`retime` 会补到建议值 |

每条警告带 `ids`（数据包走的路径、被压住的元素）和 `t`（起止秒数）；用 `preview --at <秒数>` 出那一刻的单帧看清楚再决定。

## 命令

把 `$S` 替换为当前技能的 `scripts` 绝对路径，在工作区执行。

```bash
python3 -B "$S/animate.py" retime "diagram/flow.svg" "diagram/flow.anim.json" -o "diagram/flow.anim.json"
python3 -B "$S/animate.py" check "diagram/flow.svg" "diagram/flow.anim.json"
python3 -B "$S/animate.py" preview "diagram/flow.svg" "diagram/flow.anim.json" --at 2.6,4.2
```

查看拼图并修正问题后再单独运行合成命令。需要视频时在末尾加 `--mp4 "diagram/flow.mp4"`。

```bash
python3 -B "$S/animate.py" render "diagram/flow.svg" "diagram/flow.anim.json"
```

| 子命令 | 做什么 | 需要 |
|---|---|---|
| `check` | 校验时间线、报告重叠、比较首尾两帧；不渲染 | 只要 Python |
| `preview` | 关键帧拼图：每拍取动作最多的一刻（可见的数据包优先，同分取 70% 处），下面印「拍号 · 时刻 · note」；超过 6 拍排三列，默认写到时间线旁边的 `<name>.preview.png`（`-o` 改路径）；`--at` 另外输出这些时刻的 @2x 单帧 `<name>.at-<秒>.png` | `rsvg-convert` |
| `retime` | 按「时长怎么定」重新分配每拍时长，写到 `-o`（默认 `<name>.retimed.anim.json`，可以直接写回原文件）；输出每拍改前改后的时长。结果是不动点：对输出再跑一次不会再变。几轮之后仍有节奏警告时文件照样写出，但报 `ok: false` 并以 1 退出 | 只要 Python |
| `render` | 逐帧渲染（并行）并合成 GIF，默认 `<name>.gif`（`--gif` 改路径）；`--mp4` 同时出 H.264 MP4（宽高自动取偶数） | `rsvg-convert` + `ffmpeg` |

`render` 的选项：

- `--zoom`：缩放，默认 2，和静态 @2x 一致；1.5 能明显减小体积。
- `--colors`：GIF 调色板颜色数，默认 64（2026-12 实测光晕和虚线没有色带），可以降到 48 减体积。

体积参考（2026-12，@2x）：按原文节奏 overview 6.0 秒 GIF 319KB、osmosis-sync 9.3 秒 GIF 874KB；按「时长怎么定」分配后一轮 15–40 秒，GIF 约 0.4–1.3MB（overview 17 秒 403KB、osmosis-sync 19.8 秒 1.3MB、39 秒的时序图 923KB）（静止的时间压缩得很好，体积主要看变化的面积和次数）。

输出都是一个 JSON：

- check、preview 和 render 共有：`ok`、`fps`、`pace`、`seconds`（一轮时长，已乘 pace）、`frames`、`beats`、`injected_classes`（从模板补进帧里的 class；图换过强调色时，补进来的值按图自己的那一族翻译，认不出强调色就按橙色补，所以换色后的图照常做动图）、`warnings`。
- `check`：`loop_ok`；首尾不一致时 `errors` 写出第一个不同的元素。
- `preview`：`sheet`（拼图路径）、`keyframes`（每拍取帧的时刻和 note）、`frames_at`（`--at` 的单帧路径）。
- `render`：`outputs`（每个文件的路径和字节数）、`width`、`height`、`zoom`、`colors`。
- 失败：`{"ok": false, "errors": [...]}`，时间线或参数有错以 1 退出，脚本内部错误以 2 退出。生成的 GIF / MP4 / 拼图都不要提交进仓库，它们能由 SVG + 时间线复现。

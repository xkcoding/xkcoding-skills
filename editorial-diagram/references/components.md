# 组件写法

所有片段都假定已经用了 `assets/template.svg` 的 `<style>` 和 `<defs>`。坐标按 1x 写。`CX` 是节点中心的横坐标，`X` / `Y` 是左上角坐标。

## 节点

名字的基线在节点顶部往下 25px，角色的基线在往下 43px（节点高 58 时）。

```svg
<!-- 普通组件 -->
<rect class="node" x="X" y="Y" width="150" height="58" rx="10"/>
<text class="name" x="CX" y="Y+25" text-anchor="middle">Worker</text>
<text class="role" x="CX" y="Y+43" text-anchor="middle">Background service</text>

<!-- 焦点组件：框和名字都换成橙色 -->
<rect class="node-focus" .../>  <text class="name-accent" ...>Scheduler</text>

<!-- 当前步骤：外圈光晕比节点四周各大 5px，圆角 +4 -->
<rect class="halo" x="X-5" y="Y-5" width="W+10" height="H+10" rx="14"/>
<rect class="node-active" x="X" y="Y" width="W" height="H" rx="10"/>
<text class="name-accent" ...>Event inbox</text>

<!-- 没走到的分支：灰框灰字，通常只有一行 -->
<rect class="node-muted" x="X" y="Y" width="150" height="50" rx="10"/>
<text class="name-muted" x="CX" y="Y+30" text-anchor="middle">Nothing to say</text>

<!-- 面板式节点：存储类，没有边框 -->
<rect class="panel" x="X" y="Y" width="138" height="56" rx="10"/>
<text class="name" ...>Event inbox</text>  <text class="role" ...>Database table</text>
```

## 带表格的面板（存储 / 目录）

结构：标题行 → 表头 → 行卡。行卡左右各缩进 16–20px；单元格文字距行卡左边 16px，状态列右对齐，距右边 16px。

```svg
<rect class="panel" x="X" y="Y" width="W" height="H" rx="12"/>
<text x="X+20" y="Y+28"><tspan class="panel-title">Outbox</tspan><tspan class="panel-type" dx="10">Database table</tspan></text>
<text class="col-head" x="X+32" y="Y+56">When</text>
<text class="col-head" x="X+W-32" y="Y+56" text-anchor="end">Status</text>

<!-- 已完成：弱化底色，文字灰 -->
<rect class="row-muted" x="X+16" y="R" width="W-32" height="34" rx="7"/>
<text class="cell-muted" x="X+32" y="R+22">09:00</text> ... <text class="status-off" ... text-anchor="end">sent</text>

<!-- 本图关心的一组：橙框包住几行，行与行之间用分隔线 -->
<rect class="group-focus" x="X+16" y="R" width="W-32" height="102" rx="7"/>
<text class="cell" x="X+32" y="R+22">14:10</text> ... <text class="status-on" ... text-anchor="end">pending</text>
<line class="divider" x1="X+32" y1="R+34" x2="X+W-32" y2="R+34"/>

<!-- 被丢弃：灰色虚线框，全部文字用 cell-faint -->
<rect class="row-gone" x="X+16" y="R" width="W-32" height="34" rx="7"/>

<!-- 等待用户：橙色虚线框；上方可加一行 callout 小标题 -->
<text class="callout" x="X+16" y="R-8">As a message</text>
<rect class="group-ask" x="X+16" y="R" width="W-32" height="34" rx="7"/>
```

一行如果需要补充说明，在主文字下面 16px 处加一行 `cell-faint`，行卡相应加高到 52。

## 票据卡片（定时器、任务）

用一张白色行卡，从上到下依次是：图标 → 大号时间 → 两行说明 → 虚线撕口 → 类型和来源。

```svg
<rect class="row" x="X" y="Y" width="118" height="180" rx="9"/>
<!-- 图标中心在 Y+40；时间 big，基线 Y+84；说明 cell，基线 Y+103 / Y+117 -->
<line class="perforation" x1="X+8" y1="Y+132" x2="X+110" y2="Y+132"/>
<text class="name" font-size="11.5" x="CX" y="Y+151" text-anchor="middle">Follow-up</text>
<text class="role" x="CX" y="Y+167" text-anchor="middle">Set by the agent</text>
```

时钟图标的生成方式见 `examples/timers.svg`：一个 r=17 的圆、12 条刻度、两根指针，全部用 `glyph-line`。

## 泳道（系统总览）

三列米色面板，横向排开：什么触发 → 处理时用到什么 → 产出什么。列头放在列顶居中，用 `lane-head`；列里放白色节点；回流线沿底部走一条长折线回到起点。

```svg
<rect class="panel" x="X" y="Y" width="190" height="H" rx="10"/>
<text class="lane-head" x="X+95" y="Y+26" text-anchor="middle">What starts a run</text>
```

列宽按内容定，列与列之间留 14–20px。中间那一列最宽，焦点节点通常放在这里。

**上色。** 三列是并列的分组，按「色板 → 按上下文选色」处理：

- 没有焦点：每列一个底色，面板写 `data-group`，列头用 `lane-head head-accent`（坐标取自 `examples/overview.svg`）：

```svg
<rect class="panel-sage" data-group="触发" x="24" y="24" width="152" height="272" rx="10"/>
<text class="lane-head head-accent" x="100" y="50" text-anchor="middle">什么会启动一次运行</text>
<rect class="panel-mist" data-group="运行" x="190" y="24" width="330" height="272" rx="10"/>
<text class="lane-head head-accent" x="355" y="50" text-anchor="middle">运行时用到什么</text>
<rect class="panel-clay" data-group="产出" x="534" y="24" width="152" height="272" rx="10"/>
<text class="lane-head head-accent" x="610" y="50" text-anchor="middle">运行产出什么</text>
```

- 有焦点：列可以照样上底色，但列头不能用 `head-accent`，改用同色系标题（`lane-head head-sage` 等）或保持 `lane-head`。强调色是石板蓝时，别让焦点落在雾蓝那一列（光晕会看不出来，`palette.py check` 会警告）。
- 要打印或灰度阅读：三列改用色阶，按流向由浅到深 `tier-1` / `tier-2` / `tier-3`，不写 `data-group`。
- 上了底色的泳道里，存储照样用白底行卡（下一段的理由同样成立）。

泳道里的存储不要用米色面板：它和米色泳道同色，整块会看不见（2026-12 画外卖平台概览时，「订单库」就这样消失了）。改用白底浅描边的行卡：

```svg
<rect class="row" x="X" y="Y" width="140" height="56" rx="10"/>
<text class="name" x="CX" y="Y+24" text-anchor="middle">订单库</text>
<text class="role" x="CX" y="Y+41" text-anchor="middle">MySQL · 按用户分库</text>
```

## 连线

折线不要手写圆角，用 `scripts/route.py` 按途经点生成：手写的 `Q` 容易把拐角方向写反，短线段上两个圆角还会重叠。

把 `$S` 替换为当前技能的 `scripts` 绝对路径，在工作区执行。

```bash
python3 -B "$S/route.py" "732,213 732,316 100,316 100,241" --class flow --id e-answer
# → {"ok": true, "d": "M732,213 V306 Q732,316 722,316 H110 Q100,316 100,306 V241", "length": 802.46, "path": "<path id=…/>"}
```

途经点第一个是起点，最后一个是箭头尖（停在目标边框外 6–8px），中间是每个拐点。相邻两点必须同 x 或同 y，斜线会被拒绝。线段短于 20px 时，脚本把两端的圆角缩到线段的一半。`length` 可以用来判断这条线放不放得下带字的数据包。

```svg
<!-- 直线：终点离目标边框 6–8px -->
<path class="flow-accent" d="M196,89 H268" marker-end="url(#head-accent)"/>

<!-- 直角折线，拐角 10px：先竖后横 -->
<path class="flow-accent" d="M623,181 V314 Q623,324 613,324 H428" marker-end="url(#head-accent)"/>

<!-- 唤醒 / 旁路：橙色虚线，可以从节点底部绕外圈 -->
<path class="flow-wake" d="..." marker-end="url(#head-accent)"/>

<!-- 异步 / 另一条路：黑色细虚线 -->
<path class="flow-async" d="..." marker-end="url(#head)"/>
```

步骤标签：线是横向的，标签就放在线上方居中，最后一行的基线距线 11–13px；线是竖向的，标签放在线右侧 10px，左对齐。颜色跟线一致：橙线配 `step`，黑线配 `step-ink`。两条线往返时，一个标签放上方，一个放下方。

## 时序图

参与者横排在顶部，每人一条竖直的生命线，消息按时间从上往下排。下面的坐标取自 2026-12 画的 agentic-rag 问答时序图（1000×650，5 个参与者、14 条消息）。

```svg
<!-- 参与者：节点 160×58，中心间距 200；用户用人形。这张图讲的那个参与者用 node-focus -->
<rect class="node-focus" x="570" y="24" width="160" height="58" rx="10"/>
<text class="name-accent" x="650" y="49" text-anchor="middle">service</text>
<text class="role" x="650" y="67" text-anchor="middle">search · fetch</text>

<!-- 生命线：从节点底下 8px 画到图底 -->
<path class="guide" d="M650,90 V630"/>

<!-- 阶段：横跨整宽的米色面板，阶段名放右上角 -->
<rect class="panel" x="24" y="140" width="952" height="236" rx="10"/>
<text class="lane-head" x="960" y="162" text-anchor="end">search</text>

<!-- 激活条：10px 宽的行卡，盖住从收到调用到返回的那一段 -->
<rect class="row" x="645" y="210" width="10" height="142" rx="2"/>

<!-- 调用：从发送方生命线右 6px 到接收方前 8px（有激活条就停在激活条外） -->
<path class="flow" d="M456,214 H637" marker-end="url(#head)"/>
<text class="step-ink" x="546.5" y="206" text-anchor="middle">search(caller, args)</text>

<!-- 关键的一步用橙色，标签用 step -->
<path class="flow-accent" d="M661,286 H842" marker-end="url(#head-accent)"/>
<text class="step" x="751.5" y="278" text-anchor="middle">② 检索，ACL 作为 filter 下推</text>

<!-- 返回：黑色虚线，方向相反 -->
<path class="flow-async" d="M844,318 H663" marker-end="url(#head)"/>
<text class="step-ink" x="753.5" y="310" text-anchor="middle">先过滤再取 top-k，rerank</text>

<!-- 自调用：向右伸出 24px 再折回，圆角 6；标签放右侧 -->
<path class="flow" d="M656,230 H674 Q680,230 680,236 V246 Q680,252 674,252 H664" marker-end="url(#head)"/>
<text class="step-ink" x="688" y="245" text-anchor="start">① 拆成 lex / vec 子查询</text>
```

- 标签放在线上方 8px（基线），居中；相邻两条消息至少隔 24px，标签才不会压到上一条线。
- 自调用的路径：`route.py "656,230 680,230 680,252 664,252" --r 6`。线段只有二十几像素，圆角用 6 比 10 好看。
- SVG 注释里不能出现连续两个连字符（XML 规定），注释里别写命令行参数。
- 参与者超过 5 个、消息超过十几条，读者就跟不上了：按阶段拆成几张。做动图时，14 条消息按注意力分配要 39 秒一轮（2026-12），也说明该拆。

## 分层架构全景

整个系统一屏看完：每层一条横向的米色面板，层里放组件或按业务域分组的卡片。**不画调用线**，调用关系交给链路图一条条讲（2026-12 第一版画了二十几条调用线，用户指出全景只该讲分层和分组）。坐标取自 2026-12 画的电商全景图（1100×516，四层加一条横切能力）。

```svg
<!-- 一层：全宽面板，层名和一句说明放在左侧 166px 宽的一列里 -->
<rect class="panel" x="24" y="24" width="900" height="84" rx="10"/>
<text class="lane-head" x="44" y="52" text-anchor="start">接入层</text>
<text class="role" x="44" y="69" text-anchor="start">流量入口</text>
<!-- 层里的组件：节点 166×58，从 x=190 开始，间距 14，上下各留 14 -->
<rect class="node" x="190" y="38" width="166" height="58" rx="10"/>
<text class="name" x="273" y="63" text-anchor="middle">CDN</text>
<text class="role" x="273" y="81" text-anchor="middle">静态资源</text>

<!-- 按业务域分组：白色卡片 166×118，域名在左上，服务名两列、行距 26 -->
<rect class="panel" x="24" y="124" width="900" height="152" rx="10"/>
<rect class="row" x="190" y="140" width="166" height="118" rx="9"/>
<text class="name" x="204" y="162">用户域</text>
<text class="cell-muted" x="204" y="184">用户</text>
<text class="cell-muted" x="281" y="184">会员</text>

<!-- 焦点域：只有一个，用 group-focus，域名 name-accent，服务名用 cell（不淡化） -->
<rect class="group-focus" x="550" y="140" width="166" height="118" rx="9"/>
<text class="name-accent" x="564" y="162">交易域</text>
<text class="cell" x="564" y="184">购物车</text>
<text class="cell" x="641" y="184">订单</text>

<!-- 横切能力：右侧一条竖向面板，跨过所有层；节点 110×58，竖向间距 25 -->
<rect class="panel" x="938" y="24" width="138" height="468" rx="10"/>
<text class="lane-head" x="1007" y="52" text-anchor="middle">横切能力</text>
<rect class="node" x="952" y="70" width="110" height="58" rx="10"/>
<text class="name" x="1007" y="95" text-anchor="middle">监控告警</text>
<text class="role" x="1007" y="113" text-anchor="middle">指标 · 大盘</text>
```

- 层与层之间留 16px。单行组件的层高 84，放分组卡片的层高 152。
- 数据层的存储用白色行卡（`row`，56 高），不要用米色面板，理由同泳道。
- 每个域卡片里放 4–6 个服务名，多了就写「…等 N 个」。焦点域只有一个；有焦点域时其余卡片都用 `row`、不上底色（焦点落在其中一个分组上，分组之间就不再平等），层名用 `lane-head`。
- 没有焦点：2–3 个域卡片各用一个底色 `card-*`，写 `data-group`，服务名仍用 `cell-muted`；层名和「横切能力」用 `lane-head head-accent`。超过 3 个域时卡片都用 `row`，不上底色。完整的图见 `examples/layered-overview.svg`：

```svg
<rect class="panel" x="24" y="124" width="900" height="152" rx="10"/>
<text class="lane-head head-accent" x="44" y="152">业务层</text>
<text class="role" x="44" y="169">按业务域分组</text>
<!-- 只有三个域时卡片放宽到 230，间距 14，三张正好铺满这一层 -->
<rect class="card-sage" data-group="用户域" x="190" y="140" width="230" height="118" rx="9"/>
<text class="name" x="206" y="164">用户域</text>
<text class="cell-muted" x="206" y="192">用户</text>
<text class="cell-muted" x="302" y="192">会员</text>
<rect class="card-mist" data-group="交易域" x="434" y="140" width="230" height="118" rx="9"/>
<text class="name" x="450" y="164">交易域</text>
<text class="cell-muted" x="450" y="192">购物车</text>
<text class="cell-muted" x="546" y="192">订单</text>
```

- 想按层的先后上色（要打印，或者这张图就是要讲从接入到数据的顺序）：层面板由上到下用 `tier-1` … `tier-4`，层里的域卡片可以照样用 `card-*`；这时层名用强调色还是墨色，看图里有没有焦点。

## 扇出与汇总

一件事拆成 N 个方向分别做，再合到一起（拆查询、分片、批量任务）。用一张带表格的面板列出方向，最后一行是合计。坐标取自 2026-12 画的汇总题检索图。

```svg
<!-- 入口：橙色主线加步骤标签「每个方向」 -->
<path class="flow-accent" d="M266,99 H306" marker-end="url(#head-accent)"/>
<text class="step" x="286" y="88" text-anchor="middle">每个方向</text>

<rect class="panel" x="314" y="30" width="400" height="360" rx="12"/>
<text x="334" y="58"><tspan class="panel-title">list 模式粗筛</tspan><tspan class="panel-type" dx="10">每次 limit 20–40，不精排</tspan></text>
<text class="col-head" x="330" y="84">方向</text>
<text class="col-head" x="450" y="84">查询（示意）</text>
<!-- 每个方向一行：368×32，行距 38 -->
<rect class="row" x="330" y="96" width="368" height="32" rx="7"/>
<text class="cell" x="346" y="118">微调 · LoRA</text>
<text class="cell-muted" x="450" y="118">lex: 微调 LoRA 指令</text>
<!-- 方向多于 6 个：列 6 行，再写一行淡化的「…另外 N 个」 -->
<text class="cell-faint" x="346" y="344">…另外 3 个方向</text>
<!-- 合计：30 高，group-focus，数字橙色粗体右对齐 -->
<rect class="group-focus" x="330" y="352" width="368" height="30" rx="7"/>
<text class="cell" x="346" y="374">合计</text>
<text class="status-on" x="682" y="374" text-anchor="end">137 条候选</text>

<!-- 出口：从面板右边的竖直中线出去，接汇总节点 -->
<path class="flow-accent" d="M720,210 H756" marker-end="url(#head-accent)"/>
```

做动图时，方向逐行 `appear`，合计用 `count` 从 0 数到总数，两者同时进行，读者能看到候选越攒越多。

## 用户

```svg
<circle class="glyph" cx="CX" cy="Y+8" r="8"/>
<path class="glyph" d="M CX-14,Y+40 Q CX-14,Y+20 CX,Y+20 Q CX+14,Y+20 CX+14,Y+40 Z"/>
<text class="name" x="CX" y="Y+58" text-anchor="middle">The user</text>
```

动图里要让「轮到用户」时，把这三样包进 `<g id="n-you">`，`focus` 会把人形换成 `glyph-active`（深橙 `#b85205`，2026-12 从原文动图取色）、名字换成 `name-accent`，不加光晕。

## 折线 / 面积图（上下文用量之类）

- 坐标轴用 `flow` 线，末端带 `head` 箭头。轴名用 `role`：横轴名放在横轴下方 38px、居中；纵轴名放在纵轴顶端右侧 8px，左对齐
- 刻度用 `role`：横轴刻度在轴下方 18px，居中；纵轴刻度在轴左侧 8px，右对齐，基线比刻度线低 4px
- 上限、阈值画一条 `guide` 虚线，右端上方 8px 用 `role` 右对齐标出，比如「Context limit」「限流阈值 5 万」
- 固定的基础开销画成米色横带（`panel`），带内居中写注释：前半句用 `col-head`，后半句用 `role`
- 数据线用 `flow-accent`，线下方用 `area` 填充；关键拐点旁边写一行 `name` 作标题，再用一行 `role` 作解释
- 两段之间的休眠期用 `guide` 虚线围成空白矩形，里面写 `role` 文字
- 当前点、峰值点：`<circle class="dot" r="5"/>`，外面套一个 r=9 的 `halo` 圆。旁边写引线标注：`name` 一行写「什么时候、多少」，下面 17px 一行 `role` 写这意味着什么，两行都从点右侧 16px 起、左对齐
- 两条线之间被截掉、被丢弃的部分用 `area` 填充，里面放一个 `callout` 短标签（「被限流」）；两条线各自在末段旁边放一个和线同色的步骤标签（橙线 `step`、黑线 `step-ink`），不用图例
- 几条线有重合段时，主线（`flow-accent`）最后画。先画主线的话，重合段会被黑线盖住，主线的标签就找不到对应的线（2026-12 画流量曲线时遇到）

## 图例（只在二分时用）

放在图的底部居中：一个 14×14 的橙框小方块配一行 `role` 文字，再一个灰框小方块配一行文字。两组之间留 24px。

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

## 连线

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

## 用户

```svg
<circle class="glyph" cx="CX" cy="Y+8" r="8"/>
<path class="glyph" d="M CX-14,Y+40 Q CX-14,Y+20 CX,Y+20 Q CX+14,Y+20 CX+14,Y+40 Z"/>
<text class="name" x="CX" y="Y+58" text-anchor="middle">The user</text>
```

## 折线 / 面积图（上下文用量之类）

- 坐标轴用 `flow` 线，两端可带 `head` 箭头；轴名用 `role`，放在轴的末端
- 上限画一条 `guide` 虚线，右端用 `role` 标出「Context limit」
- 固定的基础开销画成米色横带（`panel`），带内居中写注释：前半句用 `col-head`，后半句用 `role`
- 数据线用 `flow-accent`，线下方用 `area` 填充；关键拐点旁边写一行 `name` 作标题，再用一行 `role` 作解释
- 两段之间的休眠期用 `guide` 虚线围成空白矩形，里面写 `role` 文字
- 当前点：r=5 的橙色实心圆，外面套一个 r=9 的 `halo` 圆

## 图例（只在二分时用）

放在图的底部居中：一个 14×14 的橙框小方块配一行 `role` 文字，再一个灰框小方块配一行文字。两组之间留 24px。

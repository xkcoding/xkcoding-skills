# Proposal

## Why

editorial-diagram 只能出静态图，而它模仿的 Anthropic《Building always-on agents》一文里，8 张配图有 4 张是动图：当前组件依次亮起、带光晕的圆点沿连线走、当前步骤的标签变深。讲流程、讲数据怎么流动的图，动起来比静态图好懂得多。2026-12 的可行性探查已经证明，现有工具链（逐帧生成 SVG → `rsvg-convert` → `ffmpeg`）可以做出按图的含义运动的动图：数据包带着内容沿线走、表格里长出新行、状态从「待合并」翻成「已合并」。但原型是为一张图手写了约 150 行代码，数据包还会压住步骤标签。要变成 skill 的能力，得把"这张图在讲什么"和"怎么逐帧画出来"分开：前者由理解了图的模型编排，后者由脚本确定地完成。

## What Changes

- 新增 `editorial-diagram/scripts/animate.py`（纯 Python 标准库，兼容 3.9）：读一张已经画好的静态 SVG 和一份声明式时间线（`<name>.anim.json`），逐帧生成、并行渲染、合成 GIF（可选 MP4）。子命令：
  - `check`：校验时间线（动作、目标 id、路径、帧率）并报告重叠，不渲染；
  - `preview`：出一张关键帧拼图（每拍一帧，带时刻与这一拍的含义），也可以按指定时刻出单帧，供模型用 Read 看；
  - `render`：出 GIF / MP4，报告帧数、时长、尺寸、体积。
- 一组有含义的动画动作，每个动作对应图里的一种语义：`focus`（现在轮到谁）、`flow`（这条通路正在传输及方向）、`packet`（什么数据从哪到哪，可带内容也可只是圆点）、`draw`（一条连接第一次建立）、`appear` / `vanish`（存储里多了 / 少了一条）、`flip`（状态变化）、`count`（产出累积）、`tween` / `move`（尺寸、位置随数据变化）、`scan`（谁在读哪些记录）、`wait`（还挂着、等人处理）；每一拍声明当前步骤，当前步骤的标签保持原样、其余变淡。
- 先定形态再动笔：用户没说要静态图还是动图时，按上下文（图讲的是结构还是随时间推进的过程、会发布到哪里、几张图）给出推荐并让用户选一次；一次要配多张图时，逐张列出推荐，让用户勾选哪几张做成动图。用户已经说明形态时不问。选了动图也照样交付静态图。
- SKILL.md 写明适用边界：适合讲清一个机制或流程的讲解型图（概览、单个组件、步骤流程、带样例行的数据结构、随时间变化的量），不适合清单式的大架构图、部署与网络拓扑、字段很多的 ER / 类图、参与方很多的时序图，并给出对应的去处；边界由 `/tmp` 下一组不同业务场景的实测图确定。
- peer 的 SKILL.md 与 spec 对齐：精确示意图在编辑风合适时用 editorial-diagram，否则仍用 open-artifact。
- 焦点按上下文选：没有单一主角的图（比如中立的分层总览）可以不放橙色节点；要做动图的图，静态版的焦点选最能代表全图的那一个，动画开始时可以用 `initial` 撤掉。
- 组件扩展：`references/components.md` 补上这次实测画出来的写法——时序图（生命线、消息、返回、自调用、激活条、阶段分段）、分层架构全景（层、按域分组的卡片、焦点域、横切能力竖条）、扇出与汇总（方向列表、合计行）、图表细节（轴名、阈值线、分段辅助线、引线标注）。
- 新增 `scripts/route.py`：按途经点生成带 10px 圆角的直角折线（手写圆角在两轮实测里都出过错），太短的线段自动缩小圆角，斜线拒绝。
- SKILL.md 的 description 补上"动图 / 动态流程图 / animated diagram"等触发词，让要动图的请求也能想起这个 skill。
- 时间线里每一拍必须写一句"这一拍在讲什么"（`note`），关键帧拼图把它印在帧下面，方便核对动画是否忠于图的含义。
- 首尾无缝循环：最后一段把所有持久变化退回初始状态，脚本断言最后一帧与第一帧相同。
- 重叠处理：数据包经过时自动淡化它压到的步骤标签；数据包压到节点或其他文字、或连线短到放不下数据包时报告警告（带时刻和元素 id）。文字框按 2026-12 实测的 Inter / 中文字宽估算。
- 动画不引入新颜色：只用样式表里的 class；样式表缺少动画要用的 class 时，从 skill 自带的模板补进帧里。模板新增 `.dot`（橙色实心圆，components.md 里折线图的"当前点"也一直缺这个 class）。
- `scripts/preflight.sh` 增加一行 `ffmpeg=`；没有 ffmpeg 只影响动图，静态流程照旧，缺了照例只问不装。
- 两个动态示例：`examples/osmosis-sync.anim.json`（数据语义：PR 入队、扫读、合并、剪藏计数、等待确认）与 `examples/overview.anim.json`（照原文"五个组件怎么配合"那张动图编排，用来校准节奏）；两张示例 SVG 补上元素 id，静态渲染结果逐像素不变。
- SKILL.md 新增「动图」一节（何时做、先静后动的顺序、动作与含义对照、节奏的实测数据、交付方式），时间线格式写进新的 `references/animation.md`；字宽估算补上大写字母约 0.7em 的实测值。

## Capabilities

### New Capabilities
- `editorial-diagram-animation`：把一张 editorial-diagram 静态图按它表达的流程做成无缝循环的动图——按上下文推荐并由用户选定形态、声明式时间线、有含义的动作语汇、校验与重叠报告、关键帧预览、GIF / MP4 输出，以及依赖检查。

- `editorial-diagram-authoring`：图怎么组织——单一强调色落在哪里（按上下文、可以没有、要做动图时怎么选），以及按途经点生成圆角折线。

### Modified Capabilities
- `peer-chat`：「Images are routed by kind」原来规定所有图片都走 open-artifact；改为讲解型的编辑风示意图由 Claude 用 editorial-diagram 画，其余照旧（精确示意图仍不交给 peer，封面与插画仍交给 codex）。editorial-diagram 的静态出图此前没有 spec，本次不改变其行为。

## Impact

- 代码：`editorial-diagram/scripts/animate.py`（新）、`editorial-diagram/scripts/route.py`（新）、`editorial-diagram/scripts/preflight.sh`、`editorial-diagram/assets/template.svg`（加 `.dot`）、`editorial-diagram/examples/*.svg`（加 id）与两份 `*.anim.json`（新）。
- 文档：`peer/SKILL.md`（配图路由一行）、`editorial-diagram/SKILL.md`、`editorial-diagram/references/animation.md`（新）、`editorial-diagram/references/components.md`、仓库 `CLAUDE.md`、`README.md`、`CHANGELOG.md`。
- 依赖：动图需要 `ffmpeg`（GIF 用自带编码器，MP4 用 libx264）；关键帧预览只需要已有的 `rsvg-convert`。不新增 Python 包，不依赖浏览器或 Node。
- 产物：生成的 GIF / MP4 / 拼图不入库（可由 SVG + 时间线复现）。
- 下游：GIF 走 md-image-rehost 时用 `--keep-gif` 保留动画（需要 bucket 把 `.gif` 排除在原图保护之外）。

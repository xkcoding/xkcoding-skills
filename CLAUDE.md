# xkcoding-skills — Claude Code Skills 仓库

## 项目概览

个人 Claude Code Skills marketplace 仓库。每个 Skill 是一个目录，包含 SKILL.md（Agent 指令）+ references/（知识文档）+ scripts/（工具脚本）。

## 当前 Skills

### desktop-kit（MVP）

将任意 Web App（React/Vue/静态页面）打包为 macOS 桌面客户端。

**核心设计文档**：`desktop-kit/DESIGN.md` — 包含完整的设计思路、知识来源、架构决策和实现规划。该文档沉淀了从 Argus 项目中提炼的全部工程经验，**实现前务必先读此文档**。

### agent-team-setup（Stable）

一条命令完成 Claude Code Agent Teams 环境准备：开启实验特性、配置显示模式、安装依赖、验证环境。

**结构**：
- `agent-team-setup/SKILL.md` — Agent 指令入口，含 AskUserQuestion 引导和子命令路由
- `agent-team-setup/scripts/doctor.sh` — 环境诊断脚本（检测 Claude Code、tmux、iTerm2、settings.json）
- `agent-team-setup/references/agent-teams-guide.md` — Agent Teams 使用指南和最佳实践

### session-insights（Stable）

分析 Claude Code 会话数据，生成带 Mermaid 图表的 Markdown 洞察报告。支持四种模式：概览、逐个详细、并行详细（`claude -p` 真并行）、后台详细。

**结构**：
- `session-insights/SKILL.md` — Agent 指令入口，含 AskUserQuestion 路由和分流逻辑
- `session-insights/scripts/session-insights.py` — 数据提取（纯 Python 标准库）
- `session-insights/scripts/session-insights-analyze.py` — 并行分析编排（ThreadPoolExecutor + `claude -p`）
- `session-insights/references/parallel-prompt.md` — 并行模式执行指令

### skill-craft（Stable，取代已退役的 skill-audit）

写 skill，以及把写坏的 skill 救回来。六条原则（只给事实不给推断、锚定思维、确定性的活进脚本、目录自包含、外部事实标日期版本、对着现实测）+ 审查流程 + 从零写的结构决策。含一个例外：品味类 skill 的具体数值是承重的，不要按"过度详细"去精简。

**结构**：
- `skill-craft/SKILL.md` — 六条原则、审查流程、写新 skill 的入口
- `skill-craft/scripts/check.py` — 结构体检（frontmatter、跨目录链接、死链、孤儿文件、reference 成链、脚本语法、绝对路径），只测量不判断，已对本机十余个真实 skill 校准过误报
- `skill-craft/references/` — `writing.md`（从零写）、`antipatterns.md`（12 条反模式，含 BAD/GOOD）

### dark-luxury-editorial（New）

把旅行文本/路书/游记转成暗黑奢华杂志风（Kinfolk-inspired）的 React + Tailwind 编辑型网页。覆盖从 intent → 行程规划 → 内容改写 → 视觉实现 → 图片/BGM 素材 → QA 全流程。

**结构**：
- `dark-luxury-editorial/SKILL.md` — 入口路由，按任务形态（intent / 已有文本 / 视觉回归 / 素材 / 文案 / 实现 patterns / 产品演进）分流加载 references
- `dark-luxury-editorial/references/` — 8 个分主题文档：benchmark 视觉基线、brief→site 工作流、intent→行程规划、图片与音频管线、实现 recipes、editorial 文案、failure modes/QA、产品演进

### project-dossier（MVP）

把做完或交接的项目沉淀成个人知识库（默认 second-brain）里可回顾、可引用、可写简历的项目档案。从一个真实项目的档案编写中提炼：写作规则来自用户逐条的纠正，每次新纠正都加进 `references/writing-rules.md`。

**结构**：
- `project-dossier/SKILL.md` — 七步流程：选来源 → 挖素材 → 找原始判断 → 先样稿再铺开 → 出图 → 写入知识库 → 交付前检查
- `project-dossier/references/` — `writing-rules.md`（自说明、用词、结构、内容、归属、语气、图、文件）、`templates.md`（各篇骨架与字段）、`sources.md`（各来源挖什么、工具的坑）、`archaeology.md`（设计考古三分类的做法）
- `project-dossier/scripts/git_archaeology.py` — git 考古统计（纯标准库）
- `project-dossier/scripts/check_dossier.py` — 档案格式自检（纯标准库），只补查格式，不代替通读

### editorial-diagram（New）

暖调编辑风示意图（可出动图）：白底、米色面板、一个强调色（默认橙色）、无衬线字、圆角卡片、用真实样例行代替空框，风格取自 Anthropic《Building always-on agents》配图。配色按上下文从固定色池里选：有焦点时强调色给焦点，没有焦点时给分组 / 层的标题；2–3 个并列分组用低饱和底色（鼠尾草 / 雾蓝 / 陶土粉），有先后的分组用米色色阶；投放地有主色时整组图换强调色（橙 / 石板蓝 / 橄榄），打印时退回色阶；一组图的配色记在 `palette.json` 里保持一致，由 `palette.py` 校验。SVG 只用内嵌样式表上色（不用 `var()`），@2x PNG 由 `rsvg-convert`（librsvg）渲染；第一次画图前由脚本检查渲染器、Inter 字体和 ffmpeg，缺了只问不装。没说静态图还是动图时先按上下文推荐、让用户选。动图由 `animate.py` 按声明式时间线逐帧渲染：模型负责编排（每一拍讲什么、用哪些有含义的动作），脚本负责校验、关键帧拼图和合成，首尾两帧必须一致。每拍时长按观众的注意力分配（`retime`），不照搬原文的节奏；折线由 `route.py` 按途经点生成。

**结构**：
- `editorial-diagram/SKILL.md` — 六条风格原则、适用边界（7 个业务场景实测）、色板（像素取色 + 用户对比选定的底色、色阶、三族强调色）与按上下文选色、字号尺寸、先定形态、流程（渲染后必须看图）、动图
- `editorial-diagram/scripts/preflight.py` — 用实际渲染检查 Inter 和工具可用性，`preflight.sh` 保留为旧入口
- `editorial-diagram/scripts/render.py` — 校验配色和字体后用 librsvg 导出 @2x PNG
- `tests/editorial_diagram_install.py` — 用 npx 在临时目录测试全局和项目级安装，兼容多种 Agent。技能内的资源相对 SKILL.md 定位，不依赖客户端专用变量
- `editorial-diagram/scripts/animate.py` — 动图：`check` / `preview` / `render` / `retime`（按注意力分配时长），纯 Python 标准库，兼容 3.9，每个子命令输出一个 JSON；透明度一律走外套 `<g>`（样式表优先于属性）
- `editorial-diagram/scripts/route.py` — 途经点 → 带圆角的直角折线 path（JSON 输出）
- `editorial-diagram/scripts/palette.py` — 配色：`check`（配色规则校验，只读）/ `record`（一组图的 `palette.json`）/ `accent`（强调色 5 个值整套替换）/ `list`；强调色三族只在这里定义，`animate.py` 补 class 时从这里取，跟随图的强调色
- `editorial-diagram/assets/template.svg` — 唯一定义颜色的样式表（含分组底色、色阶、标题上色的 class）+ 箭头 marker
- `editorial-diagram/references/components.md` — 节点、表格面板、票据卡片、泳道、时序图、分层全景、扇出与汇总、连线、图表、图例的写法
- `editorial-diagram/references/animation.md` — 时间线字段、12 个动作的参数与含义、时长怎么定（依据与规则）、警告、命令与输出
- `editorial-diagram/examples/` — `timers.svg`（照原图复刻，用于校准）、`osmosis-sync.svg`、`overview.svg`、`layered-overview.svg`（中文示例；后者是没有焦点的分层全景，附配色记录 `palette.json`）；两张中文示例附 `*.anim.json`（osmosis 讲数据流动，overview 照原文动图的编排，时长由 `retime` 分配）

### md-image-rehost（Stable）

抽取 Markdown 里的图片，sharp 压缩后转存到自有阿里云 OSS/CDN（ali-oss），就地替换链接。远程外链 + 本地图默认都传；GIF 默认取首帧（适配 OSS 原图保护样式），`--keep-gif` 原样上传走直链保留动画；`--lossless` 出无损 WebP；对象键镜像源文件位置。**唯一依赖 Node.js 的 skill**，依赖全局装一次（`npm install -g sharp@^0.35 ali-oss@^6.23`），插件更新后复用；也可装进 skill 目录（`node_modules/` 已 gitignore）。

**结构**：
- `md-image-rehost/SKILL.md` — Agent 指令，含 OSS 环境变量约定、key 方案、GIF/样式注意事项
- `md-image-rehost/scripts/rehost.mjs` — 自包含 CLI（抽取→压缩→ali-oss 上传→改写），自动加载 `~/.config/md-image-rehost.env`
- `md-image-rehost/package.json` — sharp + ali-oss 依赖；脚本先在 skill 目录找，找不到再去 npm 全局目录找（插件更新会换目录，全局装一次即可复用）

### autoresearch（MVP）

把一个可度量的长期目标交给会话之外的循环：`scripts/ar.py` 作为独立进程驱动每一轮——组装 prompt → 拉起无状态 harness（`claude` / `codex` / `pi` / `goose` / `shell`；第三方模型只走 `pi` / `goose`，模型与凭据用工具自己的配置）→ 边界检查 → gate → score → commit → keep / discard / crash / error → 不是 keep 就 `git revert` → 记账 → 报告。定义（`research.json` + `subjects/<name>/{program.md,score,gate}`）放目标仓库里并对 agent 锁定，账本放仓库旁的 `<research>.ar/`。打分器自报版本，只在同版本内比较；`remaining` 是下一轮的状态载体。

**结构**：
- `autoresearch/SKILL.md` — 定位、子命令、三条原则、init 七步、run、读进度、人工介入、示例、退出、技术事实（只留会改变会话做法的）
- `autoresearch/scripts/ar.py` — 循环本身（纯 Python 标准库，兼容 3.9），子命令 `doctor` / `init` / `run` / `serve` / `status` / `report` / `example`；运行锁、未知键拒绝、坏 checkpoint 拒绝；每轮存 `changes.patch`
- `autoresearch/scripts/report.py` — 账本 → 单文件 HTML 报告（内嵌 JSON 与 `vendor/echarts.min.js`，离线可用）；视觉体系照 hiwork-eval-web 的 token 与组件（`--ar-*`，样式里无颜色字面量，颜色只表达含义，例外才显示）；`serve` 起着时页面轮询 `/data.json` 原地刷新
- `autoresearch/references/` — `scorer-guide.md`（契约、开循环前手跑三次、五个真实的坑）、`known-behaviors.md`（只收会改变会话做法的实测行为：各 harness 的配置入口与上限、停法、介入，带日期与版本）
- `autoresearch/examples/` — `toy/`（不需要模型，验证机制）、`kata/`（两 subject，先写用例再写实现）、`compress/`（有梯度的研究：压缩比 + 编解码器自身大小，`direction: min`）、`retrieval/`（两级管线模板：召回 → 选用，held-out 打分，公开/隐藏差距即过拟合）；每个模板可带 `autoresearch/setup.py` 在生成时产数据

### dispatch:codex（MVP）

把已 propose 的 OpenSpec change 派发给 codex：每个 change 一条 lane（herdr worktree + 分支 + codex），lane 内跑标准的 `$openspec-apply-change`；进度只认 OpenSpec 的 `tasks.md`，调度者巡检、亲手验收、写 `verify.md`、push 并开 draft 评审请求（GitHub 用 `gh`、GitLab 用 `glab`、内部平台交给运行时里现有的 MR 工具或 skill，选择按 host 记住）；merge / archive / 清理留给人。入口 `/dispatch:codex <change…>`，子命令 `status`（巡检）、`setup`（环境检测与引导）。运行时依赖 herdr、codex CLI、openspec CLI，且 Claude Code 须跑在 herdr pane 内；目标仓库零安装物。

**结构**（单个自包含 skill，不引用目录之外的文件）：
- `dispatch/codex/SKILL.md` — 调度哲学、子命令路由、派发 / 巡检 / 验收发布流程、技术事实
- `dispatch/codex/scripts/doctor.sh` — 环境体检（实际执行各工具的 version 命令，输出 JSON）
- `dispatch/codex/scripts/lane.py` — lane 的全部机械操作（plan / create / launch / prompt / list / record-verify / publish / forge / note），纯 Python 标准库，每个子命令输出一个 JSON
- `dispatch/codex/references/` — `setup.md`（安装与上手引导）、`known-behaviors.md`（带日期与版本的 herdr / codex / openspec 行为记录）

### dispatch:omp（MVP）

`/dispatch:omp`：与 `dispatch:codex` 同一套流程，执行者换成 omp（oh-my-pi；模型与凭据用 omp 自己的配置，可接 GLM 等第三方模型）。取代了已退役的 `/dispatch:pi`（旧 pi lane 显示为 `unknown_executor`，巡检不碰，由人原地收尾）。omp 自身没有 OS 沙箱，lane 的边界由三样东西给出：随 skill 发布的 lane-guard 扩展（omp 经 pi 兼容层加载）把 shell 放进 sandbox-runtime（只可写 lane worktree、主仓库 `.git` 里 commit 要写的部分与本 lane 的管理目录、各包管理器缓存与 lane 私有临时目录；凭据目录禁读；网络只放行公共包源与用户为 npm / pip / Go / Maven / Cargo 配置的源；沙箱起不来就拒绝）；守卫拦 `write` / `edit` 越界（多文件 / 移动 / 改名逐个查，软链逐段解析）与任何带 scheme 的目标，`read` 一次只收一个普通路径（goal 直接写 apply skill 的路径）（`--strict` 下越界写问人，默认拒绝）；工具白名单 `--tools read,bash,edit,write,goal` 加 `--no-pty --no-lsp`。`--approval-mode yolo` 只关掉 omp 自己的问人环节。goal 随启动参数 `--goal` 下达，omp 没有配置锁，多条 lane 不用错开。omp 会在沙箱外拉起配置里的 MCP server、加载项目扩展（含仓库自带的 `.omp/`），lane 里调用不到 MCP 工具；lane 自己改了 `.omp/` 或 `.claude/` 后 `launch` 拒绝再启动。仅 macOS / Linux。

**结构**（单个自包含 skill）：
- `dispatch/omp/SKILL.md` — 与 codex 的 SKILL.md 同构，执行者相关处按 omp 写
- `dispatch/omp/scripts/lane.py`、`doctor.sh` — 与 `dispatch/codex/scripts/` 下的**逐字节相同**（引擎执行者无关，执行者相关的都在 `lane.py` 的 `EXECUTORS` 表里；任一入口的 `status` 都管全部 lane）
- `dispatch/omp/scripts/lane-guard/` — 扩展（`index.ts`）与钉死的 `@anthropic-ai/sandbox-runtime` 依赖（`package-lock.json` 随仓库，`node_modules/` 由 setup 征得同意后 `npm ci`）
- `dispatch/omp/references/` — `setup.md`、`known-behaviors.md`（带日期与版本的 herdr / omp / lane-guard 行为）

### dispatch:agy（MVP）

`/dispatch:agy`：与 `dispatch:codex` 同一套流程，执行者换成 agy（Google Antigravity CLI；模型与账号用 agy 自己的配置，Gemini 额度与 codex、omp 各自独立）。形状像 codex 而不像 omp：边界全靠 agy 自己的机制，不需要 lane-guard。lane 以 `--mode auto --settings <会话级 settings>` 启动——打开 agy 的 terminal sandbox、只把 lane 的 worktree 设为本次会话的受信任目录（无 trust 弹层、不写用户配置）、`deny write_file(<主 checkout>)`；`launch` 先让 agy 用不起 turn 的 `-p /config`、`-p /permissions` 把它读回来，规则没生效（agy 对写错结构的规则静默忽略）或用户的 allow 规则覆盖主 checkout 就拒绝启动。goal 经 `/goal` 下达。**只有 Auto 一种姿态**：agy 的沙箱打不开 `.git`，lane 的每条 git 都在沙箱外、由审查 agent 放行（实测也放行了 push，靠 `lane_pushed_itself` 兜底），所以 `--strict` 与 yolo 都拒绝。agy 没有可读的 goal 状态，巡检不出现 `goal_*`；界面摘要不可信，验收只看文件系统。lane 改了 `.agents/`（`skills/`、`workflows/` 除外）或 `.gemini/` 后 `launch` 拒绝再启动。仅 macOS / Linux（只在 macOS 实测过）。

**结构**（单个自包含 skill）：
- `dispatch/agy/SKILL.md` — 与 codex 的 SKILL.md 同构，执行者相关处按 agy 写
- `dispatch/agy/scripts/lane.py`、`doctor.sh` — 与 `dispatch/codex/scripts/` 下的**逐字节相同**
- `dispatch/agy/references/` — `setup.md`、`known-behaviors.md`（带日期与版本的 herdr / agy / openspec 行为）

### dispatch:claude（MVP）

`/dispatch:claude`：与 `dispatch:codex` 同一套流程，执行者换成另一个 Claude Code 会话（lane 在调度会话结束后继续跑、pane 可见可接手；与调度会话共用同一个订阅的额度）。lane 以 `--setting-sources project,local` 启动，不加载用户的插件、skill、MCP 与 hooks（dispatch 自己也不在 lane 里）；会话级 `--settings` 带入 herdr 的 session hook、沙箱（Bash 不许出沙箱，只可写 worktree、`.git` 里 commit 要写的部分、临时目录与包缓存；网络只到包源）、`.git` 危险部分与凭据目录的 deny、`DISPATCH_LANE` 标记，以及 fence hook——Claude Code 的沙箱不管文件工具，fence 把 Edit / Write 限制在 worktree 内（`--strict` 下越界改为问人）。不 deny 主 checkout 整体：Edit 的 deny 会并入沙箱 denyWrite 并压过 allowWrite，覆盖到 `.git` 就无法 commit。`launch` 在 goal 前确认 settings 被读到（herdr 报出 session id）。默认 `auto`，`--strict` 为 `acceptEdits`。goal 经 `/goal` 下达，状态从 transcript 的 `goal_status` 读；没有 resume。仓库在临时目录下时拒绝启动。仅 macOS / Linux（只在 macOS 实测过）。

**结构**（单个自包含 skill）：
- `dispatch/claude/SKILL.md` — 与 codex 的 SKILL.md 同构，执行者相关处按 Claude Code 写
- `dispatch/claude/scripts/lane.py`、`doctor.sh` — 与 `dispatch/codex/scripts/` 下的**逐字节相同**
- `dispatch/claude/scripts/lane-fence.py` — fence hook（只在此目录），纯标准库，兼容 3.9
- `dispatch/claude/references/` — `setup.md`、`known-behaviors.md`（带日期与版本的 Claude Code / herdr 行为）

### peer（MVP）

`/peer`：非严肃场景（方案评审、方案讨论、博客评审、文档配图）里让 Claude 去问 codex / agy / omp，拿回意见或图片；产物永远由 Claude 写，不走 OpenSpec、worktree、评审请求，与 dispatch 互不引用。codex 走 codex-plugin-cc 的 `task`（只读沙箱），agy 与 omp 走 acpx（`agy acp` / `omp acp`），整个 agent 进程用 macOS 的 `sandbox-exec` 包住、写不进目标仓库；`--no-fs --no-terminal` 不能去掉（否则 acpx 在沙箱外代写）。调用前后的仓库变化只报告，不删除不还原。架构图由 Claude 自己用 open-artifact 画，封面与概念插图交给 codex，agy 备选。沙箱只保护目标仓库，防误写不防恶意。

**结构**（单个自包含 skill）：
- `peer/SKILL.md` — 找谁、脚本子命令、brief 怎么写、拿回来怎么用、边界
- `peer/scripts/peer.py` — `doctor` / `ask` / `draw`，纯 Python 标准库，兼容 3.9，每个子命令输出一个 JSON；启动前试写自检，拦不住就拒绝
- `peer/references/known-behaviors.md` — 带日期与版本的 acpx / codex / agy / omp 行为

**写 skill 的品味标杆**：本机的 web-access 与 baoyu-skills——确定性的活进脚本、目录自包含、原则先行且精简、skill 文本里不出现开发过程的编号。

## 开发规范

- Skill 入口文件必须是 `SKILL.md`，含 YAML frontmatter（name + description）
- 知识文档放 `references/`，可执行脚本放 `scripts/`，评测用例放 `evals/evals.json`（可选）
- marketplace 注册在 `.claude-plugin/marketplace.json`
- 中文注释和文档，代码标识符保持英文
- dispatch 的引擎（`lane.py`、`doctor.sh`）只改 `dispatch/codex/scripts/`，改完运行 `dispatch/sync-engine.sh`（同步到 `omp/scripts/`、`agy/scripts/` 与 `claude/scripts/`）；提交前 `dispatch/sync-engine.sh --check` 必须通过

## OpenSpec 使用

本仓库使用 OpenSpec 管理变更。实现 desktop-kit 时：

1. 先读 `desktop-kit/DESIGN.md` 了解完整上下文
2. 用 `/opsx:new desktop-kit-mvp` 创建变更
3. 按 DESIGN.md 第 10 节的优先级逐步实现

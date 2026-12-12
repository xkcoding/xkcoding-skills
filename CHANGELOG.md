# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- **BREAKING** — **dispatch:pi**：`/dispatch:pi` 与引擎里的 pi 执行者删除，由 `/dispatch:omp` 取代。已经派发的 pi lane 在 `status` 里显示为 `unknown_executor`，巡检不再向它们发送任何输入：进到 `<repo>.lanes/<change>/` 原地 `/opsx:apply` 收尾，或移除 worktree 后用 `/dispatch:omp` 重新派发

### Fixed

- **md-image-rehost**：`--animated` 处理帧数多的长 GIF 时不再因 sharp 默认像素上限报 `Input image exceeds pixel limit`
- **md-image-rehost**：插件更新后不再要求重装依赖：`sharp`、`ali-oss` 先在 skill 目录找，找不到再去 npm 全局目录找，全局装一次（`npm install -g sharp@^0.35 ali-oss@^6.23`）即可复用。之前插件每次更新都换缓存目录，装在里面的依赖随之丢失，而 Claude Code 自带的依赖安装 60 秒就放弃，装不完 sharp

- **dispatch**：herdr 0.9.5 之后的跟进
  - 读不到一条 lane 的进度时（`openspec` 超时或报错）给出 `progress_unreadable` 并附原因，不再把做完的 lane 判成 `idle_unfinished`；`prompt --continue` 也拒绝
  - omp 空输入框里的右对齐提示不再当成没发出去的文字，`launch` 不再因此误报失败
  - herdr 集成过期只提醒，没装才停；`env.herdr_omp_integration` / `env.herdr_antigravity_integration` 改为 `current` / `outdated` / `missing` / `unknown`
  - `doctor` 报告正在跑的 herdr server 版本（`env.herdr_server_version`），与命令行不同时提醒
  - herdr 拒绝启动命令（`agent_start_input_failed`）时隔几秒重试一次，不再先等满 90 秒

### Added

- **dispatch:claude**（新入口，`dispatch` 插件）：把 OpenSpec change 派给另一个 Claude Code 会话，与 codex / omp / agy 共用同一套派发、巡检、验收、发布流程。lane 不加载用户级配置（插件、skill、MCP、hooks），以会话级 settings 启动：Bash 在 Claude Code 的沙箱里且不许出沙箱、文件工具由随 skill 发布的 `lane-fence.py` 限制在 worktree 内、herdr 的 session hook 由 settings 带入；`launch` 在下达 goal 前确认 settings 被读到；默认 `auto`，`--strict` 为 `acceptEdits`；goal 状态从 transcript 读；`verify.md` 列出 lane 实际用到的全部模型；lane 内 `DISPATCH_LANE` 存在时引擎拒绝派发、续跑与发布。lane 与调度会话共用同一个订阅的额度
- **editorial-diagram**（新 Skill，`design-skills` 插件）：暖调编辑风示意图，白底、米色面板、一个强调色、圆角卡片、用真实样例行代替空框；输出 SVG + @2x PNG（`rsvg-convert` 渲染，第一次画图前检查渲染器与 Inter 字体，缺了只问不装）。含一张照原图复刻的校准图和两张中文示例
  - 动图：`scripts/animate.py` 读静态 SVG 和声明式时间线（`<name>.anim.json`），逐帧渲染、合成无缝循环的 GIF（可选 MP4）；子命令 `check`（校验、重叠与节奏警告、首尾一致）/ `preview`（每拍一帧的关键帧拼图，帧下印着这一拍的 note）/ `render` / `retime`。12 个有含义的动作：`focus` / `flow` / `packet` / `scan` / `wait` 是瞬时的，`draw` / `appear` / `vanish` / `flip` / `count` / `tween` / `move` 是持久的；数据包经过时步骤标签自动让路；帧率只收 20 / 25（GIF 帧时长是整数个 1/100 秒）
  - 时长按观众的注意力分配：视线移到新位置约 0.3 秒、认出变化约 0.2 秒，近处（约 60px 内）和同一组里的变化不用移视线，只有一闪而过的字计阅读时间（每秒 4 个），同时运动的数据包不超过 2 个；`check` 报太快的动作、太短的拍、停留不够，`retime` 只推后观众来不及看的变化并补到各自的最低时长。两张示例与 agentic-rag 实测图都改用它分配（例如 overview 从 6 秒到 17 秒，各拍长短随事件多少变化）
  - 先定形态：没说静态图还是动图时，按上下文推荐并让用户选一次；多张图一次问完
  - `scripts/route.py`：按途经点生成带 10px 圆角的直角折线（输出 d 与长度，短线段自动缩小圆角，斜线拒绝）
  - components.md 补上时序图、分层架构全景（只画分层与分组，不画调用线）、扇出与汇总、图表细节；焦点按上下文选，中立的总览可以没有橙色节点，做动图时静态焦点在开头撤掉
  - SKILL.md 写明适用边界（7 个业务场景实测）；`preflight.sh` 多报一行 `ffmpeg=`；模板加 `.dot`；两张示例补了 id 并附时间线
  - 配色按上下文选：色池固定（三个分组底色、四档米色色阶、橙 / 石板蓝 / 橄榄三族强调色，由用户在七种方案的对比渲染里选定），没有焦点的图不再只有黑白米，强调色改给分组 / 层的标题；2–3 个并列分组上底色，有先后的分组用色阶，投放地有主色时整组图换强调色，打印时退回色阶。`scripts/palette.py`：`check` 校验配色规则（元素上写颜色、色池外的 class、超过 3 个上色分组、色阶与底色混用、焦点与强调色标题同时出现等，一次报全），`record` 把一组图的强调色与「分组 → 底色」记进 `palette.json` 保持一致，`accent` 整套替换强调色；`animate.py` 补 class 时跟随图的强调色。新增无焦点示例 `layered-overview.svg`；现有示例与旧图的渲染不变

- **project-dossier**：把做完或交接的项目沉淀成个人知识库里的项目档案。交互式选择素材来源（代码仓库、文档、录音、会议纪要、笔记、AI 项目记忆），分来源挖素材，从第一性原理找到项目替代的原始判断，按卷宗结构（摘要卡、案例主文、决策卷、实验卷、事故卷、设计考古、反思与方向、简历与面试、附录）出稿配图，拆出简历成就并汇入跨项目成就总表
  - `scripts/git_archaeology.py`：提交量、作者、按月分布、tag、标识符首次出现（只扫已跟踪的文件），可选只算当前分支或所有分支
  - `scripts/check_dossier.py`：格式自检（日期写法、百分点、内部链接、写作元说明、跨篇裸编号、被替换叫法的残留、批次号前缀）

- **md-image-rehost**：`--lossless` 出无损 WebP，示意图 / 截图通常比 q80 更小且文字不糊；`--keep-gif` 原样上传 GIF、以直链（不挂样式）引用以保留动画，适用于把 `.gif` 排除在原图保护之外的 bucket

- **peer**（新 Skill，新插件 `peer`）：`/peer` 让 Claude 在方案评审、方案讨论、博客评审、文档配图时去问 codex / agy / omp，产物由 Claude 写
  - `ask` 把同一份 brief 发给一家或几家并发等待，支持续聊；`draw` 让 codex / agy 出图并按"本次调用新生成"取图，可在同一会话里改图；`doctor` 只检测与引导
  - peer 写不进目标仓库：codex 用只读沙箱，agy 与 omp 整个进程跑在 `sandbox-exec` 里，启动前试写自检；调用期间的仓库变化只报告

- **dispatch:agy**（新 Skill，`dispatch` 插件）：`/dispatch:agy` 把已 propose 的 OpenSpec change 派发给 agy（Google Antigravity CLI），流程与 `/dispatch:codex` 相同（派发 → 巡检 → 亲手验收 → `verify.md` → push → draft 评审请求）
  - lane 以 `agy --mode auto --settings <会话级 settings>` 启动：打开 agy 的 terminal sandbox、只信任 lane 的 worktree（无 trust 弹层）、`deny write_file(<主 checkout>)`，不写用户的 agy 配置；`launch` 先用不起 turn 的 `-p /config`、`-p /permissions` 回读，规则没生效或用户的 allow 规则覆盖主 checkout 就拒绝启动
  - goal 经 `/goal` 下达，skill 按名字点出；agy 没有可读的 goal 状态，巡检不出现 `goal_*`，`prompt --resume` 对 agy lane 拒绝
  - 只有 Auto 一种姿态：lane 的 git 在沙箱外由审查 agent 逐条放行（沙箱打不开 `.git`），`--strict` 与 yolo 都拒绝；审查 agent 放行过 push，发布前的 `lane_pushed_itself` 检查兜底
  - lane 改了 `.agents/`（`skills/`、`workflows/` 除外）或 `.gemini/` 后 `launch` 拒绝再启动，人审过后带 `--reviewed-config`
  - `doctor.sh --executor agy`：agy 版本、登录与模型（临时空目录里的 `-p /usage`、`-p /model`）、herdr 的 `antigravity-cli` 集成、`.agents/skills/` 里已提交的 apply skill、平台
  - 引擎：`project_config` 支持例外、`system_tmp` 只对 lane-guard 计算、`plan` 新增 `--strict` 以便提前拒绝；codex、omp 行为不变；`sync-engine.sh` 同步到 `agy/scripts/`

- **dispatch:omp**（新 Skill，`dispatch` 插件）：`/dispatch:omp` 把已 propose 的 OpenSpec change 派发给 omp（oh-my-pi），流程与 `/dispatch:codex` 相同
  - goal 随启动参数 `--goal` 下达，omp 一启动就开工；goal 状态从 omp 的 session 读（新增 `goal_dropped` 判定，与暂停一样只上报不恢复）；omp 没有配置锁，多条 lane 不用错开
  - lane 的边界：lane-guard（从 pi 版迁来，omp 经 pi 兼容层加载）的 OS 沙箱与写入守卫照旧；`read` 只收普通路径，网址、omp 的内部 URI（含 `skill://`，goal 改为直接写 apply skill 的路径）与无 `//` 的 scheme 一律拦下，`;` / `,` 列表逐个检查（omp 的 `read` 本来能在沙箱外联网、会修复 `https:/` 并拆开列表），`README.md:1-20` 这类行号选择照常可用；任何 `协议://` 写入也拦，`xd://` 设备与 MCP 工具因此调用不到；工具白名单 `read,bash,edit,write,goal` 加 `--no-pty --no-lsp`；`--approval-mode yolo` 只关掉 omp 自己的问人环节
  - omp 仍会在沙箱外拉起配置里的 MCP server，包括被派发仓库自带的 `.omp/mcp.json`——文档写明，派发不信任的仓库前先看一眼
  - `launch` 先等 pane 前台只剩 shell 再启动，启动命令没送达（没有 agent、前台是 shell）时清掉输入重试一次；返回时 omp 已在工作也算启动成功；记录 omp 的默认模型，`verify.md` 与评审正文写 omp 版本与模型
  - omp 退出后留在 pane 上的最后一帧判为 `exited`；`--strict` 的询问框（`↑/↓ navigate`）判为 `blocked`
  - 审查后加固（omp 与守卫）：`edit` 自己扫补丁文本，按它点名的每个文件检查（多文件补丁、缩进的头部、`MV`、`*** Move to:`、`rename`），认不出目标就拒绝；路径逐段解析软链并取磁盘上的拼写，经悬空软链或换大小写写到 lane 外会被拦；lane 改了 omp 启动时加载的项目配置（`.omp/`、`.claude/`、`mcp.json` 等，被 gitignore 的也算）后 `launch` 拒绝再启动，人审过后带 `--reviewed-config`；默认模型改读 `omp config get --json`，不受 `FORCE_COLOR` 影响
  - 审查后加固（沙箱，对 codex 无影响）：公共 `.git` 只放行 `objects`、`refs`、`packed-refs`、`reftable`、`logs`、`lfs` 与本 lane 的管理目录——此前主仓库的 `commondir` 与其他 lane 的管理文件可写，能让沙箱外的 git 执行任意配置；禁读名单加上 docker、kube、netrc、gh、glab、gcloud、azure、codex、omp 的凭据位置
  - `launch` 的重试只针对启动命令没送达：agent 起来过再退出（留下 resume 提示）不重试；重新启动时 pane 上残留的上一帧不再被当成新 agent 已退出
  - omp lane 的沙箱放开本机端口（`allowLocalBinding`，测试起本地服务）与 `/tmp`（仓库本身在 `/tmp` 下时不放，`launch` 报 `system_tmp`）；代价：lane 能连本机上开着的服务，绑 `0.0.0.0` 的测试服务运行期间局域网可达，能改删 `/tmp` 里别的程序的文件
  - `doctor.sh --executor omp`：omp 版本、默认模型及其是否可用、herdr 的 omp 集成、仓库是否提交了 apply skill（`.omp` / `.agents` / `.claude` 任一处）

- **dispatch:pi**（新 Skill，`dispatch` 插件）：`/dispatch:pi` 把已 propose 的 OpenSpec change 派发给 pi，流程与 `/dispatch:codex` 相同（派发 → 巡检 → 亲手验收 → `verify.md` → push → draft 评审请求）
  - lane-guard 扩展给出 lane 的边界：shell 在 sandbox-runtime（macOS Seatbelt / Linux bubblewrap）里跑，只可写 lane worktree、主仓库 `.git`（`hooks` / `config` 除外）、各包管理器缓存与 lane 私有临时目录，网络只放行公共包源与本机为 npm / pip / Go / Maven / Cargo 配置的源，沙箱起不来时一律拒绝；在沙箱里替不走代理的工具配好代理（Node `fetch`、JVM、Maven settings 与 `mvn` 包装）并固定 pnpm store，实测 pip、uv、npm、pnpm、bun、Go、Maven、Cargo 都能装依赖；`write` / `edit` 越界即拦，`--strict` 下改为问人且默认拒绝
  - goal 用固定版本的 `pi-codex-goal`（`-e npm:` 只为本次运行加载），项目信任用 `--approve`（只对本次运行生效）；不改用户的 pi 配置，lane 里关闭 MCP
  - 多条 pi lane 逐条启动、goal 逐条下达，彼此错开 4 秒；pi 抢配置锁失败时会带着 `unknown` 模型起来，`launch` 识别后自行重启一次
  - 发出的 prompt 会核对是否真的提交，只在输入框里正是刚发的文字时补一次回车；pi 的选择框等人时 herdr 仍报 `working`，巡检读 pane 改判为 `blocked`
- 审查后加固：pi lane 不能再改写 worktree 的 `.git` 指针与管理目录里的 `commondir` / `gitdir` / `config.worktree`（否则可让沙箱外的 git 执行仓库配置里的程序），`lane.py` 的 git 一律关闭 fsmonitor；pi 自带的 `read` / `grep` / `find` / `ls` 也执行禁读名单；npm 镜像的同域通配不再扩到 `*.com.cn` 这类公共后缀；`doctor.sh --executor` 缺值不再死循环；无模型重启前若首个 pi 停不下来就不再起第二个；旧版本留下、没有执行者字段的记录按 codex 处理
- `dispatch/sync-engine.sh`：把引擎从 `dispatch/codex/scripts/` 同步到其他执行者，`--check` 校验逐字节一致

### Changed

- **dispatch**：适配 openspec 2.x（2.3.0 实测）
  - apply skill 可以只装在家目录（`openspec init --scope global`）：`doctor` 新增 `repo.apply_skill`（`source` 为 `repo` / `user` / null，附路径），仓库里没提交、家目录里也没有才停下；旧的 `*_apply_skill_tracked` 保持原义
  - omp lane 在仓库里没有 apply skill 时，goal 写家目录那份解析后的绝对路径；哪里都读不到时 `launch` / `prompt` 拒绝，不再给出不存在的 `.omp/skills/...`
  - 收尾命令的 `/opsx:archive` 改为 2.x 的 `/openspec-archive-change`（注明 1.x 形式）；setup 里 openspec 的安装改为独立二进制，缺 skill 时给全局与项目级两条路

- **dispatch:codex** 0.3.0：执行者从 pi 换成 omp，`doctor.sh` 接受 `--executor codex|omp`；codex 的启动参数与 prompt 文本逐字节不变
- **dispatch:codex** 0.2.0：引擎改为执行者无关（`lane.py` 的 `EXECUTORS` 表）；`plan` / `create` / `launch` 需要 `--executor`，`doctor.sh` 接受 `--executor codex|pi`；执行者成为每条 lane 的属性（herdr 报告的 agent 类型 → 本机记录 → unknown），`status` 覆盖 codex 与 pi 的全部 lane，`list --table` 增加执行者列，新增 `unknown_executor` 判定；codex 的启动参数与 prompt 文本逐字节不变
- **skill-craft**：`check.py` 不再遍历 `node_modules` 与 `__pycache__`
- **peer**：精确示意图里，给读者讲清一个机制或流程的暖调编辑风图改由 editorial-diagram 画，其余仍走 open-artifact

## [0.7.0] - 2026-10-19

### Added

- **autoresearch**（新 Skill，新插件 `autoresearch`）：把一个可度量的长期目标交给会话之外的循环，几十轮无人值守地迭代
  - 循环是一个独立进程（`scripts/ar.py`，纯 Python 标准库，兼容 3.9），不依赖 Claude Code 会话：每轮组装 prompt → 拉起无状态 harness → 边界检查 → gate → score → commit → 判定 → 不是 keep 就 `git revert` → 记账 → 报告 → 判断停止
  - 四种结局：keep / discard / crash（改了锁定路径或 gate 失败，不打分）/ error（harness 或打分器坏了，不占 discard 配额）
  - git 当实验日志：每轮一个 commit（`--allow-empty`），失败的轮次 revert 而不是 reset，历史里留得住；空轮次不 revert
  - 打分器契约 `{score, version, details, remaining}`：自报版本，只在同版本内比较，换版本自动重测基线并在报告里换色带；`remaining` 是无状态 harness 的状态载体
  - 五种 harness：`claude`（`claude -p`，只接 Anthropic 模型，环境里有 `ANTHROPIC_BASE_URL` 时拒绝启动；`--max-turns` / `--max-budget-usd` 截断的轮次照常打分）、`codex`（`codex exec --json`）、`pi`（`pi --mode json`）与 `goose`（`goose run --output-format json`）——GLM 等第三方模型只走这两个，不加载使用者的全局 skill 和扩展，模型与凭据用工具自己的配置，runner 不传任何端点或 key——以及 `shell`（不调模型的命令，自测与自定义用）；工具做不到的上限（pi 的轮数与费用、goose 的费用）在启动前拒绝；超时杀整个进程组
  - 运行锁（同一研究同时只能有一个 run）、`research.json` 拼错的键拒绝而不是静默忽略、解析不了的 checkpoint 拒绝 run 而不是悄悄跳过
  - 账本在仓库旁的 `<research>.ar/`，`index.json` 可从 checkpoint 文件完全重建；报告是单文件 HTML（内嵌 JSON 与 Apache ECharts，离线可用），每轮开始和结束各生成一次；`serve` 子命令在固定的本地 URL 上提供同一页面，页面轮询 `/data.json` 原地刷新，`status` / `run` / `report` 的输出带 `url`；每轮的 diff 存为 `artifacts/<subject>/<checkpoint>/changes.patch`，报告里展开一轮就能看到改动和分数构成相对上一个最佳的变化
  - 四个示例研究：`example toy`（不需要模型，验证机制）、`example kata`（两 subject，先写用例再写实现）、`example compress`（有梯度：单文件纯 Python 编解码器压固定语料，分数 = 压缩字节 + 编解码器自身字节）、`example retrieval`（两级管线：召回率 / 召准率 → 选用率，held-out 打分，公开 / 隐藏差距即过拟合）；模板可带 `setup.py` 在生成时产数据
  - 需要 python3 ≥ 3.9、git ≥ 2.23，以及 `claude` / `codex` / `pi` / `goose` CLI 之一；目标仓库只多出一个 `autoresearch/` 定义目录和一条 `research/<name>` 分支

## [0.6.0] - 2026-09-19

### Added

- **skill-craft**（新 Skill，productivity-skills 插件）：写 skill，以及诊断、改造、体检写坏的 skill 和 prompt
  - 六条原则取代旧的五项检查清单：只给事实和约束、锚定思维不锚定行为、确定性的活进脚本、一个目录就是全世界、外部行为标日期和版本、对着现实测
  - `scripts/check.py`（纯标准库）做结构体检：frontmatter、跨目录链接、死链、孤儿文件、reference 成链、脚本语法、作者机器的绝对路径；只测量不判断，已对本机十余个真实 skill 校准误报
  - `references/antipatterns.md` 12 条反模式带 BAD/GOOD；`references/writing.md` 给从零写的结构决策
  - 明确记入品味类 skill 的例外：具体数值是承重的，不要当"过度详细"精简（v0.3.0 踩过）

### Removed

- **skill-audit**：由 skill-craft 取代。旧版只有审计清单、没有脚本、没覆盖结构与测试维度，且自身就是"怎么做"式的清单而非原则

## [0.5.0] - 2026-09-19

### Added

- **dispatch:codex**（新 Skill，新插件 `dispatch`）：把已 propose 的 OpenSpec change 派发给 codex，在 herdr 的隔离 worktree 里执行标准 apply
  - 每个 change 一条 lane，多个 change 并行；进度只认 OpenSpec 的 `tasks.md`，不引入私有状态协议
  - 默认姿态为 codex 的 `--approve-for-me`（自动审查 + 沙箱），`--strict` 可选，不提供 yolo
  - 调度者亲手重跑验收、写 `verify.md`、push 分支、开 draft 评审请求；merge / archive / 清理只打印命令
  - 评审请求不绑定 GitHub：`github.com` 用 `gh`，GitLab 用 `glab`，内部平台交给运行时里现有的 MR 工具或 skill（脚本交出与平台无关的交接包）；认不出的 host 只问一次，选择按 host 记住
  - 机械操作收在 `scripts/lane.py`（纯 Python 标准库），状态全部从 git + herdr + openspec 现查
  - 子命令 `status`（巡检）、`setup`（环境检测、征得同意后协助安装、上手与退出引导）
  - 目标仓库零安装物，卸载插件即退出
  - 需要 herdr、codex CLI、OpenSpec CLI，且 Claude Code 跑在 herdr pane 内

## [0.4.0] - 2026-06-25

### Added

- **md-image-rehost**（新 Skill，dev-skills 插件）：抽取 Markdown 里的图片，sharp 压缩后转存到自有阿里云 OSS/CDN（ali-oss），就地替换链接
  - 远程外链 + 本地相对路径图片默认都上传（`--skip-local` 仅处理远程）
  - GIF 取首帧静态图，适配阿里云 OSS「原图保护 + 仅样式访问」（动图 WebP 经样式会 `BadWebPImage` 400）
  - 对象键镜像源文件位置 `<项目名>/<md 相对路径>/<内容哈希>.<ext>`，`HEAD` 去重
  - 凭证走环境变量 / `~/.config/md-image-rehost.env` 自动加载，不入库
  - 需 Node.js ≥ 18，首次 `npm install`

## [0.3.1] - 2026-04-30

### Fixed

- **dark-luxury-editorial**: 回滚到 upstream 原始 skill 包内容（字节级一致），仅保留 `name` 字段重命名
  - 原因：v0.3.0 集成时用 skill-audit 做的"质量调优"（精简 non-negotiables、合并决策矩阵、软化约束词）实际跑了一次输出后用户反馈"效果不行"
  - 教训：美学/品味类 skill 的"过度详细"是 load-bearing，不要按 skill-audit 的反模式标准去精简
  - 移除 `agents/openai.yaml`（OpenAI Codex 平台元数据，对 Claude Code 无效）

## [0.3.0] - 2026-04-30

### Added

- **skill-audit**: 新增 Agent Skill/Prompt 质量审计 skill
  - 五项反模式检查：事实/推断混淆、行为锚定、过度详细、排他性分类、自由度匹配
  - 注册到 `productivity-skills` 插件组
- **dark-luxury-editorial**: 新增暗黑奢华杂志风网页生成 skill
  - 把旅行文本/路书/游记转成 React + Tailwind 编辑型网页
  - 8 个分主题 references（benchmark 视觉基线、brief→site 工作流、intent→行程规划、图片与音频管线、实现 recipes、editorial 文案、failure modes/QA、产品演进）
  - 注册到新增的 `design-skills` 插件组

## [0.2.0] - 2026-03-06

### Added

- **agent-team-setup**: 新增 Agent Teams 环境配置 skill
  - `SKILL.md`: 4 步向导（检测 → 配置 → 验证 → 指南）+ 子命令路由（doctor/enable/guide）
  - `scripts/doctor.sh`: 环境诊断脚本，检测 15 项依赖并输出 JSON 报告
  - `references/agent-teams-guide.md`: Agent Teams 使用指南和最佳实践
  - 注册到 `dev-skills` 插件组

## [0.1.0] - 2026-02-18

### Added

- **desktop-kit**: 将任意 Web App 打包为 macOS 桌面客户端（基于 Wails v2）
- **session-insights**: 分析 Claude Code 会话数据，生成带 Mermaid 图表的 Markdown 洞察报告
- 初始化 marketplace.json，拆分为 `dev-skills` 和 `productivity-skills` 两个插件组

# Design

## Context

![peer 架构](assets/peer-arch.png)

动机见 proposal.md「Why」，要求见 `specs/peer-chat/spec.md`。这里只记影响做法的事实与取舍。

**约束**：skill 目录自包含（不引用 `dispatch/` 的任何文件）；不改用户的工具配置（`~/.codex/config.toml`、agy settings、omp 配置）；不替用户安装或登录任何东西；面向个人使用，不做多用户 / 团队级的隔离。

### 已实测的事实（2026-11-28，macOS；acpx 0.23.0，codex-plugin-cc 1.0.4，codex-cli 0.172.0，@agentclientprotocol/codex-acp 1.13.1，agy 1.5.18，omp 18.16.0 + glm-5.3）

| # | 事实 |
|---|---|
| F1 | `agy acp`、`omp acp` 是原生 ACP stdio server；`initialize` 握手均返回 protocolVersion 1、`loadSession`、`resume`、image prompt。acpx 内置的 `antigravity` 指向另行分发的 `agy_acp_server.par`、内置 `pi` 指向 pi-acp，都不是本机这两个，所以用 `--agent 'agy acp'` / `--agent 'omp acp'`。两者都复用已有登录 |
| F2 | 用 `--agent` 时续聊要写 `prompt -s <name>`（`acpx --agent X -s` 报 unknown option）；会话按 (agent 命令, cwd, name) 定位。agy、omp 的命名会话续聊后都能复述上一轮（omp 于 2026-11-29 补测） |
| F3 | codex-acp 1.13.1 写入不发 `request_permission`：mode `agent` 与 `read-only` 都能写 cwd；写 cwd 与 /tmp 之外才请求许可，被拒后整轮 cancel。`CODEX_CONFIG` 内联的 permission profile 不出现在 mode 列表里。`approvals_reviewer` 的影响没有有效结论（那次在 /tmp 里测，/tmp 本来就可写） |
| F4 | codex-companion `task`（不带 `--write`）走 `sandbox: read-only`：读正常；编辑工具、cwd 内 shell、/tmp 写入全部被拦；本轮不中断、如实报告。没有按 id 续聊；`--resume-last` 取该工作区最近的 task，设了 `CODEX_COMPANION_SESSION_ID`（Claude 会话里会设）时只看本会话的，该工作区有 task 在跑时拒绝（读源码 1.0.4）。`task --json` 输出 `threadId`、`rawOutput`，`--prompt-file` 读文件 |
| F5 | agy `--deny-all` 下一次拒绝后整轮不再输出文本（acpx exit 5）；它没有列目录 / 搜索工具，查结构靠 `run_command`，所以 deny-all 会让它白跑 |
| F6 | `agy acp --sandbox` 的沙箱拦得住对 cwd 的写入（cwd 是不是 git 仓库都一样）；此前"能写 git 仓库"的结论是错的：transcript 显示两次都是先被拦、再带 `BypassSandbox: true` 重试，由 acpx 的 `defaultAction: approve` 放行 |
| F7 | agy 的 `run_command` 可带 `BypassSandbox: true`（dispatch-agy 的 A10 已记录）；许可请求的 kind 仍是 `execute`，只有 `rawInput` 里有这个字段 |
| F8 | omp 在 acpx 声明 fs / terminal 能力时，把写文件委托给 `fs/write_text_file`、把 bash 委托给 `terminal/create`，由 acpx 进程代做 |
| F9 | 出图：codex 的 image_gen 在只读沙箱里照样工作，图在 `~/.codex/generated_images/<thread_id>/`；agy 经 `image-generator` 子 agent 出图，在拒绝 edit 的姿态下也能出，图在 `~/.gemini/antigravity-cli/brain/<ACP sessionId>/`；两家都能在同一会话里改图。agy 在 2026-11-28 出了 3 张后遇到 429，上限未知 |
| F10 | 同一张中文架构图交给 baoyu-design：agy / omp / Claude（`claude -p`）走 HTML + headless Chrome，codex 在 workspace-write 沙箱里起不了 Chrome、改用 Pillow 画；四张目视中文都正确、观感相当。中文封面交给 codex：原生 image_gen，约 1.5 分钟，标题正确 |
| F11 | baoyu-design 已改名 `JimLiu/open-artifact`（2026-11-28 最新 v0.18.0），形态从 skill 变成插件（MCP 工具 + daemon + hooks），按 agent 分别安装：Claude Code 走 `claude plugin marketplace add` + `claude plugin install open-artifact@open-artifact`；Codex 走 `codex plugin marketplace add`；agy 走 `agy plugin install`；omp 走 `omp plugin install npm:omp-open-artifact`；也可只拷 `codex/skills/open-artifact/` 到 skill 目录。本机只有 `~/.codex/skills/baoyu-design`（2026-08-25 的旧版） |
| F13 | (2026-11-29) `sandbox-exec -f <profile> agy acp` / `omp acp`，profile 为 `(allow default)(deny file-write* (subpath "<repo 真实路径>"))`，acpx 带 `--approve-all --no-fs --no-terminal`：两家读文件、`git log` 正常，shell 与编辑工具写仓库全部 EPERM（omp 换 tee / dd / python / cp 也不行）；不加 `--no-fs --no-terminal` 时 omp 经 acpx 写成功。命名会话在这个姿态下能续聊 |
| F14 | (2026-11-30, open-artifact 0.19.0) agent 侧没有导出动作：`snapshot` 带编辑器边框，干净的 PNG 要人在页面 Share → Export；没有 `{{}}`、`dc-import` 的静态画板可以直接用 headless Chrome 截 `.dc.html`，得到与画板同尺寸的图。会话没加载它的 MCP 时走 `open-artifact.mjs artifact '<json>'` |
| F12 | `npm install -g acpx` 走 npmmirror 时元数据 15 秒拉不完，改官方 registry 几秒装好 |

## Goals / Non-Goals

**Goals:**
- 一条命令把一份 brief 发给一家或几家 peer，拿回文本或图片，目标仓库写不进去。
- 确定性的活（拼命令、沙箱、状态比对、找图）在脚本里，skill 文本只讲判断：何时找谁、brief 怎么写、结果怎么用。

**Non-Goals:**
- 不给 peer 写仓库的能力；要改代码走 dispatch。
- 不保护目标仓库以外的路径、不限网络、不防恶意：沙箱只为挡住误写。
- 不支持 macOS 以外的 agy / omp 调用。
- 不自己实现 ACP 客户端；不负责安装 acpx、open-artifact、各家 CLI。

## Decisions

### D1 独立 skill `peer/`，不并入 dispatch
dispatch 的身份是"tasks.md 是唯一进度记录"，lane / 验收 / 发布全围绕它；peer 一问一答、没有进度、不验收。并进去会让 `lane.py` 的每个状态判断多一个分支。另起目录也符合"目录自包含"。备选：在 dispatch 里加 `--freeform`——否决，理由同上。

### D2 传输：codex 用 codex-plugin-cc，agy / omp 用 acpx
codex 走 acpx 管不住写入（F3），而用户已装的 codex-plugin-cc 只读沙箱一次测通（F4）。agy、omp 原生说 ACP（F1），acpx 给了会话、权限策略、NDJSON 输出。备选：三家都用各自的 `-p` 无头模式自己拼——否决，要自己处理每家的会话 id、输出格式和权限，acpx 已经做了。备选：codex 也走 acpx——否决（F3）。代价：codex 只能续"当前仓库最近的会话"（F4），spec 已按此写。

companion 脚本的位置随插件版本变（`~/.claude/plugins/cache/openai-codex/codex/<version>/scripts/codex-companion.mjs`），脚本按版本号取最新的一个；找不到就报 codex 不可用并提示装 codex-plugin-cc。

### D3 只读靠 OS 沙箱，不靠许可回调
codex 用 companion 的只读沙箱（F4）。agy、omp 用同一招：`sandbox-exec` 包住整个 ACP 进程，profile 禁止写目标仓库的真实路径与它的 git common dir；acpx 带 `--approve-all --no-fs --no-terminal`（F13）。许可全放行是有意的：拒绝会让 agy 整轮没有文本（F5），而写入已经由内核挡住。

| peer | 调用 |
|---|---|
| codex | `node <companion> task --json --cwd <repo> --prompt-file <brief>`，续聊加 `--resume-last` |
| agy / omp | `acpx --cwd <repo> --approve-all --no-fs --no-terminal --format json --agent "/usr/bin/sandbox-exec -f <profile> <agy\|omp> acp" exec -f <brief>`，续聊用 `sessions ensure --name` + `prompt -s` |

profile 放 `~/.cache/peer/`，文件名由仓库路径的 hash 决定：agent 命令是 acpx 会话键的一部分（F2），路径必须稳定。每条命令在启动任何 peer 之前在沙箱里对仓库试写一次，写得进去就拒绝启动。备选：acpx 权限策略（否决：区分不出 bypass，F7）；srt（否决：多一个 npm 依赖，这里只要一条规则）；调用后自动还原（否决：见 D4）。

### D4 状态比对只报告
调用前后各取一次 HEAD 与 `git status --porcelain=v1 -z -uall`，并记下每个脏路径的大小与 mtime（否则看不出已脏文件又被改）。有差异就列出路径，不删除、不还原：一次调用要几分钟，期间的改动可能来自用户或 Claude，删掉就找不回来。多家并行时在一个进程里并发、外面只包一次比对。目标不是 git 仓库时跳过并注明，沙箱照样保护该目录。

### D5 出图：按类型路由，只读姿态出图，按证据取图
- 要逐字准确、可编辑的图：Claude 自己用 open-artifact。Claude 侧没有时给出安装说明由用户决定，这期间可交给 codex。
- 概念插图 / 封面：交给 codex，agy 备选。两家都用 D3 的只读姿态（F9），不需要 `--write`。
- cwd 是 `~/.cache/peer/draw/<peer>-<session>/`（默认时间戳加进程号）；上一次成功后会留下标记，再用同名 `--session` 即在同一会话里改图。
- 取图：只认调用开始之后写入、位于 scratch、`generated_images/<本次 threadId>/` 或 `brain/<本次 sessionId>/` 的图片。回复里点名的路径一个都不在其中就判失败。由 Claude 看图、拷到文档旁边、写引用。

### D6 一个纯标准库脚本 `scripts/peer.py`
子命令：`doctor`（检测 node / acpx / codex-plugin-cc / agy / omp 的版本与登录、Claude 侧 open-artifact 是否可用，缺什么给出用户自己执行的命令）、`ask <peer…> [--session NAME] [--repo PATH] -f BRIEF`（文本调用，含 D4 比对；codex 的 `--session` 只接受 `last`）、`draw <codex|agy> [--session NAME] [--repo PATH] -f BRIEF`（D5；`--repo` 是要保护的仓库，默认当前目录）。每个子命令输出一个 JSON：每家的回答文本、退出码、耗时，以及比对结果或图片候选。Python 3.9 可跑，不引第三方包。备选：bash 脚本——否决，JSON 处理与并发麻烦。

### D7 brief 是 skill 的主体
SKILL.md 的大部分篇幅讲 brief：对方看不到对话，所以材料要内联或给绝对路径；写明要什么形状、多长；要反对意见就明说并给出角色；明确"不要修改文件"；图片 brief 写逐字的标签文字与比例。结果怎么用：逐条说采纳与否；某家没返回文本要说出来（F5）。

## Risks / Trade-offs

- [`sandbox-exec` 被 Apple 标为弃用，将来可能失效] → 启动前试写自检，失效即拒绝启动，不会静默放开。
- [许可全放行，仓库外路径与网络不受限] → 写进 SKILL.md 与 known-behaviors；brief 要求不改任何文件；只对自己的仓库用。
- [用户把 agy 的 `enableTerminalSandbox` 打开后，沙箱嵌套的行为没测过] → known-behaviors 列为未验证。
- [acpx 还没到 1.0] → `doctor` 报告版本，与实测不同时提示。
- [companion 是插件内部脚本] → 只用 `task` 与 `setup`；找不到就报 codex 不可用。
- [agy 生图额度有限] → 只作备选，429 时如实报告、建议改用 codex。

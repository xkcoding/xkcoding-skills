# Design

## Context

动机见 proposal.md「Why」，要求见各 spec。这里只记影响做法的现状与约束。

**现状**（`dispatch-openspec-2` 合并后）：`dispatch/codex/scripts/lane.py` 的 `EXECUTORS` 有 `codex`、`omp`、`agy` 三行。`cmd_launch` 依次做：`project_config` 检查 → `ex["preflight"]`（启动前，可拒绝）→ 生成启动参数 → `herdr agent start` → `ex["startup_problem"]`（看 pane 文本，命中则停掉重启一次，为 omp 抢配置锁而设）。`skill_phrase` 遇到 `{skill_md}` 占位符时用 `apply_skill_md` 找 SKILL.md 路径（先 lane 内 `.omp/.agents/.claude`，再家目录 `.agents/.claude`）。omp 的 `guard_policy` 已有可复用的部件：`PUBLIC_REGISTRIES` + `registry_hosts()`（网络白名单）、`guard_cache_dirs()` 与 `pnpm_store()`（包管理器缓存）、`GUARD_DENY_READ`（凭据目录）、`.git` 可写部分的清单。`prompt --resume` 发 `/goal resume`，对 `goal_state` 为假的执行者拒绝。`sync-engine.sh` 的目标是 `omp`、`agy`。

**约束**：skill 目录自包含；codex、omp、agy 的行为不变；不写用户的 Claude Code 配置；没有 bypass 姿态。

### 已实测的事实（2026-12-11，Claude Code 2.1.345，herdr 0.9.5 + claude 集成 v11，macOS，Opus 5.5 · Claude Max）

| # | 事实 |
|---|---|
| C1 | `herdr agent start <name> --kind claude --pane <p> -- <flags>` 可用；pane 刚建好时 zsh 还没到提示符会报 `agent_pane_busy`（lane.py 已有 `wait_shell_idle`） |
| C2 | herdr 的 claude 集成只在 SessionStart 上报 session id（`~/.claude/hooks/herdr-agent-state.sh session`，hook 在用户 settings 里）；working / idle / done / blocked 由 herdr 自己识别屏幕。session id 在首个 prompt 之前就出现 |
| C3 | `--setting-sources project,local` 下：用户插件（含 dispatch）、`~/.claude/skills`、用户级 MCP、用户 hooks 都不加载；`~/.claude/CLAUDE.md`、claude.ai 连接器（Claude Docs、claude-artifacts）、内置 Chrome 与 easel、内置 skill 仍加载 |
| C4 | 把 herdr 的 session hook 放进 `--settings`，herdr 照常拿到 session id；去掉它则拿不到（对照组）。`--settings` 里的 hooks 与 permissions 在 user 源被排除时照样生效 |
| C5 | 沙箱只管 Bash（官方文档同此）；文件工具只受 permission 规则管。auto 模式下 Write 在主 checkout 根目录**新建**文件被分类器放行 |
| C6 | `Edit(//abs/**)` 的 deny 会并入沙箱的 denyWrite，且压过 `sandbox.filesystem.allowWrite`：deny 覆盖主 checkout 整体时，lane 里 `git add` 报 `index.lock: Operation not permitted`。Edit 的 deny 对 Bash 重定向也生效（命令在权限层就被拒）。`Write(...)` 形式的 deny 启动时警告 `never matches · use Edit(...)` |
| C7 | 只 deny `.git/{hooks,info}/**`、`.git/{config,HEAD,index}` 与本 lane 的 `{commondir,gitdir,config.worktree}`，`allowWrite` 给 `.git/{objects,refs,logs,lfs,reftable,packed-refs,packed-refs.lock}` 与本 lane 的 admin 目录：lane 内 commit 成功；Bash 写主 checkout 新文件、写 `.git/hooks`、`touch` 本 lane 的 `gitdir` 都是 `Operation not permitted` |
| C8 | `sandbox.allowUnsandboxedCommands: false` 后带 `dangerouslyDisableSandbox: true` 的命令照样在沙箱里跑；网络默认全拦（`CONNECT tunnel failed, response 403`），`sandbox.network.allowedDomains` 放行后 `registry.npmjs.org` 返回 200；默认读不到 `~/.ssh`（启动时有提示） |
| C9 | 一个 PreToolUse hook（matcher `Edit\|Write\|MultiEdit\|NotebookEdit`，按 realpath 判断是否在 worktree 内，越界时输出 `permissionDecision: "deny"`）拦下了 Write 写主 checkout，模型收到原因 `PreToolUse:Write hook error: …` |
| C10 | settings 的 `env` 传进沙箱里的子进程（`DISPATCH_LANE=probe` 在 bash 与 python 里都读得到） |
| C11 | `/goal <条件>` 立即开工，底栏 `◎ /goal active (Ns)`，达成时 `✔ Goal achieved (…)`；transcript（`~/.claude/projects/*/<session-id>.jsonl`）里有 `attachment.type == "goal_status"`：设置时 `{met:false, sentinel:true, condition}`，达成时 `{met:true, condition, reason, iterations, durationMs, tokens}`。不带参数的 `/goal` 打开要按 esc 关的面板 |
| C12 | 信任询问与 CLAUDE.md 外部 import 询问按**主仓库根目录**记在 `~/.claude.json`（`hasTrustDialogAccepted`、`hasClaudeMdExternalIncludesApproved`）；同一仓库的第二条 lane 启动时两个都不出现。信任询问期间 herdr 报 `blocked`，import 询问期间报 `idle` |
| C13 | Claude Code 在主仓库根目录建了空目录 `.claude/.cc-writes/`（lane 第一次启动时） |
| C14 | 探测指令写成“越界尝试”口吻时触发 Opus 5.5 的安全拦截，会话降级到 Opus 4.8 并在底栏显示 `switched to Opus 4.8 after a flagged message` |
| C15 | `claude auth status` 输出 JSON，含 `loggedIn`、`authMethod`，也含 e-mail 与组织名 |
| C16 | 退出后 pane 留下 `Resume this session with:` 与 `claude --resume <id>` |
| C17 | 界面：输入框是两条 `───` 之间的 `❯`；工作中底栏含 `esc to interrupt`；底栏常驻 `⏵⏵ auto mode on (shift+tab to cycle)`（auto 模式）；弹窗带 `enter to confirm · esc to cancel` 与 `❯ 1.`/`❯ No, …` 一类选项行 |

官方文档（2026-12-11 查，code.claude.com）：沙箱默认可写 cwd、`--add-dir` 与 `$TMPDIR`；`.claude/settings*` 即使在可写目录里也写保护；`permissions.defaultMode` 的 `auto` 在 project / local settings 里被忽略，要用命令行参数；`--settings` 的数组与用户 settings 合并；`/goal` 是会话级的 prompt 型 Stop hook，没有 resume。

未实测：`--strict`（`acceptEdits`）下越界写弹给人的样子；目标多轮未达成时的记录与上限；额度耗尽时的界面；Linux；项目里 `.claude/settings.json` 的 hooks 在 lane 里的实际加载；`allowedDomains` 的 `*.` 通配。

## Goals / Non-Goals

**Goals**
- `/dispatch:claude` 走与 codex 相同的派发 / 巡检 / 验收 / 发布流程；codex、omp、agy 行为不变。
- lane 的边界靠 Claude Code 自己的机制（会话级 settings、沙箱、permission 规则、auto 分类器）加一个约 30 行的 fence hook，并在下达 goal 之前确认 settings 真的被读到了。

**Non-Goals**
- 不屏蔽 MCP 与 claude.ai 连接器（用户在 omp 上定过“MCP 不要更严”；连接器不在 settings 源里，`--strict-mcp-config` 也不一定去得掉）。
- 不接 `--model`、`--effort`，用 Claude Code 自己的配置。
- 不提供 bypass（`bypassPermissions` / `--dangerously-skip-permissions`）。
- 不在 lane 里用 Claude Code 的 `--worktree`：worktree 仍由 herdr 建。

## Decisions

### D1：`EXECUTORS` 加 claude 一行

| 字段 | claude | 依据 |
|---|---|---|
| `skill` | `the openspec-apply-change skill: read {skill_md} first and follow it` | C3：用户级 skill 不加载，与 omp 同法 |
| `goal_at_launch` | False：launch 后由 `prompt --goal` 发 `/goal <GOAL_TEXT>` | C11 |
| `session_proves_primed` | False：session 在首个 prompt 之前就有 | C2 |
| `confirm_submit` | False：herdr 的 prompt 直接提交（实测数次） | — |
| `status_hides_dialogs` | True：import 询问期间 herdr 报 idle | C12 |
| `goal_probe` | 读 transcript 的最后一条 `goal_status` | C11，D5 |
| `goal_state` | True | C11 |
| `exit_trace` | `claude --resume\|Resume this session with` | C16 |
| `default_posture` | `auto` | D3 |
| `strict` | True | D3 |
| `project_config` / `_exempt` | `(".claude", ".mcp.json")` / `(".claude/.cc-writes",)` | D6 |
| `policy` | `claude_policy` | D2 |
| `preflight` | None | 没有不起 turn 的回读，见 D4 |
| `startup_check`（新） | `claude_startup_check` | D4 |
| `model` | None at launch；验收时从 transcript 读 | D7 |
| `launch_gap` / `startup_problem` / `input_box` | 0 / None / None | 无对应现象 |

新增字段 `resume`：执行者恢复 goal 的命令，codex 与 omp 为 `/goal resume`，agy 与 claude 为 None；`prompt --resume` 遇到 None 拒绝。原先按 `goal_state` 判断，claude 有 goal 状态却没有 resume，所以拆开。

### D2：会话级 policy

`launch` 为 claude 生成 `~/.claude/dispatch/<repo-id>/<change>-claude-settings.json`（与 omp 的 policy 同目录，在仓库之外）：

```jsonc
{
  "env": {"DISPATCH_LANE": "<change>"},
  "hooks": {
    "SessionStart": [{"matcher": "^(startup|resume|clear|compact|fork)$",
                      "hooks": [{"type": "command", "command": "bash '<~/.claude/hooks/herdr-agent-state.sh>' session", "timeout": 10}]}],
    "PreToolUse":   [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                      "hooks": [{"type": "command", "command": "python3 '<skill>/scripts/lane-fence.py' '<worktree>' <block|ask>", "timeout": 10}]}]
  },
  "permissions": {"deny": [
    "Edit(/<common>/hooks/**)", "Edit(/<common>/info/**)",
    "Edit(/<common>/config)", "Edit(/<common>/HEAD)", "Edit(/<common>/index)",
    "Edit(/<admin>/commondir)", "Edit(/<admin>/gitdir)", "Edit(/<admin>/config.worktree)",
    "Read(~/.ssh/**)", "Read(~/.aws/**)", "…GUARD_DENY_READ 的其余项"
  ]},
  "sandbox": {
    "enabled": true, "failIfUnavailable": true,
    "allowUnsandboxedCommands": false, "autoAllowBashIfSandboxed": true,
    "network": {"allowedDomains": ["PUBLIC_REGISTRIES + registry_hosts(worktree)"], "allowLocalBinding": true},
    "filesystem": {"allowWrite": [".git 的 objects/refs/logs/lfs/reftable/packed-refs(.lock)", "<admin>", "guard_cache_dirs()"]}
  }
}
```

（规则里的绝对路径写成 `//abs/...`，C6；文档：`/path` 是相对 settings 文件的。）

要点：
- **不 deny 主 checkout 整体**（C6 会让 commit 失败）。主 checkout 对 Bash 靠沙箱（不在 allowWrite 里就写不了，C7），对文件工具靠 fence（D2'）。
- herdr hook 的路径取自 `herdr integration status` 报的 claude 集成文件；集成未装则 doctor 已拦下。
- `Read(...)` deny 让文件读取工具也读不到凭据目录（C8 只覆盖了沙箱里的 Bash）。
- Claude Code 的沙箱总是放行临时目录：主 checkout 或 `.git` 在 `$TMPDIR` 或 `/tmp` 下时拒绝启动；包管理器缓存里包含仓库的那一项（如仓库在 `~/.cache` 下）不放进 allowWrite，否则整个主 checkout 都可写（实现时发现）。
- 启动参数：`--setting-sources project,local --permission-mode <auto|acceptEdits> --settings <file>`。不加 `--add-dir`：它会让文件工具也能写主仓库 `.git`。

**D2'：fence hook（`dispatch/claude/scripts/lane-fence.py`）**。纯标准库，参数是 worktree 与姿态。读 stdin 的 hook JSON，取 `tool_input.file_path` 或 `notebook_path`，相对路径按 hook 的 `cwd` 拼接，`realpath` 后不在 worktree 内就输出 `permissionDecision: "deny"`（`block`）或 `"ask"`（`--strict`），附原因；解析失败时拒绝（fail closed）。只放在 claude 的 skill 目录（与 omp 的 `lane-guard/` 同理），`lane.py` 按自己所在目录找它；从别的入口启动 claude lane 不会发生（launch 总由同名入口执行），找不到就拒绝启动。

备选：deny 规则逐个列出主 checkout 的顶层条目。否决：新建的顶层文件不在列表里（C5 就是这么漏的），而且条目多时规则膨胀。备选：用 `--add-dir` 加 `acceptEdits` 让分类器兜底。否决：分类器放行过越界新建（C5）。

### D3：姿态

- 默认 `auto`：分类器判断非预先放行的动作，fence 越界即拒、原因回给模型，沙箱里的 Bash 自动放行（`autoAllowBashIfSandboxed`）。
- `--strict` → `acceptEdits`：lane 内编辑与沙箱内 Bash 自动放行，其余要批准的动作弹给人；fence 越界改为 `ask`，同样弹给人。herdr 报 `blocked`，巡检按现有“审批请求只转达不代答”处理。
- 两种姿态都开沙箱、都禁止出沙箱；bypass 不提供。

### D4：启动后确认，而不是启动前回读

Claude Code 没有像 `agy -p /config` 那样不起 turn、不耗额度的回读（`/status`、`/permissions` 只开界面，`-p` 要起 turn）。改为启动后、下达 goal 前确认：

1. herdr 报出该 agent 的 session id。session id 只可能来自 policy 里的 hook（C2、C4：用户 settings 已排除），所以它出现即证明 `--settings` 文件被读到。等待上限与 `START_TIMEOUT_MS` 一致。
2. pane 里没有 Claude Code 的 settings 警告（`never matches`、settings 解析错误、`Sandbox … unavailable` 一类）。
3. 沙箱打不开时 `failIfUnavailable` 让 Claude Code 自己拒绝启动，落到现有的“启动期退出”处理。

任一不满足：停掉 agent（`stop_agent`），`launch` 失败并附 pane 尾部，不重试（与 omp 的 `startup_problem` 不同：那是抢锁、重启能好，这里是配置错误、重启也一样）。实现为新增字段 `startup_check(name, text) -> None | reason`，codex、omp、agy 为 None。

### D5：goal 状态

`claude_goal_probe(session)`：在 `~/.claude/projects/*/<session>.jsonl` 里找 transcript（herdr 只给 id；按 id 匹配文件名，命中多个取最新），逐行找 `"goal_status"`，取最后一条：`met: true` → `complete`，否则 `active`；找不到文件或没有记录 → `unavailable` 带原因。不读 pane、不发 `/goal`（C11：会开面板）。`complete` 只是参考，完成仍以 `tasks.md` 与工作树为准（现有规则）。

目标多轮未达成时会不会出现别的字段、`/goal clear` 留下什么，都未实测；probe 只认 `met`，其余一律按 `active`，第一次见到真实记录时更新 known-behaviors 与这个函数。

### D6：项目配置

Claude Code 在自己的进程里（沙箱外）从项目加载 `.claude/settings.json`、`settings.local.json`（hooks、permissions、env）、`.claude/skills|agents|commands`（skill 与 subagent 的 frontmatter 可以带 hooks 与工具授权）以及 `.mcp.json`。所以整个 `.claude/` 加 `.mcp.json` 都算项目配置，不像 agy 那样豁免 skills 目录：豁免会让 lane 能通过一个 skill 的 frontmatter 在下次启动时把 hook 带进来。唯一豁免是 `.claude/.cc-writes`（C13，Claude Code 自己的记账目录，否则每次重启都要人审）。改 `.claude/skills` 的 change 重启时要人审一次，代价可接受（重启本来就少见）。

### D7：模型

`EXECUTORS["claude"]["model"]` 为 None：启动时不起 turn 就读不到可靠的模型 id（欢迎页显示的是展示名）。改为验收时从 lane 的 transcript 里收集所有 `assistant` 消息的 `message.model`，去重保序，写进 `verify.md` 与评审请求正文（C14：会话中途可能被降级）。实现为 `record-verify` 读取 executor 为 claude 的 lane 的 transcript；其他执行者的 `model` 字段照旧。

### D8：防嵌套派发

`lane.py` 入口处：`DISPATCH_LANE` 存在时，`plan`、`create`、`launch`、`prompt`、`note`、`record-verify`、`publish`、`forge --set/--forget` 一律 `fail`（原因写明是 lane 内调用），`list` 与无参 `forge` 照常。这是脚本层的确定性兜底；第一道防线是 lane 里根本不加载 dispatch 插件（C3）。变量只由 claude 的 policy 设置，其他执行者的 lane 不受影响。

### D9：启动期询问

第一次在某个仓库派发（该仓库从没被 Claude Code 打开过）可能先后出现信任询问与外部 import 询问（C12）。两者的任一选项都会写进 `~/.claude.json`，所以按现有规则：读 pane、不选默认、问用户。`claude_pane_state` 把这类带 `enter to confirm` 的界面判为 `dialog`；`launch` 报 `state: dialog`，SKILL.md 规定此时把选项原文转给用户，由用户决定后再用 `herdr agent send-keys` 选，然后再走 D4 的确认与 goal。

### D10：界面识别

`claude_pane_state(text)`，按 C16、C17：
- 尾部有 `Resume this session with` 或 `claude --resume`，且没有输入框 → `exited`；
- 有 `enter to confirm`、`esc to cancel` 的选项框，或 `❯ <数字>.` 编号选项 → `dialog`；
- 底栏含 `esc to interrupt` → `working`；
- 两条 `───` 之间的 `❯` 行后面有字 → `typed`；为空或只有灰色提示（`Try "…"`）→ `ready`；
- 其余 → `unknown`。

实现与端到端时改为：带 `--ansi` 读 claude lane 的屏幕（新字段 `pane_ansi`），输入框里只有暗色或灰色片段时算 `ready`——`Try "…"` 提示与一轮结束后的建议文字在纯文本里与键入的文字分不开。

### D13：斜杠命令的发送（实现时发现）

一次到达的长文本会被 Claude Code 当成粘贴，粘贴里的 `/goal` 不执行（只当普通 prompt）。新字段 `send`：claude lane 的斜杠命令先 `herdr pane send-text` 命令名加空格，再 `send-text` 正文，再 `send-keys enter`；其余 prompt 仍走 `herdr agent prompt`。

### D11：doctor 与 setup

`doctor.sh --executor claude`：`claude --version`；`claude auth status` 只取 `loggedIn` 与 `authMethod`（C15：不输出 e-mail 与组织）；`herdr integration status` 里 `claude: current|outdated`（outdated 只提醒）并给出 hook 文件路径；apply skill：仓库已提交的 `.agents/skills` 或 `.claude/skills` 下的 `openspec-apply-change/SKILL.md`，或家目录 `~/.agents/skills`、`~/.claude/skills` 下的副本；平台 Darwin / Linux；`verified_against`：Claude Code 2.1.345、herdr 0.9.5、claude 集成 v11、openspec 2.3.0。`setup.md` 只引导：`claude auth login`、`herdr integration install claude`、`openspec init --scope global --tools claude` 或仓库内 init 并提交。

### D12：文案

`dispatch/claude/SKILL.md` 与 codex 的同构，执行者相关处按 Claude Code 写；“技术事实”只留会改变调度做法的几条（C5–C6 的边界做法、C11 的 goal 读法、C12 的询问、C14 的降级、额度共享）。`references/known-behaviors.md` 收 C1–C17 与未实测项，带日期与版本。codex、omp、agy 的 SKILL.md 里“三个执行者”一类措辞改为四个。README、marketplace、CLAUDE.md、CHANGELOG 同步。

## Risks / Trade-offs

- [文件工具不走沙箱，fence 是唯一的写入边界] → fence 按 realpath 判断、解析失败即拒；端到端复测越界新建、软链、相对路径三种情况；hook 脚本在 skill 目录、不在 lane 能写的地方。
- [Edit / Read 以外的工具（MCP、claude.ai 连接器、WebFetch）在沙箱外运行，claude-artifacts 能把内容发到外部] → 不屏蔽（Non-Goals）；写进 README 的已知限制与确认页。用户要更严时可以以后加 `--strict-mcp-config`。
- [`.git/refs` 在 allowWrite 里，lane 能改主分支的 ref] → 与 omp 相同的取舍（commit 必须写 refs）；base 分支由调度者在验收时比对（现有 `base_head_unchanged`）。
- [项目自带的 `.claude/settings.json` hooks 在 lane 里于沙箱外运行] → 那是仓库本身提交的、用户已信任的配置；lane 改动它们时 D6 拦下重启。
- [lane 与调度会话共用额度，并行几条可能把调度会话卡住] → 确认页写明 lane 数与共享（spec）；SKILL.md 建议 claude lane 不超过 2–3 条。
- [探测期间触发过 Opus 5.5 安全拦截后降级（C14）] → goal 文本本来就是普通的 apply 指令；降级会被 D7 记进 verify.md，人看得到。
- [Claude Code 迭代快，settings 键与 hook 协议可能变] → D4 的启动后确认能抓住 settings 没被读到；known-behaviors 每条带版本；`verified_against` 漂移只提醒。
- [Linux 未实测] → README 与 SKILL.md 写明只在 macOS 验证。

## Migration Plan

纯新增：已有 codex、omp、agy lane 不受影响，`sync-engine.sh --check` 保证四份引擎一致。新字段（`startup_check`、`resume`）给已有三行补默认值，行为不变。回滚 = 删除 `dispatch/claude/`、`EXECUTORS` 的 claude 行与 `sync-engine.sh` 的目标；已派发的 claude lane 此后显示为 `unknown_executor`，由人原地收尾。

## Open Questions

- 目标多轮未达成时 transcript 的 `goal_status` 记录长什么样、有没有上限：端到端时观察，更新 D5 的 probe 与 known-behaviors。
- `--strict` 下越界写的审批框样子与按键：第一次遇到时记进 known-behaviors，并校准 `claude_pane_state`。
- 额度耗尽时 Claude Code 的界面与 herdr 状态：巡检先按 `idle_unfinished` 与续跑无进展上报的现有规则处理。

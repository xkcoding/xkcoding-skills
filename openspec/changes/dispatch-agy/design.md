# Design

## Context

动机见 proposal.md「Why」，要求见各 spec。这里只记影响做法的现状与约束。

**现状**（`dispatch-omp-sandbox-ergonomics` 合并后）：`dispatch/codex/scripts/lane.py` 的 `EXECUTORS` 有 `codex`、`omp` 两行。`cmd_launch` 里 `ex["policy"]` 同时决定两件事：生成策略文件、计算 `system_tmp`（只对 lane-guard 有意义）。`project_config` 是一组名字，按"等于或以 `名字/` 开头"匹配，不支持例外。`cmd_prompt` 在 `goal_at_launch` 为假时发 `"/goal " + GOAL_TEXT`，`--resume` 发 `/goal resume`。`doctor.sh` 只认 `--executor codex|omp`。`sync-engine.sh` 的目标只有 `dispatch/omp/scripts`。

**约束**：skill 目录自包含；codex、omp 的行为逐字节不变；不写用户的工具配置；没有 yolo；没有 `--strict`（用户决定，见 D6）。

### 已实测的事实（2026-11-27，agy 1.5.18，herdr 0.9.0 + antigravity-cli 集成 v3，openspec 1.12.0，Gemini 4 Neon (High)，macOS）

| # | 事实 |
|---|---|
| A1 | `agy` 是 Google Antigravity CLI，真身在 `~/.local/bin/agy`；cmux 会在 PATH 前面插一个同名 wrapper，但 herdr pane 里解析到的是真身 |
| A2 | `herdr agent start <name> --kind agy --pane <p> -- --mode auto --settings <file>` 直接进入输入框；herdr 报 `agent: "agy"`，session 的 `source` 是 `herdr:antigravity_cli`，首个 prompt 之前为 null，首个 turn 期间出现 |
| A3 | `--settings` 接受 JSON 文件或内联 JSON，只对本次会话生效、不落盘（实测 `~/.gemini/antigravity-cli/settings.json` 前后一致）。`permissions` 的结构是 `{"allow":[…],"deny":[…],"ask":[…]}`，经 `--settings` 传入的规则挂在 `global` 作用域 |
| A4 | 写错结构的 `permissions`（如 `{"write_file(/x)":"deny"}`）**不报错、被静默忽略**；数组结构报 `invalid value` 退出 |
| A5 | `agy --settings <f> -p "/permissions" --output-format json` 与 `-p "/config"`、`-p "/model"`、`-p "/usage"` 都不起 turn、不耗额度、不留会话，能读回生效的规则、配置、模型 id（`data.id`，如 `gemini-4-neon-high`）与额度 |
| A6 | 本机默认 `enableTerminalSandbox: false`、`agentMode: auto`；会话级 `trustedWorkspaces: [<lane>]` 让 agy 不弹 trust 框直接进入输入框 |
| A7 | 规则语法：`command(<前缀>)`、`read_file(<绝对路径>)`、`write_file(<绝对路径>)`、`mcp(<server>/<tool>)`、`read_url(<域名>)`、`execute_url(<域名>)` |
| A8 | `/goal <目标>` 是交互命令（"Run until the specified goal is completely finished"）；目标里写 "by using the openspec-apply-change skill"，agy 读 `.agents/skills/openspec-apply-change/SKILL.md` 并走完 apply：3 task、3 个 commit（每个含 `tasks.md` 勾选）、自己跑 `openspec instructions apply` 确认 `all_done`，02:26:10 → 02:30:05，一个 turn 做完 |
| A9 | 沙箱 + Auto 下：编辑工具写主 checkout 被 `deny write_file(<main>)` 拦下（"Matches user-configured deny rule"）；shell 往主 checkout、主仓库 `.git`、仓库外任意路径写都是 `operation not permitted`；读 `~/.config/gh/hosts.yml` 被拒 |
| A10 | 沙箱里的 git 不可用：没有 `--add-dir` 时读不到用户 gitconfig include 的 `~/.config/git/…`；加 `--add-dir <main>/.git` 与 `allow read_file(~/.config/git)` 后报 `fatal: not a git repository: (null)`，`.git` 仍不可写。lane 的每条 git 命令都以 `BypassSandbox: true` 运行，由审查 agent 放行，全程无人工弹窗 |
| A11 | 允许申请 bypass 时，`git push origin change/<c>` 被审查 agent 放行并成功（推到本地 bare 仓库） |
| A12 | pane 上的动作摘要不可信：写入被 deny 拒绝时界面仍显示 `● Edited 1 file (probe-tool.txt)` |
| A13 | 界面：输入框是两条 `───` 之间的 `>`；工作中底栏为 `esc to cancel … auto · <模型> · <effort>`，上方有转圈符与 `Running command... Ns`、`N/M steps`；空闲时底栏为 `? for shortcuts`；`/` 自动补全菜单带 `↑/↓ Navigate · enter Select · tab Complete` |
| A14 | 两次 ctrl+c 退出，留下 `Resume with -c (or command below):` 与 `agy --conversation=<id>` |
| A15 | goal 与会话存于 `~/.gemini/antigravity-cli/conversations/<id>.db`（SQLite，步骤是 protobuf blob）与 `brain/<id>/.system_generated/logs/transcript*.jsonl`；没有找到可读的 goal 状态字段 |
| A16 | `openspec init --tools antigravity` 写 `.agents/skills/openspec-*` 与 `.agents/workflows/opsx-*.md`；`--tools codex` 写的 `.agents/skills/` 同样可用 |

未实测：Auto 模式真正弹给人的审批框长什么样（实测全程没出现）、`/goal` 跨 turn 续跑（一个 turn 就做完了）、额度耗尽时的表现、未登录时 `-p /usage` 的输出、Linux、项目里 `.agents/hooks.json` 等文件的实际加载。

## Goals / Non-Goals

**Goals**
- `/dispatch:agy` 走与 codex 相同的派发 / 巡检 / 验收 / 发布流程；codex、omp 行为不变。
- lane 的边界只靠 agy 自己的机制（沙箱、Auto 审查、会话级规则），并在启动前回读确认它们真的生效了。

**Non-Goals**
- 不为 agy 写守卫扩展（用户决定照 codex 的路子）。
- 不读 agy 的 goal 状态（A15）；不接 `--effort`、`--model`，用 agy 自己的配置。
- 不提供 `--strict` 与 yolo（D6）。
- 不使用 agy 的 remote agent、swarm、sidecar。

## Decisions

### D1：`EXECUTORS` 加 agy 一行，大部分字段照 codex

| 字段 | agy | 依据 |
|---|---|---|
| `skill` | `the openspec-apply-change skill` | A8 |
| `goal_at_launch` | False：launch 后由 `prompt --goal` 发 `/goal <GOAL_TEXT>` | A8 |
| `session_proves_primed` | True：session 在首个 prompt 之后才出现 | A2 |
| `confirm_submit` | False：herdr 的 prompt 直接提交（实测两次都即刻开工） | A8 |
| `goal_probe` | 恒返回 `unavailable`，原因 "agy does not expose goal state" | A15 |
| `exit_trace` | `agy --conversation=\|Resume with -c` | A14 |
| `default_posture` | `auto` | D6 |
| `launch_gap` / `startup_problem` / `input_box` | 0 / None / None | 无对应现象 |
| `model` | `agy -p /model --output-format json` 的 `data.id` | A5 |

`goal_probe` 不可用就意味着巡检永远得不到 `goal_*` verdict，agy lane 停下来时落到 `idle_unfinished`（读 pane → 上报问题或续跑一次）。spec 里"不推断 goal 状态"对应的就是这一点。`prompt --resume` 对没有 goal 状态的执行者直接拒绝，避免发出 `/goal resume`。

### D2：会话级 policy 文件与启动前回读

`launch` 为 agy 生成 `~/.claude/dispatch/<repo-id>/<change>-agy-settings.json`：

```json
{
  "enableTerminalSandbox": true,
  "trustedWorkspaces": ["<lane worktree 真实路径>"],
  "permissions": { "deny": ["write_file(<主 checkout 真实路径>)"] }
}
```

启动参数是 `--mode auto --settings <file>`，不加 `--add-dir`（A10：没有作用），也不另加 `--sandbox`（由 settings 打开、由回读确认）。

启动前在 lane worktree 里执行 `agy --settings <file> -p "/config" --output-format json` 与 `-p "/permissions" --output-format json`，确认 `enableTerminalSandbox` 为 true、`trustedWorkspaces` 含 lane、`global.deny` 含那条规则。任一不符，`launch` 失败并附回读原文。理由是 A4：结构写错会被静默忽略，而界面上看不出规则没生效（A12）。在 lane 的 cwd 里回读，项目与共享作用域的规则会一起显示，便于发现会抵消 deny 的 allow。

实现上把 `cmd_launch` 里的 `ex["policy"]` 与 `system_tmp` 拆开：`system_tmp` 只在执行者使用 lane-guard 时计算（新增一个字段或按函数判断），omp 的输出不变；agy 的 policy 函数返回文件路径，回读放在新增的 `preflight` 字段（可调用对象，返回 None 或拒绝原因），codex、omp 设为 None。

备选：把 policy 内联进命令行。否决：herdr 的启动命令已经很长（omp 的 O13 出现过丢字），而且文件留在 `~/.claude/dispatch/` 便于事后核对。

### D3：git 在沙箱外由审查 agent 放行，接受这个取舍

A10 表明在 agy 1.5.18 里没有办法让 linked worktree 的 git 留在沙箱内。可选做法：

1. 接受 bypass + 审查 agent（选定）。和 codex 默认姿态的信任模型相同：越界操作交给执行者自己的审查模型判断。
2. 给 git 加 `allow command(git commit)` 之类的规则。未验证 allow 能否免掉 bypass 审查，而且免审只会更宽，不会更严。不做。
3. 自己写守卫。用户已否决。

后果：push 不会被策略拦住（A11），沿用 codex 的两道防线——goal 文本里的禁令，发布前检查 origin 上是否已有该分支（`lane_pushed_itself`）。这一点写进 SKILL.md、README 与派发确认页。

### D4：agy 的界面识别

`agy_pane_state(text)`，按 A13、A14：
- 尾部出现 `Resume with -c` 或 `agy --conversation=`，且没有输入框 → `exited`；
- 出现 `↑/↓` 导航提示，或以数字编号的选项行 → `dialog`（保守：自动补全菜单也算 dialog，此时本来就不该发东西）；
- 底栏含 `esc to cancel` → `working`；
- 两条 `───` 之间有 `>` 输入框且底栏含 `? for shortcuts` → `ready`；
- 其余 → `unknown`。

审批框没见过，`status_hides_dialogs` 先设 False，靠 herdr 的 `blocked` 状态加上面的 dialog 规则兜底；第一次见到真实的审批框时更新 known-behaviors 与这个函数。

### D5：项目配置的匹配加例外

agy 在沙箱外加载 `.agents/` 下的 hooks、plugins、agents、rules、sidecars 等配置（来自 changelog），文件名还在变。所以不枚举文件名，而是把 `.agents`、`.gemini` 整个算作项目配置，再豁免 `.agents/skills`、`.agents/workflows`（这两处只是给模型的文字，OpenSpec 自己就写在这里；如果整个拉黑，改 skill 的 change 每次重启都要人审）。引擎的 `project_config` 匹配增加一个 `project_config_exempt` 元组，codex、omp 设为空，行为不变。

### D6：只有 auto 一种姿态

`--mode accept-edits` 下要出沙箱的命令都弹给人，而 agy lane 的每条 git 都要出沙箱（A10），所以严格姿态等于每个 commit 停一次。用户决定不提供。`plan --executor agy --strict` 与 `launch --executor agy --strict` 在创建任何东西之前就拒绝，SKILL.md 在确认页之前也不接受这个 flag。yolo（`--dangerously-skip-permissions`）会去掉审查 agent，而它是 agy lane 里 git 唯一的关卡，同样不提供。

### D7：doctor 与 setup

`doctor.sh --executor agy`：
- `agy --version`（真正执行，A1 的 wrapper 也会被执行到，能跑即可）；
- 登录：在一个临时空目录里执行 `agy -p "/usage" --output-format json`，`status` 为 `SUCCESS` 且有额度数据即视为已登录；
- 模型：同样在临时目录里执行 `-p "/model"`，取 `data.id` 与 `label`；
- herdr 集成：`herdr integration status` 里 `antigravity-cli: current`；
- 仓库：已提交 `.agents/skills/openspec-apply-change/SKILL.md`；
- 平台：`uname` 为 Darwin 或 Linux；
- `verified_against`：agy 1.5.18、herdr 0.9.0、antigravity-cli 集成 v3、openspec 1.12.0。

探针在临时空目录里跑，是为了不在沙箱外加载目标仓库的 `.agents/` 配置。`setup.md` 只引导：安装 agy、在 agy 里登录、`herdr integration install antigravity-cli`、`openspec init --tools antigravity` 并提交，不替用户执行。

### D8：文案

`dispatch/agy/SKILL.md` 与 codex 的同构：子命令、前置检查、调度哲学、脚本表、派发、巡检、验收发布、交还给人、技术事实；执行者相关处按 agy 写，"技术事实"只留会改变调度做法的几条（A4、A10–A12、A15）。`references/known-behaviors.md` 收 A1–A16，带日期与版本。codex 与 omp 的 SKILL.md 里"不是 codex 或 omp""总览里也会出现 omp 的 lane"一类句子改为三者，并写明往 agy lane 发东西时按 `/dispatch:agy` 的规则。README 的执行者列表、姿态表、前置条件、已知限制、目录树一并更新。

## Risks / Trade-offs

- [审查 agent 是 git 唯一的关卡，它放行过 push（A11）] → goal 文本禁止 push；`publish` 之前检查 origin，标记 `lane_pushed_itself` 交给人裁决；写进确认页。
- [沙箱外的 git 由审查 agent 放行，理论上可以被用来改主 checkout（例如 `git -C <main> …`）；`deny write_file` 只管编辑工具] → goal 写明只在本目录工作；验收在 lane 的 worktree 里进行，base 分支由 dispatcher 自己从不写入；残余风险写进 known-behaviors 与 README 的已知限制。
- [用户自己的 agy 配置里如果有放行主 checkout 的 allow 规则，deny 是否优先未验证] → 回读时一并显示所有作用域的规则；看到针对主 checkout 的 allow 规则就拒绝启动。
- [Linux 上没有用户命名空间时，agy 可能关掉沙箱降级运行，而 `/config` 仍报 `true`（Windows 上 changelog 记过类似降级）] → 只在 macOS 实测过，README 与 SKILL.md 写明 Linux 未验证。
- [agy 迭代很快（几天一个版本），Auto 模式的语义变过（1.5.16 起 Auto 模式放行仓库内的越界写）] → known-behaviors 每条带版本；`verified_against` 漂移只提醒一行；回读能抓住 settings 结构的变化。
- [沙箱禁读 `~/.config`，依赖那里配置的工具在 lane 里可能出错] → 只记录，不放开；git 本来就在沙箱外跑。
- [所有 agy lane 共用一个 Google 账号的 5 小时与每周额度] → 确认页在 lane 超过 4 条时提醒（与 codex 相同）；额度耗尽的表现未实测，巡检按 `idle_unfinished` 与续跑无进展上报的现有规则处理。

## Migration Plan

纯新增：已有 codex、omp lane 不受影响，`sync-engine.sh --check` 保证三份引擎一致。回滚 = 删除 `dispatch/agy/`、`EXECUTORS` 的 agy 行与 `sync-engine.sh` 的目标；已派发的 agy lane 此后显示为 `unknown_executor`，由人原地收尾。

## Open Questions

- Auto 模式弹给人的审批框长什么样、按键是什么：第一次遇到时记进 known-behaviors，并校准 `agy_pane_state`。
- 未登录时 `-p "/usage"` 的输出：doctor 先按"非 SUCCESS 或没有额度数据即未登录"判断，见到实际输出后再细化。
- 长任务下 `/goal` 跨 turn 续跑与自动 compact（`AGY_CLI_AUTO_COMPACT_OVERRIDE`）的表现。

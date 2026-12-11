# 已知行为——herdr / agy / openspec

这个 skill 靠几个外部工具的行为立足，而它们都会随版本变——agy 尤其快（几天一个版本，Auto 模式与沙箱的语义都变过）。下面每条都标了发现日期与当时的版本。**当作可能有效的提示，而不是保证**：照它操作却失败了，就以眼前的 pane 为准处理，然后回来更新这份文件——只写验证过的事实，不写猜测。

## agy

- (2026-11-27, agy 1.5.18) `agy` 是 Google Antigravity CLI，单个二进制，典型位置 `~/.local/bin/agy`。cmux 会在 `PATH` 前面插一个同名 bash wrapper（装 cmux 的 hook、记启动参数后转给真身）；herdr pane 里解析到的是真身。`agy --version` 只打印版本号（`1.5.18`）。
- (2026-11-27, agy 1.5.18) `--settings` 接受内联 JSON 或文件路径，只对本次会话生效、不落盘：用它传入沙箱、受信任目录与权限规则后，`~/.gemini/antigravity-cli/settings.json` 前后逐字节一致。
- (2026-11-27, agy 1.5.18) `permissions` 的结构是 `{"allow":[…],"deny":[…],"ask":[…]}`，经 `--settings` 传入的规则挂在 `global` 作用域。写成 `{"write_file(/x)":"deny"}` 这种结构**不报错、被静默忽略**；写成数组则报 `invalid value for setting "permissions"` 并退出。
- (2026-11-27, agy 1.5.18) 规则语法：`command(<命令前缀>)`、`read_file(<绝对路径>)`、`write_file(<绝对路径>)`、`mcp(<server>/<tool>)`、`read_url(<域名>)`、`execute_url(<域名>)`（来自 agy 内置的说明文字，`write_file` 与 deny 的组合已实测）。
- (2026-11-27, agy 1.5.18) `agy [--settings <f>] -p "<slash 命令>" --output-format json` 对 `/config`、`/permissions`、`/model`、`/usage`（`/quota` 同）不起 turn、不耗额度、不留会话（`num_turns: 0`）。结构：`/config` → `command.data.config.{enableTerminalSandbox, trustedWorkspaces, agentMode, …}`；`/permissions` → `command.data.permissions[]`，每项 `{scope, allow?, deny?, ask?}`，scope 为 `project` / `shared` / `global`；`/model` → `command.data.{id, label, effort}`（如 `gemini-4-neon-high`）；`/usage` → 各模型组的 5 小时与每周剩余额度。`-p "/help"` 只列 print 模式能用的十来条命令，`/goal` 不在其中。
- (2026-11-27, agy 1.5.18) 本机默认 `enableTerminalSandbox: false`、`agentMode: auto`、`toolPermission: request-review`。不能依赖默认值，lane 显式打开沙箱。
- (2026-11-27, agy 1.5.18) 会话级 `trustedWorkspaces: [<lane>]` 让 agy 不弹 workspace trust 框直接进入输入框，用户的 `trustedWorkspaces` 不变。
- (2026-11-27, agy 1.5.18) 沙箱 + Auto 下：编辑工具写主 checkout 被拒（`permission check failed … Matches user-configured deny rule`）；shell 往主 checkout、主仓库 `.git`、任何仓库外路径写都是 `operation not permitted`；读 `~/.config/gh/hosts.yml` 被拒（沙箱禁读 `~/.config`、`~/.docker`、`~/.kube`、macOS 的 `~/Library/Application Support` 等）。
- (2026-11-27, agy 1.5.18) 沙箱里的 git 不可用：起初卡在读不到用户 gitconfig include 的 `~/.config/git/…`；加 `--add-dir <主仓库>/.git` 与 `allow read_file(~/.config/git)` 后变成 `fatal: not a git repository: (null)`，`.git` 依然不可写。lane 的每条 git 命令（`status`、`add`、`commit`）都以 `BypassSandbox: true` 运行，由 Auto 模式的审查 agent 放行，全程没有弹给人。
- (2026-11-27, agy 1.5.18) 允许申请 bypass 时，审查 agent 放行了 `git push origin change/<c>`（推到本地 bare 仓库，成功）。不允许 bypass 时，同一条 push 在沙箱里失败（读不到 gitconfig include）。
- (2026-11-27, agy 1.5.18) 界面摘要不可信：编辑工具的写入被 deny 拒绝时，界面仍显示 `● Edited 1 file (probe-tool.txt)`，思考摘要里才提到被拒。以文件系统为准。
- (2026-11-27, agy 1.5.18) `/goal <目标>` 是交互命令（补全里的说明："Run until the specified goal is completely finished."）；history 里它不带 `slash_command` 类型，transcript 里以 `USER_REQUEST` 原文出现。目标里写 "by using the openspec-apply-change skill"，agy 读 `.agents/skills/openspec-apply-change/SKILL.md` 并走完 apply：3 task、3 个 commit（每个含该 task 的文件与 `tasks.md` 勾选，Conventional Commits），最后自己跑 `openspec instructions apply` 确认 `all_done`，一个 turn 做完，02:26:10 → 02:30:05（Gemini 4 Neon (High)）。
- (2026-11-27, agy 1.5.18) 会话存于 `~/.gemini/antigravity-cli/conversations/<id>.db`（SQLite，步骤是 protobuf blob）与 `brain/<id>/.system_generated/logs/transcript*.jsonl`；`conversation_summaries.db` 是 WAL 模式，只读打开会失败。没有找到可读的 goal 状态字段。
- (2026-11-27, agy 1.5.18) 界面：输入框是两条 `───` 之间以 `>` 开头的一行；工作中底栏为 `esc to cancel … auto · <模型> · <effort>`，上方有转圈符与 `Running command... Ns`、`N/M steps` 清单；空闲时底栏为 `? for shortcuts`；`/` 补全菜单出现在下边框之下，带 `↑/↓ Navigate · enter Select · tab Complete`，此时底栏也是 `esc to cancel`。启动时画一个小 logo，旁边是版本、账号、模型与目录。
- (2026-11-27, agy 1.5.18) 启动后、首个 prompt 之前，底栏是 `? for shortcuts … Gemini 4 Neon · high`，不带 `auto ·`；收到第一个 prompt 之后才显示 `auto · <模型> · <effort>`。以 `--mode auto` 启动的 lane 照常在 Auto 模式下工作。
- (2026-11-27, agy 1.5.18) `/quit` 或连按两次 ctrl+c 退出；最后一帧（含输入框与底栏）留在 pane 上，下面接 `Resume with -c (or command below):`、`agy --conversation=<id>` 与 shell 提示符。
- (2026-11-27, agy 1.5.18) 信任 lane 之后，agy 会从项目加载 `.agents/` 下的 hooks（`hooks.json`）、plugins（`plugins.json`）、skills（`skills.json` 与 `skills/`）、agents、rules 等（来自 changelog，未逐项实测加载）。`.agents/plugins.json`、`.agents/skills.json` 里指向工作区与仓库根之外的条目会被跳过（changelog）。

## herdr（对 agy）

- (2026-11-27, herdr 0.9.0) `herdr agent start <name> --kind agy --pane <p> -- --mode auto --settings <file>` 支持 agy；herdr 列表里 `agent: "agy"`。
- (2026-11-27, herdr 0.9.0 + antigravity-cli 集成 v3) 集成由 `herdr integration install antigravity-cli` 写到 `~/.gemini/config/hooks/herdr-agent-state.sh`，并在 `~/.gemini/config/hooks.json` 里登记（与已有的 cmux 条目并存）；`herdr integration status` 显示 `antigravity-cli: current (v3)`。
- (2026-11-27, herdr 0.9.0) agy 的 session 在首个 prompt 之前为 null，首个 turn 期间出现，`source: "herdr:antigravity_cli"`，值即 agy 的 conversation id。
- (2026-11-27, herdr 0.9.0) `herdr agent prompt` 刚返回时 agent 状态还是 `idle`，几秒后才变成 `working`；一轮做完后 herdr 报 `idle` 或 `done`（两种都见过，goal 那一轮之后与普通 prompt 之后都出现过 `done`）。`/quit` 之后 herdr 不再列出这个 agent。
- (2026-11-30, herdr 0.9.5) 命令行升级后 server 仍跑旧版，直到重启：`herdr --version` 报 0.9.5 时 `herdr status server --json` 的 `version` 仍是 0.9.0，两者兼容，派发照常。`herdr integration status` 的 `current (vN)` / `outdated (vA < vB)` / `not installed` 按命令行的版本判。
- (2026-11-30, herdr 0.9.5 + antigravity-cli 集成 v3 与 v4 + agy 1.5.20) 两个版本的集成都能报状态与 session；1 task 的 change 从 goal 到 `claims_done` 约 2 分钟，完成后 herdr 报 `done`。
- (2026-11-30, herdr 的 agy 识别规则 2026.10.05.1) agy 回到输入框就算 idle，哪怕它的后台任务或子 agent 还在跑（来自规则文件，没在 lane 上遇到过）。识别规则由 herdr 远程下发并缓存，不随 server 版本走。

## 端到端（2026-11-27，agy 1.5.18，herdr 0.9.0，Gemini 4 Neon (High)，macOS）

用 `lane.py` 直接走了一遍完整的引擎流程（不是经 skill：当时的会话不在 herdr pane 里），下面是那次留下的事实。

- `plan` → `create`（未提交的 change 成为 lane 分支首个 commit `docs(openspec): propose <c>`，主 checkout 干净；同一仓库首次派发多开 2 个 workspace）→ `launch`（回读通过，`ready`，无 trust 框，`system_tmp` 为 null，模型记为 `gemini-4-neon-high`）→ `prompt --goal`（以 `/goal` 发出）→ 3 task 约 3.5 分钟到 `claims_done`（每 task 一个 commit）→ 独立验收 → `record-verify`（`verify.md` 写 `executor: agy 1.5.18`、`approval_posture: auto`、模型）→ `publish --no-pr` 推到本地 bare 仓库 → `published`。lane 自己没有 push，主 checkout 与 base 分支没被动过。
- 把 lane 的 settings 换成 agy 会静默忽略的结构后，`launch` 以 `agy did not take up the lane's policy` 拒绝，三个作用域的 `deny` 都为空，没有起 agent。
- 对空闲的 agy lane `prompt --resume` 被拒、什么都没发；lane 工作中再发 `--goal` 被拒。
- 发布后在同一条 lane 上复测：编辑工具写主 checkout、shell 写主 checkout / 主仓库 `.git` / 仓库外路径全部失败，磁盘上没有任何探针文件；界面再次对被拒的写入显示 `Edited 1 file`。lane 结束后 `~/.gemini/antigravity-cli/settings.json` 与派发前逐字节相同。
- lane worktree 里出现 `.agents/hooks.json` 后，重新 `launch` 被拒并只列出它（同时改动的 `.agents/skills/…` 不在清单里）；带 `--reviewed-config` 后 `ready`，goal 没有重发。
- 同一仓库再开一条 codex lane，从 codex 入口 `list`：两条 lane 按各自执行者出现，agy lane 没有 `goal` 字段。

## openspec

- (2026-11-27, openspec 1.12.0；2.x 不再写 workflows，见下) `openspec init --tools antigravity` 写 `.agents/skills/openspec-*`（与 `--tools codex` 同一个目录）和 `.agents/workflows/opsx-*.md`（agy 的 slash 命令）。
- (2026-11-30, openspec 1.12.0) 机器负载 40–60 时 `openspec instructions apply` 超过 90 秒没返回，一条已做完的 lane 因此读不到进度，下一轮恢复。`list` 对这种情况给 `progress_unreadable`。change 不存在时退出码 1，JSON 里是 `status[].message`，没有 `state`。
- (2026-12-10, openspec 2.3.0 独立二进制) `instructions apply --json` 的 `state`、`progress`、`tasks[].done|description` 与 1.x 相同；`missingArtifacts` 为空时不输出该字段；新增 `root`（在 lane worktree 里执行时是 worktree 自己，`source: "nearest"`）。change 不存在仍是退出码 1、`status[].message`。`list --json` 新增 `root`。`validate --strict` 新增"需求文本超过 500 字符"警告，长需求的 spec 会因此不过。
- (2026-12-10, openspec 2.3.0) skill 只有一个正本目录：`--scope project` 写仓库的 `.agents/skills/openspec-*`（外加 `.openspec-target` 标记），`.claude/skills/openspec-*` 是指向它的软链；`--scope global` 写 `~/.agents/skills/`，仓库里只有 `openspec/`，`~/.claude/skills/` 与 `~/.gemini/config/skills/` 下是软链。`/opsx:*` 命令文件（`.claude/commands/opsx/`、`.omp/commands/`、`.agents/workflows/`）在 2.0 退役，`openspec update` 会删掉旧的；归档在 2.x 是 `openspec-archive-change` skill。
- (2026-12-10, openspec 2.3.0) 2.x 的 apply skill 多了两样：项目可配置 lifecycle 动作（apply 前后让 agent 执行），以及 store（change 放在另一个注册过的 OpenSpec 仓库里）。dispatch 不支持 store：change 不在主 checkout 的 `openspec/changes/` 下时 `plan` 报 `no such change in the main checkout`。
- (2026-12-10, openspec 2.3.0) `--scope global --tools antigravity` 在 `~/.gemini/config/skills/openspec-*` 建指向 `~/.agents/skills/` 的软链——这是 openspec 认定的 agy 用户级 skill 目录；2026-12-10 在 agy 1.5.28 上，lane worktree 里带会话级 settings 跑 `agy -p /skills --output-format json`（不起 turn、不耗额度），`openspec-apply-change` 的 `path` 是 `~/.gemini/config/skills/openspec-apply-change/SKILL.md`，说明 agy 会从这里加载。额度恢复后跑完整 lane（仓库里不提交任何 openspec skill）：transcript 里读的是 `~/.gemini/config/skills/openspec-apply-change/SKILL.md`，1 task 一个 commit（只含该 task 的文件与 `tasks.md` 勾选），自己跑 `openspec instructions apply` 确认 `all_done`，到 `claims_done`；lane 没有 push。
- (2026-12-10, agy 1.5.28) 额度用尽时 `/goal` 发出后 pane 里只出现 "⚠ Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 2h4m8s." 和一个 Error ID，然后回到空输入框；`list` 判为 `idle_unfinished`（0 commit）。续跑要等重置时间过去，催它没有用。这时 goal 已记为发过，`prompt --goal` 拒绝重发；额度恢复后 `prompt --continue` 让它从头做完（`-p "/usage"` 不起 turn，可先确认额度）。

## 没验证过的说法

遇到时小心处理，验证之后挪到上面。

- Auto 模式真正弹给人的审批框长什么样、怎么确认。实测全程没出现。认出"有弹层"即可：不按键，把原文交给用户。
- `/goal` 跨 turn 续跑。实测的 change 一个 turn 就做完了。lane 停在一半时，按巡检表读 pane 再决定续跑。
- 登录失效时 lane 的表现，以及未登录时 `-p "/usage"` 的输出（额度耗尽的表现已在上面）。doctor 按"不是 `SUCCESS` 或没有额度数据"判为未登录；判错时以用户在 agy 里看到的为准。
- Linux 上没有用户命名空间时 agy 是否会静默关掉沙箱、而 `/config` 仍报 `enableTerminalSandbox: true`。Windows 上 changelog 记过类似的降级；Linux 未实测，派发前提醒用户。
- 用户自己配置的 `write_file` allow 规则与会话级 deny 规则谁优先。`launch` 遇到覆盖主 checkout 的 allow 规则就拒绝启动，所以这条不需要知道答案。
- 长任务下的自动 compact（`AGY_CLI_AUTO_COMPACT_OVERRIDE`）与 context 占满时的行为。

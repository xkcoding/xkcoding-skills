## Why

想把 OpenSpec change 也派给 Google Antigravity CLI（`agy`）：模型用用户自己 Google 账号下的 Gemini，额度与 codex、omp 各自独立。2026-11-27 在本机实测（agy 1.5.18、herdr 0.9.0、openspec 1.12.0）：agy 自带 terminal sandbox、Auto 模式下有独立的审查 agent、有 `/goal`、认 `.agents/skills/`，`--settings` 只对本次会话生效、不落盘。一条 3 task 的 OpenSpec apply 在 herdr lane 里从头跑到尾，每个 task 一个 commit、全程没有停下来问人。它的形状和 codex 一样，不需要 omp 那套 lane-guard。

## What Changes

- 新增入口 `/dispatch:agy`（`dispatch/agy/` 自包含 skill），子命令与 `/dispatch:codex` 相同（`status`、`setup`、change 名），flag 支持 `--ready`、`--no-pr`、`--no-loop`；**`--strict` 对 agy 不提供**：agy 的 git 每次都要出沙箱，严格姿态会在每个 commit 停下来等人，传了就拒绝并说明原因。yolo（`--dangerously-skip-permissions`）同样不提供。
- 引擎 `EXECUTORS` 新增 `agy` 一行。agy lane 以 `agy --mode auto --settings <policy 文件>` 启动；policy 只对本次会话生效：打开 terminal sandbox、只把 lane 的 worktree 设为受信任目录（不弹 trust、不写用户配置）、`deny write_file(<主 checkout>)`。启动前用 `agy --settings <文件> -p /permissions` 回读，规则没生效就拒绝启动（agy 对写错结构的 `permissions` 静默忽略，实测）。
- goal：输入框出现后发 `/goal <goal 文本>`，skill 用自然语言点名（"by using the openspec-apply-change skill"）。
- agy lane 的 git 命令一律在沙箱外执行、逐条由 Auto 模式的审查 agent 放行（沙箱里读不到 `.git`，`--add-dir` 也打不开，实测）。审查 agent 放行了 push（实测），所以"lane 不 push"与 codex 一样靠 goal 文本加发布前的 `lane_pushed_itself` 检查。这是写进文档的取舍，不是漏洞。
- 巡检：agy 没有可读的 goal 状态（会话存为不透明的 protobuf blob），verdict 只由 `tasks.md`、工作树、herdr 状态与 pane 得出，不推断任何 `goal_*`。pane 上的动作摘要不可信（写入被拒时仍显示 "Edited 1 file"，实测），验收以文件系统为准。
- lane 改了 agy 启动时在沙箱外加载的项目配置（`.agents/hooks.json` 等）后，`launch` 拒绝再启动，人审过后带 `--reviewed-config`。机制与 omp 共用。
- `setup` 与前置检查：`agy` 能运行且已登录、herdr 的 `antigravity-cli` 集成已装（只引导用户自己装）、目标仓库已提交 `.agents/skills/openspec-apply-change/SKILL.md`（`openspec init --tools antigravity` 或 `--tools codex` 都写这里）、仅 macOS / Linux。
- `verify.md` 与评审请求正文写明代码由 agy 编写，附版本、模型与姿态 `auto`。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `dispatch-executors`：执行者从 codex + omp 扩为 codex + omp + agy；新增 agy lane 的边界（会话级 policy 与回读、git 经审查 agent 出沙箱、不改用户的 agy 配置、改了项目配置后不自动重启）。
- `dispatch-lane-launch`：姿态要求改写为"越界操作要么被拦，要么由执行者自己的审查模型逐条判定，从不无条件放行"，加入 agy 的默认姿态，并规定 agy 拒绝 `--strict`；goal 下达与启动期提示加入 agy 的场景。
- `dispatch-preflight`：依赖检测、herdr 集成与仓库初始化的引导加入 agy。
- `dispatch-supervision`：agy 不报告 goal 状态时不推断、不 resume。
- `dispatch-publish`：评审请求出处加入 agy 的场景。

## Impact

- 新目录 `dispatch/agy/`：`SKILL.md`、`scripts/{lane.py,doctor.sh}`（引擎副本）、`references/{setup.md,known-behaviors.md}`。
- 改动：`dispatch/codex/scripts/lane.py` 与 `doctor.sh`（agy 行与检测，经 `sync-engine.sh` 同步到 omp、agy）、`dispatch/sync-engine.sh`（目标加 `agy`）、`dispatch/codex/SKILL.md` 与 `dispatch/omp/SKILL.md`（巡检表里"不是 codex 或 omp"一类的措辞、跨执行者的 lane 处理）、`dispatch/README.md`、`.claude-plugin/marketplace.json`（加 `./dispatch/agy`）、仓库 `CLAUDE.md`、`CHANGELOG.md`。
- 依赖：agy ≥ 1.5.18（已登录）；herdr 的 `antigravity-cli` 集成（实测 v3）。不新增任何 npm / Python 依赖。
- 用户侧：在 agy 里登录 Google 账号；自己运行 `herdr integration install antigravity-cli`；所有 agy lane 共用一个账号的额度。

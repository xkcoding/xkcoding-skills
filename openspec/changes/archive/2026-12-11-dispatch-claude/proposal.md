## Why

dispatch 的三个执行者都由 herdr 拉起、调度，而调度者自己就是 Claude Code。herdr 0.9.5 同样支持 `--kind claude`，把 change 派给另一个 Claude Code 实例，能得到原生 subagent 或 worktree 隔离给不了的东西：lane 在调度会话结束后继续跑，pane 可见、人随时能接手，多条 change 并行时不占调度会话的上下文，验收与发布走同一套流程。2026-12-11 在本机实测（Claude Code 2.1.345、herdr 0.9.5 + claude 集成 v11），Claude Code 的会话级 settings、bash 沙箱、auto 权限模式与 `/goal` 足以围出一条 lane 的边界，只缺一处：文件工具不走沙箱，需要一个很小的 PreToolUse hook 把写入限制在 worktree 内。

## What Changes

- 新增入口 `/dispatch:claude`（`dispatch/claude/` 自包含 skill），子命令与 `/dispatch:codex` 相同（`status`、`setup`、change 名），flag 支持 `--strict`、`--ready`、`--no-pr`、`--no-loop`。
- 引擎 `EXECUTORS` 新增 `claude` 一行。claude lane 以 `claude --setting-sources project,local --permission-mode auto --settings <会话级 policy>` 启动（`--strict` 时为 `acceptEdits`）：不加载用户级的插件、skill、MCP 与 hooks；policy 只对本次会话生效，含 herdr 的 session hook、bash 沙箱（只可写 lane worktree、主仓库 `.git` 里 commit 要写的部分、包管理器缓存；网络只放行公共包源与用户配置的源；不许出沙箱）、`.git` 危险部分与凭据目录的 deny 规则、一个随 skill 发布的 fence hook（文件工具只能写 lane worktree，`--strict` 下越界改为问人），以及环境变量 `DISPATCH_LANE`。
- 防嵌套派发：lane 里不加载 dispatch 插件；引擎在 `DISPATCH_LANE` 存在时拒绝一切会创建、启动、发送或发布的子命令。
- goal：输入框出现后发 `/goal <goal 文本>`；apply skill 按文件路径点名（与 omp 相同，因为用户级 skill 不加载）。巡检从 session 的 transcript 读 `goal_status` 记录得到目标状态；Claude Code 没有 `/goal resume`，`prompt --resume` 对 claude lane 拒绝。
- 启动后确认会话级 settings 被读到（herdr 报出 session id 即证明 hook 生效）且 Claude Code 没有报 settings 警告，否则停掉 agent、拒绝下达 goal。
- lane 改了 Claude Code 启动时在沙箱外加载的项目配置（`.claude/`、`.mcp.json`）后，`launch` 拒绝再启动，人审过后带 `--reviewed-config`。机制与 omp、agy 共用。
- `setup` 与前置检查：`claude` 能运行且已登录、herdr 的 `claude` 集成已装、apply skill 在仓库里已提交或装在用户级、仅 macOS / Linux。
- 确认页提醒：claude lane 与调度会话共用同一个订阅的额度。
- `verify.md` 与评审请求正文写明代码由 Claude Code 编写，附版本、lane 实际用到的模型与姿态。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `dispatch-executors`：执行者从 codex + omp + agy 扩为四个；新增 claude lane 的边界（不加载用户级配置、会话级 policy 与启动后确认、沙箱与 fence hook、不改用户的 Claude Code 配置、改了项目配置后不自动重启）与防嵌套派发。
- `dispatch-lane-launch`：姿态要求加入 claude 的默认姿态与 `--strict`；goal 下达加入 claude 的场景；启动期弹窗加入 Claude Code 的信任与外部 import 询问。
- `dispatch-preflight`：依赖检测、登录、herdr 集成与 apply skill 的引导加入 claude；额度共享的提醒。
- `dispatch-supervision`：claude lane 的 goal 状态来自 transcript；不对 claude lane 发 goal resume。
- `dispatch-publish`：评审请求出处加入 claude 的场景，模型取 lane 实际用到的模型。

## Impact

- 新目录 `dispatch/claude/`：`SKILL.md`、`scripts/{lane.py,doctor.sh}`（引擎副本）、`scripts/lane-fence.py`（fence hook，只在此目录）、`references/{setup.md,known-behaviors.md}`。
- 改动：`dispatch/codex/scripts/lane.py` 与 `doctor.sh`（claude 行与检测，经 `sync-engine.sh` 同步）、`dispatch/sync-engine.sh`（目标加 `claude`）、`dispatch/{codex,omp,agy}/SKILL.md`（跨执行者措辞）、`dispatch/README.md`、`.claude-plugin/marketplace.json`、仓库 `CLAUDE.md`、`CHANGELOG.md`。
- 依赖：Claude Code ≥ 2.1.345（已登录、支持 auto 权限模式的模型）；herdr 的 `claude` 集成（实测 v11）。不新增 npm / Python 依赖。
- 用户侧：所有 claude lane 与调度会话共用一个订阅的额度；第一次在某个从未用 Claude Code 打开过的仓库派发时，可能要人答信任与外部 import 两个询问。

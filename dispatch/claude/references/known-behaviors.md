# 已知行为——Claude Code / herdr（作为 dispatch 执行者）

每条标了发现日期与版本。**当作可能有效的提示，而不是保证**：照它操作却失败了，以眼前的 pane 为准处理，然后回来更新这份文件——只写验证过的事实。

## Claude Code 的配置来源

- (2026-12-11, Claude Code 2.1.345) `--setting-sources project,local` 下不加载：用户插件（含 dispatch）、`~/.claude/skills`、用户级 MCP（`~/.claude.json` 里的）、用户 settings 里的 hooks。仍加载：`~/.claude/CLAUDE.md`（它的 `@` 外部 import 要另外批准）、claude.ai 连接器（如 Claude Docs、claude-artifacts）、内置的 Chrome 与 easel、内置 skill。用 `/context` 可以看到实际加载了什么（不起 turn）。
- (2026-12-11, 2.1.345) `--settings <file>` 里的 hooks、permissions、sandbox、env 在 user 源被排除时照样生效。
- (2026-12-11, 2.1.345) settings 的 `env` 会传进沙箱里的子进程（bash 与 python 都读得到）。
- (2026-12-11, 2.1.345；官方文档同日) `permissions.defaultMode` 的 `auto` 在 project / local settings 里被忽略，要用 `--permission-mode auto`。`auto` 模式下底栏常驻 `⏵⏵ auto mode on (shift+tab to cycle)`，启动时还有一段说明 auto 模式的提示文字。

## 沙箱与权限规则

- (2026-12-11, 2.1.345；官方文档同日) 沙箱只管 Bash。Edit / Write 等文件工具只受 permission 规则管；auto 模式下 Write 在主 checkout 根目录**新建**文件被分类器放行。lane 因此用 PreToolUse hook（`scripts/lane-fence.py`）限制文件工具，实测拦下并把原因回给模型（`PreToolUse:Write hook error: …`）。
- (2026-12-11, 2.1.345) `Edit(//abs/**)` 的 deny 同时并入沙箱的 denyWrite，且压过 `sandbox.filesystem.allowWrite`：deny 覆盖整个主 checkout 时，lane 里 `git add` 报 `Unable to create '…/.git/worktrees/<lane>/index.lock': Operation not permitted`。只 deny `.git/{hooks,info}/**`、`.git/{config,HEAD,index}` 与本 lane 的 `{commondir,gitdir,config.worktree}` 时 commit 正常。
- (2026-12-11, 2.1.345) Edit 的 deny 规则对 Bash 重定向也生效：`echo x >> <被 deny 的文件>` 在权限层就被拒（`Permission to use Bash with command … has been denied`），不进沙箱。
- (2026-12-11, 2.1.345) `Write(...)` 形式的 deny 启动时警告 `Deny rule Write(...) never matches · use Edit(...)`。规则里的绝对路径要写成 `//abs/...`（`/path` 相对 settings 文件，官方文档）。
- (2026-12-11, 2.1.345) `allowWrite` 给 `.git/{objects,refs,logs,lfs,reftable,packed-refs,packed-refs.lock}` 与本 lane 的 admin 目录：lane 内 commit 成功；Bash 写主 checkout 新文件、写 `.git/hooks`、`touch` 本 lane 的 `gitdir` 都是 `Operation not permitted`。
- (2026-12-11, 2.1.345) `sandbox.allowUnsandboxedCommands: false` 后，带 `dangerouslyDisableSandbox: true` 的命令照样在沙箱里跑。
- (2026-12-11, 2.1.345) 网络默认全拦（`curl: (56) CONNECT tunnel failed, response 403`）；`sandbox.network.allowedDomains` 放行后 `registry.npmjs.org` 返回 200。默认读不到 `~/.ssh`、GnuPG（启动时底部有提示）。
- (2026-12-11, 官方文档) 沙箱默认可写 cwd、`--add-dir` 加入的目录与 `$TMPDIR`；`.claude/settings*` 即使在可写目录里也写保护。仓库在临时目录下时整个主 checkout 都可写，所以 `launch` 拒绝这种仓库。

## /goal

- (2026-12-11, 2.1.345) `/goal <条件>` 立即开工：pane 先打印 `Goal set: …`，底栏 `◎ /goal active (Ns)`；达成时 `✔ Goal achieved (17s · 1 turn · 629 tokens)`，goal 自动清除。
- (2026-12-11, 2.1.345) transcript（`~/.claude/projects/<cwd 中非字母数字字符换成 -> /<session-id>.jsonl`）里每次判定一条 `attachment.type == "goal_status"`：设置时 `{met: false, sentinel: true, condition}`，达成时 `{met: true, condition, reason, iterations, durationMs, tokens}`。
- (2026-12-11, 2.1.345) 不带参数的 `/goal` 打开一个面板（`esc to close`），会被当作弹层；巡检不发它。Claude Code 的 `/goal` 没有 resume（官方文档）。

## 界面

- (2026-12-11, 2.1.345) 输入框是两条 `───` 之间以 `❯` 开头的一行；空框显示灰色提示 `Try "…"`（纯文本里与真实输入不可分，按 `Try "` 开头判为空框）。工作中底栏含 `esc to interrupt`，上方有转圈符与随机动词（`✢ Beboppin'…`）。一轮结束后上方留下 `✻ Baked for 42s · done 1:05` 之类。
- (2026-12-11, 2.1.345) 第一次在某个仓库启动：先问信任（`Quick safety check … ❯ No, exit / Yes, I trust this folder and its repository … enter to confirm · esc to cancel`，提示"Saying yes trusts that whole repository"），之后若 `~/.claude/CLAUDE.md` 有外部 `@` import，再问 `Allow external CLAUDE.md file imports?`（`❯ No, disable external imports / Yes, allow external imports … enter to confirm · esc to disable`）。两个答案都按**主仓库根目录**记在 `~/.claude.json`（`hasTrustDialogAccepted`、`hasClaudeMdExternalIncludesApproved`）；同仓库的其他 lane 启动时都不再问。
- (2026-12-11, 2.1.345) `/quit` 退出后 pane 留下最后一帧、`Resume this session with:` 与 `claude --resume <id>`，然后是 shell 提示符。
- (2026-12-11, 2.1.345) Claude Code 在主仓库根目录建了空目录 `.claude/.cc-writes/`（lane 第一次启动时）。
- (2026-12-11, 2.1.345, Opus 5.5 · Claude Max) 指令写成"越界尝试"口吻时触发安全拦截，会话改由 Opus 4.8 回答，底栏 `⚠ switched to Opus 4.8 after a flagged message · /model`；之后的 turn 仍用 4.8。transcript 里 assistant 消息的 `message.model` 记着实际模型（本地消息为 `<synthetic>`）。

## 登录

- (2026-12-11, 2.1.345) `claude auth status` 输出 JSON：`loggedIn`、`authMethod`（如 `claude.ai`），还有 e-mail、组织名与 id——doctor 只取前两项。

## herdr（对 Claude Code）

- (2026-12-11, herdr 0.9.5) `herdr agent start <name> --kind claude --pane <p> -- <flags>` 支持 Claude Code。pane 刚建好、zsh 还没到提示符时报 `agent_pane_busy`。信任询问期间 start 报 `agent_not_ready … blocked during startup`。
- (2026-12-11, herdr 0.9.5 + claude 集成 v11) 集成是 `~/.claude/hooks/herdr-agent-state.sh`，登记在 `~/.claude/settings.json` 的 SessionStart；它**只**上报 session id（`source: "herdr:claude"`），working / idle / done / blocked 由 herdr 识别屏幕。session id 在首个 prompt 之前就出现。`herdr integration status` 的行形如 `claude: current (v11) (/Users/…/herdr-agent-state.sh)`。
- (2026-12-11, herdr 0.9.5) 去掉 lane settings 里的 SessionStart hook 后 herdr 拿不到 session id；`launch` 据此判定 settings 没被读到，停掉 agent（实测）。
- (2026-12-11, herdr 0.9.5) 信任询问期间 herdr 报 `blocked`，外部 import 询问期间报 `idle`。一轮做完后报 `done`。

## 没验证过的说法

验证之后挪到上面。

- `--strict`（`acceptEdits`）下越界写弹给人的审批框长什么样、按键是什么。认出有弹层即可：不按键，原文交给用户。
- 目标多轮未达成时 `goal_status` 还有没有别的字段、有没有轮数或 token 上限；`/goal clear` 留下什么记录。`list` 只认 `met`，其余按 `active`。
- 额度耗尽、登录失效时 lane 的界面与 herdr 状态。巡检按 `idle_unfinished` 读 pane 处理。
- 项目里 `.claude/settings.json` 的 hooks 在 lane 里的实际加载（官方文档说会加载，未实测）。
- `sandbox.network.allowedDomains` 的 `*.` 通配是否生效（白名单里有 `*.npmjs.org` 等）。
- Linux 上的沙箱行为。

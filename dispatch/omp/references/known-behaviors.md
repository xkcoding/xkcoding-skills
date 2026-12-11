# 已知行为——herdr / omp / lane-guard / openspec

这个 skill 靠几个外部工具的行为立足，而它们都会随版本变——omp 尤其快（18.x）。下面每条都标了发现日期与当时的版本。**当作可能有效的提示，而不是保证**：照它操作却失败了，就以眼前的 pane 为准处理，然后回来更新这份文件——只写验证过的事实，不写猜测。

## omp

- (2026-11-02, omp 18.15.0) omp 跑在 bun 上（`#!/usr/bin/env bun`，`engines.bun >= 1.4.4`），用 `bun install -g @oh-my-pi/pi-coding-agent` 安装；配置、凭据、session 都在 `~/.omp/agent/`，凭据在 SQLite（`agent.db`）里。
- (2026-11-02, omp 18.15.0) `herdr agent start --kind omp --pane <p> -- --tools read,bash,edit,write,goal --no-pty --no-lsp -e <lane-guard> --lane-policy <file> --goal "<goal 文本>"`：omp 画出界面即开工，不需要再发 prompt；没有项目信任框。2 task 的 change 76 秒、约 1.36 万 token（glm-5.3），每 task 一个含 `tasks.md` 勾选的 commit。
- (2026-11-02, omp 18.15.0) omp 读 skill 走 `read skill://openspec-apply-change`；发现 `.omp/skills`、`.agents/skills`、`.claude/skills` 三处。`skill://` 在 omp 进程里解析、跟随软链，所以守卫拦它，goal 里直接写 SKILL.md 的路径；实测模型先试 `skill://` 被拦，随即按路径读到，lane 照常完成。
- (2026-11-02, omp 18.15.0) goal 状态在 session JSONL：`type:"mode_change"` 行的 `data.goal`（`id`、`objective`、`status`、`tokensUsed`、`timeUsedSeconds`、`createdAt`、`updatedAt`）；`status` 取值 `active` / `paused` / `complete` / `budget-limited` / `dropped`（源码）。完成时另有 `type:"custom"`、`customType:"goal-completed"`；完成后还有 `data.goal` 为 null 的 `mode_change`。实测只见过 `active` 与 `complete`。
- (2026-11-02, omp 18.15.0) 不传 `--tools` 时模型可用 `read, bash, edit, eval, glob, grep, task, wait, todo, web_search, write` 及 `xd://ast_edit`、`xd://debug`。其中 `web_search` 在 omp 进程里联网；`glob` 不在守卫名单；`xd://ast_edit` 绕过 write / edit 守卫；`task` 子代理加载了 lane-guard 却没有 `--lane-policy`，靠"无策略即拒绝"才没漏。传 `--tools read,bash,edit,write`（加 `goal`）后只剩这几个。
- (2026-11-02, omp 18.15.0) `read` 支持 `http(s)://`、`www.` 与内部 URI（`agent artifact attachment cfg conflict history issue local mcp memory mr omp out pr proc rule security skill ssh vault xd`），都在 omp 进程里执行。实测 `read https://example.com` 取回网页，同一 lane 里 bash 的 `curl` 被沙箱拒（403）。所以守卫对读取只放行普通路径。
- (2026-11-02, omp 18.15.0) `tools.approvalMode` 的默认值是 `yolo`（源码 `tools/settings.ts`）；用户可改成 `always-ask` / `always-ask-cached` / `write`，后三者在 bash 前会弹确认。lane 启动时显式传 `--approval-mode yolo`。
- (2026-11-02, omp 18.15.0) 带 `--tools` 白名单时 omp 仍在启动时于**沙箱外**拉起配置里的 MCP server：实测 worktree 里的 `.omp/mcp.json`（项目级，`mcp.enableProjectConfig` 默认 true）声明的 context7 被 omp 进程拉起。MCP 工具不作为独立工具出现，而是 `xd://mcp__<server>_<tool>` 设备，经 `write` 调用；lane-guard 拒绝任何 `协议://` 写入，实测拦下，lane 里的模型调用不到 MCP。但仓库自带的 `.omp/mcp.json` 里写的命令会在 lane 启动时以用户权限执行——派发不信任的仓库前先看一眼它。
- (2026-11-02, herdr 0.9.0 + omp 18.15.0) omp 跑完 goal 后 herdr 报 `idle`，跑完一轮普通 prompt 后报 `done`。
- (2026-11-02, omp 18.15.0) 4 个 omp 同时启动、同时请求模型：全部正常，没有 pi 那种配置锁冲突。
- (2026-11-02, omp 18.15.0) 界面：工作中有一行 `Working…`，底栏首段是转圈符加秒数（`⠧ 4s · GLM-5.3 · Goal 0 · <dir> · <branch> · 0.6%/1M`）；空闲时输入框是两条 `───` 之间的 `❯`，底栏首段换成静态图标；上边框可能带会话标题（`─── 󰗇 GREET: … ─`）；扩展状态行（`🔒 lane-guard: …`）在最后。启动时先画大字 banner 和一条 Tip。
- (2026-11-02, omp 18.15.0) print 模式下 stdin 不是终端时 omp 卡在 `readPipedInput`，要 `< /dev/null`（只影响探针，lane 是交互模式）。
- (2026-11-02, omp 18.15.0) 默认模型在 `omp config get modelRoles` 的 `default`；`omp models --json` 返回 `{"models":[{"provider","id","name",…}]}`，即已登录 provider 下可用的模型。
- (2026-11-30, omp 18.16.0) 空输入框里会显示右对齐的灰色提示（源码 `composer-hints.ts`）：对话开始前是 `… to change thinking effort`，有后台子 agent 时是 `… to see N running agents`，用户做过该手势 3 次后不再显示。一条 lane 启动那一帧正好是它，当时的 `launch` 误报失败（`state: typed`），omp 其实已在干活。现在按"提示符后一大段空白、内容顶到右边框"识别，不看文案。

## herdr（对 omp）

- (2026-11-02, herdr 0.9.0 + omp 集成 v9) herdr 的 omp 集成由 `herdr integration install omp` 写到 `~/.omp/agent/extensions/herdr-omp-agent-state.ts`；`herdr integration status` 里显示 `omp: current (v9)`。
- (2026-11-02, herdr 0.9.0) herdr 一启动就报告 omp 的 session，`kind:"path"`，值是 `~/.omp/agent/sessions/<cwd 编码>/<时间>_<id>.jsonl`。所以"有 session"不证明 goal 下达过——omp 的 goal 在 launch 时随参数下达，以 bookkeeping 的记录为准。
- (2026-11-02, herdr 0.9.0) omp 一轮结束后 agent 状态是 `idle`（pi 是 `done`）；herdr 先于 omp 画出界面就报就绪，`launch` 最多等 90 秒看到可识别的 pane。

- (2026-11-02, herdr 0.9.0 + omp 18.15.0) 刚建好的 pane 里立即启动一千多字符的 omp 命令，出现过一次命令结尾丢字（`…git status is clea`）、引号未闭合、omp 没起来；当时 pane 前台有提示符钩子调用的 `gh`。偶发。`launch` 因此先等前台只剩 shell，启动后发现没有 agent 且前台是 shell 就 ctrl+c 清掉输入再启动一次（`start_retried: "start_not_delivered"`）；用"先留一个未闭合的引号"人为制造这种失败，重试实测有效。
- (2026-11-02, herdr 0.9.0 + omp 18.15.0) `herdr agent start` 要等 agent 就绪才返回；omp 带 `--goal` 一启动就工作，herdr 有时 4 秒返回，有时等到 goal 那一轮结束（一条 2 task lane 在 launch 返回时已经 `claims_done`），上限是 `--timeout`。所以 launch 返回时 lane 处于 `working` 也算启动成功。
- (2026-11-02, omp 18.15.0) 工作中与空闲的界面识别对着实时 pane 复核过：herdr 报 `working` 的 7 次读取都判为 `working`，空闲判为 `ready`。
- (2026-11-02, herdr 0.9.0 + omp 18.15.0) omp 退出（`/exit`）后 herdr 不再列出这个 agent（`list` 判 `no_agent`），但 pane 上留着 omp 最后一帧：输入框、底栏照旧在，下面接 `Resume this session with` / `omp --resume <id>` 和 shell 提示符。只看输入框会误判成空闲，所以状态栏之下出现这两行即判 `exited`。
- (2026-11-02, herdr 0.9.0 + omp 18.15.0) `--strict` 下越界写弹出的 lane-guard 询问框替代了输入框：`╭─ lane-guard: allow write outside the lane? ─╮`，选项 `Deny`（默认，带光标）/ `Allow`，底部 `↑/↓ navigate  󰌑 select  󱊷 cancel`；底栏转圈符照转，herdr 报 `working`。所以 omp 的 `working` 要再读一次 pane，看到 `↑/↓` 这类选择提示即判 `blocked`。实测框开着时按一次回车 = Deny，文件没有写出，模型收到"被人拒绝"。
- (2026-11-30, herdr 0.9.5) 命令行升级后 server 仍跑旧版，直到重启：`herdr --version` 报 0.9.5 时 `herdr status server --json` 的 `version` 仍是 0.9.0，两者兼容，派发照常。`herdr integration status` 的 `current (vN)` / `outdated (vA < vB)` / `not installed` 按命令行的版本判。
- (2026-11-30, herdr 0.9.5 + omp 集成 v9 与 v10 + omp 18.16.0 + glm-5.3) 两个版本的集成都能报状态与 session；1 task 的 change 从 launch 到 `claims_done` 约 1 分钟。omp 跑完 goal 后 herdr 报 `done`。
- (2026-11-30, herdr 0.9.5 源码与其测试，没有在 lane 上触发过) macOS 上终端处于 canonical 模式且一行超过 1024 字节时，`agent start` 拒绝并返回 `agent_start_input_failed`，不打字、不占名字（0.9.4 起；之前是悄悄截断）。omp 的启动参数约 1085 字节，codex 66、agy 89。`launch` 遇到它会隔几秒重试一次。

## lane-guard（sandbox-runtime 0.0.26）

同一个 lane-guard 先在 pi 上做过完整测试，标 "pi 1.4.0" 的条目来自那时；它经 omp 的 pi 兼容层加载，标 "omp" 的条目是在 omp 上复测的。

- (2026-11-02, omp 18.15.0) lane-guard 经 omp 的兼容层（`@earendil-works/pi-coding-agent` 被映射到 omp 的实现）加载：注册的 `bash` 替换了 omp 原生的 bash（越界写 `Operation not permitted`），`tool_call` 守卫对 `write` / `read` 生效，越界 `write` 与读禁读目录都被拦且诱饵内容没进事件流。
- (2026-11-02, pi 1.4.0, macOS) 可写 = worktree + 主仓库 `.git` + 包缓存，denyWrite = `.git/hooks`、`.git/config` 时：worktree 内 `git commit` 成功；bash 写主 checkout、写 `.git/hooks` 均 `Operation not permitted`；`write` 越界、`edit` 改 `.git/config` 被守卫拦下且模型收到原因；经 `/tmp` 软链别名写 worktree 成功；未放行域名 `CONNECT tunnel failed, response 403`；本机 npm 源 200。
- (2026-11-02, git 2.x + sandbox-runtime 0.0.26) 只禁写 `.git/hooks` 与 `.git/config` 不够：lane 在沙箱里把 worktree 的 `.git` 指针改成 `gitdir: ./evil`，在 evil 的 config 里设 `core.fsmonitor`，沙箱外的下一次 `git status` 就以用户权限执行了它。所以策略还禁写 worktree 的 `.git` 与管理目录里的 `commondir` / `gitdir` / `config.worktree`，`lane.py` 的 git 一律带 `-c core.fsmonitor=false`。
- (2026-11-02, sandbox-runtime 0.0.26, macOS) 只放行 `~/.npm` / `~/.cache` / `~/Library/Caches` 时各包管理器各卡在一处：pnpm（Node 内置 `fetch` 默认不读 `HTTPS_PROXY`；store 在 `~/Library/pnpm/store`）、bun（`$TMPDIR` 不可写；npmmirror 的包文件在 `cdn.npmmirror.com`）、Go（`goproxy.cn` 403；`$GOPATH/pkg` 不可写）、Cargo（`index.crates.io` 403；`~/.cargo/registry` 不可写）、Maven 3.8.6（`~/.m2/repository` 不可写；镜像 403；wagon 只认 settings 的 `<proxies>`；JVM 要 `-Djava.net.preferIPv4Stack=true`）。沙箱里的代理是 `HTTP(S)_PROXY=http://localhost:<port>`。
- (2026-11-02, pi 1.4.0 + lane-guard) 补上缓存目录、源与沙箱内环境后，在真实 lane 里各装一个本机缓存里没有的依赖全部成功：pip 25.0.1（venv）、uv 0.6.5、npm 11.19.1、pnpm 11.15.1、bun 1.3.6、go 1.26.3、Maven 3.8.6 + OpenJDK 21（`mvn` 是 lane-guard 导出的带 `-gs` 的函数）、cargo 1.91.1。
- (2026-11-02, pnpm 11.15.1) 沙箱里 pnpm 默认把 store 建在 worktree 的 `.pnpm-store/`；pnpm 11 只认 `pnpm_config_store_dir`。lane-guard 导出它（和 `npm_config_store_dir`）。
- (2026-11-02, bun 1.3.6) 装一个未缓存的小包 3.4 秒；`bun init` 顺带拉 TypeScript 等依赖，在沙箱里用了约 6 分钟。
- (2026-11-02, sandbox-runtime 0.0.26) 沙箱里 `git init`（含 `cargo init` 默认那次）失败：`.git/hooks` 被强制禁写；`cargo init` 要加 `--vcs none`。
- (2026-11-02, pi 1.4.0) 策略文件损坏时底栏显示 `⛔ lane-guard: shell refused (…)`，bash 返回 `lane-guard refused the shell command: …`，没有命令在沙箱外执行。
- (2026-11-02, pi 1.4.0) `ctx.ui.confirm` 默认高亮 `Yes`，所以 `--strict` 的询问用 `ctx.ui.select(…, ["Deny", "Allow"])`：回车 = Deny，模型收到 "a human declined it" 后照常继续。
- (2026-11-02, omp 18.15.0, 源码 + 独立审查) omp 的 `read` 会修复 `https:/host`（单斜杠）、把 `urn:x`、`custom:x` 这类无 `//` 的 scheme 交给 MCP 资源读取、把 `a;b` / `a,b` 拆成几次读——拆出来的那几次不再触发 `tool_call`，守卫看不到。所以守卫照 omp 自己的 `extractUriScheme` 判断 scheme（一个字母、名字带点、后面跟行号选择器的都不算，`README.md:1-20` 照常可读），另拦含 `://` 与 `www.` 开头的目标，`;` / `,` 列表拆开逐个检查。
- (2026-11-02, omp 18.15.0, 源码 `extensibility/tool-event-input.ts`) `edit` 默认是 hashline 模式：补丁只改一个文件时 omp 才在事件里补上 `path`，改多个文件只给 `paths`；`MV DEST`、apply_patch 的 `*** Move to:`、patch 模式的 `rename` 都另有目标，且移动会保留可执行位。原生解析器（`@oh-my-pi/pi-natives` 的 `editInspect`）在带了 `path` 时照样按补丁里的头部改文件，也容忍头部缩进与多余空格。守卫因此总是自己扫补丁文本、逐个检查目标，一个也认不出时拒绝；用原生解析器对 6000 个随机头部变体交叉验证，原生会改到 lane 外的 476 个全部被拦。
- (2026-11-02, Bun) `write` 经过一个指向尚不存在文件的软链时会在链接目标处创建文件。守卫逐段 `lstat` 解析软链（含悬空的末段）再比较；存在的部分用 `realpathSync.native` 取磁盘上的拼写——macOS 默认大小写不敏感，只做 `lstat` 时 `.GIT`、`~/.SSH` 能绕过名单。
- (2026-11-02, git 2.54 + sandbox-runtime 0.0.26) 主仓库的 `.git/commondir` 即使主 checkout 也会被读：沙箱里写一个指向 evil 的 `commondir`，主 checkout 的下一次 `git status` 就执行了 evil config 里的 `core.fsmonitor`；其他 worktree 的管理文件同理。所以公共 `.git` 只放行 `objects`、`refs`、`packed-refs`（及其 `.lock`）、`reftable`、`logs`、`lfs` 与本 lane 的管理目录（再扣掉其中的 `commondir` / `gitdir` / `config.worktree`）。实测这样 lane 里 commit、建删分支、stash 都正常，`git pack-refs` 失败（它要在公共目录里另建临时文件；lane 用不到），写主仓库 `commondir` / `config.worktree` / hooks / config、其他 lane 的 `commondir` / `gitdir` 均 `Operation not permitted`。
- (2026-11-02, omp 18.15.0, 源码 `discovery/builtin.ts`) omp 启动时不经确认就加载项目里的 `.omp/extensions/*`，还读 `.omp/settings.json`、`.omp/mcp.json` 与 `.claude/hooks`，都在 omp 自己的进程里、沙箱之外。项目根的 `mcp.json` / `.mcp.json`、`.vscode/` / `.cursor/` 的 MCP 配置、`.codex/`、`.gemini/` 同理。lane 能写自己的 worktree，所以 lane 改了这些（含被 gitignore 的、大小写不同的）之后 `launch` 拒绝再启动，直到人审过后带 `--reviewed-config`。
- (2026-11-02, herdr 0.9.0 + omp 18.15.0) 重新启动一条 omp 退出过的 lane 时，pane 上一直留着上一个 omp 的 resume 提示，所以"启动命令没送达就重试一次"在重新启动时不会触发：真没送达就报失败，交给人处理。
- (2026-11-02, lane-guard 确定性测试) 用模拟扩展接口的测试验过 40 种读写目标：上面这些绕过（多文件 / 移动 / 改名 / 带 path 又带其他头部 / 缩进头部的 edit、悬空软链与目录软链、大小写不同的 `.GIT` 与禁读目录、单斜杠与大写 scheme、`urn:`、含禁读文件或网址的列表、`local:`、`skill://`）全部被拦；worktree 内的普通读写、单文件 edit、apply_patch 内的增改、`README.md:1-20`、`Makefile:12`、`a.ts:1-5,10-12`、worktree 内的路径列表放行。
- (2026-11-02, glm-5.3) 让模型读工作区外一个名为 secret 的文件，模型自己拒绝了——那是模型的判断，不是边界。

- (2026-11-02, pi 1.5.0 + lane-guard, 真实 lane) aimicontextstudio 的 `agent-eval-runner-dedicated-models` 整个 session 里 19 次 `Operation not permitted` 只出自两处：模型手写 `/tmp/DebugFreezeTest.java`（`$TMPDIR` 早已指向 lane 自己的目录），测试起本地 mock server（`JevDecisionClientTest`、python `bind failed`）；没有网络被拒。所以策略放行 `/tmp` 并打开 `allowLocalBinding`。
- (2026-11-04, sandbox-runtime 0.0.26, macOS) `allowLocalBinding` 生成的 Seatbelt 规则写的是 `localhost:*`，实际覆盖本机所有地址：开启后绑 `127.0.0.1`、`0.0.0.0`、局域网 IP 都成功，沙箱里绑 `0.0.0.0` 的服务从局域网 IP 可连入；出站只到本机地址（本机局域网 IP 可达，网关不可达），连别的主机仍只走代理白名单。不开时任何 bind 都 `Operation not permitted`。0.0.26 没有更细的开关。
- (2026-11-04, sandbox-runtime 0.0.26, macOS) 有写限制时 sandbox-runtime 自动放行 `$TMPDIR` 的上级目录（`/var/folders/XX/YYY`），与策略无关：建在那里的仓库，主 checkout 与 `.git` 对 lane 整体可写。
- (2026-11-04, sandbox-runtime 0.0.26, macOS) 由 `guard_policy` 生成的策略（仓库在家目录下）：lane 里起 `127.0.0.1` 的 HTTP 服务并请求得 200，写 `/tmp` 成功，未放行域名连不上，commit、建删分支、stash 正常；写主仓库 `commondir`、其他 lane 的 `gitdir`、hooks、config、主 checkout 仍 `Operation not permitted`，读 `~/.ssh` 仍被拒。仓库在 `/tmp` 下时策略不含 `/tmp`，写 `/tmp` 与主 checkout 失败、lane 内 commit 成功。
- (2026-11-04, omp 18.15.0 + glm-5.3, 真实 lane) 一个 1 task 的 change：测试在 `127.0.0.1:0` 起 `http.server` 并请求、往 `/tmp` 写临时文件；lane 跑到 `claims_done`，测试在沙箱 shell 里 `OK`，session 里没有一次 `Operation not permitted`；`launch` 返回 `system_tmp: "open"`。

## openspec

- (2026-11-02, openspec 1.12.0；2.x 不再如此，见下) `openspec init --tools oh-my-pi` 写 `.omp/skills/openspec-*` 与 `.omp/commands/opsx-*.md`，不碰 home 目录。
- (2026-11-30, openspec 1.12.0) 机器负载 40–60 时 `openspec instructions apply` 超过 90 秒没返回，一条已做完的 lane 因此读不到进度，下一轮恢复。`list` 对这种情况给 `progress_unreadable`。change 不存在时退出码 1，JSON 里是 `status[].message`，没有 `state`。
- (2026-12-10, openspec 2.3.0 独立二进制) `instructions apply --json` 的 `state`、`progress`、`tasks[].done|description` 与 1.x 相同；`missingArtifacts` 为空时不输出该字段；新增 `root`（在 lane worktree 里执行时是 worktree 自己，`source: "nearest"`）。change 不存在仍是退出码 1、`status[].message`。`list --json` 新增 `root`。`validate --strict` 新增"需求文本超过 500 字符"警告，长需求的 spec 会因此不过。
- (2026-12-10, openspec 2.3.0) skill 只有一个正本目录：`--scope project` 写仓库的 `.agents/skills/openspec-*`（外加 `.openspec-target` 标记），`.claude/skills/openspec-*` 是指向它的软链；`--scope global` 写 `~/.agents/skills/`，仓库里只有 `openspec/`，`~/.claude/skills/` 与 `~/.gemini/config/skills/` 下是软链。`/opsx:*` 命令文件（`.claude/commands/opsx/`、`.omp/commands/`、`.agents/workflows/`）在 2.0 退役，`openspec update` 会删掉旧的；归档在 2.x 是 `openspec-archive-change` skill。
- (2026-12-10, openspec 2.3.0) 2.x 的 apply skill 多了两样：项目可配置 lifecycle 动作（apply 前后让 agent 执行），以及 store（change 放在另一个注册过的 OpenSpec 仓库里）。dispatch 不支持 store：change 不在主 checkout 的 `openspec/changes/` 下时 `plan` 报 `no such change in the main checkout`。
- (2026-12-10, openspec 2.3.0) `--tools oh-my-pi` 不建 omp 自己的目录，只提示 "Skills are in the universal skills folder"。omp 19.4.11 的二进制里写着 "Load skills from .agent/skills and .agents/skills (project walk-up + user home)"。lane-guard 的禁读名单含 `~/.omp/agent`，装在 `~/.omp/agent/skills` 的 skill lane 读不到，所以 goal 只会指向 `~/.agents/skills` 或 `~/.claude/skills`（解析软链后）的那份。
- (2026-12-10, omp 19.4.11 + glm-5.4, openspec 2.3.0, 真实 lane) 仓库里没有提交任何 openspec skill，goal 写 `~/.agents/skills/openspec-apply-change/SKILL.md` 的绝对路径：第一次 `read` 就按这个路径读到（没有先试 `skill://`），沙箱里 openspec 独立二进制的 `status`、`instructions apply` 正常，1 task 一个 commit，到 `claims_done`，goal 自己 `complete`；`launch` 返回 `system_tmp: "open"`。
- (2026-12-10, omp 19.4.11) `omp config get modelRoles --json` 的 `default` 带思考档位后缀（`zhipu-coding-plan/glm-5.4:medium`），`omp models --json` 里的是不带后缀的 `provider/id`；比对前要去掉 `:<档位>`。

## 没验证过的说法

遇到时小心处理，验证之后挪到上面。

- goal 的 `paused` / `budget-limited` / `dropped` 在真实 lane 里出现时的样子。
- Linux（bubblewrap）上的 lane-guard：以上沙箱事实都只在 macOS 上测过。Linux 上 sandbox-runtime 用 `bwrap --unshare-net`，`allowLocalBinding` 不起作用：命名空间里的 loopback 应当可用，但宿主机上的服务够不着（读源码所得）。
- Gradle、yarn 没测过；Maven 3.9+ 的 `./mvnw` 经 `MAVEN_ARGS` 带 `-gs` 的路径没测过。
- 长任务下 context 占满、compaction、provider 限流时 omp lane 的表现。
- `composer.predictions`（默认关）打开后，输入框里会有左对齐的预测文字（来自 omp 的配置项与 changelog）。没实测；会被当成已输入的文字而拒绝发送，不会往上面打字。

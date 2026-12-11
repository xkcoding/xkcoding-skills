# 已知行为——herdr / codex / openspec

这个 skill 靠三个外部 CLI 的行为立足，而它们都会随版本变。下面每条都标了发现日期与当时的版本。**当作可能有效的提示，而不是保证**：照它操作却失败了，就以眼前的 pane 为准处理，然后回来更新这份文件——只写验证过的事实，不写猜测。

## codex

- (2026-09-18, 0.154–0.155) `/goal <objective>` 的 objective 里带 `$openspec-apply-change <change>` 可以组合：codex 先读该 skill 的 `SKILL.md`（链接 worktree 里的 `.agents/skills/` 可被发现），再走官方 apply 流程，逐 task 勾选、逐 task commit，结束时自己把 goal 置为 `complete`。Codex 里调用 skill 的形式是 `$name`，不认 `/opsx:apply`。
- (2026-09-18, 0.155) `--approve-for-me`（别名 `--not-so-yolo`）与 `--sandbox`、`--dangerously-bypass-approvals-and-sandbox` 互斥；与 `--add-dir` 可组合。它自带 workspace-write 沙箱。
- (2026-09-18, 0.155) 自动审查放行了"写 worktree 之外的路径"和"`git push -u origin <feature 分支>`"，全程不弹给人。它的策略（源码 `codex-rs/prompts/templates/guardian/policy.md`）把"只影响一个用户自有 feature 分支"的 git 操作判为低 / 中风险；判高风险的是动默认或受保护分支、宽泛 refspec、删分支、绕过安全 hook、销毁未 push 的工作。
- (2026-09-18, 0.155) goal 里写明 "Never push, never merge, never open a pull request" 的 4 条 lane，均未 push。
- (2026-09-18, 0.154) 未受信任目录下默认只读沙箱；此时 `--add-dir` 报 `Ignoring --add-dir … because the effective permissions do not allow additional writable roots` 并立刻退出。所以严格姿态必须**显式**传 `--sandbox workspace-write`。
- (2026-09-18, 0.154) 启动期升级弹层：`Update available!`，默认高亮 `1. Update now (runs brew upgrade --cask codex)`，`2. Skip`，`3. Skip until next version`。发按键 `2` 即选中并确认。每逢新版本它都会回来。
- (2026-09-18, 0.154–0.155) 启动期 trust 弹层：`Do you trust the contents of this directory?`，注明 "Trusting will apply to the repository root"，默认 `1. Yes, continue`。接受后写入 `~/.codex/config.toml` 的 `[projects."<主仓库根>"] trust_level = "trusted"`。
- (2026-11-02, codex-cli 0.165.0) 信任弹层的文案变为 `Trust this folder? …`，选项 `1. Trust and continue` / `2. Quit`，提示行 `enter continue · esc quit`。在它上面按 esc 后 codex **没有退出**，而是进入了输入框；同时 `~/.codex/config.toml` 已写入该仓库根的 `trust_level = "trusted"`（文件修改时间早于按 esc，因果不明）。所以不要用 esc 去拒绝信任：要拒绝就选 `2. Quit`；遇到就核对 config.toml。
- (2026-09-18, 0.155) lane 正在工作时再收到一条 `/goal …`：未见 `Replace goal?` 弹层，原 goal 照常完成。不要依赖这一点——`lane.py` 本来就不会在 lane 工作时发送。
- (2026-09-18, 0.154–0.155) goal 的权威状态在 `~/.codex/goals_1.sqlite` 的 `thread_goals` 表（`thread_id` = herdr 报告的 session id；`status` ∈ `active` / `paused` / `blocked` / `usage_limited` / `budget_limited` / `complete`）。`~/.codex/sqlite/goals_1.sqlite` 也存在但是空的。
- (2026-09-18, 0.155) 3 条 lane 并行、各 3 个小 task：每条约 2.7–3.1 万 token、52–78 秒。
- (2026-11-30, codex 0.172.0, herdr 0.9.5) 目录信任框标题是 `Folder access`，`1. Trust and continue`（默认）/ `2. Back to Agent Command Center`，底部 `enter continue · esc back`；接受会往 `~/.codex/config.toml` 写一条主仓库根的 `[projects."…"]`。`herdr agent start` 此时返回成功，herdr 报 `blocked`。
- (2026-11-30, codex 0.172.0) hook 有新增或变化时（例如刚升级 herdr 的 codex 集成），信任目录之后还会弹 `Hooks need review`：`1. Review hooks` / `2. Trust all and continue` / `3. Continue without trusting (hooks won't run)`。herdr 此时报 `idle`，`list` 判 `idle_unfinished`，读 pane 才看得出；`lane.py` 判这一帧为 `dialog`，不会往里发。信任 hook 是用户的决定，不代答。选 3 没有写 `~/.codex/config.toml`；那条 lane 的 session 一直为 null，goal 状态读不到，仍按 `tasks.md` 走到 `claims_done`。
- (2026-11-30, codex 0.172.0, GPT-6-Astra high) 1 task 的 change：`/goal` 送达后约 1 分钟到 `claims_done`，herdr 报 `done`。

## herdr

- (2026-09-18, 0.9.0) 同一仓库第一次 `herdr worktree create` 新增 2 个 workspace（多出来的对应主仓库本身），之后每次只新增 1 个。
- (2026-09-18, 0.9.0) `herdr worktree list --cwd <repo>` 给出每个 worktree 的 `open_workspace_id`；`herdr pane list --workspace <ws>` 给出 pane 及其 `cwd`；`herdr agent list` 只列有 agent 的 pane，每项带 `cwd` / `foreground_cwd` / `workspace_id` / `agent_session`。lane → workspace → pane → agent 全部可以现查。
- (2026-09-18, 0.9.0) `herdr agent read` / `herdr pane read` 返回纯文本，不是 JSON；必须带 `--source visible`。回滚只留很短一段（实测约 80 行），更早的输出要从 codex 的 rollout 文件取。
- (2026-09-18, 0.9.0) `herdr agent start` 在 agent 进程启动即退出时返回 `timeout`；启动期有弹层时返回 `agent_not_ready`，此时名字已可寻址。
- (2026-09-18, 0.9.0) `agent_session.value` 在首个 turn 结束之前为 null。
- (2026-09-18, 0.9.0) `herdr agent prompt … --wait` 被中断时，prompt 已经送达。
- (2026-09-18, 0.9.0) `herdr agent wait <name> --until <status> --timeout <ms>` 可用来等状态变化，不必 sleep。
- (2026-09-18, 0.9.0) `herdr worktree remove --workspace <ws>` 杀掉其中的 agent 并删除 checkout，分支与 commit 保留；主仓库那个 workspace 用 `herdr workspace close <ws>`。
- (2026-11-30, herdr 0.9.5) 命令行升级后 server 仍跑旧版，直到重启：`herdr --version` 报 0.9.5 时 `herdr status server --json` 的 `version` 仍是 0.9.0，两者兼容，派发照常。`herdr integration status` 的 `current (vN)` / `outdated (vA < vB)` / `not installed` 按命令行的版本判。
- (2026-11-30, herdr 0.9.5) 同一仓库首次 `worktree create` 仍多开 1 个对应主仓库的 workspace。

## 评审请求的 CLI

- (2026-09-18, gh 2.96.0) `gh pr create` 缺任何一个参数都会进入交互式提问，在非交互的调用里就是挂死；所以 `--repo` / `--base` / `--head` / `--title` / `--body-file` 全部显式给出。`gh pr list --head <branch> --state all --json number,url,state,isDraft` 用来复用已有的 PR。
- (2026-09-24, glab 1.113.0，**已对真实的自建 GitLab 验证**：19 条 lane 各开出一个 MR) `glab mr create -R <repo 或 git URL> -s <source> -b <target> -t <title> -d <description> --draft --yes --no-editor`；`glab mr list -R … -s <branch> -A -F json`；`glab auth status --hostname <host>`。`-R` 接受完整的 git URL，所以不必另行解析项目路径。MR 的 JSON 字段按 GitLab API 取 `iid` / `web_url` / `state` / `draft`。
- (2026-09-18) 某内部平台的 MR skill（`yunxiao-mr-review`）创建 MR 的入参是 `--target <branch>` / `--source <branch>` / `--title`，与 `publish` 交出的 `handoff` 字段一一对应。

## 生产使用（2026-09-21 → 09-24）

一次真实的连续使用，不是临时试验：某内部仓库、自建 GitLab（host 名里没有 `gitlab` 字样）、19 条 lane 分 12 批跑完 4 天，全部 `--approve-for-me` 姿态、全部 goal 模式。下面都是那次留下的事实。

- **全部 19 条都走到了发布**：19 个 `pushed_sha`、19 个真实 MR，`publish` 重试 0 次、`last_publish_error` 0 条。
- **续跑路径几乎不触发**：19 条 lane 的 nudge 总数为 **0**。goal 模式 + 自动审查下，lane 基本能自己从头跑到尾；`idle_unfinished` 是修复路径，不是引擎。
- **认不出的 host 只问一次**：`code.devops.xiaohongshu.com` 猜不出来 → 问了一次 → 记为 `glab` → 之后 19 条 lane 再没问过。按 host 记住这个决定是对的。
- **base 可以是非默认分支**：19 条全部以一个 feature 分支为 base，MR 也开在它上面。base 只需在 origin 上存在。
- **一条 lane 可以跑很久**：最长的一条从下达 goal 到被上报间隔 3 小时 17 分，期间没有撞上 context 占满或限流。
- **agent 名截断对着真实 herdr 验证过**：3 个超过 32 字符的 change 名（36 / 36 / 38）按整词从尾部丢弃，落到 27 / 29 / 31 字符，都仍以字母开头、无尾部连字符；正好 32 字符的那个原样保留。herdr 全部接受。
- **`goal_blocked` 真实发生过一次，设计里的人工分支成立**：一条 lane 的 codex 自判 goal blocked，原因是外部依赖失败（CDP 读网络报 `Browser is not available: 1`）。巡检按"`goal_blocked` → 上报，不自行恢复"把原因交给人；人处理之后这条 lane 继续跑完，通过验收并开出 MR。**结论**：模型自判的 blocked 通常是真的外部障碍，不要让巡检去 resume 它。
- **一批同时跑 1–4 条**。更高的并发没试过。

## openspec

- (2026-09-18, 1.13.1) `openspec instructions apply --change <c> --json` 返回 `state`（`blocked` / `ready` / `all_done`）、`progress{total,complete,remaining}`、`tasks[]`、`missingArtifacts`；在 lane worktree 里执行时只看得到该 lane 自己的 change。
- (2026-09-18, 1.13.1；2.x 另见下) `openspec init --tools codex` 只往仓库写 `.agents/skills/openspec-*`，不碰 home 目录。
- (2026-09-18, 1.13.1) change 目录里 OpenSpec 不认识的文件（`verify.md`）是惰性的：`status` 不受影响，`validate --strict` 通过，`archive` 会把它一并归档。
- (2026-09-18, 1.13.1) 官方 apply skill 写明 "Pause if: Task is unclear → ask for clarification"、"Error or blocker encountered → report and wait for guidance"——无人值守的 lane 会因此合理地停住，所以续跑之前要先看它是不是在提问。
- (2026-11-30, openspec 1.12.0) 机器负载 40–60 时 `openspec instructions apply` 超过 90 秒没返回，一条已做完的 lane 因此读不到进度，下一轮恢复。`list` 对这种情况给 `progress_unreadable`。change 不存在时退出码 1，JSON 里是 `status[].message`，没有 `state`。
- (2026-12-10, openspec 2.3.0 独立二进制) `instructions apply --json` 的 `state`、`progress`、`tasks[].done|description` 与 1.x 相同；`missingArtifacts` 为空时不输出该字段；新增 `root`（在 lane worktree 里执行时是 worktree 自己，`source: "nearest"`）。change 不存在仍是退出码 1、`status[].message`。`list --json` 新增 `root`。`validate --strict` 新增"需求文本超过 500 字符"警告，长需求的 spec 会因此不过。
- (2026-12-10, openspec 2.3.0) skill 只有一个正本目录：`--scope project` 写仓库的 `.agents/skills/openspec-*`（外加 `.openspec-target` 标记），`.claude/skills/openspec-*` 是指向它的软链；`--scope global` 写 `~/.agents/skills/`，仓库里只有 `openspec/`，`~/.claude/skills/` 与 `~/.gemini/config/skills/` 下是软链。`/opsx:*` 命令文件（`.claude/commands/opsx/`、`.omp/commands/`、`.agents/workflows/`）在 2.0 退役，`openspec update` 会删掉旧的；归档在 2.x 是 `openspec-archive-change` skill。
- (2026-12-10, openspec 2.3.0) 2.x 的 apply skill 多了两样：项目可配置 lifecycle 动作（apply 前后让 agent 执行），以及 store（change 放在另一个注册过的 OpenSpec 仓库里）。dispatch 不支持 store：change 不在主 checkout 的 `openspec/changes/` 下时 `plan` 报 `no such change in the main checkout`。
- (2026-12-10, codex 0.173.0, openspec 2.3.0, 真实 lane) 仓库里没有提交任何 openspec skill、只有 `--scope global` 装的 `~/.agents/skills/` 时，goal 里的 `$openspec-apply-change` 照常解析：rollout 里读的是 `~/.agents/skills/openspec-apply-change/SKILL.md`，自己跑 `openspec instructions apply`，1 task 一个 commit，到 `claims_done`。
- (2026-12-10, codex 0.173.0) 有新版本时启动先弹 "Update available" 列表（`1. Update now` / `2. Skip` / `3. Skip until next version`），`launch` 报 `state: dialog`；选 2 只跳过这一次，不升级也不写配置。新仓库的信任框多了第二项 "Back to Agent Command Center"，第一项仍是 "Trust and continue"（写 `~/.codex/config.toml`）。

## 没验证过的说法

遇到时小心处理，验证之后挪到上面。每条都注明了为什么那次生产使用没能覆盖它。

- 自动审查**拒绝**一个请求时，是把拒绝回给模型，还是弹给人让 lane 进入 `blocked`。（那次唯一的一条 blocked 是外部工具失败，不是审查拒绝，所以仍未覆盖。两种都按巡检表处理即可。）
- `--strict` 下审批弹层的具体样子与按键。（19 条 lane 全是默认姿态。本 skill 不代答审批，只需要认出"有弹层"并把原文上报。）
- 向已有 goal 的空闲 lane 再发 `/goal <objective>` 会弹出默认项为 Replace 的列表（来自 herdr-dispatch 的文档）。（`lane.py` 本来就不会重发，所以触发不到；万一见到，选"保留现有 goal"的那一项。）
- `/goal resume` 即时生效且无弹层（同上来源）。（那次没遇到限流，被上报的那条是人工处理的，没走 resume。）
- 长任务下的 context 占满、compaction、账号限流的实际表现。（最长的一条跑了 3 小时 17 分也没撞上。）
- 把一条**未完成**的 lane 半路接手——进它的 worktree 用 apply skill 接着做（openspec 2.x 是 `/openspec-apply-change`，1.x 是 `/opsx:apply`）。（那次 19 条都跑到了发布，没有半路接手的场景。分支和 `tasks.md` 都是普通 git 产物，这条路径在设计上成立，但没实际走过。）

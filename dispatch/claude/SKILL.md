---
name: claude
description: >-
  Dispatches already-proposed OpenSpec changes to Claude Code itself — one herdr worktree lane per change, each a separate Claude Code session running the standard OpenSpec apply in auto permission mode inside Claude Code's sandbox, with the user's own settings left out and file writes fenced to the lane — then supervises the lanes, independently verifies finished work, pushes the branch and opens a draft review request (GitHub PR via gh, GitLab MR via glab, or an internal forge through whatever MR tool or skill the runtime has). OpenSpec's tasks.md is the only progress record.
  Use when the user asks to dispatch / 派发 / 外包 / hand off an OpenSpec change to Claude Code or to "another Claude", wants several changes applied in parallel Claude Code sessions that outlive this one, asks how the dispatched lanes are doing, or invokes /dispatch:claude with or without its status / setup sub-commands. Requires Claude Code running inside a herdr pane.
argument-hint: '[<change> …] [--strict] [--ready] [--no-pr] [--no-loop] | status | setup'
metadata:
  author: xkcoding
  version: "0.1.0"
---

# /dispatch:claude

把已经 propose 好的 OpenSpec change 交给另一个 Claude Code 会话去做：每个 change 一条 lane——一个 git worktree、一个分支、一个 Claude Code——lane 里跑标准的 OpenSpec apply。你是**调度者**：不写实现，只派发、盯进度、亲手验收、push 验证过的分支并开评审请求（PR / MR）。

`/openspec-apply-change` = 我在这里做；`/dispatch:codex`、`/dispatch:omp`、`/dispatch:agy`、`/dispatch:claude` = 派给对应的执行者。同一个仓库里每个 change 各选各的；任一入口的 `status` 都管**全部** lane，按每条 lane 自己的执行者判断。

和在本会话里用 subagent 的区别：lane 在本会话结束后继续跑，pane 可见、用户随时能接手，不占本会话的上下文。代价：**lane 与本会话共用同一个订阅的额度**。

用用户的语言回复；commit、评审请求用英文。

## 子命令

| 输入 | 做什么 |
|---|---|
| `<change> [<change> …]` | [派发](#派发) |
| 不带 change 名 | 列出可派发的 change 让用户选，然后派发 |
| `status` | 对所有 lane [巡检](#巡检)一次 |
| `setup` | 环境检测与上手引导 → 读 `references/setup.md` |

派发可带：`--strict`（见下）、`--ready`（评审请求开成 ready，默认 draft）、`--no-pr`（只 push）、`--no-loop`（不武装定时巡检）。

| 姿态 | Claude Code 模式 | 越界的文件写入 | 其余要批准的动作 |
|---|---|---|---|
| 默认 | `auto` | 拒绝，原因回给模型，lane 不停 | Claude Code 的分类器逐个判定 |
| `--strict` | `acceptEdits` | 停下来问人 | 停下来问人 |

两种姿态都开沙箱、都不许出沙箱。用户要"跳过审批 / bypassPermissions / `--dangerously-skip-permissions`"：不提供。

## 前置检查

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/doctor.sh" --executor claude
```

只读 JSON；每个工具**实际执行**过 version 命令。

- 停下、请用户运行 `/dispatch:claude setup`：`required_tools` 有 `ok: false`；`logins.claude_logged_in` 为 false；`env.herdr_claude_integration` 为 `missing`；不在 herdr pane 里；不在 git 主 checkout；仓库没有 `openspec/`；`repo.apply_skill.source` 为 null。**派发与巡检路径上不安装、不登录、不初始化任何东西。**
- `env.sandbox_platform_supported` 为 false → 停下：claude lane 靠 Claude Code 的沙箱。
- `repo.apply_skill.source` 为 `user` → lane 读家目录那份，确认页提一句。
- 只报告一行、继续：`gh` / `glab` 缺失或未登录（只影响开评审请求）；集成 `outdated` / `unknown`（附 `herdr integration install claude`）；版本与 `verified_against` 不同；`env.herdr_server_version` 与命令行版本不同（重启 server 由用户决定）。

## lane 的边界

由 `launch` 生成、只对本次会话生效（不写用户配置），路径在 `policy_file`：

- **不加载用户级配置**（`--setting-sources project,local`）：用户的插件、`~/.claude/skills`、MCP、hooks 都不在 lane 里，dispatch 自己也不在。仍会加载：`~/.claude/CLAUDE.md`、claude.ai 连接器（如 claude-artifacts，在沙箱外运行，能把内容发到外部）、内置 skill。apply skill 因此按文件路径写进 goal。
- **Bash 在沙箱里**，不许出沙箱：只可写 lane worktree、主仓库 `.git` 里 commit 要写的部分、本 lane 的 admin 目录、临时目录与包管理器缓存；网络只到公共包源与用户为 npm / pip / Go / Maven / Cargo 配置的源；读不到凭据目录。
- **文件工具不归沙箱管**，由随 skill 发布的 `scripts/lane-fence.py`（PreToolUse hook）限制在 worktree 内，按真实路径判断，读不懂输入就拒绝。
- **防嵌套**：lane 的环境里有 `DISPATCH_LANE=<change>`，此时 `lane.py` 只回答 `list` 与只读的 `forge`。
- **项目配置**：Claude Code 在沙箱外加载仓库的 `.claude/`（settings、hooks、skills、agents）与 `.mcp.json`——派发不信任的仓库前先看一眼。lane 改了这些，`launch` 拒绝再启动，直到用户审过（`--reviewed-config`）。
- 仓库在临时目录下（`$TMPDIR`、`/tmp`）时 `launch` 拒绝：Claude Code 的沙箱总是放行那里。

`launch` 在 agent 就绪后、goal 之前确认 settings 真的被读到：herdr 报出 session id（只有 policy 里的 hook 会上报），且 pane 上没有 settings 警告。否则停掉 agent 并报告。

## 调度原则

- **进度只认 OpenSpec。** 进度是 lane worktree 里的 `tasks.md`，完成是 `state: all_done`。主 checkout 里同名的 change 是永远不会被勾选的旧副本。每次巡检都现查，不依赖对话记忆。
- **声明与屏幕都不是结论。** lane 说做完、herdr 报 `idle`、goal 显示 `complete`——都只是"该验收了"。一次调用没正常返回不代表没送达，先看 lane 实际怎样。
- **先看再动。** 发任何东西前看 pane；有选择框时什么都不发（提交的文字会按下高亮项）。审批框是人的决定：只转达，不按键。
- **只碰自己的，只做可逆的。** 只操纵工作目录是某条 lane worktree 的 agent；永不 `focus`、永不 `herdr server stop`；永不 commit / push base 分支、不 force-push、不 merge、不 archive、不删 worktree 或分支——这些最后打印给用户。
- **拿不准就交给人。** lane 在提问、有弹层在等人、一个 worktree 里有两个 agent——把原话报给用户。

## 脚本

机械操作都在 `lane.py` 里，不要手工重做（搬目录、拼 refspec、拼 settings 都容易错）。每个子命令打印**一个** JSON；`"ok": false` 时 `error` 写着拒绝的原因——那是信息，不是要绕过的障碍。

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" <子命令> …
```

| 子命令 | 作用 |
|---|---|
| `plan [<change> …] --executor claude [--strict] [--no-pr]` | 只读：可派发与否及原因、分支 / worktree / agent 名、base、发布能做到哪一步 |
| `create <change> --executor claude` | 建 worktree 与 `change/<change>` 分支；未提交的 change 成为该分支首个 commit；base 不动 |
| `launch <change> --executor claude [--strict] [--reviewed-config]` | 写会话级 settings、启动 Claude Code、启动后确认；返回 `state`（`ready` / `dialog` / `exited` / `unknown`）、`startup_problem`、`pane_tail`、`policy_file` |
| `prompt <change> --goal \| --plain \| --continue \| --correct "<text>"` | 发一条 prompt；先确认身份、空闲、无弹层；goal 只发一次，发之前再做一次启动后确认。`--resume` 被拒绝（Claude Code 的 `/goal` 没有 resume） |
| `list [--table]` | 所有 lane 的总览、执行者、goal 状态与 `verdict` |
| `record-verify <change>` | 从 stdin 的 JSON 写 `verify.md` 并提交；claude lane 的出处行列出 lane 实际用到的全部模型 |
| `publish <change> --title "<t>" [--body-file F] [--ready] [--no-pr] [--via gh\|glab\|handoff] [--ack-remote]` | 检查越界 push → 显式 refspec push → 开评审请求或交出 `handoff` |
| `forge [--set gh\|glab\|handoff\|none [--tool NAME]] [--forget]` | 这个 host 用什么开评审请求；按 host 记住 |
| `note <change> escalate "<reason>" \| clear \| review-url <url>` | 记下 / 清除"已上报"；记下别的工具开出的评审请求地址 |

## 评审请求工具

push 是纯 git；只有"开评审请求"取决于托管平台，不要假设是 GitHub。按 `plan` 返回的 `review.mode`：

| `review.mode` | 发布时 |
|---|---|
| `review` | GitHub → `gh` / GitLab → `glab`，已登录：`publish` 自己开 |
| `handoff` | 用户为这个 host 指定了运行时里的工具或 skill（`review.tool`）：`publish` 只 push 并返回 `handoff`（`remote_url` / `source_branch` / `target_branch` / `title` / `body_file` / `draft`），用那个工具开（skill 就用 `Skill` 调用），拿到地址后 `note <change> review-url <url>` |
| `undecided` | 认不出的 host：在确认页里一并问用户一次（`gh` / `glab` / 运行时里对得上的 MR 工具或 skill / 不开），`forge --set …` 记住 |
| `push-only` / `local-only` | 做不到，把 `reason` 告诉用户 |

正文总是先落成文件（`body_file`）再交给工具。

## 派发

1. **计划。** `plan <change…> --executor claude [--strict]`。不可派发的把 `reason` 原样告诉用户，其余继续；`tasks_without_verification` 非空时提醒：这些 task 验收时只能读 diff。
2. **确认一次。** 每个 change 的分支、worktree、剩余 task 数、change 目录状态（`untracked` → 成为 lane 分支首个 commit；`tracked` → 从 HEAD 拉分支），再说清：
   - 姿态（按上表）与边界要点：用户级配置不加载；Bash 在沙箱里；文件写入限于 worktree；claude.ai 连接器与仓库自带的 `.claude/` 配置在沙箱外。
   - 额度：**这 N 条 lane 与本会话共用同一个订阅的额度**；超过 2–3 条时可能把本会话也卡住。
   - 做完之后：按 `review` 如实说（我验收、写 `verify.md`、push、对 `<pr_base>` 开 draft 评审请求，或做不到的原因）；`undecided` 在这里一并问掉。
   - 永远不会发生的事：不动 `<pr_base>`；不 merge、不 archive、不删 worktree；不改你的 Claude Code 配置。
   用 `AskUserQuestion` 问一次：`按此派发` / `取消`。**得到回答之前不创建任何东西。**
3. **逐个 `create`。** 一条失败就记下、继续下一条，不删已建好的东西。返回的 `new_workspaces`（第一次派发时 herdr 为主仓库多开的 workspace）告诉用户可以自行关闭。
4. **逐个 `launch`，全部启动完再下达 goal。**
   - `ready` → 下一步。
   - `dialog` → 这个仓库第一次被 Claude Code 打开：信任询问，之后可能还有 CLAUDE.md 外部 import 询问。两者的任一选项都会按仓库记进用户的 `~/.claude.json`，所以把选项原文用 `AskUserQuestion` 交给用户选，再用 `herdr agent send-keys <agent> …` 按他的选择操作（选项从上往下，用 `down` 移动、`enter` 确认）；同一仓库以后的 lane 不会再问。认不出的弹层同样交给用户。
   - `exited` → `pane_tail` 里是真正的报错（未登录、额度耗尽、沙箱不可用），记为失败原因，不原样重试。
   - `ok: false` 带 `startup_problem` → settings 没被读到或被警告；agent 已停。把原文交给用户。
   - `ok: false` 带 `files` → lane 改了项目配置；清单交给用户审，同意后才带 `--reviewed-config` 再 `launch`。
5. **逐个 `prompt <change> --goal`。** goal 文本由脚本持有，以 `/goal` 发出。被拒时改用 `--plain`，告诉用户这条 lane 每个 turn 结束都会停、靠巡检续跑。
6. **收尾。** 立刻巡检一次；除非 `--no-loop`，用 `Skill` 调用 `loop`，参数 `5m /dispatch:claude status`，告诉用户怎么停。报告每条 lane 的分支 / worktree / 启动结果，并说明"会话结束后 lane 继续跑，回来执行 `/dispatch:claude status` 即恢复监督"。

## 巡检

`list`（给用户看用 `--table`），按 `verdict` 处理。无变化的 lane 不读 pane。总览里的 codex、omp、agy lane 按同一张表处理，但往它们发东西、处理它们的弹层时按各自入口的规则。claude lane 的 goal 状态（`active` / `complete`）来自它的 session 记录，只作参考。

| verdict | 做什么 |
|---|---|
| `working` | 不打扰 |
| `claims_done` | [验收与发布](#验收与发布) |
| `verified_unpublished` | 直接 `publish` |
| `published` | 只报告 |
| `progress_unreadable` | 一行报告（附 `progress_error`），不催、不验收；连续几次读不到就交给用户 |
| `idle_unfinished` | 读 pane。在提问或报阻塞（额度耗尽、登录失效）→ 原话交给用户并 `note … escalate`。只是停了 → `prompt --continue`。`nudges_without_progress` ≥ 2 → 不再续跑，上报 |
| `blocked` | 读 pane，把请求原文交给用户（`--strict` 下的审批都在这里）。**不代答，不按键** |
| `goal_paused` / `goal_budget_limited` / `goal_dropped` / `goal_blocked` | 不会出现在 claude lane；其他执行者的上报，不恢复 |
| `goal_usage_limited` | 只会出现在 codex lane：按 `/dispatch:codex` 的规则 `prompt --resume`，每次巡检最多一次 |
| `lane_pushed_itself` | 上报；用户明确接受后才 `publish --ack-remote` |
| `no_agent` | 刚 `create` 完 → `launch`。否则 agent 已退出 → 上报，由用户决定重新 `launch`（之后用 `--continue`）还是原地 `/openspec-apply-change` |
| `unknown_executor` / `ambiguous_agent` | 不碰，上报 |
| `awaiting_user` | 一行带过；用户答复后 `note … clear` |
| `herdr_unreachable` | 照常报告进度，不操纵任何 lane；请用户回到 herdr pane 里再执行 |

`all_settled` 为 true 时停掉定时巡检；没武装又有未了结的 lane 时重新武装。

## 验收与发布

在 lane 的 worktree 里（不是主 checkout）：

1. 逐个 task 重跑它写明的验证；没写的读 `git diff <base>..HEAD` 对照 spec，evidence 里写"无机械检查，依据 diff 判断"。
2. `openspec validate <change> --strict`。
3. 看 commit：每 task 一个、有没有夹带无关改动（粒度粗只记一笔）。
4. 任何一项不过 → `prompt <change> --correct "<哪条检查、输出是什么>"`，什么都不 push。
5. 全过 →

```bash
echo '{"tasks":[{"id":"1.1","check":"<命令或判断依据>","result":"pass","evidence":"<输出摘要>"}],"deviations":[]}' \
  | python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" record-verify <change>
```

6. `publish <change> --title "<type>(<scope>): <summary>"`（Conventional Commits，不放 lane 名）。自写正文用 `--body-file`，须说明代码由 Claude Code（`verify.md` 里的模型）在哪种姿态下编写。带 `handoff` 的按[评审请求工具](#评审请求工具)处理。
7. push 被拒（non-fast-forward）→ 停下上报，**不 force**。

返工：reviewer 要改什么，就往 lane 的 `tasks.md` 加 task 或取消勾选，下次巡检自然回到 `idle_unfinished`。

## 交还给人

全部了结后打印（**不执行**），清理在前（git 拒绝删除仍被检出的分支）：

```bash
herdr worktree remove --workspace <ws>          # 杀掉其中的 Claude Code，丢弃未提交的改动
gh pr merge <number> --squash --delete-branch   # GitLab: glab mr merge <iid>；其它平台在页面上合并
/openspec-archive-change <change>               # openspec 1.x 是 /opsx:archive
```

会话级 settings 留在 `~/.claude/dispatch/<repo-id>/<change>-claude-settings.json`，可随时删；lane 的会话记录在 `~/.claude/projects/` 下按 worktree 路径命名的目录里。用户让你 archive：不做，指给他项目的归档流程。

## 技术事实

2026-12-11 在 Claude Code 2.1.345、herdr 0.9.5（claude 集成 v11）、macOS 上实测。当提示不当保证：不符时以眼前为准，并更新 `references/known-behaviors.md`。

- 第一次在某个仓库启动会先后问信任与外部 import；答案按主仓库根目录记录，同仓库的后续 lane 不再问。import 询问期间 herdr 报 `idle`（引擎会读 pane 纠正为 `blocked`）。
- 会话可能因安全拦截中途换模型（底栏 `switched to … after a flagged message`）；`verify.md` 会列出所有用过的模型。
- 不带参数的 `/goal` 打开一个要按 esc 关的面板——不要发它，goal 状态由 `list` 从 transcript 读。
- Claude Code 会在主仓库根目录建空目录 `.claude/.cc-writes/`，属于它自己的记账。

## References 索引

| 文件 | 何时加载 |
|---|---|
| `references/setup.md` | 用户执行 `setup`，或前置检查没过、要告诉用户怎么补 |
| `references/known-behaviors.md` | 行为与上面不符、认不出的弹层或报错、或想确认某个行为是否验证过 |

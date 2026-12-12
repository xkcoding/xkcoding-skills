---
name: agy
description: >-
  Dispatches already-proposed OpenSpec changes to agy (the Google Antigravity CLI) — one herdr worktree lane per change, each running the standard OpenSpec apply in agy's Auto mode inside agy's own terminal sandbox, with whatever Gemini model agy is configured for — then supervises the lanes, independently verifies finished work, pushes the branch and opens a draft review request (GitHub PR via gh, GitLab MR via glab, or an internal forge through whatever MR tool or skill the runtime has). OpenSpec's tasks.md is the only progress record.
  Use when the user asks to dispatch / 派发 / 外包 / hand off an OpenSpec change to agy, Antigravity or Gemini, wants a change applied on their Google account's quota in an isolated worktree, asks how the dispatched lanes are doing, or invokes /dispatch:agy with or without its status / setup sub-commands. Requires Claude Code running inside a herdr pane.
argument-hint: '[<change> …] [--ready] [--no-pr] [--no-loop] | status | setup'
metadata:
  author: xkcoding
  version: "0.1.0"
---

# /dispatch:agy

把已经 propose 好的 OpenSpec change 交给 agy（Google Antigravity CLI）去做：每个 change 一条 lane——一个独立的 git worktree、一个分支、一个 agy——lane 里跑的就是标准的 OpenSpec apply。你是**调度者**：不写一行实现，只负责派发、盯进度、亲手验收、把验证过的分支 push 出去并开评审请求（PR / MR）。

`/openspec-apply-change` = 我在这里做；`/dispatch:codex` = 派给 codex；`/dispatch:omp` = 派给 omp；`/dispatch:agy` = 派给 agy；`/dispatch:claude` = 派给另一个 Claude Code 会话。同一个仓库里每个 change 各选各的；任一入口的 `status` 都管仓库里**全部** lane，并按每条 lane 自己的执行者判断。

agy 用的模型与账号是 agy 自己配置的（用户登录的 Google 账号、`/model` 里选的模型），这里不传、不改、不读凭据。

用用户的语言回复；commit、评审请求用英文。

## 子命令

| 输入 | 做什么 |
|---|---|
| `<change> [<change> …]` | 派发这些 change → [派发](#派发) |
| 不带 change 名 | 列出可派发的 change 让用户选，然后派发 |
| `status` | 对所有 lane 巡检一次 → [巡检](#巡检) |
| `setup` | 环境检测、征得同意后协助安装、上手引导 → 读 `references/setup.md` |

派发可带：`--ready`（评审请求直接开成 ready，默认 draft）、`--no-pr`（只 push，不开评审请求）、`--no-loop`（不武装定时巡检）。

**agy 只有一种姿态：Auto 模式 + agy 自己的 terminal sandbox。** 用户要 `--strict`：说明不提供——agy lane 的每条 git 命令都要出沙箱，严格姿态等于每个 commit 都停下来等人；要严格审批就改用 `/dispatch:codex --strict`、`/dispatch:omp --strict` 或 `/dispatch:claude --strict`。用户要"跳过审批 / yolo / `--dangerously-skip-permissions`"：同样不提供——Auto 模式已经不需要人盯着，而审查 agent 是 lane 里 git 命令唯一的关卡。

## 前置检查

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/doctor.sh" --executor agy
```

只读，输出一份 JSON。它对每个工具**实际执行** version 命令——`PATH` 上存在但跑不起来的 shim 也算缺失。agy 的登录与模型在一个临时空目录里用不起 turn 的 `-p /usage`、`-p /model` 读取，不会加载目标仓库的配置。

- `required_tools` 里有 `ok: false`、`logins.agy_signed_in` 为 false、`env.herdr_antigravity_integration` 为 `missing`、不在 herdr pane 里、不在 git 主 checkout、仓库没有 `openspec/`、`repo.apply_skill.source` 为 null（仓库里没有**已提交**的 apply skill，`~/.gemini/config/skills/` 下也没有） → 停下，说清缺什么，请用户运行 `/dispatch:agy setup`。**派发和巡检路径上不安装、不登录、不初始化任何东西。**
- `env.sandbox_platform_supported` 为 false（不是 macOS 或 Linux）→ 停下：agy lane 靠 agy 自己的 terminal sandbox，这里没有。
- `repo.apply_skill.source` 为 `user`：lane 会用家目录里的那份（openspec 2.x 用 `--scope global` 安装就是这样），确认页里提一句；为 `repo` 时用仓库里提交的那份，即使家目录里有更新的版本。
- `gh` / `glab` 缺失或未登录不算停：它们只管"开评审请求"，push 不需要它们。具体会怎样由 `plan` 返回的 `review` 决定，在确认页里提前说明。
- `env.herdr_antigravity_integration` 为 `outdated`（装了，但比 herdr 命令行期望的旧）或 `unknown`（没看懂 herdr 的回答）：报告一行，带上 `herdr integration install antigravity-cli`，继续。
- 工具版本与 `verified_against` 不同，或 `env.herdr_server_version`（正在跑的 server，空串为读不到）与 herdr 命令行版本不同：各报告一行，继续。server 要不要重启由用户决定，重启会影响里面的 agent。

## 调度哲学

**进度只有一份真相，在 OpenSpec 里。** 计划是 change 的 artifact，进度是 lane 里那份 `tasks.md`，完成声明是 `state: all_done`。不另建任何进度文件。每次巡检都从 git、herdr、openspec 现查，不依赖对话记忆，也不依赖上一个会话——所以读进度永远在 lane 的 worktree 里读，主 checkout 里的同名 change 可能是一份永远不会被勾选的旧副本。agy 没有可读的 goal 状态，所以这一条对 agy lane 是全部依据。

**声明不是结论，屏幕也不是。** lane 说做完了、herdr 报 `idle`——都只是"该去验收了"的信号。agy 的界面摘要尤其不能当证据：一次被规则拒绝的写入，界面上照样显示 `Edited 1 file`。验收由你在 lane 的 worktree 里亲手重跑，看文件系统和 git，不看 pane 上的总结。同理，一次调用没有正常返回，不代表 lane 没收到：被中断的 prompt 多半已经送达，先看 lane 实际怎样了再决定下一步。

**先看再动。** 往 lane 发任何东西之前先看它的 pane。有选择列表停在那里时什么都不发——提交的文字会按下高亮项。agy 弹给人的审批框是人的决定，不是你的：只转达，不按键。认不出来的弹层，把原文交给用户。

**只碰自己的，只做可逆的。** 只操纵工作目录就是某条 lane worktree 的那个 agent；永不 `focus`（会抢用户的焦点），永不 `herdr server stop`。永不 commit 或 push base 分支；永不 force-push；永不 merge、archive、删 worktree、删分支——这些命令最后打印给用户，由人来跑。

**边界来自 agy 自己的机制，启动前先确认它们真的生效。** 每条 lane 带一份只对本次会话生效的 settings（不写进用户的 agy 配置）：打开 terminal sandbox；把 lane 的 worktree 设为本次会话唯一新增的受信任目录（所以没有 trust 弹层）；`deny write_file(<主 checkout>)`。agy 对写错结构的 `permissions` 不报错、直接忽略，所以 `launch` 会先让 agy 把这份 settings 读回来，规则不在就拒绝启动。沙箱里的命令写不了 lane 以外的任何地方，也读不到 `~/.config` 等凭据位置。

**git 在沙箱外，由 agy 的审查 agent 逐条放行——这是取舍，不是漏洞。** agy 的沙箱把 `.git` 当受保护路径，linked worktree 在沙箱里连 `git status` 都跑不了，`--add-dir` 也打不开。所以 lane 的每条 git 命令都申请出沙箱，由 Auto 模式里另一个 agent 判定后执行，不问人。这和 codex 默认姿态的信任模型相同：越界操作交给执行者自己的审查模型。代价有两个，确认页如实说：审查 agent 放行过 lane push 自己的分支，所以"lane 不 push"靠 goal 里写明，加上发布前检查 origin 上是不是已经有了这条分支；被放行的命令不受沙箱约束，理论上也能动主 checkout，`deny write_file` 只管 agy 的编辑工具。

**agy 进程在沙箱外加载项目配置。** 信任 lane 之后，agy 会读 `.agents/` 下的 hooks、plugins、agents、rules、sidecars 等，以及 `.gemini/`——仓库自带的这些会在 lane 启动时以用户权限生效，派发不信任的仓库前先看一眼。lane 自己改了这些（`.agents/skills/` 与 `.agents/workflows/` 除外，那里只是给模型的文字），`launch` 拒绝再启动它，直到用户审过（`--reviewed-config`）。

**拿不准就交给人。** lane 在提问、有弹层在等人、同一个 worktree 里有两个 agent——把原话报给用户，不要替他回答。

## 脚本

机械、易错的操作都在 `lane.py` 里，不要手工重做它们（手工搬目录、拼 refspec、拼 agy 的 settings 都容易出错）。每个子命令打印**一个** JSON；`"ok": false` 时 `error` 写着它为什么拒绝——拒绝是信息，不是要绕过的障碍。

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" <子命令> …
```

| 子命令 | 作用 |
|---|---|
| `plan [<change> …] --executor agy [--no-pr]` | 只读。哪些 change 可派发、不可派发的原因（已有 lane 时附 `lane_executor`）、推导出的分支 / worktree / agent 名、base、发布能做到哪一步 |
| `create <change> --executor agy` | 建 worktree 与 `change/<change>` 分支；change 还没提交时，把它搬进 worktree 成为该分支的首个 commit。base 分支不会被动 |
| `launch <change> --executor agy [--reviewed-config]` | 写 lane 的会话级 settings、让 agy 读回确认、在 lane 的 pane 里启动 agy；返回 `state`：`ready` / `dialog` / `exited` / `unknown`，附 `pane_tail`、`model`、`policy_file` |
| `prompt <change> --goal \| --plain \| --continue \| --correct "<text>"` | 发一条 prompt。发之前自动确认身份、确认 lane 空闲、确认没有弹层；goal 只会发出一次。agy 没有 goal 状态，`--resume` 会被拒绝 |
| `list [--table]` | 所有 lane（含 codex、omp、claude 的）的总览、执行者与 `verdict`。`--table` 每条 lane 一行，给人看 |
| `record-verify <change>` | 从 stdin 的 JSON 写 `verify.md` 并提交到 lane 分支 |
| `publish <change> --title "<t>" [--body-file F] [--ready] [--no-pr] [--via gh\|glab\|handoff] [--ack-remote]` | 检查越界 push → 显式 refspec push → 能自己开评审请求就开（或复用已有的），否则交出 `handoff` |
| `forge [--set gh\|glab\|handoff\|none [--tool NAME]] [--forget]` | 这个远端的 host 用什么开评审请求；选择按 host 记住 |
| `note <change> escalate "<reason>" \| clear \| review-url <url>` | 记下 / 清除"已上报给用户"；记下别的工具开出来的评审请求地址 |

## 评审请求工具

push 是纯 git，任何托管都一样；**只有"开评审请求"取决于代码放在哪**。不要假设是 GitHub。`plan` 返回的 `review.mode` 说明这个仓库会怎么走：

| `review.mode` | 含义 | 发布时 |
|---|---|---|
| `review` | host 是 GitHub → `gh`，或 GitLab → `glab`，且该 CLI 已登录 | `publish` 自己开（全参数显式，不会卡在交互提问上） |
| `handoff` | 用户为这个 host 指定了运行时里的某个工具或 skill（记在 `review.tool`） | `publish` 只 push，并返回 `handoff`：`remote_url` / `source_branch` / `target_branch` / `title` / `body_file` / `draft`。用那个工具开——是 skill 就用 `Skill` 调用它，把这几样交给它；拿到地址后 `note <change> review-url <url>` |
| `undecided` | 认不出的 host，也没有记住过选择 | 在派发的确认页里**一并问用户一次**：`gh` / `glab` / 运行时里现有的某个 MR 工具或 skill（看看可用的 skill 列表里有没有对得上这个 host 的）/ 不开。然后 `forge --set …` 记住，同一个 host 以后不再问 |
| `push-only` / `local-only` | 做不到，`reason` 里写着为什么 | 如实告诉用户，不硬开 |

评审请求的正文永远先落成文件（`handoff.body_file`），再交给任何工具——换工具不用重写，也留了一份记录。具体的 `gh` / `glab` / 某个 skill 只是例子；运行时里有别的等价工具，按同样的规则用。

## 派发

1. **计划。** `plan <change…> --executor agy`。不可派发的 change 把 `reason` 原样告诉用户（已有 lane 时说明它由哪个执行者在跑），其余照常继续；`tasks_without_verification` 非空时提醒用户：这些 task 没写怎么验证，验收时只能靠读 diff。
2. **确认一次。** 展示每个 change 的分支、worktree、剩余 task 数、change 目录状态（`untracked` → 会成为 lane 分支的首个 commit；`tracked` → 从当前 HEAD 拉分支）、模型（`doctor` 的 `logins.agy_model`），再加三句话：
   - 姿态——`agy Auto 模式 + terminal sandbox：lane 内的编辑与沙箱里的命令直接执行；要出沙箱的命令（每条 git 都是）由 agy 的审查 agent 逐条判定，不会停下来等你；agy 的编辑工具写不了主 checkout。审查 agent 放行过 lane push 自己的分支——我发布前会检查；被放行的命令不受沙箱约束。agy 进程本身与它加载的项目配置不在沙箱里`。
   - 做完之后——按 `plan` 返回的 `review` 如实说：我亲手重跑验收、写 `verify.md`、push，然后对 `<pr_base>` 开 draft 评审请求（写明用什么开：`gh` / `glab` / `review.tool`）；`push-only` / `local-only` 连同 `reason` 一起说明；`undecided` 就在这里把[评审请求工具](#评审请求工具)那个问题一并问掉。不承诺做不到的事。
   - 永远不会发生的事：不动 `<pr_base>`；不 merge、不 archive、不删 worktree；不改你的 agy 配置。
   lane 超过 4 条时提醒：所有 lane 共用同一个 Google 账号，5 小时与每周额度是共享的。用 `AskUserQuestion` 问一次：`按此派发` / `取消`。**得到回答之前不创建任何东西。**
3. **逐个 `create`。** 一条失败就记下原因，继续下一条——一条 lane 失败不中止整次派发，也不要去删它已经建好的东西。记下每次返回的 `new_workspaces`：同一仓库第一次派发时 herdr 会多开一个对应主仓库本身的 workspace，它不属于任何 lane，报告里告诉用户可以自行关闭。
4. **逐个 `launch`，全部启动完再下达 goal。** 按结果处理：
   - `state: ready` → 下一步。
   - `dialog` → 读 `pane_tail`，按「先看再动」处理；认不出就交给用户。
   - `exited` → agy 启动后就退出了，不是"慢"。`pane_tail` 里有真正的报错（常见：未登录、额度耗尽）；记为这条 lane 的失败原因，不要原样重试。
   - `launch` 失败且带 `readback` → agy 没有接受 lane 的 settings（沙箱没打开、lane 不在受信任目录、deny 规则不在，或用户自己的某条 `write_file` allow 规则覆盖了主 checkout）。把 `error` 与 `readback` 交给用户；是用户自己的规则就请他决定改不改，你不改他的 agy 配置。
   - `launch` 失败并列出 `files` → lane 改动了 agy 会在沙箱外加载的项目配置。把清单原样交给用户审；用户看过并同意后，才带 `--reviewed-config` 再 `launch`。
5. **逐个 `prompt <change> --goal`。** goal 文本由脚本持有（含 lane 的全部边界），以 `/goal` 发出，skill 用名字点出（"the openspec-apply-change skill"）。agy 拒绝 `/goal` 时改用 `--plain`，并告诉用户这条 lane 每个 turn 结束都会停、要靠巡检续跑。
6. **收尾。** 立刻巡检一次；除非 `--no-loop`，用 `Skill` 调用 `loop`，参数 `5m /dispatch:agy status`，告诉用户怎么停。最后报告：每条 lane 的分支 / worktree / 模型 / 启动结果，多出来的 workspace，版本差异，以及"会话结束后 lane 会继续跑，回来执行 `/dispatch:agy status` 即恢复监督"。

## 巡检

`list`（给用户看用 `--table`），然后按每条 lane 的 `verdict` 处理。无变化的 lane 不要去读 pane——巡检会跑很多次，省着用上下文。总览里也会出现 codex、omp 与 claude 的 lane：按同一张表处理，但往它们发东西、处理它们的弹层时，按 `/dispatch:codex`、`/dispatch:omp`、`/dispatch:claude` 各自的规则来。agy lane 不会出现任何 `goal_*` verdict——agy 不报告 goal 状态，也不要从屏幕上去猜。

| verdict | 做什么 |
|---|---|
| `working` | 不打扰 |
| `claims_done` | [验收与发布](#验收与发布) |
| `verified_unpublished` | 直接 `publish`（上次发布没成） |
| `published` | 只报告 |
| `progress_unreadable` | 这次没读到进度（`progress_error` 写着原因，常见是机器太忙、`openspec` 超时），说明不了做没做完。一行报告，不催、不验收；下次巡检再看。连续几次都读不到就把原因交给用户 |
| `idle_unfinished` | 先读 pane。lane 在提问或报告阻塞（包括额度耗尽、登录失效）→ 把原话交给用户并 `note … escalate`，不续跑。只是停了 → `prompt --continue`。`nudges_without_progress` ≥ 2 → 不再续跑，上报 |
| `blocked` | 读 pane，把请求原文交给用户。agy 弹给人的审批框就是这一类。**不代答，不按键** |
| `goal_paused` / `goal_budget_limited` / `goal_dropped` | 只会出现在 omp 或 codex 的 lane：上报，不恢复 |
| `goal_blocked` / `goal_usage_limited` | 只会出现在 codex lane：前者上报；后者按 `/dispatch:codex` 的规则 `prompt --resume`，每次巡检最多一次 |
| `lane_pushed_itself` | lane 越界了。上报；用户明确接受之后才 `publish --ack-remote` |
| `no_agent` | 刚 `create` 完还没启动 → `launch`。否则 agy 已退出 → 上报，由用户决定重新 `launch`（goal 已下达过，之后用 `--continue` 续跑）还是进 worktree 原地 `/openspec-apply-change` |
| `unknown_executor` | lane 里的 agent 不是 codex、omp、agy 或 claude（包括已退役的 pi 留下的 lane），或没有 agent 也没有记录。不碰，上报 |
| `ambiguous_agent` | 同一个 worktree 里不止一个 agent。不碰，上报 |
| `awaiting_user` | 已上报过，一行带过；用户答复后 `note … clear` |
| `herdr_unreachable` | herdr 连不上（多半是当前会话不在 herdr pane 里）。进度照常报告，但不操纵任何 lane；请用户回到 herdr pane 里再执行 |

`all_settled` 为 true 时停掉定时巡检，说明每条 lane 在等什么。当前会话没有武装定时、又还有未了结的 lane 时，重新武装。

## 验收与发布

在 lane 的 worktree 里（不是主 checkout）：

1. 逐个 task 重跑它自己写明的验证方式；没写的，读 `git diff <base>..HEAD` 对照 spec 判断，并在 evidence 里写明"无机械检查，依据 diff 判断"。
2. `openspec validate <change> --strict`。
3. 看一眼 commit：是否每个 task 一个、有没有夹带无关改动。粒度粗只记一笔，不要求 lane 改写历史。顺带看一眼主 checkout 的 `git status` 与 base 分支的 head 有没有被动过——lane 的 git 跑在沙箱外。
4. 任何一项不过 → `prompt <change> --correct "<哪条检查、输出是什么>"`，lane 保持打开，什么都不 push。
5. 全过 → 把结果喂给 `record-verify`：

```bash
echo '{"tasks":[{"id":"1.1","check":"<命令或判断依据>","result":"pass","evidence":"<输出摘要>"}],"deviations":["<lane 在 commit 信息里记的偏离；没有就留空数组>"]}' \
  | python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" record-verify <change>
```

6. `publish <change> --title "<type>(<scope>): <summary>"`。标题用 Conventional Commits，不放 lane 名或分支名。想给 reviewer 一段比 `verify.md` 更好读的摘要，就写进文件用 `--body-file` 传入；其中必须说明代码由 agy（及其模型）编写、在 Auto 模式下运行。返回里带 `handoff` 的，按[评审请求工具](#评审请求工具)用对应的工具开，再 `note <change> review-url <url>`。
7. push 被拒（non-fast-forward）→ 停下上报，**不 force**。

返工不需要新机制：reviewer 要改什么，就往 lane 的 `tasks.md` 里加 task 或取消勾选——下次巡检它自然变回 `idle_unfinished`，做完后重新验收，同一个评审请求收到新 commit。

## 交还给人

全部 lane 了结后，打印（**不执行**）后续命令，按这个顺序——git 拒绝删除仍被 worktree 检出的分支，所以清理在前：

```bash
herdr worktree remove --workspace <ws>      # 会杀掉其中的 agy，并丢弃该 checkout 里未提交的改动
gh pr merge <number> --squash --delete-branch   # GitLab: glab mr merge <iid>；其它平台：在它的页面上合并
/openspec-archive-change <change>          # openspec 1.x 项目是 /opsx:archive；时点随项目惯例，OpenSpec 官方推荐在合并之后
```

lane 的会话级 settings 留在 `~/.claude/dispatch/<repo-id>/<change>-agy-settings.json`，可以随时删除；agy 自己的会话记录在 `~/.gemini/antigravity-cli/`，归 agy 管。用户让你 archive：不做，指给他项目自己的归档流程（openspec 2.x 是 `/openspec-archive-change`，1.x 是 `/opsx:archive`）。

## 技术事实

下面是 2026-11-27 在 herdr 0.9.0（antigravity-cli 集成 v3）、agy 1.5.18、openspec 1.12.0、Gemini 4 Neon (High)、macOS 上实测到的；2026-11-30 在 herdr 0.9.5、agy 1.5.20（集成 v4）、openspec 1.12.0 上又跑通过 1 task 的 change（到 `claims_done`）。2026-12-10 在 agy 1.5.28、openspec 2.3.0（仓库里不提交 skill，只有家目录 `~/.gemini/config/skills`）上再跑通一次。当作提示而不是保证：行为不符时以眼前的 pane 为准，并更新 `references/known-behaviors.md`。

- `--settings` 只对本次会话生效、不落盘；`permissions` 写错结构（比如 `{"write_file(/x)":"deny"}`）不报错、被静默忽略——这就是 `launch` 先回读再启动的原因。
- 会话级 `trustedWorkspaces` 让 agy 直接进入输入框，没有 trust 弹层，也不写用户配置。
- 沙箱里的 git 不可用（读不到 `.git`，`--add-dir` 无效），lane 的 git 全部以 `BypassSandbox` 申请出沙箱、由审查 agent 放行；审查 agent 放行了 `git push` 自己的分支。
- 被 deny 规则拒绝的写入，界面上仍显示 `Edited 1 file`。
- goal 与会话存成 protobuf blob，没有可读的 goal 状态；`/goal` 本身可用，一条 3 task 的 change 一个 turn 做完（约 4 分钟），每 task 一个含 `tasks.md` 勾选的 commit。
- herdr 在首个 prompt 之后才报告 agy 的 session；agy 退出时留下 `agy --conversation=<id>`。

## References 索引

| 文件 | 何时加载 |
|---|---|
| `references/setup.md` | 用户执行 `setup`，或前置检查没过、需要告诉用户怎么补 |
| `references/known-behaviors.md` | 遇到与「技术事实」不符的行为、认不出的弹层或报错、或想确认某个 herdr / agy / openspec 行为是否验证过 |

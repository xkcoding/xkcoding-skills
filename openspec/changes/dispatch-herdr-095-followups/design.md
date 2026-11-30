# Design

## Context

动机见 proposal.md「Why」，要求见各 spec。引擎只改 `dispatch/codex/scripts/`，再同步到 omp、agy；codex、agy 的识别逻辑不动。`dispatch-agy` 还没归档，它的 delta 改了四个 spec 里的若干要求，所以这里只新增要求，唯一修改的「Version drift is reported, not blocking」不在它的 delta 里。

### 事实（2026-11-30，隔离的 herdr 0.9.5 session，omp 18.16.0、agy 1.5.20、codex 0.172.0、openspec 1.12.0，macOS，机器负载 40–60）

| # | 事实 | 来源 |
|---|---|---|
| H1 | `create` 三家、`launch` codex 与 agy、1 task 的 goal 跑到 `claims_done`（agy、omp）都正常；同一仓库首次 `create` 仍多开 1 个主仓库 workspace；过期的集成（omp v9、antigravity-cli v3）照样报 session 与状态 | 实测 |
| H2 | 命令行 0.9.5 连着 0.9.0 的 server：`herdr --version` 报 0.9.5，`herdr status server --json` 的 `version` 报 0.9.0 | 实测 |
| H3 | `herdr integration status` 每行 `<名字>: current (vN)` / `outdated (vA < vB)` / `not installed`，按命令行的版本判 | 实测 |
| H4 | omp `launch` 返回 `ok: false`、`state: "typed"`；那一帧输入框是 `❯`、约 88 个空格、`󰘶 󰌒 to change thinking effort`，到右边框为止。omp 随后正常做完并提交，bookkeeping 没有 `goal_sent_at` | 实测（一次） |
| H5 | 这是 omp 的 composer hint：「the right-aligned placeholder shown in the empty composer」。两条：有后台子 agent 时的 `to see N running agent(s)`；对话未开始时的 `to change thinking effort`。用户做过该手势 3 次后不再显示 | omp 18.16.0 源码 `composer-hints.ts` |
| H6 | omp 的 `composer.predictions`（默认关）会在输入框里显示左对齐的预测文字 | omp `config list` 与 CHANGELOG，未实测 |
| H7 | `openspec instructions apply` 超过 90 秒：`apply_status` 返回 None，`N/M` 显示 `None/None`，做完的 omp lane 判成 `idle_unfinished`；下一轮恢复 `claims_done` | 实测 |
| H8 | herdr ≥ 0.9.4 在 macOS 上，终端处于 canonical 模式且一行超过 `_PC_MAX_CANON`（1024 字节）时拒绝 `agent start`，错误码 `agent_start_input_failed`，不打字、不占用名字 | 0.9.5 源码与其测试；未在 lane 上触发过 |
| H9 | omp 的启动参数（含 goal）约 1085 字节，codex 66、agy 89 | 实测 |

## Goals / Non-Goals

**Goals:** 消掉两个误判与一个误挡；报告 server 版本；被拒的启动不白等。

**Non-Goals:**
- 不改成事件驱动的巡检（状态在 goal 中途会变动）；不用 `--machine`。
- 不升级 herdr、不装集成、不重启 server——都由用户做。
- 不处理 H6：默认关；开着时预测文字会被当成已输入的文字而拒绝发送，这个方向是安全的，写进 known-behaviors。

## Decisions

### D1 `apply_status` 区分"读到了"与"读不到"
`apply_status` 读不到时返回带 `error` 的结果而不是 None：超时、退出码非零时的首行 stderr 或 JSON 里的 message、输出不可解析。`lane_overview` 在 `working` 判断之后、`claims_done` / `idle_unfinished` 之前插入 `progress_unreadable`，前面那些不看进度的 verdict 顺序不变；lane 带 `progress_error`。`prompt --continue` 读不到时拒绝且不记 nudge。`plan`、`create`、`record-verify` 现有的拒绝行为不变，只把原因带出来。

`progress_unreadable` 不进 `settled`，因此定时巡检继续；`escalated` 的 lane 仍显示 `awaiting_user`。备选：读不到时沿用上次的进度——否决，等于把进度存进 bookkeeping，违反"进度现查"。备选：加长超时——否决，只是把误判推后。

### D2 omp 占位提示按"右对齐"识别，不按文案
输入框只有一行、提示符之后先是一大段空白（≥ 10 个空格）才有内容、且内容止于右边框附近（差 ≤ 2 列）时，视为空。提示会增减、会本地化快捷键图标，按文案匹配会再次失效。人或 prompt 打的字紧跟在 `❯ ` 后面，不会满足这三条；拿不准仍是 `typed`。列宽按 East Asian Width 计，私有区图标算 1 列。`omp_pane_state` 与 `confirm_submitted` 共用 `omp_input_box`，一处改两处生效。

### D3 集成状态三态
`doctor.sh` 解析 H3 的那一行：`current` / `outdated` / `missing`，解析不出为 `unknown`。SKILL 只在 `missing` 时停下，`outdated`、`unknown` 报告一行。字段名不变、类型从布尔改为字符串：只有本插件的文档读它。

### D4 server 版本
`env.herdr_server_version` 取自 `herdr status server --json`（jq 读 `.version`，`running` 为 false 或读不到时为空串）。比较与措辞由 SKILL 里已有的"版本不同报告一行"承担。

### D5 启动被拒立刻重试
`start()` 拿到 `agent_start_input_failed` 时不进入等界面的循环，直接返回；随后重试一次（前台已是 shell，再留 5 秒让它到提示符，然后 `wait_shell_idle`），`start_retried` 记 `start_refused`。与 `start_not_delivered` 共用同一次重试额度，总共最多重试一次。第二次仍被拒则失败，带上 herdr 的 message。

## Risks / Trade-offs

- [右对齐判定误把真实文字当空，导致往上面打字] → 三个条件同时满足才算；真实文字前要有 ≥ 10 个空格且正好顶到右边框。
- [omp 改版后提示不再右对齐] → 回到 `typed`，误报但不误发。
- [H8 没有在真实 lane 上触发过] → 用替身 herdr 验证分支；known-behaviors 标为来自源码。
- [`progress_unreadable` 可能长期持续，如 lane 里的 change 元数据损坏；change 目录整个消失时现有规则不再把它当 lane，不走这里] → 每轮带原因报告给用户，不自动处理。

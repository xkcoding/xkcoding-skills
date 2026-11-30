## 1. 引擎（只改 `dispatch/codex/scripts/`）

- [x] 1.1 `apply_status` 返回读不到的原因，`lane_overview` 新增 `progress_unreadable` 与 `progress_error`，`prompt --continue` 在读不到时拒绝且不记 nudge，`plan` / `create` / `record-verify` 带出原因（design D1）（验证：用 `PATH` 前置的替身 `openspec` 分别模拟超时、非零退出、非 JSON 输出，对临时仓库的 lane 跑 `list`：agent 空闲时 verdict 为 `progress_unreadable` 且带原因，agent `working` 时仍为 `working`，已验证并推送的 lane 仍为 `published`；`prompt --continue` 返回 `ok: false` 且 bookkeeping 的 `nudges` 不变；换回真 `openspec` 后恢复 `claims_done`）
- [x] 1.2 `omp_input_box` 把右对齐占位提示视为空（design D2）（验证：H4 的原始帧判为 `ready`；把文案换成 `to see 2 running agents` 与一句任意中文，同样 `ready`；`❯ hello`、`❯` 后 3 个空格加文字、两行文字、长到顶满右边框的文字都判为 `typed`；omp known-behaviors 里已有的 working / dialog / exited 帧判定不变）
- [x] 1.3 `start()` 遇 `agent_start_input_failed` 立即返回并重试一次，`start_retried` 为 `start_refused`，第二次失败带 herdr 的 message（design D5）（验证：替身 `herdr` 第一次拒绝、第二次放行时总耗时不含 `SETTLE_S`、只启动一个 agent；两次都拒绝时 `ok: false` 且带 message；`start_not_delivered` 的原路径不受影响）
- [x] 1.4 `doctor.sh`：集成三态、`env.herdr_server_version`（design D3、D4）（验证：替身 `herdr` 依次输出 current / outdated / not installed / 空，字段分别为 `current` / `outdated` / `missing` / `unknown`；server 没在跑时版本为空串；真机输出是合法 JSON，server 版本与 `herdr status server --json` 一致；`--executor codex` 除新字段外与改动前一致）
- [x] 1.5 运行 `dispatch/sync-engine.sh`（验证：`--check` 退出码 0）

## 2. 文档

- [x] 2.1 三个 `SKILL.md`：巡检表加 `progress_unreadable`（只报告，不催），前置检查改为"集成没装才停，过期报告一行"，版本差异一句加上 herdr server；omp / agy 的 `setup.md` 同步（验证：`grep -c progress_unreadable dispatch/*/SKILL.md` 三个都 ≥ 1；`skill-craft/scripts/check.py` 对三个目录 flags 为空）
- [x] 2.2 三份 `known-behaviors.md` 按日期与版本补 H1–H9 中与各自相关的条目，H8 标明来自源码、H6 标明未实测；`doctor.sh` 的 `VERIFIED_*` 只更新实测过的（herdr、omp、agy、openspec），codex 仅在 4.2 跑过之后更新（验证：新条目都带日期与版本；`doctor.sh` 的 `verified_against` 与文档一致）
- [x] 2.3 `dispatch/README.md` 与 `CHANGELOG.md` 的 Unreleased（验证：README 里对集成的要求与 SKILL 一致；CHANGELOG 能 grep 到 `progress_unreadable`）

## 3. 回归

- [x] 3.1 `openspec validate dispatch-herdr-095-followups --strict` 与 `openspec validate --specs --strict` 通过；`dispatch/sync-engine.sh --check` 通过（验证：三条命令退出码 0）

## 4. 端到端（隔离的 herdr 0.9.5 session，不动用户的默认 session）

- [x] 4.1 omp 与 agy 各派一个 1 task 的 change：`launch` 都返回 `ok: true`，跑到 `claims_done`；omp 的 `goal_sent_at` 有值（验证：`launch` 与 `list` 输出；结束后 `herdr session list` 里没有探针 session，`~/.claude/dispatch/` 里没有探针目录）
- [x] 4.2 codex 派一个 1 task 的 change 跑到 `claims_done`；信任框要用户同意才接受（会写 `~/.codex/config.toml`），用户不同意则跳过并在 known-behaviors 写明未验证（验证：`list` 显示 `claims_done`，或 known-behaviors 有"未验证"条目）

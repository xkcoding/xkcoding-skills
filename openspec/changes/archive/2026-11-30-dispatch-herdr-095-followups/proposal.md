## Why

herdr 升到 0.9.5 后，2026-11-30 在隔离 session 里用真实 `lane.py` 跑了一遍：接口不用改，但前置检查因为 herdr 集成"过期"把 `/dispatch:omp`、`/dispatch:agy` 整个挡住，并且暴露了两个与 herdr 无关的误判——做完的 lane 在 `openspec` 超时时被判成 `idle_unfinished`（巡检会去催它），omp 启动成功却被报成失败。

## What Changes

- 读不到一条 lane 的进度（`openspec` 超时、报错、输出不可解析）时给出独立的 verdict `progress_unreadable` 并附原因：只报告，不催；`prompt --continue` 也拒绝。
- omp 空输入框里的右对齐占位提示不再当成"有文字没发出去"：`launch` 不再误报失败，续跑也不会因此被拒。
- herdr 集成区分"没装"与"过期"：没装才停下，过期只报告一行并给出升级命令。
- `doctor` 同时报告 herdr server 的版本；与命令行不一致或与验证版本不同时报告一行，不阻塞。
- herdr 以 `agent_start_input_failed` 拒绝启动命令时立刻重试一次，不再先等满 90 秒。
- 更新 `verified_against` 与 known-behaviors 到本次实测过的版本；没跑过的（codex 的 goal 全程）不改成已验证。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `dispatch-supervision`：新增"进度读不到不等于没做完"。
- `dispatch-executors`：新增"omp 的占位提示不是待发送的文字"。
- `dispatch-preflight`：新增集成过期只报告；版本差异要求纳入 herdr server。
- `dispatch-lane-launch`：新增"被 herdr 拒绝的启动命令立刻重试"。

## Impact

- `dispatch/codex/scripts/lane.py`、`doctor.sh`（经 `sync-engine.sh` 同步到 omp、agy）。
- 三个 `SKILL.md` 的前置检查与巡检表、omp / agy 的 `references/setup.md`、三份 `known-behaviors.md`、`dispatch/README.md`（若提到集成要求）、`CHANGELOG.md`。
- `doctor` 输出：`env.herdr_omp_integration` / `env.herdr_antigravity_integration` 从布尔改为 `current` / `outdated` / `missing` / `unknown`，新增 `env.herdr_server_version`。只有本插件的 SKILL 与 setup 读这些字段。
- 与未归档的 `dispatch-agy` 不冲突：只新增要求，唯一修改的要求不在它的 delta 里。与 PR #8（peer）都会动 `CHANGELOG.md`。

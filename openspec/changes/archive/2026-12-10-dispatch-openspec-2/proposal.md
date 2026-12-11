## Why

openspec 升到 2.3.0（独立二进制）后，skill 的安装位置变了：项目级统一写 `.agents/skills/`（`.claude/skills/` 变成软链，omp 不再有 `.omp/skills/`），也可以用 `--scope global` 只装进 `~/.agents/skills/`，`/opsx:*` 命令文件在 2.0 被移除。dispatch 的前置检查只认"仓库里已提交的 apply skill"，于是全局安装的仓库会被 doctor 拦下；omp lane 在仓库里找不到 skill 时，goal 会让模型去读一个不存在的 `.omp/skills/...`。2026-12-10 实测：dispatch 读的 `openspec instructions apply --json`、`list --json`、`validate --strict` 在 2.3.0 下字段兼容，不用改。

## What Changes

- `doctor` 同时认两种来源的 apply skill：仓库里已提交的（lane 从 git 拉出来能看到），以及执行者会在家目录读到的用户级副本；报告来源与路径，两处都没有才停下。
- omp lane 的 goal 在仓库里没有 apply skill 时，写用户级 `SKILL.md` 的绝对路径（lane-guard 允许读的位置）；哪里都找不到时 `launch` / `prompt` 拒绝，不再给出不存在的路径。
- 三个 `SKILL.md`：前置检查的停止条件随之改写；收尾命令里的 `/opsx:archive` 改为 2.x 的 `/openspec-archive-change`（1.x 项目仍是 `/opsx:archive`）。
- 三个 `setup.md`：openspec 的安装改为独立二进制；缺 apply skill 时给两条路——全局安装（`openspec init --scope global --tools …`），或项目级安装并提交 `.agents/skills/`。
- 三份 `known-behaviors.md` 补 2.3.0 的实测事实，标出过时的 1.x 条目。
- 真实 lane 在 2.3.0 上跑通后，`VERIFIED_OPENSPEC` 与"技术事实"里的版本改为 2.3.0；没跑通的执行者不改。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `dispatch-preflight`：repository 缺 apply skill 的三个场景改为"仓库里和用户级都没有"，引导里加上全局安装。
- `dispatch-executors`：omp 的 goal 指向 apply skill 的方式——lane 里有就用 lane 里的路径，没有就用用户级副本的绝对路径。

## Impact

- `dispatch/codex/scripts/lane.py`、`doctor.sh`（经 `sync-engine.sh` 同步到 omp、agy）。
- 三个 `SKILL.md`、三个 `references/setup.md`、三份 `references/known-behaviors.md`、`dispatch/README.md`（若提到 apply skill 或安装方式）、`CHANGELOG.md`。
- 本机副作用：无。setup 仍不替用户初始化 OpenSpec、不安装 skill。

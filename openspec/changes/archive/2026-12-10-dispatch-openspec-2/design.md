## Context

见 proposal.md。2026-12-10 在 openspec 2.3.0（独立二进制，`~/.local/bin`）上实测到的事实：

- `openspec init --scope global --tools codex,antigravity,oh-my-pi,claude`（用临时 HOME 跑）：正本写进 `~/.agents/skills/`，`~/.claude/skills/openspec-*` 与 `~/.gemini/config/skills/openspec-*` 是指向它的软链；对 oh-my-pi 只提示"Skills are in the universal skills folder"，不建 omp 自己的目录。仓库里只写 `openspec/`。
- `--scope project`：`.agents/skills/openspec-*` 加一个 `.openspec-target` 标记，`.claude/skills/openspec-*` 是软链；没有 `.omp/skills/`、`.agents/workflows/`，也没有 `/opsx:*` 命令文件。
- `instructions apply --json`：`state` / `progress` / `tasks[].done|description` 不变；`missingArtifacts` 为空时不输出；多了 `root`。change 不存在时退出码 1、`status[].message`。`list --json` 多了 `root`。在 linked worktree 里 `root` 是 worktree 自己。
- 各执行者读用户级 skill 的位置（二进制里的字符串，未逐个起 lane 验证）：codex 0.173.0 有 `user-agent-skills` / `.agents/skills`；omp 19.4.11 有 "Load skills from .agent/skills and .agents/skills (project walk-up + user home)"；agy 只能从 openspec 的写法推断是 `~/.gemini/config/skills`。
- lane-guard 的禁读名单含 `~/.omp/agent`、`~/.codex`，不含 `~/.agents`、`~/.claude`。

## Goals / Non-Goals

**Goals:**
- 只装了全局 skill 的仓库可以派发三种执行者。
- 仓库里提交了 skill 的仓库行为不变。

**Non-Goals:**
- 不支持 OpenSpec 2.x 的 store（change 不在仓库 `openspec/changes/` 下的项目）：`plan` 已经以"no such change in the main checkout"拒绝，这次只在 known-behaviors 记一笔。
- 不处理 2.x apply skill 的 lifecycle 动作：它们由项目配置、在 lane 里按 goal 的边界执行，dispatch 不介入。
- 不替用户装 skill、不跑 `openspec init` / `update`。

## Decisions

**D1 doctor 报来源，不只报布尔。** 新字段 `repo.apply_skill`：`{"source": "repo" | "user" | null, "path": …}`。`repo` 先于 `user`（仓库里提交的副本 lane 一定看得到，且项目级优先于用户级）。旧字段 `*_apply_skill_tracked` 保留原义（仓库里已提交），SKILL.md 改看新字段。备选：把旧布尔改成"仓库或用户级"——会让字段名说谎，放弃。

**D2 用户级位置按执行者固定，不做泛化扫描。** codex：`~/.agents/skills/`；omp：`~/.agents/skills/`，其次 `~/.claude/skills/`，解析软链后必须不在禁读名单里；agy：`~/.gemini/config/skills/`。都是 openspec 2.3.0 `--scope global` 实际写的位置。备选：扫描执行者支持的所有用户目录——会把 `~/.omp/agent/skills` 这种 lane 读不到的位置也算进来，放弃。

**D3 omp 的 goal 用解析后的绝对路径。** 仓库里有就沿用相对路径；没有就用用户级副本 `realpath` 后的绝对路径——lane-guard 按解析后的路径判断，给它解析后的路径能让一次 `read` 直接成功。都没有时 `launch` 与 `prompt` 以原因拒绝（现在会退回一个不存在的 `.omp/skills/...`）。

**D4 收尾命令写 2.x 的形式并注明 1.x。** `/openspec-archive-change <change>`（2.x 只有 skill），括注"1.x 项目是 `/opsx:archive`"。不改成 `openspec archive` CLI：项目的归档 skill 可能还做别的事，dispatch-publish 要求指向"项目自己的归档流程"。

**D5 版本号只认跑通过的。** `VERIFIED_OPENSPEC` 改成 2.3.0 的前提：至少一条执行者的 lane 在只装全局 skill 的仓库里跑到 `claims_done`；各 SKILL.md"技术事实"那一行只写各自真正跑过的组合。

## Risks / Trade-offs

- [agy 的用户级位置是推断的] → 端到端里专门测"仓库没提交 skill、只有 `~/.gemini/config/skills`"；不成立就把 agy 的用户级来源去掉，并在 known-behaviors 记下实测结果。
- [仓库提交的是 1.x 的旧 skill，用户级是 2.x] → lane 用仓库那份，行为同以前；doctor 报 `source: repo` 让用户知道。
- [执行者同时升级了（omp 19、agy 1.5.28、codex 0.173）] → 端到端顺带覆盖；只有跑过的版本才写进 `VERIFIED_*`。

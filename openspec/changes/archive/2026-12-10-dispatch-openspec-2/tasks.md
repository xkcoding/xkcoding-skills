## 1. 引擎（只改 `dispatch/codex/scripts/`）

- [x] 1.1 `doctor.sh`：按执行者报 `repo.apply_skill`（`source` 为 `repo` / `user` / null，附 `path`），旧的 `*_apply_skill_tracked` 保持原义（design D1、D2）（验证：临时仓库三种状态——提交了 `.agents/skills`、只有用户级、都没有——分别对三个执行者跑，字段符合预期；用临时 HOME 让用户级缺席；omp 的用户级若解析到禁读目录则不算；输出是合法 JSON）
- [x] 1.2 `lane.py` 的 `apply_skill_md`：仓库里没有时返回用户级副本解析后的绝对路径，都没有时 `launch` / `prompt` 以原因拒绝（design D3）（验证：临时 HOME + 临时 worktree 下三种状态的返回值；都没有时 `launch` 返回 `ok: false` 且未启动 agent）
- [x] 1.3 运行 `dispatch/sync-engine.sh`（验证：`--check` 退出码 0）
- [x] 1.4 端到端时发现：omp 19 的 `modelRoles.default` 带思考档位后缀（`…/glm-5.4:medium`），`doctor` 精确比对模型列表误报 `omp_model_ready: false`、挡住派发；比对前去掉 `:<档位>`（验证：本机 `logins.omp_model_ready` 为 true；无后缀的模型名照旧比对）

## 2. 文档

- [x] 2.1 三个 `SKILL.md`：前置检查改看 `repo.apply_skill`；收尾的 `/opsx:archive` 改为 `/openspec-archive-change`（注明 1.x 形式）（design D4）（验证：`grep -n "opsx:archive" dispatch/*/SKILL.md` 只剩括注；`skill-craft/scripts/check.py` 对三个目录 flags 为空）
- [x] 2.2 三个 `setup.md`：openspec 安装改为独立二进制；缺 apply skill 时给全局与项目级两条路（验证：三份都能 grep 到 `--scope global`，不再出现 `npm install -g @fission-ai/openspec`）
- [x] 2.3 三份 `known-behaviors.md`：补 2.3.0 事实（JSON 兼容、安装位置、命令文件移除、store 不支持），把被推翻的 1.x 条目标为"1.x"（验证：新条目都带日期与版本）
- [x] 2.4 `dispatch/README.md`（若涉及）与 `CHANGELOG.md` 的 Unreleased（验证：README 与 SKILL 的说法一致）

## 3. 回归

- [x] 3.1 `openspec validate dispatch-openspec-2` 与 `dispatch/sync-engine.sh --check` 通过；`--strict` 下只允许出现"Requirement text is very long"警告（openspec 2.3 新增的规则，存量 11 个 spec 同样触发，拆分需求不在本次范围）

## 4. 端到端（隔离的 herdr session，仓库不提交任何 openspec skill，只有用户级）

- [x] 4.1 omp 派一个 1 task 的 change 跑到 `claims_done`，goal 里是用户级 `SKILL.md` 的绝对路径（验证：`launch` 与 `list` 输出；结束后没有残留探针 session 与 `~/.claude/dispatch/` 探针目录）
- [x] 4.2 agy 同上；若 agy 读不到 `~/.gemini/config/skills`，按 design 的风险条目去掉 agy 的用户级来源并记入 known-behaviors（验证：`list` 显示 `claims_done`，或 known-behaviors 有实测结论）。2026-12-10：`agy -p /skills` 证实 agy 1.5.28 会加载 `~/.gemini/config/skills` 里的 apply skill；额度恢复后 `prompt --continue` 跑完整 lane 到 `claims_done`，读的是 `~/.gemini/config/skills` 那份
- [x] 4.3 codex 同上（验证：`list` 显示 `claims_done`）
- [x] 4.4 按 D5 更新 `VERIFIED_OPENSPEC` 与各执行者实测过的 `VERIFIED_*`、各 SKILL.md"技术事实"那一行（验证：`doctor.sh` 的 `verified_against` 与文档一致）

## Workflow follow-up

- 推送分支、开 PR；合并后归档本 change。

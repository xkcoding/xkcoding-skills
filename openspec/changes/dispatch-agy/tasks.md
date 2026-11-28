## 1. 引擎（只改 `dispatch/codex/scripts/`）

- [x] 1.1 `cmd_launch` 把 `system_tmp` 的计算与 `ex["policy"]` 拆开（只对使用 lane-guard 的执行者计算），给 `codex`、`omp` 行补上新字段 `preflight: None`、`project_config_exempt: ()`（design D2、D5），codex 与 omp 的行为不变（验证：`python3 -c 'import runpy; m=runpy.run_path("dispatch/codex/scripts/lane.py", run_name="t"); print(sorted(m["EXECUTORS"]), [m["EXECUTORS"][k]["preflight"] for k in ("codex","omp")])'` 打印 `['codex', 'omp'] [None, None]`；`git diff` 里 omp 的 launch 输出字段没有增减）
- [x] 1.2 `project_config` 匹配支持 `project_config_exempt`，大小写不敏感，被 gitignore 的文件照样算（验证：用 `runpy` 调匹配函数，配置 `(".agents", ".gemini")`、例外 `(".agents/skills", ".agents/workflows")`，输入 `.agents/hooks.json`、`.Agents/Plugins.json`、`.gemini/settings.json`、`.agents/skills/x/SKILL.md`、`.agents/workflows/opsx-apply.md`，只有前三个命中）
- [x] 1.3 新增 `agy_policy`：把 design D2 的会话级 settings 写到 `~/.claude/dispatch/<repo-id>/<change>-agy-settings.json`，路径取真实路径（验证：在临时 git 仓库 + linked worktree 里调用，文件内容为 `enableTerminalSandbox: true`、`trustedWorkspaces: [<worktree 真实路径>]`、`permissions.deny: ["write_file(<主 checkout 真实路径>)"]`）
- [x] 1.4 新增 `agy_preflight`：在 lane worktree 里执行 `agy --settings <file> -p "/config" --output-format json` 与 `-p "/permissions" --output-format json`，沙箱没打开、lane 不在 `trustedWorkspaces`、deny 规则不在、或任一作用域里有覆盖主 checkout 的 `write_file` allow 规则时返回拒绝原因与回读原文（验证：对 1.3 的文件返回 None；把 `permissions` 改成 `{"write_file(<main>)":"deny"}` 后返回拒绝原因，且 `launch` 输出 `ok: false`、不启动 agent）
- [x] 1.5 新增 `agy_pane_state`（design D4）、`agy_launch_flags`（`--mode auto --settings <file>`）、`agy_label`（`agy --version`）、`agy_model`（`-p "/model" --output-format json` 的 `data.id`，在临时空目录里执行）、`agy_goal_probe`（恒为 `unavailable`），并在 `EXECUTORS` 加 `agy` 行（字段按 design D1）（验证：`runpy` 打印 `['agy', 'codex', 'omp']`；把 known-behaviors A13、A14 里的空闲、工作中、补全菜单、退出四段 pane 文本喂给 `agy_pane_state`，依次得到 `ready`、`working`、`dialog`、`exited`）
- [x] 1.6 `plan` 与 `launch` 对 `--executor agy --strict` 在创建任何东西之前拒绝并说明原因；`prompt --resume` 对 goal 状态不可用的执行者拒绝、不发送（验证：`lane.py plan <c> --executor agy --strict` 与 `launch … --strict` 输出 `ok: false` 且不出现新 worktree；对 agy lane 的 `prompt --resume` 输出 `ok: false`）
- [x] 1.7 `doctor.sh` 支持 `--executor agy`（design D7）：版本、登录（临时空目录里的 `-p "/usage"`）、模型、herdr 的 `antigravity-cli` 集成、已提交的 `.agents/skills/openspec-apply-change/SKILL.md`、平台、`verified_against`；不需要的工具（codex、omp、rg、npm）不报缺失（验证：在本仓库执行 `bash dispatch/codex/scripts/doctor.sh --executor agy | python3 -m json.tool` 合法，`agy` 版本为 1.5.18、集成为 current；`--executor codex` 与 `--executor omp` 的输出字段与改动前一致）
- [x] 1.8 `sync-engine.sh` 的目标加 `dispatch/agy/scripts`，运行一次同步（验证：`dispatch/sync-engine.sh --check` 退出码 0；`cmp dispatch/codex/scripts/lane.py dispatch/agy/scripts/lane.py` 无输出）

## 2. `dispatch/agy/` skill

- [x] 2.1 写 `dispatch/agy/SKILL.md`，与 codex 的同构，按 design D8：frontmatter（name、触发描述、`argument-hint` 不含 `--strict`）、子命令、前置检查（`doctor.sh --executor agy`）、只有 auto 一种姿态及其理由、git 在沙箱外由审查 agent 放行的取舍、派发确认页文案、巡检表（无 `goal_*`）、验收发布（正文写 agy 版本、模型与 Auto 姿态）、技术事实（验证：`python3 skill-craft/scripts/check.py dispatch/agy` 无错误）
- [x] 2.2 写 `dispatch/agy/references/setup.md`（安装 agy、登录、`herdr integration install antigravity-cli`、`openspec init --tools antigravity` 并提交、要在 herdr pane 里运行；都只引导不执行）与 `references/known-behaviors.md`（A1–A16 与未实测项，带日期与版本）（验证：`check.py dispatch/agy` 无死链、无孤儿文件；SKILL.md 的 References 索引列出这两个文件）
- [x] 2.3 更新 `dispatch/codex/SKILL.md` 与 `dispatch/omp/SKILL.md`：入口说明加 `/dispatch:agy`，巡检里"不是 codex 或 omp""总览里也会出现 omp 的 lane"一类的句子改为三个执行者，并写明往 agy lane 发东西按 `/dispatch:agy` 的规则（验证：`grep -n "codex 或 omp" dispatch/*/SKILL.md` 没有遗漏 agy 的地方；`check.py` 对两个目录都无错误）

## 3. 仓库文档与注册

- [x] 3.1 更新 `dispatch/README.md`：执行者列表与流程图、姿态表加 agy（只有 auto，以及 git 的取舍）、前置条件、已知限制（审查 agent 放行 push、沙箱外 git 的残余风险、Linux 未验证、共享额度）、留在磁盘上的东西（`<change>-agy-settings.json`）、目录树（验证：README 中出现 `/dispatch:agy`、`antigravity-cli`、`-agy-settings.json`，目录树与 `ls dispatch/agy` 一致）
- [x] 3.2 `.claude-plugin/marketplace.json` 的 dispatch 插件加 `./dispatch/agy` 并更新描述（验证：`python3 -m json.tool .claude-plugin/marketplace.json` 合法，skills 列表含 `./dispatch/agy`）
- [x] 3.3 仓库 `CLAUDE.md` 增加 `dispatch:agy` 小节，dispatch 的开发规范说明引擎同步到三个目录；`CHANGELOG.md` 的 Unreleased 加 Added 条目（验证：两文件里能 grep 到 `dispatch:agy`）
- [x] 3.4 主 spec 的 Purpose 跟上：`openspec/specs/dispatch-executors/spec.md` 的 "codex or omp" 与 `openspec/specs/dispatch-lane-launch/spec.md` 的 "a codex agent" 改为不限定执行者的表述（验证：`openspec validate --specs --strict` 通过，两处 Purpose 不再只提 codex / omp）

## 4. 端到端实测（Claude Code 跑在 herdr pane 里）

- [ ] 4.1 在临时仓库（不放 `/tmp` 或 `$TMPDIR`，带本地 bare remote）里用 `/dispatch:agy <c>` 派发一个 3 task 的 change：确认页不提供 `--strict`、写明 git 的取舍；`launch` 的回读通过、无 trust 框；goal 发出；lane 自己做到 `all_done`；验收、`record-verify`、`publish --no-pr` 成功（验证：`lane.py list --table` 显示该 lane 依次经过 `working` → `claims_done` → `published`，`verify.md` 写着 agy 版本、模型与 Auto 姿态）
- [x] 4.2 同一条 lane 上复测边界：编辑工具写主 checkout 被拒、shell 写主 checkout / `.git` / 仓库外被拒；lane 结束后 `~/.gemini/antigravity-cli/settings.json` 与派发前逐字节相同（验证：文件系统里没有探针文件；`cmp` 派发前保存的 settings 副本无输出）
- [x] 4.3 lane 写入 `.agents/hooks.json` 后重新 `launch` 被拒并列出该文件，带 `--reviewed-config` 后通过；在同一仓库再开一条 codex 或 omp lane，用 `/dispatch:codex status` 巡检，两条 lane 都按各自的执行者出现（验证：`launch` 的 `files` 含 `.agents/hooks.json`；`list` 输出里 agy lane 的 `executor` 为 `agy`、没有 goal 字段）
- [x] 4.4 把 4.1–4.3 新观察到的行为（尤其是审批框、`/goal` 续跑、额度相关）按日期与版本写进 `dispatch/agy/references/known-behaviors.md`，清理临时仓库与 herdr workspace（验证：known-behaviors 的新条目带 2026 年日期与 agy 版本；`ls` 临时目录不存在、`herdr workspace list` 里没有残留）

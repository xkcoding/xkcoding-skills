## Why

dispatch 的三个执行者（codex / agy / omp）都绑在 OpenSpec + worktree + PR 上，日常更常见的是不严肃的场景：写技术方案、讨论方案、写博客、给文档配图。这些场景只需要让 Claude 去问问别的模型、拿回意见或图片，不需要 lane、不需要验收。2026-11-28 在本机实测（acpx 0.23.0、codex-plugin-cc 1.0.4、agy 1.5.18、omp 18.16.0）：三家都能被 Claude 无头调用、能续聊，只读姿态各有一条测得通的做法，codex 与 agy 都能出图且出图不需要给它们仓库写权限。

## What Changes

- 新增自包含 skill `peer/`（入口 `/peer`），Claude 用它和 codex / agy / omp 交流。不走 OpenSpec、不开 worktree、不开 PR，与 dispatch 互不引用。
- 文本类（方案评审、方案讨论、博客评审）：peer 只读，只交回意见；产物永远由 Claude 写。支持一次性提问、命名会话续聊、同一份 brief 并行发给多家后由 Claude 汇总。传输层不自研：codex 走已安装的 codex-plugin-cc（`task` 不带 `--write`，只读沙箱；续聊 `--resume-last`），agy 与 omp 走 acpx（ACP 客户端）调各自原生的 `agy acp` / `omp acp`。
- 只读是强制的：codex 用自己的 OS 只读沙箱；agy 与 omp 整个进程用 macOS 的 `sandbox-exec` 包住，禁止写目标仓库（它们自己申请出沙箱、扩展与 MCP 也逃不出去），包不住就不启动。调用前后各取一次仓库状态，有变化只报告，不删除也不还原——调用要几分钟，期间的改动可能是用户自己的。
- 配图一律路由给 open-artifact（原 baoyu-design）：架构图 / 流程图 / 示意图这类要逐字准确、可编辑的图，由 Claude 自己用 open-artifact 出（HTML 截图，实测与 peer 出的观感相当）；概念插图 / 封面交给 codex（原生 image_gen，只读沙箱里就能出图），agy 作备选。图片落在 scratch 或对方自己的目录里，由 Claude 拷进文档的 assets 目录。
- skill 主体是"怎么给 peer 写 brief"（对方看不到 Claude 的对话），外加一个纯标准库脚本承担确定性的活：环境体检、按家拼出调用命令、git status 前后比对、出图后定位本次新生成的图片。
- 接受的边界：`sandbox-exec` 只保护目标仓库，仓库外仍可写、网络不限，防误写不防恶意；仅 macOS。写进 `references/known-behaviors.md`（带日期版本）。

## Capabilities

### New Capabilities

- `peer-chat`：Claude 与外部 agent 的非严肃协作——意见类调用的只读姿态与兜底、会话续聊与并行汇总、配图的路由与取回、环境体检。

### Modified Capabilities

（无）

## Impact

- 新目录 `peer/`：`SKILL.md`、`scripts/peer.py`、`references/known-behaviors.md`。
- 改动：`.claude-plugin/marketplace.json`（新增 `peer` 插件）、仓库 `CLAUDE.md`（当前 Skills 列表）、`CHANGELOG.md`。
- 运行时依赖（用户自己装，skill 只检测和引导）：acpx（npm，Node ≥ 22.13；本机实测 0.23.0）、codex-plugin-cc、已登录的 agy / omp；配图另需 open-artifact（Claude 侧，可选）与 codex 的 image_gen。仓库本身不新增依赖。
- 额度：agy 的生图额度有限（2026-11-28 测试中出了 3 张后遇到 429，上限未知），所以只作备选。

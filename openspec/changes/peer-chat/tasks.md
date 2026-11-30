## 1. 脚本 `peer/scripts/peer.py`（纯标准库，Python 3.9 可跑）

- [x] 1.1 `doctor`：检测 node、acpx（版本，与实测 0.23.0 不同时提示）、codex-plugin-cc 的 companion（按版本号取 `~/.claude/plugins/cache/openai-codex/codex/<version>/scripts/codex-companion.mjs` 中最新的）、`agy --version`、`omp --version`、Claude 侧是否有 open-artifact（插件或 skill）；缺失项给出用户自己执行的安装 / 登录命令，不执行任何安装（验证：`python3 peer/scripts/peer.py doctor | python3 -m json.tool` 合法，本机三家均为可用；`PATH` 去掉 acpx 所在目录后再跑，agy、omp 报不可用并带 `npm install -g acpx@…`，codex 仍为可用）
- [x] 1.2 沙箱与状态比对（design D3、D4）：生成 profile、启动前试写自检；调用前后比对 HEAD、`git status` 与脏路径的大小 / mtime，只报告（验证：在临时 git 仓库里，自检报告写不进去；模拟调用期间新建文件、改干净文件、再改已脏文件，三者都被列出且内容原样保留；没有变化时列表为空）
- [x] 1.3 `ask <peer…> [--session NAME] [--repo PATH] -f BRIEF`（design D3）：codex 的 `--session` 只接受 `last`，多家并发、外面只包一次比对；输出每家的回答文本、退出码、耗时，没有文本的标出来（验证：`ask codex agy omp` 三家都有文本、比对为空；agy、omp 各用同一 `--session` 追问一次、codex 用 `last` 追问一次，都能复述上一轮；让 agy、omp 分别用编辑工具和 shell 往临时仓库写文件，都不出现在磁盘上）
- [x] 1.4 `draw <codex|agy> [--session NAME] -f BRIEF`（design D5）（验证：`draw codex` 在只读姿态下返回一张本次生成的图片，同一 `--session` 再改一次得到新图；回复只点名旧路径或不存在的路径时结果为失败）

## 2. skill 文本

- [x] 2.1 写 `peer/SKILL.md`：frontmatter（name `peer`、触发描述覆盖方案评审 / 方案讨论 / 博客评审 / 文档配图 / "问问 codex/agy/omp"）、何时用 peer 与何时不用（要改代码走 dispatch）、找谁（文本三家、配图按类型路由，design D5）、brief 怎么写（design D7，含配图 brief 写逐字标签与比例）、结果怎么用（逐条说采纳与否、没返回文本要说出来、图片由 Claude 拷进 assets 并引用）、脚本子命令与输出字段（验证：`python3 skill-craft/scripts/check.py peer` 无错误；SKILL.md 里不出现 `/Users/` 一类的本机绝对路径）
- [x] 2.2 写 `peer/references/known-behaviors.md`：design 的 F1–F13 按"会改变会话做法"的标准筛选后写入，每条带日期与版本，含边界（沙箱只保护目标仓库、`--no-fs --no-terminal` 的原因、BypassSandbox）、codex 只能续本会话最近的 task、agy 拒绝后无文本、agy 生图额度、open-artifact 的安装方式（验证：每条都以 `(<日期>, <工具> <版本>)` 开头；SKILL.md 的引用索引列出它，`check.py peer` 无孤儿文件）
- [x] 2.3 验证 open-artifact 在 Claude Code 里怎么出 PNG（design Open Questions）：用户同意后按上游说明安装插件，出一张中文架构图，把"能直接导出 / 需要截图"的结论写进 SKILL.md 的配图一节与 known-behaviors；用户不同意安装则写明 Claude 侧缺 open-artifact 时退而交给 codex（验证：SKILL.md 配图一节与实际做法一致；known-behaviors 有对应带日期的条目）

## 3. 仓库注册与文档

- [x] 3.1 `.claude-plugin/marketplace.json` 新增 `peer` 插件（`skills: ["./peer"]`）（验证：`python3 -m json.tool .claude-plugin/marketplace.json` 合法且含 `./peer`）
- [x] 3.2 仓库 `CLAUDE.md` 的"当前 Skills"加 `peer` 小节（定位、结构），`CHANGELOG.md` 的 Unreleased 加 Added 条目（验证：两文件里能 grep 到 `peer`，小节列出的文件与 `ls -R peer` 一致）

## 4. 端到端

- [x] 4.1 在本仓库用 `/peer` 走一遍四个场景：让三家评审一份技术方案（并行）、与 agy 续聊一轮、让 Claude 用 open-artifact（或按 2.3 的退路）出一张中文架构图、让 codex 出一张博客封面并由 Claude 拷进文档 assets（验证：每次调用的 JSON 里比对为空；封面与架构图文件存在并被文档引用；结束后 `git status` 只有预期的文档改动）
- [x] 4.2 把 4.1 中新观察到的行为按日期与版本补进 `peer/references/known-behaviors.md`，清理 `~/.cache/peer/draw/` 下的测试目录与 `~/.acpx/` 里的测试会话（验证：known-behaviors 新条目带日期与版本；`ls ~/.cache/peer/draw` 为空或不存在）

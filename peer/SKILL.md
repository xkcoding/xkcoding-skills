---
name: peer
description: >-
  Asks codex, agy (Antigravity / Gemini) or omp (GLM and other third-party models) for an opinion or an
  image while Claude keeps writing the deliverable: reviews of a technical design, plan discussion, blog
  review, second opinions, several models on one question, and illustrations for documents. The peers can
  read the repository but cannot write it.
  Use when the user wants another model's view or picture — 问问 codex / 让 agy 看看 / 找 GLM 评审一下 /
  方案评审 / 方案讨论 / 第二意见 / 几家模型一起看 / 博客帮我审一下 / 给文档配图 / 出张封面 / 画架构图 /
  second opinion / ask codex / roundtable / illustrate this doc — or invokes /peer. Not for handing over
  code changes.
argument-hint: '[doctor | <问题或需求>]'
metadata:
  author: xkcoding
  version: "0.1.0"
---

# /peer

让 Claude 去问别的模型，拿回意见或图片。**产物永远由 Claude 写**：peer 能读仓库，写不进去。

要让别的 agent 改代码、走 worktree 和评审请求，那是另一类活，不在这里做。

用用户的语言回复。

## 找谁

| 需求 | 找谁 |
|---|---|
| 评审、讨论、第二意见 | codex / agy / omp 任选，或同一份 brief 并行发几家。用户点名就按点名的来 |
| 架构图、流程图、示意图（文字要准、以后要改） | Claude 自己画，不找 peer：给读者讲清一个机制或流程、要暖调编辑风（白底、米色面板、单一橙色）的，用 editorial-diagram（也能出动图）；其余的，或者没装 editorial-diagram 时，用 open-artifact（没有 open-artifact 时见[下文](#claude-自己画图)） |
| 封面、概念插图 | codex；agy 只在 codex 不可用或用户点名时用 |

omp 没有生图工具。

## 脚本

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/peer.py" <子命令> …
```

| 子命令 | 做什么 |
|---|---|
| `doctor` | 每家能不能用、版本、是否登录，Claude 侧有没有 open-artifact；`fix` 是给用户执行的命令 |
| `ask <codex\|agy\|omp …> -f BRIEF [--session NAME] [--repo PATH]` | 发给一家或几家，等全部返回 |
| `draw <codex\|agy> -f BRIEF [--session NAME] [--repo PATH]` | 出图，返回本次新生成的图片路径 |

每个子命令打印一个 JSON。`ok: false` 时看 `error`，原样告诉用户，不要绕过去。第一次用或报不可用时跑 `doctor`；缺什么让用户自己装、自己登录。

- `--repo` 是要保护的仓库，默认当前目录；在子目录里也会保护到 git 根与 `.git`。
- 一次调用常要一到八分钟，用后台方式跑 Bash。
- `ask` 续聊：agy、omp 第一次就给 `--session NAME`，之后同名追问，不用重发 brief。codex 只认 `--session last`：接上本 Claude 会话在这个仓库里最近的一次。
- `draw` 改图：把返回的 `session` 原样传回 `--session`，再 `draw` 同一家（codex 也是这样，不写 `last`），brief 只写要改什么。
- `changed_during_call` 列出调用期间仓库里变过的路径，**不等于是 peer 改的**——也可能是用户或你自己。把路径告诉用户，不要自行删除或还原。

## brief 怎么写

对方看不到这段对话，也不知道用户是谁、在意什么。brief 写成文件，放在仓库之外的临时位置。一份够用的 brief 有：

- **任务**：一句话说清要它判断什么。"看看这个方案"得到的是泛泛的表扬；"找出并发时会出错的地方"得到的是行号。
- **材料**：短的直接贴进去，长的给绝对路径。把已经定了、不用再争的约束也写上，否则它会花篇幅去推翻它们。
- **要什么形状**：条数、字数、排序、语言，确定的和推测的分开标。
- **立场**：要反对意见就明说。几个模型来回聊很容易互相附和，讨论时给其中一家指定反方。
- **不要修改任何文件。**

图片的 brief 另外写："你的环境里有 open-artifact 或 baoyu-design 就先读它的配图指引，按它定画面与提示词，不落任何文件"、比例、画面文字逐字给出并写明"除此之外不要任何文字"、要避开的俗套、"用生图工具直接出图，不要用 HTML / SVG / 代码画"、"环境只读，不要复制或移动图片"、"回复只写图片的绝对路径"。

brief 和它点名的文件会发给对方的模型服务商。材料里有凭据或用户没打算外发的内容时，先问用户。

## 拿回来怎么用

- peer 的话是意见，不是结论。涉及事实的（行号、API 行为）自己核实过再采纳。
- 告诉用户采纳了哪些、没采纳哪些、为什么，并写明是谁说的。只有一家说过的，不要写成几家的共识。
- 哪家失败了或没有文本，照实说，连同 `error`；不要当成"没有意见"。`stopped` 表示回答被截断，文本还在但不完整。
- 图片自己看一遍，逐字核对画面文字，再拷到文档旁边的资源目录并在文档里引用。`images` 为空就是没出成；不要去拷 `ignored_paths` 里的文件。`unfinished_images` 是出了图但调用没正常结束，看过、告诉用户之后再决定用不用。
- agy 报额度用完时，告诉用户并建议改用 codex；不要拿 HTML 或 SVG 顶替插画。

## Claude 自己画图

讲解型的编辑风示意图交给 editorial-diagram（它自己渲染 PNG，不经过 open-artifact）。其余的图：`doctor` 的 `open_artifact.available` 为真就用它（旧版 baoyu-design 也算），架构图、流程图这类静态图用它的 `design` 类型，`folder` 指到仓库之外，免得工程文件进仓库。

文档要的是 PNG，而 open-artifact 没有给 agent 用的导出：`snapshot` 带编辑器边框，只适合自查。两条路：画板是纯静态 HTML（没有 `{{…}}`、没有 `dc-import`）时，用 headless Chrome 直接截 `project/*.dc.html`；否则把页面链接给用户，由用户 Share → Export。

```bash
"<Chrome 可执行文件>" --headless=new --disable-gpu --hide-scrollbars --user-data-dir=<临时目录> \
  --window-size=<画板宽>,<画板高> --force-device-scale-factor=2 --screenshot=<输出.png> "file://<画板.dc.html>"
```

`open_artifact.available` 为假时，把它的 `fix` 给用户，由用户决定装不装；用户不装，可以改用 `draw codex` 出成光栅图，并说明以后不能编辑、文字要逐字核对。

## 边界

agy 与 omp 的整个进程跑在 macOS 的 `sandbox-exec` 里，写目标仓库（含 `.git`）会被内核拒绝，它们自己申请出沙箱也没用；脚本每次先试写一次，拦不住就不启动。codex 用它自己的只读沙箱。

沙箱只保护 `--repo`：agy 和 omp 的许可请求全部放行，**仓库之外仍可写，网络不限**。它防误写，不防恶意。omp 启动时还会加载仓库里的 `.omp/` 扩展与 MCP，不信任的仓库不要用它看。

## References 索引

| 文件 | 何时加载 |
|---|---|
| `references/known-behaviors.md` | 某家的表现和这里说的不一样、调用失败要找原因，或要改脚本里的调用方式时 |

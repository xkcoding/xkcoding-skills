# setup — 环境检测与上手引导

`/dispatch:claude setup` 是**唯一**允许安装东西的地方，而且只在用户逐项同意之后。

## 体检

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/doctor.sh" --executor claude
```

在要派发的仓库里运行。给用户一张表：工具 / 状态 / 版本或报错。必需：`openspec`、`herdr`、`claude`、`git`、`jq`、`python3`。可选：`gh`、`glab`（只用于在 GitHub / GitLab 上开评审请求）。codex、omp、agy 及其依赖与 claude lane 无关，不报缺失。

## 缺失的工具：逐项问，同意才装

每个缺失的工具单独问一次（`AskUserQuestion`：`执行这条命令` / `我自己装，先跳过`），问题里写出准确命令。同意 → 执行**恰好那一条**，再重跑体检。拒绝 → 留下命令，继续下一项。不用 `sudo`；装失败如实报告，不换办法硬装。

先看 `brew --version` 能不能跑。

| 工具 | 有 Homebrew | 没有 Homebrew |
|---|---|---|
| openspec | 独立二进制，命令见表下 | 同左 |
| herdr | `brew install herdr` | 指向 https://herdr.dev |
| claude | 已经在用 Claude Code 就有；`claude --version` 跑不起来时指向 https://code.claude.com 的安装说明 | 同左 |
| gh（GitHub 仓库才需要） | `brew install gh` | 指向 https://cli.github.com |
| glab（GitLab 仓库才需要） | `brew install glab` | 指向 https://gitlab.com/gitlab-org/cli |
| jq | `brew install jq` | 系统包管理器 |
| python3 | `brew install python` | 系统包管理器 |
| git | 不代装 | 不代装 |

openspec（官方安装脚本，2026-12 的推荐方式）：

```bash
curl -fsSL https://raw.githubusercontent.com/Fission-AI/OpenSpec/main/scripts/binary/install.sh | sh
```

## 只引导、不代办

| 体检字段 | 告诉用户 |
|---|---|
| `logins.claude_logged_in: false` | 请自己运行 `claude auth login`。lane 用的是这个登录、这个订阅的额度 |
| `env.herdr_claude_integration: missing` | 请自己运行 `herdr integration install claude`（写 `~/.claude/hooks/herdr-agent-state.sh` 并登记进 `~/.claude/settings.json`）。lane 不加载用户 settings，但会从 `env.herdr_claude_hook` 那个文件把 hook 带进自己的会话；没有它 herdr 报不出 lane 的 session，`launch` 会拒绝 |
| `env.herdr_claude_integration: outdated` / `unknown` | 不阻塞。`outdated` 用 `herdr integration install claude` 升级；`unknown` 看 `herdr integration status` |
| `env.sandbox_platform_supported: false` | claude lane 只在 macOS 与 Linux 上派发（靠 Claude Code 的沙箱；Linux 未实测） |
| `logins.gh_authenticated: false` | 可选。`gh auth login`；不登录也能用，只是只 push 不开 PR。GitLab 对应 `glab auth login --hostname <host>` |
| `env.in_herdr_pane: false` | 派发需要 Claude Code 跑在 herdr pane 里：先运行 `herdr`，再在其中启动 `claude` |
| `repo.has_openspec_dir: false` | 请自己运行 `openspec init --tools claude`（交互式；`--scope global` 把 skill 装在家目录，`--scope project` 装进仓库、之后要提交 `.agents/skills/`） |
| `repo.apply_skill.source: null` | 仓库里没有**已提交**的 apply skill（`.agents/skills/` 或 `.claude/skills/`），`~/.agents/skills/`、`~/.claude/skills/` 下也没有。请用户二选一：`openspec init --scope global --tools claude`（家目录，所有仓库共用）；或 `openspec init --tools claude` 并**提交** `.agents/skills/`——lane 从 git 拉出，没提交的看不到 |
| `repo.apply_skill.source: "user"` | 不用做什么：lane 按路径读家目录那份 |
| `repo.is_main_checkout: false` | 派发要从主 checkout 发起 |

不登录、不经手凭证、不选模型、不装 herdr 集成、不启动 herdr、不替用户初始化或提交。lane 的 settings 只对 lane 的会话生效，不写用户的 Claude Code 配置。

仓库若放在 `$TMPDIR` 或 `/tmp` 下，claude lane 会被拒绝（Claude Code 的沙箱总是放行临时目录），请用户挪到别处。

## 评审请求用什么开

在目标仓库里运行 `python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge` 看这个远端会怎么走。host 认不出来时问用户一次（`glab` / 运行时里的某个 MR 工具或 skill / 不开），然后记住：

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --set handoff --tool <工具或 skill 名>
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --set glab
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --forget
```

选择按 host 存在 `~/.claude/dispatch/forges.json`，四个入口共用。

## 版本差异

`tools.*.version` 与 `verified_against` 不同的，各报告一行，不阻塞，不建议降级。`env.herdr_server_version` 与命令行不同也报告一行；重启 server 会影响里面的 agent，由用户决定。

## 上手引导

体检之后给出，保持简短。

```
/openspec-propose <想做的事>          想并行就拆成几个互不相干的 change
        ↓  你 review 计划
/dispatch:claude <change> [<change> …]
        ↓  确认一次 → 每个 change 一条 lane（一个独立的 Claude Code 会话）
        ↓  每 5 分钟巡检；做完后我亲手验收、写 verify.md、push、开 draft 评审请求
你 review → 你 merge → 你 /openspec-archive-change
```

**取舍，说一次**：lane 与本会话共用同一个订阅的额度；lane 里不加载你的插件、用户级 skill、MCP 与 hooks，但 claude.ai 连接器仍在。第一次在某个仓库派发，Claude Code 会问信任与外部 import，我会把选项转给你。

**会话结束之后**：定时巡检随本会话结束；lane 继续干活。回来后在同一个仓库、herdr pane 里执行 `/dispatch:claude status` 即恢复监督。

**怎么退出**：本 skill 没往仓库里装任何东西，卸载插件即可。留下的是普通的 `change/*` 分支、commit（多一份 `verify.md`）和评审请求；半路退出就进 worktree 原地 `/openspec-apply-change`。本机上属于本 skill 的只有 `~/.claude/dispatch/`，随时可删。

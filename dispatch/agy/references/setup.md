# setup — 环境检测与上手引导

`/dispatch:agy setup` 是**唯一**允许安装东西的地方，而且只在用户逐项同意之后。

## 体检

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/doctor.sh" --executor agy
```

在用户想派发的那个仓库里运行，仓库相关的检查才有意义。给用户一张表：工具 / 状态 / 版本或报错。必需：`openspec`、`herdr`、`agy`、`git`、`jq`、`python3`。可选：`gh`、`glab`——它们只用于"开评审请求"，而且只在代码托管在 GitHub / GitLab 时才用得上；托管在内部平台的仓库两个都不需要。codex、omp 与它们的依赖（`rg`、`npm`）与 agy lane 无关，不报缺失。

## 缺失的工具：逐项问，同意才装

每个缺失的工具单独问一次（`AskUserQuestion`：`执行这条命令` / `我自己装，先跳过`），问题里写出将要执行的准确命令。同意 → 执行**恰好那一条**，再重跑体检确认。拒绝 → 机器保持原样，把命令留在输出里，继续下一项。不用 `sudo`；装失败就如实报告输出，不换别的办法硬装。

先用 `brew --version` 能不能跑来决定用哪一列。

| 工具 | 有 Homebrew | 没有 Homebrew |
|---|---|---|
| openspec | 独立二进制（不依赖 Node，装到 `~/.local/bin`），命令见表下 | 同左 |
| herdr | `brew install herdr` | 指向 https://herdr.dev |
| agy | 指向 https://antigravity.google/docs/cli/reference.md，请用户按官方说明安装（这里没有验证过的安装命令） | 同左 |
| gh（仓库在 GitHub 时才需要） | `brew install gh` | 指向 https://cli.github.com |
| glab（仓库在 GitLab 时才需要） | `brew install glab` | 指向 https://gitlab.com/gitlab-org/cli |
| jq | `brew install jq` | 请用户用系统包管理器安装 |
| python3 | `brew install python` | 请用户用系统包管理器安装 |
| git | 不代装 | 不代装 |

openspec 的安装命令（OpenSpec 官方安装脚本，2026-12 时的推荐方式；已经用 npm / Homebrew 装过的，`openspec install` 会换成独立二进制）：

```bash
curl -fsSL https://raw.githubusercontent.com/Fission-AI/OpenSpec/main/scripts/binary/install.sh | sh
```

`agy` 在 `PATH` 上解析到的可能是 cmux 之类终端插进来的同名 wrapper；能跑就算可用，不用处理。

## 只引导、不代办

| 体检字段 | 告诉用户 |
|---|---|
| `logins.agy_signed_in: false` | 请自己运行 `agy`，在里面用 Google 账号登录；登录后在 `/model` 里选好要用的模型。lane 用的就是这里选的模型 |
| `env.herdr_antigravity_integration: outdated` / `unknown` | 不阻塞。`outdated` 是集成比 herdr 命令行期望的旧，用 `herdr integration install antigravity-cli` 升级；`unknown` 时看 `herdr integration status` |
| `env.herdr_antigravity_integration: missing` | 请自己运行 `herdr integration install antigravity-cli`（它会写 `~/.gemini/config/hooks/herdr-agent-state.sh` 并在 `~/.gemini/config/hooks.json` 里登记）。没有它 herdr 报不出 agy 的状态与 session |
| `env.sandbox_platform_supported: false` | agy lane 只在 macOS 与 Linux 上派发：边界靠 agy 自己的 terminal sandbox |
| `logins.gh_authenticated: false` | 可选，仅 GitHub 仓库相关。请自己运行 `gh auth login`；不登录也能用，只是 lane 验证后只 push、不开 PR。GitLab 对应 `glab auth login --hostname <host>` |
| `env.in_herdr_pane: false` | 派发需要 Claude Code 跑在 herdr pane 里：先运行 `herdr`，再在其中启动 `claude` |
| `repo.has_openspec_dir: false` | 请自己运行 `openspec init --tools claude,antigravity`（交互式）。openspec 2.x 会问 skill 装哪：`--scope global` 装家目录、仓库里只多一个 `openspec/`；`--scope project` 装进仓库，之后要提交 `.agents/skills/` |
| `repo.apply_skill.source: null` | 仓库里没有**已提交**的 apply skill，`~/.gemini/config/skills/`（openspec 在那里建指向 `~/.agents/skills/` 的软链） 下也没有。两条路，请用户自己选、自己运行：装在家目录（`openspec init --scope global --tools antigravity`，openspec 2.x，所有仓库共用，仓库里不留文件）；或装进仓库（`openspec init --tools antigravity`）并把 `.agents/skills/` **提交**——lane 是从 git 拉出来的，没提交的文件 lane 里看不到 |
| `repo.apply_skill.source: "user"` | 不用做什么：lane 会用家目录里那份。仓库里也提交了的话（`source: "repo"`）用仓库那份，它可能比家目录的旧 |
| `repo.is_main_checkout: false` | 派发要从主 checkout 发起，不是从某个 worktree |

不登录、不经手凭证、不选模型、不装 herdr 集成、不启动 herdr、不替用户初始化或提交。lane 的 settings 只对 lane 的会话生效，setup 也不往用户的 agy 配置里写任何东西。

## 评审请求用什么开

在目标仓库里运行 `python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge` 看这个远端会怎么走。host 认不出来（内部平台）时问用户一次：用 `glab`、交给运行时里现有的某个 MR 工具或 skill、还是不开。然后记住：

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --set handoff --tool <工具或 skill 名>   # 例：内部平台的 MR skill
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --set glab                           # 自建 GitLab，host 名里没有 gitlab 字样
python3 "${CLAUDE_SKILL_DIR}/scripts/lane.py" forge --forget
```

选择按 host 存在 `~/.claude/dispatch/forges.json`，同一个 host 的所有仓库共用（四个 dispatch 入口也共用），以后不再问。

## 版本差异

`tools.*.version` 与 `verified_against` 不同的，每个工具报告一行（"agy 1.5.20，本 skill 验证于 1.5.18"）。不阻塞，不建议降级。agy 迭代很快，Auto 模式与沙箱的细节变过，遇到不符的行为以眼前为准，并更新 `known-behaviors.md`。

`env.herdr_server_version` 是正在跑的 herdr server 的版本，升级 herdr 命令行之后 server 还停在旧版，直到重启。与命令行不同就报告一行；重启会影响里面正在跑的 agent，由用户决定。

## 上手引导

体检之后给出下面这些。保持简短。

**日常流程**

```
/openspec-propose <想做的事>          照常规划；想并行就拆成几个互不相干的 change
        ↓  你 review 计划
/dispatch:agy <change> [<change> …]
        ↓  确认一次 → 每个 change 一条 lane
        ↓  每 5 分钟自动巡检；lane 做完后我亲手重跑验收、写 verify.md、push、开 draft 评审请求（PR / MR）
你 review → 你 merge → 你 /openspec-archive-change
```

**这个执行者的取舍，说一次**：agy lane 只有 Auto 模式。lane 里的 git 命令都在 agy 的沙箱之外执行，每条由 agy 的审查 agent 放行；它放行过 lane push 自己的分支，所以发布前会检查。需要每一步都由人批准的 change，用 `/dispatch:codex --strict`、`/dispatch:omp --strict` 或 `/dispatch:claude --strict`。

**会话结束之后**：定时巡检活在当前会话里，会话结束它就没了；lane 里的 agy 会继续干活，只是没人盯。回来后在同一个仓库、herdr pane 内执行 `/dispatch:agy status`，监督即恢复——状态全部现查，不依赖上一个会话。

**怎么退出**

- 这个 skill **没有往你的仓库里装任何东西**：没有 schema，没改 `openspec/config.yaml`，没有 git hook。卸载插件就是全部的退出手续。
- 留下的只有普通的 git 产物：`change/*` 分支、它们的 commit（每个 change 目录下多一份 `verify.md`，对 OpenSpec 是惰性文件）和评审请求。
- 正在跑的 lane 也能半路退出：分支是普通分支，进度就在 `tasks.md` 里。进到那个 worktree，原地 `/openspec-apply-change` 接着做。
- 本机上属于本 skill 的只有 `~/.claude/dispatch/`，随时可删，不丢任何进度。herdr 的 `antigravity-cli` 集成是你自己装的，不用时 `herdr integration uninstall antigravity-cli`。

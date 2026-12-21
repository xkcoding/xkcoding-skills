# xkcoding-skills

个人 Skills 仓库。支持 Claude Code 插件安装，[editorial-diagram](#跨-agent-安装-editorial-diagram) 还可以单独安装到其他支持 Agent Skills 的工具。

## Skills

| Skill | 描述 | 状态 |
|-------|------|------|
| [desktop-kit](desktop-kit/) | 将任意 Web App 打包为 macOS 桌面客户端 | MVP |
| [session-insights](session-insights/) | 分析 Claude Code 会话数据，生成 Mermaid 图表洞察报告（支持并行分析） | Stable |
| [md-image-rehost](md-image-rehost/) | 抽取 Markdown 里的图片，压缩后转存到自有阿里云 OSS/CDN 并替换链接 | Stable |
| [editorial-diagram](editorial-diagram/) | 暖调编辑风示意图（白底、米色面板、一个强调色，按上下文给分组配淡底色），SVG + @2x PNG，可按时间线出无缝循环的动图 | New |
| [skill-craft](skill-craft/) | 写 skill，以及诊断、改造、体检写坏的 skill 和 prompt | Stable |
| [autoresearch](autoresearch/) | 把一个可度量的目标交给会话之外的循环：每轮一个无状态 agent，打分器决定留下还是 revert，一份报告看全部轮次 | MVP |
| [dispatch:codex](dispatch/) | 把已 propose 的 OpenSpec change 派发给 codex：每个 change 一条 herdr worktree lane，进度由 OpenSpec 管，调度者验收后开评审请求（PR / MR，不绑定 GitHub） | MVP |
| [dispatch:omp](dispatch/) | 同上，执行者换成 omp（oh-my-pi，模型用 omp 自己的配置，可接 GLM 等第三方模型）；lane 的 shell 跑在 OS 沙箱里，文件读写限定在 lane 内，只开五个工具 | MVP |

## 跨 Agent 安装 editorial-diagram

使用 [Skills CLI](https://github.com/vercel-labs/skills) 选择目标 Agent。只安装这一项，无需 Claude Code。已通过 Marketplace 或手动安装同名技能时，请先确认要使用哪份，避免多份同时触发。

```bash
# 全局安装，交互选择 Agent
npx skills add xkcoding/xkcoding-skills --skill editorial-diagram -g

# 也可以在项目根目录只给指定 Agent 安装
npx skills add xkcoding/xkcoding-skills --skill editorial-diagram -a codex claude-code cursor

# 从本地检出安装，路径指向仓库根目录
npx skills add /path/to/xkcoding-skills --skill editorial-diagram -g
```

只需执行其中一条。安装范围由 `-g` 控制，去掉它只装到当前项目。可用 `--copy` 替代符号链接，目标名称见 [Agent 列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。若宿主不在列表中但支持 [Agent Skills](https://agentskills.io/specification)，可将整个 `editorial-diagram/` 放到该宿主的技能目录。

- 安装时需要 Node.js 和 npx（Skills CLI 1.10.1 要求 Node.js 22.20+）。使用 GitHub 来源时还需 Git。
- 运行时需要读写工作区并执行 Python 3.9+ 的权限。静态 PNG 和关键帧需要 `rsvg-convert`，建议安装 Inter 和中文字体。GIF 还需 FFmpeg，MP4 还需 libx264。脚本不会自动安装这些依赖。
- 在仓库根目录可运行 `python3 -B editorial-diagram/scripts/preflight.py` 检查环境。安装后新开会话，试试“用 editorial-diagram 画一张中文静态图，用两次支付回调解释为什么只入账一次”。具备看图能力的宿主还能复查排版。

## 其他技能与 Claude Code 插件的前置要求

- Python 3（标准库，无外部依赖）
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI 已安装
- Node.js ≥ 18（仅 `md-image-rehost` 需要；依赖全局装一次 `npm install -g sharp@^0.35 ali-oss@^6.23`，插件更新后不用重装）
- [herdr](https://herdr.dev)、[OpenSpec](https://github.com/Fission-AI/OpenSpec) CLI，加上 codex CLI（`dispatch:codex`）或 omp + npm + ripgrep（`dispatch:omp`，仅 macOS / Linux）；`/dispatch:codex setup`、`/dispatch:omp setup` 会逐项检测并在征得同意后协助安装
- git ≥ 2.23 与 `claude` / `codex` / `pi` / `goose` CLI 之一（仅 `autoresearch` 需要；第三方模型用 `pi` 或 `goose`；`/autoresearch doctor` 逐项检测，只报告不安装）

## 安装

### 方式一：Plugin Marketplace（推荐）

在 Claude Code 中运行：

```bash
/plugin marketplace add xkcoding/xkcoding-skills
```

然后安装插件：

```bash
# 安装全部
/plugin install dev-skills@xkcoding-skills
/plugin install productivity-skills@xkcoding-skills

# 或按需安装
/plugin install productivity-skills@xkcoding-skills
```

### 可用插件

| 插件 | 说明 | 包含 Skills |
|------|------|-------------|
| **dev-skills** | 开发技能 — 打包、构建、脚手架、资产处理 | [desktop-kit](desktop-kit/)、[agent-team-setup](agent-team-setup/)、[md-image-rehost](md-image-rehost/) |
| **productivity-skills** | 效能技能 — 洞察、复盘、工作流优化 | [session-insights](session-insights/)、[skill-craft](skill-craft/) |
| **design-skills** | 设计与编辑技能 — 视觉美学、内容转网页 | [dark-luxury-editorial](dark-luxury-editorial/)、[editorial-diagram](editorial-diagram/) |
| **autoresearch** | 自驱研究 — 会话之外的多轮改进循环，打分器驱动 | [autoresearch](autoresearch/) |
| **dispatch** | 派发技能 — 把 OpenSpec change 交给外部 agent 在隔离 worktree 里执行 | [codex](dispatch/)（`/dispatch:codex`）、[omp](dispatch/)（`/dispatch:omp`） |

也可以直接告诉 Claude Code：

> 请帮我安装 github.com/xkcoding/xkcoding-skills 中的 Skills

### 方式二：手动安装（全局）

```bash
git clone https://github.com/xkcoding/xkcoding-skills.git ~/xkcoding-skills

# 安装你需要的 Skill（以 session-insights 为例）
mkdir -p ~/.claude/skills
cp -r ~/xkcoding-skills/session-insights ~/.claude/skills/session-insights
```

### 方式三：手动安装（项目级）

```bash
cd /path/to/your-project

mkdir -p .claude/skills
cp -r /path/to/xkcoding-skills/session-insights .claude/skills/session-insights
```

### 方式四：符号链接（适合本仓库开发者）

```bash
ln -s /path/to/xkcoding-skills/session-insights ~/.claude/skills/session-insights
```

### 更新

通过 Marketplace 安装的用户：

1. 在 Claude Code 中运行 `/plugin`
2. 切换到 **Marketplaces** 标签
3. 选择 **xkcoding-skills** → **Update marketplace**

手动安装的用户重新 `git pull && cp -r` 即可。

### 验证

启动新的 Claude Code 会话，输入 `/` 后查看自动补全列表中是否出现对应 Skill 名称。

## 仓库结构

```
xkcoding-skills/
├── .claude-plugin/
│   └── marketplace.json         # Skills 注册清单
├── CLAUDE.md                    # Claude Code 项目指令
├── CHANGELOG.md                 # 版本变更记录
├── README.md                    # <- 你在这里
│
├── desktop-kit/                 # Skill: Web -> macOS Desktop
│   ├── README.md                # Skill 详细文档
│   ├── SKILL.md                 # Skill 入口（Agent 指令）
│   ├── DESIGN.md                # 设计文档
│   ├── TESTING.md               # 测试流程
│   ├── scripts/                 # 工具脚本
│   └── references/              # 知识文档
│
├── agent-team-setup/            # Skill: Agent Teams 环境准备
│   ├── SKILL.md
│   ├── scripts/                 # 环境诊断脚本
│   └── references/
│
├── session-insights/            # Skill: 会话洞察分析
│   ├── README.md                # Skill 详细文档
│   ├── SKILL.md                 # Skill 入口（Agent 指令）
│   ├── references/              # 并行模式指令等知识文档
│   └── scripts/                 # 数据提取 + 并行分析脚本
│
├── skill-craft/                 # Skill: 写 skill / 审查与优化 skill
│   ├── SKILL.md
│   ├── scripts/                 # check.py（结构体检，只测量不判断）
│   └── references/              # writing.md（从零写）、antipatterns.md（反模式目录）
│
├── dark-luxury-editorial/       # Skill: 暗黑奢华杂志风网页
│   ├── SKILL.md
│   └── references/              # 8 个分主题文档
│
├── editorial-diagram/           # Skill: 暖调编辑风示意图
│   ├── SKILL.md
│   ├── scripts/                 # preflight.sh（依赖检查）、animate.py（动图）、route.py（圆角折线）、palette.py（配色校验与记录）
│   ├── assets/                  # template.svg（样式表与色池 + 箭头）
│   ├── references/              # components.md（组件写法）、animation.md（时间线）
│   └── examples/                # 复刻校准图 + 中文示例（附 .anim.json 时间线、palette.json 配色记录）
│
├── md-image-rehost/             # Skill: Markdown 图片转存阿里云 OSS/CDN
│   ├── README.md                # Skill 详细文档
│   ├── SKILL.md                 # Skill 入口（Agent 指令）
│   ├── scripts/                 # rehost.mjs（抽取→压缩→上传→改写）
│   ├── evals/                   # 触发/行为评测用例
│   ├── package.json             # sharp + ali-oss 依赖
│   └── oss.env.example          # OSS 配置示例
│
├── autoresearch/                # Skill: 会话之外的多轮改进循环
│   ├── SKILL.md                 # Skill 入口（Agent 指令）
│   ├── scripts/                 # ar.py（循环本身）+ report.py（账本 -> 单文件报告）
│   ├── references/              # 打分器指南、外部工具已知行为（带日期与版本）
│   └── examples/                # toy / kata / compress（有梯度）/ retrieval（召回→选用两级管线）四个示例研究
│
├── dispatch/                    # 插件: 派发 OpenSpec change 给外部 agent
│   ├── README.md                # 插件文档
│   ├── sync-engine.sh           # 把 codex 的引擎（lane.py / doctor.sh）同步到其他执行者，--check 校验一致
│   ├── codex/                   # Skill: /dispatch:codex（自包含）
│   │   ├── SKILL.md             # Skill 入口（Agent 指令）
│   │   ├── scripts/             # doctor.sh（环境体检）+ lane.py（lane 的全部机械操作，两种执行者共用）
│   │   └── references/          # setup 引导、herdr/codex/openspec 已知行为
│   └── omp/                     # Skill: /dispatch:omp（自包含）
│       ├── SKILL.md             # Skill 入口（Agent 指令）
│       ├── scripts/             # 与 codex 逐字节相同的 doctor.sh / lane.py + lane-guard/（omp 经 pi 兼容层加载的扩展：OS 沙箱 + 读写守卫）
│       └── references/          # setup 引导、herdr/omp/lane-guard 已知行为
│
└── openspec/                    # OpenSpec 变更管理
    └── changes/
```

## 开发规范

### Skill 目录约定

```
<skill-name>/
├── README.md             # Skill 文档（面向用户）
├── SKILL.md              # Agent 指令入口，含 YAML frontmatter（name + description）
├── DESIGN.md             # 设计文档（面向开发者，可选）
├── TESTING.md            # 测试流程（可选）
├── scripts/              # 可执行工具脚本
├── references/           # Agent 按需加载的知识文档
└── evals/                # 触发/行为评测用例（可选，evals.json）
```

### 通用规则

- Skill 入口必须是 `SKILL.md`，YAML frontmatter 中包含 `name` 和 `description`
- 知识文档放 `references/`，Agent 按需读取，避免 context 膨胀
- 可执行脚本放 `scripts/`，用于 Agent 无法直接完成的操作
- Skills 注册在 `.claude-plugin/marketplace.json`
- 中文注释和文档，代码标识符保持英文

### 新增 Skill

1. 创建 `<skill-name>/` 目录
2. 编写 `SKILL.md`（含 YAML frontmatter）
3. 在 `.claude-plugin/marketplace.json` 的 `skills` 数组中添加路径
4. 编写 `README.md` 说明用法

## 路线图

- [x] **desktop-kit MVP** — Wails 壳、图标、DMG、构建脚本
- [ ] **desktop-kit P1** — Sparkle 自动更新、发布脚本、故障排查
- [ ] **desktop-kit P2** — CHANGELOG -> appcast、更多框架检测
- [x] **session-insights MVP** — 会话数据提取、Mermaid 报告生成、summary/detailed 模式
- [x] **session-insights 并行分析** — 分批并行 + 后台执行 + 进度反馈
- [x] **autoresearch MVP** — 外部 runner、五种 harness（claude / codex / pi / goose / shell）、打分器契约、静态报告、四个示例研究（toy / kata / compress / retrieval）
- [ ] **autoresearch P1** — 接真实项目的打分器（DRR 召回率 / 召准率 / GT 资产选用率）

## License

MIT

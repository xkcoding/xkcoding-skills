---
name: project-dossier
description: >-
  把一个做完或交接的项目沉淀成个人知识库里可回顾、可引用、可写简历的项目档案：交互式选择素材来源（代码仓库、文档、录音、会议纪要、笔记、AI 项目记忆），分来源挖素材、做 git 考古，从第一性原理找到项目替代的原始判断，按卷宗结构出稿并配图，拆出简历成就并汇入跨项目成就总表。
  Use when the user wants to 沉淀项目 / 项目复盘 / 项目档案 / 写进 second-brain / 为简历整理项目 / 交接后总结 / 离职前留档, or asks to turn a finished project's code, docs and recordings into a long-term archive.
metadata:
  author: xkcoding
  version: "0.1.0"
---

# project-dossier

档案主要写给离开项目之后的自己看：手里没有内部链接、记不清口径时，仍能读懂、能引用、能写简历。用用户的语言回复。

## 参考文件

| 文件 | 何时加载 |
|---|---|
| `references/writing-rules.md` | 写任何一篇之前，连同知识库里的写作纠正文件（见第 4 步） |
| `references/templates.md` | 开始写某一篇时，看它的骨架和字段 |
| `references/sources.md` | 第 2 步给各来源派子任务时，连同要挖的问题一起交给子任务 |
| `references/archaeology.md` | 写设计考古之前 |

## 流程

### 1. 选来源

用 AskUserQuestion 让用户勾选，没有的选项让用户补：

- 代码仓库（可多个）与子目录、档案主人的 git 作者名；
- 文档：公司文档平台 / 飞书 / Notion / 本地目录；
- 录音与会议：录音笔（如 Plaud）/ 会议纪要工具 / 腾讯会议；
- 个人笔记与日记的位置；
- AI 项目记忆目录；
- 时间范围；
- 项目里常出现的人名，以及录音转写里常见的误识别写法；
- 知识库位置（默认 second-brain）与素材存放目录（默认 `~/Documents/项目复盘素材/<项目>/`）。

### 2. 挖素材

每个来源派一个子任务，按 `references/sources.md` 挖，写成带出处的素材文件。代码仓库跑：

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/git_archaeology.py" --repo <仓库> --path <子目录> --author <作者名> --all-branches \
  --ident-scan '<开关前缀>_[A-Z0-9_]+'
```

提交数加不加 `--all-branches` 各跑一次，两种口径都记下。素材合并后，列出缺口（任命与交接原因、口径争议、数字冲突），只就缺口问用户，不问能从素材里查到的事。

### 3. 找原始判断

从第一性原理回答：没有这个项目时，这件事是谁、怎么做的；项目要替代的判断是什么；它由哪几部分组成，每部分现在的水平和数字。给用户确认后，这就是案例主文第一、二节的骨架。

### 4. 先样稿，再铺开

先出摘要卡、案例主文前两节和一张组成图，让用户确认密度、写法和图的风格。确认后按 00 → 08、再简历层的顺序写。

用户每次纠正写法，把纠正追加进知识库里的写作纠正文件（second-brain 默认 `02_Areas/职业/档案写作纠正.md`，没有就新建），不存到记忆里，也不改本 skill 的 `references/writing-rules.md`：skill 通常装在插件缓存里，插件更新时会被覆盖，改动也回不到源仓库。用户要把纠正沉淀进 skill 时，由用户在源仓库里合并。

### 5. 出图

按 `references/writing-rules.md` 的「图」一节：架构图、组成图用 baoyu-diagram 出 PNG，时间线、时序用 Mermaid；导出后看一遍 PNG。

### 6. 写入知识库

- 先看知识库现有的目录与 frontmatter 惯例，按惯例放。second-brain 的默认位置：档案放 `04_Archive/<项目>/`，简历层放 `04_Archive/<项目>/简历/`，图放 `05_Attachments/<项目>/`，成就追加进 `02_Areas/职业/成就总表.md`。
- 知识库里原来指向这个项目的链接，改成指向摘要卡；摘要卡末尾放档案目录和相关笔记链接。
- 不提交、不推送，除非用户要求。

### 7. 交付前检查

1. 每篇用读取工具从头到尾读一遍，按读者视角找：看不懂的词、跨篇依赖、和别处矛盾的说法、归属错位、时间顺序颠倒、说过头的数字。
2. 跑格式自检，逐条判断是否要改（报出的「用户」可能确实指产品用户）：

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/check_dossier.py" <档案目录> [--glossary terms.json] [--run-ids <批次号,...>]
```

   `--run-ids` 只在项目有评测批次这类编号时用。

3. 改完再读一遍改到的段落。

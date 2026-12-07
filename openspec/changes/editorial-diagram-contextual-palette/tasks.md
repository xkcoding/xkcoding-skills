# Tasks

## 1. 模板色池

- [x] 1.1 `assets/template.svg` 的样式表新增 `panel-sage/mist/clay`、`card-sage/mist/clay`（底色 + 同色系描边）、`head-sage/mist/clay`、`tier-1`…`tier-4`、`head-accent`，色值照 proposal；现有 class 的值一个不改；验证：把 `examples/timers.svg`、`osmosis-sync.svg`、`overview.svg` 的 `<style>` 换成新模板的样式表后渲染，与改动前的 PNG 逐像素相同（`cmp` 或逐像素比较脚本，临时文件放 `/tmp`）
- [x] 1.2 在 `/tmp` 下用新模板的 class 重画对比页里的 B+D 泳道图和分层图；验证：渲染结果与 `/tmp/ed-explore/out/lanes-BD@2x.png`、`layered-BD@2x.png` 视觉一致，用 Read 看过；组合 class（`lane-head head-accent`）生效

## 2. `palette.py`：强调色整套替换

- [x] 2.1 新建 `scripts/palette.py` 骨架：子命令 `accent` / `check` / `record` / `list`，每个子命令输出一个 JSON，参数错误也以 JSON 报告并以 1 退出；色值表（橙、石板蓝、橄榄三族，每族强调 / 光晕 / 激活底色 / 面积填充 / 人形高亮 5 个值）只在这里定义；`list` 输出色池；验证：Python 3.9.6（`/Library/Developer/CommandLineTools/usr/bin/python3`）与 3.14 下 `--help`、缺参数、`list` 都按预期
- [x] 2.2 `accent <svg> <name> [-o out]`：识别当前强调色族（两族同时出现报错），把 5 个值在样式表与 `<defs>` 里整套替换；未知强调色拒绝并列出色池；验证：`overview.svg` 换成石板蓝后 `grep -i` 不到橙色一族任何值，中性色与底色的值和换之前逐字相同，再换回橙色后与原文件逐字节相同；渲染三张示例 × 三种强调色共 9 张 PNG，用 Read 逐张看过
- [x] 2.3 实测石板蓝强调色与雾蓝底色同框（B+D 泳道图换成石板蓝）；验证：用 Read 看图后在 design.md 的风险条目里记下结论；若判定混淆，`check` 对"石板蓝 + mist"给出警告并写进 SKILL.md

## 3. `palette.py`：校验与配色记录

- [x] 3.1 `check <svg> [--series palette.json]` 实现 design.md 第 5 点表格里的全部规则，一次报全，只读不写，有问题以 1 退出，成功时报告强调色、用到的底色与分组；验证：一张故意写错 6 处的 SVG（元素上写颜色、第 4 个底色、色阶与底色叠用、焦点 + 橙色标题、两种标题上色混用、上色卡片缺 `data-group`）一次报出 6 条且没有文件被改动；1.2 画的两张图 `check` 通过；`timers.svg`、`osmosis-sync.svg`、`overview.svg` `check` 通过（三张都有焦点）
- [x] 3.2 `record <svg> [--series palette.json]`：读出强调色与 `data-group` → 底色，合并进记录；新分组追加，冲突拒绝写入并报告，记录里超过 3 个上色分组时拒绝；验证：对 1.2 的分层图 `record` 生成的 `palette.json` 与 design.md 第 4 点的格式一致；再对一张把交易域改成 sage 的图 `record`，返回冲突且文件未变；`check --series` 对这张图报出分组名、记录的底色与实际的底色
- [x] 3.3 在 SKILL.md 写 `palette.py` 的子命令与使用时机（画完一组图里的第一张后 `record`，之后每张先读记录、交付前 `check --series`），目录表加 `scripts/palette.py` 的加载时机；验证：skill-craft `check.py` 对 editorial-diagram 无 flags，SKILL.md 里提到的命令都能照写执行

## 4. `animate.py` 跟随图的强调色

- [x] 4.1 `_inject_classes` 从 `palette.py` 导入色值表，先识别图的强调色族，再把从模板补进来的声明翻译成这一族；认不出强调色时按橙色补；验证：把 `osmosis-sync.svg` 换成石板蓝并删掉样式表里的 `.dot`，对它的 `.anim.json` 跑 `preview`，关键帧里圆点是石板蓝，帧 SVG 里 `grep` 不到橙色一族的值；原样的 `osmosis-sync.svg` 跑 `check` 与改动前输出一致
- [x] 4.2 `references/animation.md` 补一句：换过强调色的图照常做动图，缺的 class 会按图的强调色补；验证：文档描述与 4.1 的行为一致

## 5. 选色规则与组件写法

- [x] 5.1 SKILL.md 改写原则 1、2 中关于颜色的句子（一个强调色；分组靠低饱和底色或色阶；没有主角时强调色给标题），六条原则条数不变；新增「上下文信号 → 手段」判断表（焦点 → 强调色给谁；并列 2–3 组 → 底色，超过 3 组 → 不上色；有序 → 色阶；投放地有主色 → 换强调色，色池里没有就保持橙色并告诉用户；打印 / PDF / 灰度 → 色阶）；色板表补底色、色阶、三族强调色；验证：skill-craft `check.py` 无 flags；判断表的每一行都能在 `specs/editorial-diagram-palette/spec.md` 找到对应的要求
- [x] 5.2 `references/components.md` 的「泳道」「分层架构全景」补上分组底色（`panel-*` / `card-*` + `data-group`）、色阶（`tier-*`）、标题上色（`lane-head head-accent`、`head-*`）的写法与示例片段，「分层架构全景」里"没有焦点时……"那句按新规则改写；验证：把文档里的每个片段拼进模板渲染，没有报错，`palette.py check` 通过
- [x] 5.3 新增示例 `examples/layered-overview.svg`（无焦点的分层全景，三个业务域上底色，层名用强调色），附 `examples/palette.json`；SKILL.md 目录表登记；验证：`check --series examples/palette.json` 通过，渲染后用 Read 看过没有出框、压线

## 6. 仓库文档

- [x] 6.1 仓库 `CLAUDE.md` 与 `README.md` 里 editorial-diagram 的描述（"单一橙色强调"）改成按上下文选色，结构清单加 `scripts/palette.py` 与新示例；`CHANGELOG.md` 的 Unreleased 记一条（并入已有的同名小节，不新建重复小节）；验证：`grep -n '单一橙色' CLAUDE.md README.md` 无结果，CHANGELOG 的 Unreleased 下每种小节只出现一次

## 7. 集成验证

- [x] 7.1 先查 `~/.claude/skills` 下有没有 editorial-diagram 的旧副本挡住插件版；然后在当前会话里用 Skill 工具按 SKILL.md 从头画两张图（不另起 `claude -p` 会话）：一张无焦点的三泳道总览、一张有焦点的单组件流程图，再给第一张补画一张同组的分层图；验证：第一张用了底色 + 强调色标题并 `record`，第二张标题不用强调色，第三张复用记录里的底色，三张 `check --series` 都通过，渲染后都用 Read 看过
- [x] 7.2 仓库卫生：生成的 PNG、临时 SVG、`palette.json`（示例目录里的除外）都不在 git 里，`/tmp/ed-explore/` 等临时目录已清理；验证：`git status` 只含源文件改动

## Workflow follow-up

- 用户验收后 push 分支并开 PR；合并后归档这个 change（归档放 main），删除本地与远端特性分支。

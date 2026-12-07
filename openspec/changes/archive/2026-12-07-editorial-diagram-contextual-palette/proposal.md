# Proposal

## Why

editorial-diagram 的原则 1 是「只有一个强调色」：没有主角的中立图（泳道总览、分层全景）按现行规则一个橙色都不放，画面只剩白底、米色面板、黑框白卡三种表面，用户反馈「配色有点单一」。2026-12-07 用 `rsvg-convert` 把同一张泳道总览和一张分层全景按七种配色方案各渲染一张做对比，用户的选择是：完全中立（现状）不要；「分组底色 + 橙色当路标」首选；中性色阶梯、分组底色、同色系标题、橙色路标、按投放地换强调色都可以接受。用户同时指出配色不该固定，应结合上下文选择。所以要改的不是换一套固定配色，而是：候选色池固定、由人定好色值；用哪些手段、给哪个分组配哪个色，由模型按上下文从色池里挑；一组图前后一致。

## What Changes

- 原则 1 改写：一张图仍只有一个**强调色**；分组靠低饱和底色或中性色阶区分，不再要求全图只有黑白灰米。没有主角的图不再允许"完全不着色"。
- 固定的候选色池，写进 `assets/template.svg` 的样式表（仍是唯一定义颜色的地方），色值取自对比页实测渲染：
  - 分组底色 3 个：鼠尾草 `#e6ebdf`、雾蓝 `#e3e9ef`、陶土粉 `#f1e5e1`（卡片描边与同色系深色标题各一组）；
  - 中性色阶 4 档：`#f6f4ef` / `#f1efe8` / `#ebe8de` / `#e5e1d4`；
  - 强调色 3 个：橙 `#d55e00`（默认）、石板蓝 `#2f5d8a`、橄榄 `#6b7a2e`，每个都带一整套派生色（光晕、激活底色、面积填充、人形高亮）。
- 按上下文选手段（模型判断，规则写进 SKILL.md）：
  - 有焦点 → 橙色给焦点节点（现状）；没有焦点 → 橙色给分组 / 层的标题，当作路标；
  - 并列且平等的分组（≥ 2 个，最多 3 个上色）→ 分组底色；有先后或高低的分组 → 色阶；
  - 有焦点又有分组底色时，标题用同色系深色或墨色，不用橙色；
  - 投放地有自己的主色 → 整组图换强调色的色相；要打印、放进 PDF、灰度阅读 → 分组退回色阶，不靠色相区分；
  - 色阶与分组底色不在同一组面板上叠用。
- 新增 `scripts/palette.py`（纯标准库，兼容 Python 3.9，每个子命令输出一个 JSON）：
  - `accent`：把一张图的强调色整套换成色池里的另一个；
  - `check`：校验配色规则（元素上不写颜色、只用色池里的 class、底色不超过 3 个、色阶与底色不叠用、有焦点时标题不用橙色、标题橙色与同色系标题不同时出现），以及与这组图的配色记录是否一致；
  - `record`：把一张图实际用的强调色和"分组 → 底色"写进同目录的 `palette.json`，下一张图先读它。
- 分组上色时，上色的面板或卡片带 `data-group="<分组名>"`，供 `check` / `record` 识别同一分组。
- `animate.py` 补齐缺失 class 时跟随这张图自己的强调色，不再一律补橙色。
- `references/components.md` 的泳道与分层全景补上分组底色、色阶、标题上色的写法；SKILL.md 的色板表与流程同步。
- 校准不变：`examples/timers.svg`（有焦点、无并列分组）按新规则不需要任何改动，改完样式表后它的渲染必须与改动前逐像素相同。

## Capabilities

### New Capabilities
- `editorial-diagram-palette`: 配色怎么定——固定的候选色池、按上下文挑选手段的规则、强调色整套替换、配色校验、一组图的配色记录。

### Modified Capabilities
- `editorial-diagram-authoring`: 「The accent marks what the figure is about」——没有主角的图不再允许完全不着色，橙色改给分组 / 层的标题。
- `editorial-diagram-animation`: 「Animation adds no colours」——补齐缺失 class 时使用这张图自己的强调色，而不是模板的橙色。

## Impact

- `editorial-diagram/assets/template.svg`：样式表新增底色、色阶、标题上色的 class；默认强调色不变，现有 class 的值不变。
- `editorial-diagram/scripts/palette.py`：新增。
- `editorial-diagram/scripts/animate.py`：`_inject_classes` 按图的强调色补 class。
- `editorial-diagram/SKILL.md`、`references/components.md`：原则 1、色板、流程、泳道与分层全景写法。
- `editorial-diagram/examples/`：新增一张无焦点的示例（分组底色 + 橙色标题），现有示例不改。
- 仓库根 `CLAUDE.md` 与 `README.md` 里 editorial-diagram 的描述（"单一橙色强调"）同步改写。
- 无新依赖。已经画好的图不受影响（不改现有 class 的值）。

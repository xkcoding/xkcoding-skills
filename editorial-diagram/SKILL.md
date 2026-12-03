---
name: editorial-diagram
description: >-
  Draws technical diagrams (architecture, flow, data-structure, timeline, system overview) as SVG + @2x PNG in a warm editorial style: white canvas, warm beige panels, one orange accent, sans-serif labels, rounded cards, concrete example rows instead of abstract boxes — the look of Anthropic's engineering-article figures such as "Building always-on agents" (2026-11).
  Use when the user wants a diagram or 配图 in this style: says 暖调 / 编辑风 / always-on 那种图 / Anthropic 那种配图 / editorial diagram / 和之前那组图一个风格, or asks to redraw an existing figure to match it. For dark-theme or multi-colour category diagrams use baoyu-diagram instead; for painted or AI-generated illustrations use an image-generation skill.
metadata:
  author: xkcoding
  version: "1.0.0"
---

# editorial-diagram — 暖调编辑风示意图

产物是一个 SVG 加一张 @2x PNG。风格取自 Anthropic《Building always-on agents》（2026-11）里的 8 张配图。`examples/timers.svg` 是照着其中一张复刻的，可以用来对照原图；`examples/osmosis-sync.svg` 是同一风格的中文图。

## 这个风格靠什么成立

这六条决定了图像不像，改图时先对照它们。

1. **只有一个强调色。** 橙色 `#d55e00` 只用在三处：这张图讲的那个东西、正在讲的那条流程、需要读者注意的状态。其余全部是中性的黑灰。一张图里通常只有 1 个橙色节点，最多 2 个。想再加一种颜色来区分类别时，改用面板、虚线或灰度来区分。原图里没有第二种颜色。
2. **层级靠表面区分，不靠颜色。**
   - 白底黑框：参与者或组件（Run、Worker）
   - 白底橙框、橙色名字：焦点组件
   - 浅橙底橙框，外面套一圈淡橙色光晕：动画里"当前这一步"的组件
   - 米色面板、无边框：存储、容器、上下文。标题和类型名写在同一行，标题橙色粗体，类型名灰色，比如「Event inbox  Database table」
   - 面板里的白色行卡、浅灰描边：一条条记录
   - 浅灰框、灰字：没走到的分支，或不选的选项
   - 虚线：可选、异步、延后、被丢弃的东西。灰色虚线表示被丢弃，橙色虚线表示等待用户确认或唤醒
3. **用真实样例，不画空框。** 存储里放 2–4 行具体数据，比如时间、内容、状态。状态列右对齐：进行中的用橙色粗体，已完成的用灰色。「去重」「批处理」这类机制，读者看例子就能懂，不用再写说明。
4. **每个节点写两行。** 第一行是名字，粗体，英文不超过 3 个词、中文不超过 6 个字；第二行是角色，灰色常规体，说明它是什么，比如「Background service」「数据库表」。英文只首词大写，不全大写，结尾不加句号。
5. **连线讲故事。** 步骤标签写成「编号 + 动词短语」，比如「1. Write the event」，粗体，颜色跟线一致。标签放在线旁边，太长就折成两行，不要缩小字号。主线用橙色，交接和返回用黑色。线走直角折线，拐角做 10px 圆角。
6. **克制。** 图上不写标题，标题交给正文的图注；不加网格、阴影、渐变。只有在「需要自己搭 / 平台内置」这类二分时才画一行图例。图标只用两种：橙色线性小图标（时钟之类），以及实心黑色人形，表示用户。

## 目录里有什么

| 文件 | 何时加载 |
|---|---|
| `assets/template.svg` | 每张图都从这里起手，`<style>` 和 `<defs>` 原样保留 |
| [references/components.md](references/components.md) | 写某个组件（表格面板、票据卡片、泳道、连线、图表、图例）前查它的尺寸和写法 |
| `examples/timers.svg` | 对照原图校准：改样式表之前，先确认改完后这张图还和原图一致 |
| `examples/osmosis-sync.svg`、`examples/overview.svg` | 中文图起手：流程加表格面板；泳道系统总览 |

## 色板

样式表 `assets/template.svg` 是唯一定义颜色的地方，数值是从原图像素取的。

| 用途 | 色值 |
|---|---|
| 画布 | `#ffffff` |
| 面板（米色） | `#f1efe8` |
| 强调色（橙） | `#d55e00` |
| 墨色：黑框、正文、黑色箭头 | `#1f1f1e` |
| 行卡描边、弱化框 | `#dddbd2` |
| 弱化行底色 | `#faf9f5` |
| 行内分隔线 | `#e9e7df` |
| 次要文字：角色、类型名 | `#666664` |
| 表头 | `#55554f` |
| 淡化文字、灰色虚线 | `#9c9a92` |
| 光晕（橙色淡化） | `#f3cfb3` |
| 激活节点底色、面积图填充 | `#fdf1e8` / `#fcefe5` |

## 字号与尺寸

坐标统一按 1x 写，PNG 按 2x 导出。

- 节点名字 13px/700，角色 11px；面板标题 13px/700 橙色，类型名 11px 灰色
- 表头 11px/700，单元格 11px；步骤标签 10.5px/700；注释 10px；面板里的大数字（如时间）16px/700 橙色
- 普通节点约 110–180 × 58，圆角 10；面板圆角 12；行卡高 34–40，圆角 7
- 节点描边 2，行卡 1.5，橙色主线 2.5，黑色线 2
- 节点之间留 40–60px，用来放步骤标签；画布四周留白至少 24px
- 估算宽度时，中文 11px 每字约 11px，英文每字符约 6px，另外两边各留 16px 内边距

## 字体（第一次画图前检查一次）

原图的英文字体是 Inter。没装的话也能画，只是会退到 Helvetica Neue，字形窄一些、圆一些。装不装由用户决定，**不要自己动手装**。

```bash
if { command -v fc-list >/dev/null && fc-list : family | grep -qi '^Inter'; } \
   || ls "$HOME/Library/Fonts" /Library/Fonts 2>/dev/null | grep -qi '^Inter'; then echo installed
elif [ -f "$HOME/.config/editorial-diagram/skip-inter" ]; then echo skipped
else echo missing; fi
```

- 输出 `installed` 或 `skipped`：直接开始画，不提字体的事。
- 输出 `missing`：用 AskUserQuestion 问一次，附一句「影响：英文会用 Helvetica Neue，和原图字形略有差别；中文不受影响」。给三个选项：
  1. **用 Homebrew 装**：`brew install --cask font-inter`（macOS，Inter 4.x，SIL OFL 开源授权，装到 `~/Library/Fonts`）。用户选了才执行。
  2. **自己装**：给出官网 https://rsms.me/inter/ ，用户装好后告诉你，你再检查一遍。Linux 用发行版的包管理器装 Inter，或者从官网下载。
  3. **不装，用 Helvetica Neue**：执行 `mkdir -p ~/.config/editorial-diagram && touch ~/.config/editorial-diagram/skip-inter`，以后就不再问了。告诉用户：想重新被问到，删掉这个文件就行。
- 装完后：有 `fc-cache` 就先跑 `fc-cache -f`，再跑一遍上面的检查。还是 `missing`，说明渲染器看不到这个字体：如实告诉用户，用回退字体继续画，不要反复重装。

## 流程

1. **先想清楚这张图只讲哪一件事：** 焦点是谁，主线是哪几步。焦点不止一个就拆成几张图。原文 8 张图，每张只讲一个组件。
2. 复制 `assets/template.svg`，`<style>` 和 `<defs>` 原样保留，清掉演示内容。组件的写法查 [references/components.md](references/components.md)。版式相近的可以从 `examples/` 里拿一张起手。
3. 上色只用样式表里的 class，不要在元素上直接写 `fill` / `stroke` 颜色。唯一的例外是图标上的小实心三角。想用一种新颜色时，先回去看原则 1。
4. 按下面的方法渲染 PNG，然后**用 Read 打开 PNG 看一遍**：文字有没有出框或压到线，标签和箭头有没有打架，橙色是不是只落在焦点上。有问题就改 SVG 重新渲染，直到干净为止。不看图就交付，十有八九会有文字压线。
5. 交付 `<name>.svg` 和 `<name>@2x.png`，默认保存在输入文件同目录下的 `diagram/`。要放进 Obsidian 笔记、走 CDN 的话，交给 md-image-rehost，带 `--lossless`。

## 渲染

首选 baoyu-diagram 的 `main.ts`。这里的 SVG 不含 `var()`，它会原样转换。要找带 `sharp` 依赖的那份安装：

```bash
main=$(for f in $(find "$HOME/.claude/plugins" -path '*baoyu-diagram/scripts/main.ts' 2>/dev/null); do d=$(dirname "$f"); [ -d "$d/node_modules/sharp" ] && { echo "$f"; break; }; done)
bun "$main" <name>.svg -o <name>@2x.png
```

找不到的话退而用 `rsvg-convert -z 2 <name>.svg -o <name>@2x.png`。两者底层都是 librsvg：没装 Inter 时英文落到 Helvetica Neue（见上面「字体」一节），中文落到冬青黑体或苹方。

## 技术事实

- librsvg 支持 `<style>` 里的 class 选择器，也支持 `<tspan>` 上的 class；不支持 CSS `var()`。所以颜色直接写在样式表里，不用变量。（librsvg 2.5x，2026-12 实测）
- 箭头 marker 用 `markerUnits="userSpaceOnUse"`，这样箭头大小不随线宽变化。线的终点停在目标边框外 6–8px，箭头尖正好贴到边框。
- 文本居中用 `text-anchor="middle"`；同一行里「标题 + 类型名」用两个 `<tspan>`，类型名带 `dx="10"`。

# Tasks

## 1. 模板与依赖检查

- [x] 1.1 `assets/template.svg` 加 `.dot { fill: #d55e00; }`，`references/components.md` 的"当前点"改用 `dot` class；验证：模板渲染结果与改动前逐像素相同（没有元素使用 dot），components.md 不再出现"橙色实心圆"却无 class 的写法
- [x] 1.2 `scripts/preflight.sh` 增加第三行 `ffmpeg=ok <版本> | ffmpeg=missing`；验证：正常 PATH 下三行都对，去掉 ffmpeg 的 PATH 下只有 ffmpeg 行变成 missing、另两行不变，`shellcheck` 通过
- [x] 1.3 SKILL.md「第一次画图前」写明 `ffmpeg=missing` 只影响动图、要问不装、给出 `brew install ffmpeg` / `sudo apt install ffmpeg`；验证：skill-craft `check.py` 无 flags

## 2. 解析与校验（`animate.py check`）

- [x] 2.1 建 `scripts/animate.py` 骨架：子命令 `check` / `preview` / `render`，每个子命令输出一个 JSON，参数错误也以 JSON 报告并以 1 退出；验证：Python 3.9.6（`/Library/Developer/CommandLineTools/usr/bin/python3`）与 3.14 下 `--help` 和缺参数都按预期
- [x] 2.2 SVG 载入：注册默认命名空间、按 id 建索引、从样式表读 class 的字号；帧样式表缺动画 class 时从 skill 自带模板补；验证：对 `assets/template.svg` 与三张示例，不加任何动作序列化出的帧与原 SVG 渲染逐像素相同
- [x] 2.3 路径追踪：M/L/H/V/Q/C/Z 含相对写法、1px 采样、按弧长定位，A/S/T 报错并指出路径与命令；验证：`M196,89 H268` 长度 72，overview 回流线长度与手算一致（误差 < 1px），含 `A` 的路径被拒绝且消息含路径 id
- [x] 2.4 时间线校验：拍必须有 note、动作名在语汇内、目标 id 存在、`flip`/`count` 的目标是单行 text、`tween` 属性是数值、动作时间不超出本拍、fps 只收 20/25；所有问题一次报全；验证：一份故意写错 6 处的时间线，`check` 一次报出 6 条且不产生任何文件
- [x] 2.5 新建 `references/animation.md`，写时间线的顶层字段（fps、initial、steps、ambient、beats、hold、reset）与校验规则；验证：把文档里的完整示例存成文件跑 `check`，0 个错误

## 3. 状态模型与动作

- [x] 3.1 状态引擎：`initial` 覆盖、拍首尾相接、瞬时 / 持久两类、缓动插值、`hold` 与 `reset`；无缝循环断言比较 t=0 与 t=T 的序列化帧；验证：两个示例的 `check` 报告 `loop_ok: true`；人为让 reset 为 0 时断言失败并指出第一个不同的元素
- [x] 3.2 透明度与位移一律走外套 `<g>`；验证：对 `class="halo"` 元素做淡入，`preview --at` 取窗口中点那帧，像素值介于淡入前后两帧之间
- [x] 3.3 瞬时动作 `focus`、`flow`（已是虚线的沿用自身虚线，实线用 7 5）、`packet`（药丸 / 圆点，前 10% 淡入、后 15% 淡出）、`scan`、`wait`，以及 `step` 让非当前步骤的标签变淡；验证：对每个动作用 `preview --at` 取窗口内和窗口后各一帧，用 Read 看到效果出现且窗口后消失
- [x] 3.4 持久动作 `draw`、`appear`（fade / above / below / left / right）、`vanish`、`flip`（交叉淡化）、`count`（`format` 含 `{n}`）、`tween`、`move`；验证：每个动作取窗口前、中、后三帧，窗口后保持终值直到 reset，reset 后回到初值
- [x] 3.5 在 `references/animation.md` 写每个动作的参数、含义、瞬时或持久；验证：文档里每个动作的示例片段都能通过 `check`

## 4. 重叠检测

- [x] 4.1 文字框估算（中文 1.0em、大写 0.70em、其余 0.56em、粗体 ×1.04，按 text-anchor 定位）；验证：对 2026-12 的校准字符串（实测宽度见 design.md）估算误差在 ±10% 内
- [x] 4.2 数据包与 `steps` 标签相交时该标签淡到 0.25；与其他文字或节点相交、药丸长于路径时给警告（合并成时间段，带元素 id）；验证：osmosis 时间线里"剪藏"包经过"3. squash-merge"那几帧标签变淡；一份故意把药丸放在短连线上的时间线得到 short-edge 警告
- [x] 4.3 在 `references/animation.md` 写每种警告的含义和常见改法（改圆点、换路线、挪标签）；验证：文档列出的警告类型与脚本实际可能输出的类型一致（grep 脚本中的警告代码）

## 5. 预览与编码

- [x] 5.1 `preview`：每拍 70% 处取一帧，1x 渲染，两列拼成一张 SVG（帧以 base64 PNG 嵌入，下方印"拍号 · 时刻 · note"），再用 `rsvg-convert` 出 PNG；`--at` 另出单帧；验证：PATH 里没有 ffmpeg 时也能出拼图，用 Read 看到每帧下的说明
- [x] 5.2 `render`：线程池并行渲染帧到临时目录，按 design 的参数出 GIF，可选 MP4（宽高取偶数），结束删除临时目录，JSON 报告帧数、时长、尺寸、体积；验证：20fps 的 GIF 每帧时长都是 5/100 秒、25fps 都是 4/100 秒且无限循环，`ffprobe` 读到 MP4 的尺寸与时长，临时目录不残留；没有 ffmpeg 时 JSON 报错并点名 ffmpeg
- [x] 5.3 确定性：同一输入渲染两次；验证：两次 GIF 的 sha256 相同
- [x] 5.4 在 `references/animation.md` 写三个子命令、选项（`--zoom`、`--colors`、`--mp4`、`--at`）和输出 JSON 字段；验证：文档里的命令照抄能跑通

## 6. 示例

- [x] 6.1 `examples/osmosis-sync.svg`、`examples/overview.svg` 补元素 id（节点组、连线、行、状态文字、步骤标签）；验证：两张图的静态渲染与 main 上的版本逐像素相同
- [x] 6.2 写 `examples/osmosis-sync.anim.json`（PR 入队、扫读、逐条合并、剪藏计数、等待确认、交付）；验证：`check` 0 错误，剩余警告逐条说明为何保留；用 Read 看关键帧拼图，每帧画面与 note 一致；出 GIF 并报告体积
- [x] 6.3 写 `examples/overview.anim.json`，照原文"五个组件怎么配合"那张动图编排；验证：下载原文 GIF 到临时目录（不入库），对齐时刻抽帧并排比较，节奏与动作一致；报告时长与体积

## 7. 文档

- [x] 7.1 SKILL.md 流程开头加「先定形态」：未说明形态时按上下文推荐并用一次 AskUserQuestion 让用户选（单张图两选项、推荐在前并写理由；多张图一个多选问题逐张列推荐；`ffmpeg=missing` 时动图选项注明要先装；已说明形态时不问），推荐依据写成事实（原文 8 张图的分界、体积约 7 倍、PDF / 打印只显示第一帧）；description 补"动图 / 动态流程图 / animated diagram"触发词；加「适合 / 不适合 / 去处」对照（以 `/tmp/ed-scenarios/` 实测的 7 张业务场景图为依据：订单超时、支付幂等、RAG、流量曲线适合；电商分层架构全景（分层 + 按域分组 + 不画调用线）适合；外卖概览约 10 节点、9 条线在上限附近；全量服务调用拓扑、多可用区部署这类靠颜色或图标分区的图超出）；`references/components.md` 补两条实测事实：泳道里的存储用白底浅描边行卡（米色面板会和泳道融为一体）、图表里主线最后画（重合段不被盖住）；验证：skill-craft `check.py` 无 flags，description 含新触发词，这一步的写法是事实加选项而不是判定规则
- [x] 7.2 SKILL.md 新增「动图」一节：先静后动的顺序、动作与含义对照表、原文节奏的实测数据（标 2026-12）、交付（GIF 默认、MP4 可选、发布走 md-image-rehost `--keep-gif`）；目录表加 `scripts/animate.py` 与 `references/animation.md` 的加载时机；字宽估算补"大写约 0.7em"；验证：skill-craft `check.py` 无 flags，SKILL.md 里提到的命令与文件都存在
- [x] 7.3 peer 的 SKILL.md 配图路由表：精确示意图在编辑风合适时用 editorial-diagram，否则仍用 open-artifact；验证：与 `specs/peer-chat/spec.md` 的 MODIFIED 要求逐句对得上，peer 的 skill-craft `check.py` 无 flags
- [x] 7.4 仓库 `CLAUDE.md`、`README.md`（目录树与说明）、`CHANGELOG.md`（并入 Unreleased 已有的 `### Added`，不新建同名小节）；验证：`grep` 确认三处提到 animate.py，CHANGELOG 的 Unreleased 下每种小节只出现一次

## 8. 集成验证

- [x] 8.1 用 Python 3.9.6 对两个示例跑完 `check`、`preview`、`render`；验证：全部成功，输出与 3.14 下一致
- [x] 8.2 在当前会话里按 SKILL.md 从头走两遍（不另起 `claude -p` 会话）：一篇讲流程的笔记、一篇讲单个组件结构的笔记，都不说明形态；验证：两次都只问一次形态，前者推荐动图、后者推荐静态图，理由都落在笔记内容上；选动图的那次交付 SVG、@2x PNG、`.anim.json`、GIF，过程中看过关键帧拼图
- [x] 8.3 仓库卫生：生成的 GIF / MP4 / 拼图 / 帧都不在 git 里，临时目录已清理；验证：`git status` 只含源文件改动

## 9. 用户反馈后的追加（2026-12）

- [x] 9.1 模板加 `.glyph-active`（`#b85205`，从原文动图第 70 帧取色），`focus` 支持人形组：人形换色、名字变橙、不加光晕；两张示例和 agentic-rag 的 D、I 给用户人形包 `<g id>`；验证：静态渲染逐像素不变，`preview --at` 的单帧里人形变深橙
- [x] 9.2 圆点数据包照原文改成「光晕 + 白边 + 实心点」；验证：关键帧里可见白边
- [x] 9.3 时间线加 `pace`（所有时长统一乘以它，只表达整体偏好）；验证：overview 设 1.5 时从 6.0 秒变 9.0 秒且 `loop_ok`
- [x] 9.5 时间模型：`check` 报 `too_fast` / `beat_too_short` / `too_many_moving` / `hold_too_short`；依据注意力转移、旁中央视野、阅读速度、多目标追踪的文献值（2026-12 查证，取保守值）；验证：按原文节奏写的 overview / osmosis 报出太快的动作与太短的拍
- [x] 9.6 `retime`：模拟观众按先后一件件看（同时同处算一件、近处不移视线、数据包看清方向即可、只有一闪而过的字计阅读），只推后来不及看的变化，强调类动作跟着延长、数据包与状态变化只补到最低时长，拍尾留看清的时间，迭代到复查无节奏警告；验证：五份时间线一轮收敛、复查 0 警告；overview 6.0→17.0 秒、osmosis 9.3→19.8 秒、D 10.1→39.1 秒，各拍长短随事件多少变化
- [x] 9.7 两张示例与 agentic-rag 三张动图改用 `retime` 分配的时长（不再用固定的 `pace: 1.5`），重新出拼图与 GIF；验证：五份 `check` 都 `loop_ok`、0 警告，关键帧与 note 一致
- [x] 9.4 文档：animation.md（「时长怎么定」一节写依据与规则、`retime` 命令、新的警告代码、`pace` 的定位、人形 focus、圆点样式、体积参考）、SKILL.md（色板加 `#b85205`、节奏改为按注意力分配并指向 animation.md）、components.md（人形高亮）；验证：skill-craft `check.py` 无 flags，文档不再出现「统一 pace 1.5」

## 10. 焦点、组件与折线

- [x] 10.1 `scripts/route.py`：途经点 → 带 10px 圆角的直角折线 d 与长度（JSON 输出）；去掉重复点与共线点；线段短于两倍圆角时圆角缩到线段一半；斜线拒绝并点名两个点；可选 `--class` 直接输出 `<path>`；验证：overview 回流线的途经点生成的路径与示例里手写的长度一致（误差 < 1px）且渲染后逐像素相同，斜线与短线段两种情况按 spec 处理，Python 3.9 与 3.14 一致
- [x] 10.2 SKILL.md：风格规则第一条补「焦点按上下文选、中立总览可以没有橙色节点」；「动图」一节补「静态焦点选最能代表全图的，动画开始时用 initial 撤掉」；目录表加 `scripts/route.py`；流程第 2 步写明折线用 route.py；验证：skill-craft `check.py` 无 flags
- [x] 10.3 `references/components.md` 补四节：时序图、分层架构全景、扇出与汇总、图表细节（轴名与刻度位置、阈值虚线右端标注、峰值点引线标注、被截掉部分的填充与标签），坐标与类名取自 `/tmp/arag-diagrams` 与 `/tmp/ed-scenarios` 的实测图；连线一节改为用 route.py；验证：把每节的示例片段拼进模板渲染，用 Read 看到与实测图一致，没有压线和出框
- [x] 10.4 仓库 `CLAUDE.md`、`README.md`、`CHANGELOG.md` 补 route.py 与组件扩展；验证：grep 三处提到 route.py，CHANGELOG 的 Unreleased 下每种小节仍只出现一次

## Workflow follow-up

- 提交并开 PR；合并需用户同意。
- change 只在本分支上，合并前在本分支归档（`/opsx:archive`）。
- 合并后更新已安装的插件，并确认 `~/.claude/skills` 下没有同名副本盖住插件版。

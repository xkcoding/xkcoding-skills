# 各工具的实测行为

都是在某天某个版本上看到的，当提示，不当保证；不符就以眼前看到的为准，然后更新这里。环境是 macOS。

## 写保护

- (2026-11-30, acpx 0.23.0 + agy 1.5.20 + omp 18.16.0) `sandbox-exec` 包住 `agy acp` / `omp acp`，profile 为 `(allow default)(deny file-write* (subpath "<仓库真实路径>"))`，许可全放行：读文件、`git log` 正常；shell 写、编辑工具写、`git commit` 都被拒，磁盘上没有文件。
- (2026-11-29, acpx 0.23.0 + omp 18.16.0) acpx 默认声明 fs 与 terminal 能力，omp 会把写文件和 bash 交给 acpx 进程代做，那个进程在沙箱外：不带 `--no-fs --no-terminal` 时 omp 写仓库成功。
- (2026-11-28, agy 1.5.18) agy 自带的 `--sandbox` 拦得住写 cwd，但 `run_command` 可带 `BypassSandbox: true` 重试；许可请求的 kind 仍是 `execute`，acpx 的策略认不出来。策略放行时它真的写进了仓库。
- (2026-11-28, codex-acp 1.13.1) 经 acpx 调 codex 时，mode `agent` 与 `read-only` 都能不经许可写 cwd，`--deny-all` 管不住。所以 codex 不走 acpx。
- (2026-11-30, codex-plugin-cc 1.0.4, codex-cli 0.172.0) companion 的 `task` 不带 `--write` 时是只读沙箱：读正常，写 cwd、写 `/tmp`、`git commit` 都被拒，本轮不中断。

## 会话与输出

- (2026-11-28, acpx 0.23.0) 用 `--agent` 时续聊要写 `prompt -s <name>`；`acpx --agent X -s` 报 unknown option。会话按 (agent 命令, cwd, 名字) 定位，所以 profile 路径必须稳定。
- (2026-11-28, acpx 0.23.0) 内置的 `antigravity` 指向另行分发的 `agy_acp_server.par`，`pi` 指向 pi-acp，都不是本机的 `agy` / `omp`。
- (2026-11-30, agy 1.5.20 + omp 18.16.0) 沙箱姿态下的命名会话能续聊。
- (2026-11-30, codex-plugin-cc 1.0.4) `task --resume-last` 取该工作区最近的 task；有 `CODEX_COMPANION_SESSION_ID` 时（Claude 会话里会有）只看本会话的；该工作区有 task 在跑时报错。没有按 id 续聊。
- (2026-11-28, agy 1.5.18) 工具请求被拒后，agy 整轮不再输出文本；它查目录结构靠 `run_command`，所以 `--deny-all` 会让它白跑。
- (2026-11-30) 同一份"读两个文件并评审"的 brief：codex 约 1 分钟，agy 约 4 分钟，omp（glm-5.3）约 7 分钟；限定"只读这两个文件、不跑别的检查"的一轮是 26 秒、169 秒、166 秒。

## 出图

- (2026-11-30, codex-cli 0.172.0) image_gen 在只读沙箱里照样工作，约 1 分钟，图在 `~/.codex/generated_images/<threadId>/`；续聊能在原图上改，其余保持不变。
- (2026-11-30, agy 1.5.20) 经 `image-generator` 子 agent 出图，约 1–2 分钟，图在 `~/.gemini/antigravity-cli/brain/<ACP sessionId>/`，`.system_generated/` 里还有一份副本。
- (2026-11-28, agy 1.5.18) 出了 3 张后遇到 `RESOURCE_EXHAUSTED (429)`，提示 3 小时多以后恢复；额度上限未知。
- (2026-11-30, codex-cli 0.172.0) brief 让它先读 baoyu-design 的配图指引时，它在只读沙箱里读到了 `~/.codex/skills/baoyu-design/built-in-skills/generate-images.md` 再出图，总共约 1 分钟。codex 侧没装 open-artifact。
- (2026-11-30) 中文标题与副标题，codex 与 agy 各出的封面都逐字正确。
- (2026-11-28, baoyu-design 2026-08-25 版) 架构图走 HTML 加 headless Chrome 截图；codex 在 workspace-write 沙箱里起不了 Chrome。Claude 自己画的与三家观感相当。
- (2026-11-30, open-artifact 0.19.0, Claude Code) 装完要开新会话才有它的 MCP 工具；当前会话可用 `node <插件目录>/skills/open-artifact/scripts/open-artifact.mjs artifact '<json>'`，效果相同，daemon 监听 `127.0.0.1:4800`。
- (2026-11-30, open-artifact 0.19.0) `design` 类型的动作只有 check / upload / context / asking / snapshot；snapshot 默认 1440×900 且带编辑器边框。1280×720 的静态画板用 headless Chrome 以 2 倍缩放直接截 `.dc.html`，得到干净的 2560×1440。
- (2026-11-30, open-artifact 0.19.0) 不给 `folder` 时按它自己的规则放，通常是工作目录的 `artifacts/`（README 说 git 仓库里会自带 `.gitignore`，未验证）。
- (2026-11-28, open-artifact 0.18.0) baoyu-design 改名为 `JimLiu/open-artifact`，从 skill 变成带 MCP 与 daemon 的插件，各 agent 安装方式不同，见其 README。

## 没验证的

- agy 设置里 `enableTerminalSandbox` 打开时，与外层 `sandbox-exec` 嵌套会怎样。若 agy 的命令全部失败，先看这个。
- omp 的 `xd://report_issue`：2026-11-28 见它在写失败后上报过一条。源码注释说 `dev.autoqaConsent` 未同意前不写入也不上传，没有抓包确认；不想要就 `omp config set dev.autoqaConsent denied`。
- Linux 没有 `sandbox-exec`，agy 与 omp 会被脚本拒绝启动。

# R-040 开工前真机预检（D12）

- 日期：2026-11-28
- 本人同意：D12“装到本机测完就删”

| 项 | 做法 | 结果 |
|---|---|---|
| Claude Code 会不会把子文件夹里的 `SKILL.md` 当成单独的 skill | 在 `%USERPROFILE%\.claude\skills\zz-tianji-probe\` 放外层 `SKILL.md`（name `zz-tianji-probe`），在 `orig\SKILL.md` 放内层（name `zz-tianji-probe-nested`）。当前会话的技能列表自动刷新后只出现外层；另开一个全新子 Agent 看它的技能列表，也只有外层 | PASS：只认外层，不扫子文件夹。探针已删除 |
| Codex 会不会扫子文件夹里的 `SKILL.md` | 本机没有 `codex` 命令行，没法不开界面驱动 Codex | NOT_TESTED。方案已把原包入口改名 `orig/METHOD.md`、`orig/agents/openai.yaml` 改名 `openai.original.yaml`，就算 Codex 会递归扫，也找不到这两个文件名 |
| Codex 再加 11 个关闭自动调用的 skill 后，列表会不会挤掉别的 skill | 同上，没有 `codex` 命令行 | NOT_TESTED，留到发版前在 Codex 桌面端实测 |

本机 `PATH` 里也没有 `claude` 命令行（桌面端自带），所以 Claude 这一项是用桌面端会话做的。

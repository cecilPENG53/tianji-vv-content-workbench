# 本地版 v0.3.0 发布验证（2026-11-25）

发布包：`release/local-v0.3.0/天机_VV内容工作台_本地知识库版_v0.3.0.zip`，76,962,587 字节，SHA256 `8dab35777b21c5325656caa6b2ef756ba2af7fd8c72f4d1cc01f8458979f1f21`。内容：与原版 v0.3.0 功能对齐（以原版 tag `v0.2.6` 为基线、tag `v0.3.0` 为目标三方合并），数据格式 0.3。知识库快照与 v0.2.10 相同（SHA256 `9c59fc1c…5bb9ee`，114 篇 Markdown，267 段）。

## 已实测

- 自动测试 146 项通过，0 失败、0 跳过（`local-edition/source/validation/automated-tests.json`）。其中 10 个测试文件原样移植自原版 v0.3.0，`test_installer_upgrade.py` 6 项为本地版安装器的升级安全测试（含 Windows PowerShell 5.1 实跑）。
- 开发阶段第一次完整运行有 2 项失败，修复后通过：SAVE05（bundle 只比对前 30 个候选，267 段随包资料把已读方法挤出去）；PowerShell 升级测试（`-Python` 多包一层数组、安装器没启动时报错误码 0）。
- 分发验收 PASS（`distribution-tests.json`）。
- 用发布 zip 解压后的 `install.py --host claude --host codex` 装进一个空的模拟用户目录：两边都装上 0.3.0，新建默认资料工作区，写入 AGENTS.md 和 CLAUDE.md，中文说明给出两个宿主的调用方式。
- zip 内 288 个条目，没有 records、raw、outputs、`__pycache__`、`.env`、安装体检记录；文本文件里没有本机用户名、邮箱或飞书凭证样式的字符串。

## NOT_TESTED

- 真实 Codex / Claude Code 会话里的收藏箱、平台档案、创作流程与候选。
- 学员真实的 v0.2.x 资料工作区升级（只用了合成 0.2.6 夹具）。
- 拖进 AI 窗口安装的完整流程（README 命令没改，安装器改了）。
- 天机工作台网页对本地版的支持。
- 无 Python 机器、PowerShell 7、Mac、SmartScreen、原生插件导入界面。

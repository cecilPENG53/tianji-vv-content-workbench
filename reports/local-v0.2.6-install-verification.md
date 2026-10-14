# 本地版 v0.2.6 安装验证（2026-10-14）

发布包：`release/local-v0.2.6/天机_VV内容工作台_本地知识库版_v0.2.6.zip`，76,632,475 字节，SHA256 `1de69f96fe5b86e3065f0f5b9c52fdf0bf8cfd8ce492aeb47b896ec47d78857e`。

## 已实测

- 自动测试：60 项通过，0 失败、0 跳过（`local-edition/source/validation/automated-tests.json`）。
- 分发验收：PASS（`local-edition/source/validation/distribution-tests.json`），包括确定性构建、搬迁后安装与 doctor、安装后实际读取、替换导出并升级保留记录。
- Windows PowerShell 5.1.26100：候选包（与最终包代码相同，只差下面这条显示修正）按学员方式解压后运行 `Install-Codex.ps1`，用合成用户目录和合成工作区：
  - 自检 9 项全部输出；两宿主都未检测到时 “AI 工具” 标为需处理并给出下载地址，其余通过。
  - Codex（`.agents/skills`）与 Claude Code（`.claude/skills`）两处安装成功并校验。
  - 工作区生成 `AGENTS.md` 和 `CLAUDE.md`。
  - `安装体检结果.txt` 以 UTF-8 写出，可读。
  - 再次运行显示 “已是同一版本，保持不变”。
  - 安装后副本：`tools title` 对 21 字标题返回超限 1 字；`learning list` 正常。
- 测试后修正一处显示：两个宿主的 “下一步” 都编号为 3，改成一个 “3. 输入开场白” 下列两行。修正后重跑了 60 项自动测试和分发验收，PowerShell 实测没有对最终包重跑。
- 发布包隐私扫描：没有本人飞书 ID、姓名、邮箱、个人工作区路径；没有 `__pycache__`、`.env`、体检结果文件。

## NOT_TESTED

- 无 Python 机器上的静默安装（winget / python.org 分支、签名校验、装后继续）。
- 直接双击 `双击安装.bat`（会装进本人真实用户目录，未执行）。
- 真实 Codex、Claude Code 会话中的调用与手册问答。
- Mac 上的 `python3 install.py --host auto`。
- 浏览器下载标记触发的 SmartScreen 提示。

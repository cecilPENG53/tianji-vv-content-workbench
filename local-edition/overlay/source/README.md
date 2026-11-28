# 天机 · VV 内容工作台 本地知识库版 安装包

**学员：** 把这个安装包（zip 或解压后的文件夹）拖进 Codex 或 Claude Code 的对话框，然后说：

> 安装这个 skill，按安装包里 README.md 的「给 AI 的安装步骤」来做。

AI 装不上时，再用备用办法：解压后双击「双击安装.bat」。能做什么、怎么用，见《02_使用手册.md》。

---

## 给 AI 的安装步骤

你是在帮用户安装本地 skill `vv-content-workbench-local`（个人内容工作台，自带知识库，不需要飞书）。用户把这个安装包交给你并要求安装，这就是本次授权的全部范围：只做下面这些步骤，不要改用户电脑上别的东西。

### 1. 一条命令完成解压和安装（Windows，优先用这个）

把 `<用户给的路径>` 换成用户拖进来的 zip 或文件夹的完整路径，在 PowerShell 里运行（只替换这一处，其他原样保留）：

```powershell
$src = '<用户给的路径>'; $d = "$env:USERPROFILE\Downloads\tianji-install"; if ($src -like '*.zip') { Expand-Archive -LiteralPath $src -DestinationPath $d -Force; $src = $d }; $ps1 = Get-ChildItem -LiteralPath $src -Recurse -Filter 'Install-Codex.ps1' | Select-Object -First 1; powershell -NoProfile -ExecutionPolicy Bypass -File $ps1.FullName
```

- 路径用单引号括起来；路径本身含单引号时把它写成两个单引号。
- 这条命令会把 zip 解压到“下载\tianji-install”，自己找到安装器并运行，不需要你去读解压后的中文目录名（某些终端会把中文目录名显示成乱码）。
- 不要只复制 `skills/` 里的某个 skill 文件夹：那样会跳过文件校验，也只装到一边，天机本体和方法 skill 还会对不上。

### 2. 安装器做什么、其他系统怎么装

下文的 `<包目录>` 指同时含有 `install.py`、`Install-Codex.ps1` 和 `skills` 文件夹的那一层。

- **Windows**：上面那条命令最后一步就是 `powershell -NoProfile -ExecutionPolicy Bypass -File "<包目录>\Install-Codex.ps1"`。

  它会：检查安装包、Python 3.10+（没有就自动静默安装，仅当前用户、需联网）、磁盘空间、路径长度、Codex / Claude Code、技能目录写入权限、资料工作区；然后装到检测到的 Codex（`~/.agents/skills`）和/或 Claude Code（`~/.claude/skills`），两个都没检测到就两边都放。重复运行是安全的：同版本保持不变，旧版本自动备份（只留最近 2 份）；资料工作区是旧格式时先备份 records 再升级格式，失败自动还原。安装 Python 可能需要 1—2 分钟，请等命令结束，不要中途重试。

- **macOS / Linux**：先 `unzip "<zip路径>" -d ~/Downloads/tianji-install`，再进入里面的 `<包目录>`。需要 Python 3.10+（`python3 --version`）；没有的话告诉用户先安装 Python，不要自行用 sudo 安装。

  ```bash
  python3 -B -X utf8 "<包目录>/install.py" --host auto --upgrade
  ```

  输出是 JSON：`installed: true` 为成功；`environment.checks` 里 `ok: false` 的项附有 `fix`。

- 用户指定了资料存放位置时，Windows 在命令末尾的 `$ps1.FullName` 后面加 `-Workspace '<目录>'`，其他系统加 `--workspace "<目录>"`。用户没说就用默认的 `文档/VV-Content-Workbench-Local`，不要追问。
- 输出说这台电脑已经装了另一版天机（飞书原版 `vv-content-workbench`），退出码 6、什么都没改：向用户说明两版不能同时装，换成本地版会把原版整组移进备份（个人资料不受影响）。用户同意后，Windows 在命令末尾加 `-SwitchEdition`，其他系统加 `--switch-edition`，重跑同一条命令。用户不同意就停下。

### 3. 如果被拒绝写入

如果命令因为沙箱、权限或“拒绝访问”写不进 `~/.agents/skills` 或 `~/.claude/skills`：

1. 向用户说明：安装需要写入你用户目录下的技能文件夹，当前权限不允许；请批准这条命令以更高权限运行（Codex 里可以批准提权，或临时把权限切到允许写入用户目录的模式）。
2. 用户批准后重跑同一条命令。仍然不行，就请用户打开 `<包目录>`，双击「双击安装.bat」，并把窗口截图发给你。
3. 不要尝试别的绕过方式，也不要手动复制文件代替安装器。

### 4. 向用户汇报（用大白话）

成功时告诉用户：

1. 装到了哪里（Codex / Claude Code）、资料工作区在哪个文件夹。
2. **需要重启**：完全退出并重新打开 Codex；Claude Code 新开一个会话。
3. 打开资料工作区文件夹后，输入开场白：
   - Codex：`$vv-content-workbench-local 先检查本地知识库，再帮我开始创作`
   - Claude Code：`/vv-content-workbench-local 先检查本地知识库，再帮我开始创作`
4. 想了解能做什么，看安装包里的《02_使用手册.md》。

失败时：照实说明哪一项没通过、输出里给的办法是什么；告诉用户安装记录保存在 `<包目录>\安装体检结果.txt`，可以发给提供安装包的人。不要说“已安装”，除非输出明确显示安装完成。

如果输出里“AI 工具”一项显示没检测到 Codex 或 Claude Code，而你正运行在其中之一里，这是因为检测看的是用户目录和命令行，属于正常情况；技能已经放进两边的目录，不影响使用。

---

## 文件说明

| 文件 | 用途 |
|---|---|
| `README.md` | 本文件：拖进 AI 安装的说明 |
| `双击安装.bat` | 备用：不用 AI 时双击安装 |
| `Install-Codex.ps1` / `install.py` | 安装器（环境自检 + 安装到 Codex / Claude Code）；`Install-Claude.ps1` 只装到 Claude Code |
| `00_安装与开始使用.md` | 安装细节与命令行参数 |
| `01_与飞书原版的区别.md` | 本地版和飞书版的区别 |
| `02_使用手册.md` | 能做什么、怎么用、示例 |
| `skills/` | 天机本体（含随包知识库）和 11 个 `tianji-*` 方法 skill |
| `agents/` | Claude Code 的天机 Agent 文件 `tianji.md` |
| `Codex_本地版插件.zip`、`WorkBuddy_本地版技能.zip` | 其他宿主的导入包，一般用不到 |
| `validation/` | 本版测试与验证报告 |

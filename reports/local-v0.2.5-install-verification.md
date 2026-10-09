# 本地版 v0.2.5 双击安装验证报告

日期：2026-10-09　环境：Windows 11、Python 3.12.14（uv 安装）、Windows PowerShell 5.1

产物：`release/local-v0.2.5/天机_VV内容工作台_本地知识库版_v0.2.5.zip`，sha256 `c436580bb5833245170370e2aec7d6780de5738dd639002c86ada7a8c7074aa6`。

## 已执行并通过

- `tests/run_tests.py`：46 项通过，0 失败、0 跳过。
- `verify_distribution.py`：通过（构建可重复、解压后哈希、中文/空格目录安装、doctor、实际读取）。
- 把压缩包解压到临时目录，在“模拟用户目录 + 中文空格工作区”下运行 `Install-Codex.ps1`（不带 `-Python`）：自动跳过应用商店占位符 python，找到 uv 安装的 Python，安装成功并输出下一步提示，退出码 0；技能文件落到 `.agents\skills\vv-content-workbench-local`。
- 同一目录再次运行：同版本保持不变，退出码 0。
- 指定不存在的 Python：给出中文提示，退出码 4。
- 只拷出脚本、没有完整安装包时运行：提示“请先全部解压”，退出码 4。

## NOT_TESTED

- 没有双击 `双击安装.bat` 本身（只验证了它调用的 PowerShell 脚本；bat 内容仅一行调用）。
- 没有在“电脑上完全没有 Python”的机器上实测；该分支只做了代码路径检查（指定无效 Python 的提示），没有真机验证。
- 没有在别人的电脑和 Codex 原生界面里验证技能加载。
- 浏览器下载的压缩包带“来自网络”标记，双击 bat 时可能出现 SmartScreen 提示，未实测。

## v0.2.5 新增：自动安装 Python

已执行：
- 在把 LOCALAPPDATA/APPDATA/USERPROFILE/ProgramFiles 指向空目录、PATH 只留系统目录的子进程里运行脚本，确认找不到 Python 时非交互运行不会擅自安装，只显示手动安装说明，退出码 4。
- 对 `https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe` 发 HEAD 请求，返回 200，大小 26,964,224 字节；本机存在 winget。
- v0.2.5 压缩包解压后在中文/空格路径下安装成功。

NOT_TESTED（没有真的在本机安装 Python，避免改动系统）：
- winget 安装分支、python.org 下载分支、Authenticode 签名校验、安装后自动继续。
- 交互提示（输入 Y）的实际表现。
- 公司/学校电脑可能禁用 winget 或联网，会回到手动说明。

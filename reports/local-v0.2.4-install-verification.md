# 本地版 v0.2.4 双击安装验证报告

日期：2026-10-09　环境：Windows 11、Python 3.12.14（uv 安装）、Windows PowerShell 5.1

产物：`release/local-v0.2.4/天机_VV内容工作台_本地知识库版_v0.2.4.zip`，sha256 `573743f1d4c9fed78d6dd4524c0a495f3831ee497bb4bd2adf1d41d7ec8b7d31`。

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

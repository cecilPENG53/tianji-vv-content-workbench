# VV 内容工作台 v0.4.3 功能与验证报告

本版本是整理版，发出需求池 R-035（本地知识库版改由原版生成，安装器的环境自检收回原版）和 R-036（测试只留一份）。数据格式没有改，仍是 schema 0.3：0.3 的工作区不需要迁移。创作功能和 v0.4.2 相同。

## 变更

- 安装器（`install.py`、`Install-Codex.ps1`）：
  - 本地知识库版的环境自检收回原版：Python 3.10+、安装包完整、磁盘空间（300 MB）、安装路径长度（250 字符）、每个要装的宿主的技能目录能否写入、检测不到 Codex 和 Claude Code 时给下载地址、资料工作区（给了路径时）。不通过就不装，退出码 4；`--check-only`（`-CheckOnly`）只自检。写入检查改为在最近的已存在目录里写探针再删掉，自检不新建任何文件夹（本地版原来的检查会先建目录，原版的测试“什么都没装时不能留下文件夹”抓到了这一点）。
  - PowerShell 入口：包解压检查（压缩包预览里直接运行、包内路径超过 240 字符时停下）、缺 Python 时自动为当前用户装 Python 3.12（winget，不行再 python.org 官方安装程序并核对签名为 Python Software Foundation；`-NoInstallPython` 关闭）、窗口内容另存 `安装体检结果.txt`（`-Json` 时不写）；参数 `-Target` 另有别名 `-Host`、`-Host_`。
  - 一份安装器两版共用：读包根目录 `version.json` 的 `name` 和 `edition`。本地版不写目标时检测到哪个装哪个、没给工作区时用 `文档/VV-Content-Workbench-Local`；原版照旧默认 Codex、只在给了工作区时碰资料。安装结果多了 `edition`、`knowledge`（装后 doctor 的知识部分）和 `environment`。
- 引擎：
  - 新增 `scripts/knowledge_source.py` 和 `assets/edition.json`（原版为 `original`）。retrieval_service 和 workbench 里和知识来源有关的地方都经过它：doctor 的 remote 块、connection 命令、knowledge sync / sync-status、检索结果里的 retrieval_plan，以及本地版才有的随包分段、图片资源、整句命中加分、`knowledge library-status`。原版下这些行为不变。
  - 原版能看到的变化：doctor 多 `edition`；检索候选多 `source_file`；`read_method` 和 doctor 同一个文件只读一次。
- 测试（R-036）：
  - 开发仓库外层 `tests/` 只留入口 `run_tests.py`，设好仓库根目录后调用 `source/tests/run_tests.py`，参数原样转发。
  - `source/tests` 按 `VV_SOURCE` 指向的包取技能名（读它的 `version.json`），`VV_REPO_ROOT` 指向仓库时用 `inputs/` 里的 v0.1.2 基线，这样同一套测试能在派生的本地版上跑；几处断言按版别写（本地版 doctor 的 remote 为 not_required、方法卡里可以有 `LKB-` 分段、包清单从 package-manifest 读）。
- 文档：`00_安装与开始使用.md` 写明环境自检、自动装 Python 和 `安装体检结果.txt`；CHANGELOG。
- 分发清单：新增 `assets/edition.json`、`scripts/knowledge_source.py`；归档 v0.4.2 的测试与发布报告。

## 结果

自动测试 187 组：通过 187，失败 0，跳过 0；测试时间 2026-11-28T07:37:08.932357+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818（本机没有 PowerShell 7）。组数和 v0.4.2 相同，没有新增原版测试；改动由原有的安装器测试（含 PowerShell 实跑）和检索测试覆盖。

开发过程中原版测试有 3 组失败、已修复：PowerShell 输出改版后缺少“安装完成。”（2 组），环境自检建了技能目录、违反“什么都没装时不留下文件夹”（1 组）。`test_r027_methods.py` 里“钩子检索‘反常’时开头十六法第 3 节排在包内方法第一”的断言改为在全部候选里只看包内方法：本地版的随包分段会排在前面，原版结果不变。

本地版测试 174 组：通过 174，失败 0，跳过 0（原版测试 150 组原样在本地版上跑，加本地版自己的 24 组；不在本地版跑的原版测试：test_connection.py、test_distribution.py、test_library_sync.py）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），0 项失败。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区运行，PowerShell 测试用 Windows PowerShell 5.1 实际运行 `Install-Codex.ps1`、`Install-Claude.ps1`。
- 构建：`release/VV内容工作台_安装包_v0.4.3` 是在写这份报告、改最后一处测试之前误打的一次，里面的发布报告还是 v0.4.2 的，`test_r027_methods.py` 也是旧的，不作发布用（release/ 里已有的不覆盖，所以留着）。发布用的是 `release/v0.4.3-final/VV内容工作台_安装包_v0.4.3`。
- 派生的本地版：`local-edition/derive.py` 生成后 `--check` 报告一致；在合成工作区上 doctor 通过（方法 366 条：原版 99 条加随包导出 267 段），`connection check` 返回 not_required，`knowledge sync` 被拒（退出码 4）。

## 未测（NOT_TESTED）

- PowerShell 自动安装 Python 的分支（winget 和 python.org 下载）：本机已有 Python，测试都给了 `-Python`，这条路径本版没有实际跑过；它是从本地版 v0.3.0 原样搬来的。
- 双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7。
- 飞书真实联网读取，本版未重跑。

## 已知限制

- 私密原文拦截只做整段原样匹配（R-039，v0.5）；流程里选的选题和开头还没接进写稿任务的门禁（R-038，v0.5）。
- 原地改旧快照又把大小和修改时间改回原样，只有 `doctor` 能发现（v0.4.2 起）。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.4.2 报告](v0.4.2-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。demo-results.json 和模块操作演示.md 是 v0.2.0 的合成演示，本版未重跑。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

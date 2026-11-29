# VV 内容工作台 v0.6.0 功能与验证报告

本版本发出需求池 R-043：VV 自己的 6 份方法（knowledge 01–06）在天机 Agent 和“天机能做什么”的回答里有了入口，只指路，不拆成单独的 skill。数据格式没有改，仍是 schema 0.3；安装方式和 v0.5.1 一样。版本号由本人定为 0.6.0，原计划在 0.6 做的改数据格式那批顺延到 v0.7.0。

## 变更

- 天机 Agent `agents/tianji.md`：加一张 VV 方法表，写明想做什么用天机本体的哪个任务类型、主要读哪几篇：
  - 小红书笔记、标题、封面：`writing`、`title`、`cover`，读 02、03
  - 抖音口播：`script`，读 04、05
  - 视频脚本、镜头表、分镜、拍摄：`script`、`storyboard`、`shoot`，读 05
  - 朋友圈：`writing`、`rewrite`，读 06
  - 起号计划：`launch`
  - 发布后复盘：`review`

  另外写明 01 定位与受众、03 选题与内容素材是随定位、选题、写稿任务一起给的基础方法。对应关系按 `knowledge/routes.json` 核对过。
- 天机本体 `SKILL.md`：“方法目录”一条补一句：本人问“天机能做什么”时，列完 11 样还要提到这几样。
- 不拆的理由（独立审查结论）：
  - 01–06 切成 63 节，挂在 20 多个任务类型上，是按节查的参考资料，不是能单独做完的一件事。
  - 单独做成 skill，收益和现在“叫天机本体并带上任务类型”差不多。
  - 会和 `tianji-positioning`、`tianji-topic` 重名打架。
  - 还要改打包、安装器、本地版生成和测试。
- 文档：CHANGELOG、`00_安装与开始使用.md`；归档 v0.5.1 的测试与发布报告。
- 引擎代码、安装器、打包清单都没有改（清单只多了两份归档报告）。

## 结果

自动测试 205 组：通过 205，失败 0，跳过 0；测试时间 2026-11-29T11:25:43.484527+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818。开发中的同一套改动先跑过一次，205 组通过（`reports/r043-dev-tests.json`）。

本地版测试 188 组：通过 188，失败 0，跳过 0；分发验收 PASS。网页测试没有重跑：本版没有改引擎命令，网页只调用引擎命令，沿用 v0.5.0 的 127 组通过（`reports/v0.5.0-web-tests.json`）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），0 项失败。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区运行，PowerShell 测试用 Windows PowerShell 5.1 实际运行 `Install-Codex.ps1`、`Install-Claude.ps1`。
- 装到本机和真实工作区 doctor 的结果见 `reports/v0.6.0-install-verification.md`（开发仓库）。

## 未测（NOT_TESTED）

- 新加的 VV 方法表能不能让模型在真实对话里把“写小红书笔记”这类话叫到对的任务类型，没有在真机上试过；这是给模型的说明，自动测试不覆盖语义效果。
- 其余同 v0.5.1：Codex 递归扫描和技能列表上限；`tianji.md` 只在 `--agent` 下生效；真机单独调用方法 skill 时不另写档案文件；用户名带空格时 `${CLAUDE_SKILL_DIR}`；PowerShell 自动安装 Python 的分支；双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7；飞书真实联网读取；agents 文件夹是符号链接（不是目录联接）的情况。

## 已知、未处理

- `knowledge/00_阅读导航.md` 还写着“十一份资料”，并列着 v0.5.0 已删的 07–11；`knowledge/source-ownership.json` 也还登记着 07–11。两处随包分发，内容和实际文件对不上，记在需求池 R-043 下面。
- 01–06 的权属登记仍是“独立权属未核验”。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.5.1 报告](v0.5.1-release-report.md)（内含 v0.5.0 报告）。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

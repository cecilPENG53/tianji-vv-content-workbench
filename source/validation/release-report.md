# VV 内容工作台 v0.7.0 功能与验证报告

本版本发出需求池 R-044：11 个 `tianji-*` 方法 skill 成为 VV 自己的版本，去掉 `orig/`，方法正文和天机接线合成一份 `SKILL.md`。数据格式没有改，仍是 schema 0.3；安装方式和 v0.6.0 一样。版本号由本人定为 0.7.0，原计划在 v0.7.0 做的改数据格式那批顺延到 v0.8.0。

## 变更

- 方法 skill：
  - `orig/` 里的文件上移到 skill 根目录，路径不变，正文里的相对链接照样有效；三处指向原入口 `../METHOD.md` 的链接改指 `../SKILL.md`。
  - 原 `METHOD.md` 正文合进 `SKILL.md`，后面接三节：“天机档案”（找引擎和工作区、有档案模式、无档案模式）、“和天机做法不一样的地方”、“规矩”。
  - 删掉存档脚本拦截桩、`user_meta.json`、`agents/openai.original.yaml`；`tianji-video/scripts/prepare_video.py` 是真工具，保留。描述里不再写“老师原包原样”。
- “和天机做法不一样的地方”：11 个 skill 共 101 条，每条写本方法怎么做（出处文件）、天机怎么做（命令）、这次怎么合。原则是两边都参考、交出最完整的结果，存档只走天机，用到哪一处在交付时告诉本人。命令都对照 `workbench.py` 的参数定义核对过。
- 引擎 `scripts/family.py`：
  - 方法库索引直接读 skill 文件夹，路径从 `family:<名字>/orig/<文件>` 改成 `family:<名字>/<文件>`，入口节是 `SKILL.md`。
  - 每节的版本是“方法版本-文件哈希前 12 位”：改了哪个文件，那个文件各节的旧读取在联合检索里自动作废，不用手动改版本号。
  - 长列表也能切节：原来只在空行处切，一长串条目会整段超过上限；现在条目之间也可以切。
  - M07–M11 的旧 ID 仍转到各自 `SKILL.md` 第一节；`family:` 路径越界防护、示例只当参考、24 字照搬拦截都没变。
- 本体：模块手册（钩子、道具、情境、升华、Vlog、创作流程）、方法目录 `module-catalog.json`、工作区说明模板、`agents/tianji.md` 跟着改；《VVAI创作方法项目规则》开头加一段：在天机里，规则里讲的本地文件不另写，内容照样做全，存档走天机。
- 打包：`release-files.json` 的 `family` 清单按新结构重列，另加两份 v0.6.0 归档报告。
- 开发仓库：退役 `tools/import_originals.py` 和 `docs/内部/原包锁定.json`；`test_family.py` 改成检查合并后的结构（没有 `orig/`、三节齐全、版本对得上、清单和磁盘一致）。

## 结果

自动测试 205 组：通过 205，失败 0，跳过 0；测试时间 2026-12-05T23:21:04.539971+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818。开发中的同一套改动先跑过一次，205 组通过（`reports/dev-tests-r044.json`）。

本地版测试 188 组：通过 188，失败 0，跳过 0；分发验收 PASS。网页测试 127 组通过（`reports/workbench-tests-r044.json`；网页创作页的方法说明改了措辞）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），0 项失败。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区运行，PowerShell 测试用 Windows PowerShell 5.1 实际运行 `Install-Codex.ps1`、`Install-Claude.ps1`。
- 学员安装包（本地版 zip，含里面的两个导入包）逐文件扫过，没有本机路径或用户名。

## 未测（NOT_TESTED）

- 新加的“和天机做法不一样的地方”能不能让模型在真实对话里两边都参考、并在交付时提醒本人，没有在真机上试过；这是给模型的说明，自动测试只检查结构。
- 写差异时发现的几处两边冲突（例如两条主线里设计的第一人称经历、13 项定位报告下游只读到 11 栏、选题“两套各半”引擎没有登记方法套），先按天机写，交本人决定，记在需求池 R-044。
- 其余同 v0.6.0：Codex 递归扫描和技能列表上限；`tianji.md` 只在 `--agent` 下生效；用户名带空格时 `${CLAUDE_SKILL_DIR}`；PowerShell 自动安装 Python 的分支；双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7；飞书真实联网读取；agents 文件夹是符号链接（不是目录联接）的情况。

## 已知、未处理

- `knowledge/00_阅读导航.md` 还写着“十一份资料”，并列着 v0.5.0 已删的 07–11；`knowledge/source-ownership.json` 也还登记着 07–11（同 v0.6.0）。
- 01–06 的权属登记仍是“独立权属未核验”。
- `references/source-map.json` 是方法来源记录，里面还写着已删的 `user_meta.json` 和存档脚本，作为来源追溯保留，没改。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.6.0 报告](v0.6.0-release-report.md)（内含更早的报告链接）。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

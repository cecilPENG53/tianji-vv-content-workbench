# VV 内容工作台 v0.4.0 功能与验证报告

本版本发出需求池 R-027 第一批：道具设计、情境设计、内容升华、Vlog 设计四个新创作模块，开头十六法并进钩子，以及配套的候选多选、两套各半和经历提醒。数据格式没有改，仍是 schema 0.3：0.3 的工作区不需要迁移；0.2 及更早的工作区照 v0.3.0 的规则迁移（见 v0.3.0 报告）。

## 变更

- 方法正文：知识库新增 M07 道具设计、M08 情境设计、M09 内容升华、M10 Vlog设计、M11 开头十六法五份文件，共 36 节，`knowledge/index.json` 从 63 节变成 99 节；原有 M01—M06 的 63 节文件未改。示例全部自拟，来源登记写“VVAI 调整整理”（`knowledge/source-ownership.json`），方法名保留原名。`knowledge/00_阅读导航.md` 加上新文件。
- 新模块：模块手册 `references/modules/prop-design.md`、`situation-design.md`、`content-uplift.md`、`vlog-design.md`；`assets/workflow-registry.json` 登记任务类型 `prop_design`、`situation_design`、`content_uplift`、`vlog_design`；`knowledge/routes.json` 各自路由到 M07—M10。`assets/module-catalog.json` 里这四样本事填上 `uses_modules`，“开头处理”和 Vlog 的说明按现状改写（Vlog 第 4 站先记画幅，故事板以后出）。SKILL.md、`workflows.md`、`storage.md`、`creation-flow.md`、`quality.md` 同步。
- 钩子：`hooks.md` 改写，路由加 M11，`routes.json` 新增可选的 `featured` 列表，钩子路由固定 M11-01、M03-08、M04-04 在同分时排在前面（`retrieval_service.py` 的 search 和 method_cards 都按这个排序）。默认钩子数从 3—5 个改为 4 个（两套各 2 个），本人说的数量优先。
- 两套各半：钩子选项和候选可写 `method_set`（`tianji` 天机开头公式、`sixteen` 开头十六法，登记在注册表钩子模块的 `method_sets`），声明 `split_evenly` 时引擎校验每个都标了套、两套数量相等，不符合就拒收且不写入。单独“开头处理”、IP 第 7 站、获客第 8 环节照旧出十六法 48 个，不声明各半。
- 多选：候选组可声明 `multiple`（可选 `max_select`），`candidates select` 一次选多项，`merge` 合进多项；`schemas.py` 和 `record.schema.json` 新增的字段都是可选的，旧数据照常读取，不改 schema 版本。
- 经历提醒：`quality_service.py` 按注册表的 `experience_check`，四个新模块里没有依据的本人经历列进版本回执的 `experience_reminders`，不拦截；带数字、百分比、效果、客户反馈、资历等关键词的句子按证明性内容处理，照旧拦截。其他模块仍是 `block`。
- 发版文档：`00_安装与开始使用.md` 的“本版新增”改为本版内容，v0.3.0 的新增并进“以前版本加入”；`02_兼容性与来源.md` 补上新方法的来源与授权；`native-host-checklist.md` 加 v0.4 四个模块与两套各半的宿主验收行。
- 归档 v0.3.0 的测试与发布报告（`v0.3.0-automated-tests.json`、`v0.3.0-release-report.md`），release-files.json 同步。本版新增的其他分发文件：上面五份知识库文件、四份模块手册，测试 `test_r027_engine.py`、`test_r027_methods.py`。

## 结果

自动测试 172 组通过，0 失败，0 跳过；测试时间 2026-11-25T23:40:19.862641+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818（本机没有 PowerShell 7）。比 v0.3.0 的 159 组多 13 组：R27E01—07（候选组两套各半的校验、钩子选项声明各半、一次多选与合进多项、任何提交路径都伪造不了多选或超出上限、新模块经历只提醒而证明性内容照旧拦、新字段可选且 0.3 旧数据不用迁移、命令行重复 `--item` 多选）和 R27M01—06（新方法逐节入索引、进白名单、署名 VVAI；改写后保留各方法的定义、数量、交付形态和停点；`context` 和 `bundle` 在预算内带出新方法；原有模块的方法卡不变；`source/` 里不出现原作者名和原技能标识；注册表和方法目录接上四个新模块）。原有 159 组全部保留并通过。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），与 v0.3.0 相同。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区和中文空格假主目录中运行，覆盖上面每项改动的成功路径和拒绝路径（两套数量不等、少标一套、超过可选上限、对单选组多选、证明性内容无依据）。
- 命令行走查（开发仓库 `reports/r027-batch1-walkthrough.md`，不随包分发，每步是真实执行的命令和原样输出）：道具、情境、内容升华（多选）、Vlog（做到分镜和参考音乐）、钩子两套各半，共 57 步，用的是当时仓库里的引擎源码、合成工作区；走查后的全套复核 172 组通过（`reports/dev-tests-r027-batch1-recheck.json`）。走查环境没有联网能力，Vlog 参考音乐按方法写明未核验。
- 本次构建后的安装包：只读核对清单与哈希、私人数据、文件类型和原作者名与原技能标识，再用含中文和空格的假主目录从新包首装、从 v0.3.0 包升级，并用装出来的引擎建合成工作区跑 `doctor` 和 `context --task-type prop_design`。这一步在打包之后做，结果不在本文件里，记在开发仓库的 `reports/v0.4.0-install-verification.md`。

## 未测（NOT_TESTED）

- 真实宿主新会话里调用：Codex 输入 `$vv-content-workbench`、Claude Code 输入 `/vv-content-workbench` 后，宿主是否按手册在合适时机进入四个新模块、是否先取方法卡并实际读 M07—M11、开头是否两套各半并标套、内容升华是否让本人多选、设计的经历是否只提醒。
- 方法生成质量的人工评分（道具、情境、升华、Vlog 分镜、48 个开头）；改写后的方法老师未审。
- “当证据用”的关键词判断在真实稿件里的误拦率和漏拦率。
- Vlog 的联网选材和参考音乐核验（依赖宿主，引擎不联网）。
- 装到真实主目录（`%USERPROFILE%\.agents\skills`、`%USERPROFILE%\.claude\skills`）和实际双击 `双击安装.bat`；真实个人工作区从 0.3.0 升级。
- macOS 和 Linux；PowerShell 7（见上方测试环境，只测了本机已有的 PowerShell）。
- 飞书真实联网读取（成功、取消、失效、部分），本版未重跑。
- 天机工作台网页随本包的点选（网页不在本安装包内；网页对仓库引擎源码的点选另有开发验证 `reports/tianji-create-2026-11-27/验证说明.md`）。
- 条目很多时流程和候选的性能；知识库变成 99 节后检索的耗时没有单独测。
- 本地知识库版（local-edition）未同步本版改动。

## 已知限制

- Vlog 只做到分镜和参考音乐，故事板等做图能力（R-019）。
- “当真实证明用”靠关键词判断，可能误拦，也可能漏拦。
- 改写后的五份方法本人看过、决定先按现状用，老师未审。
- 第二批（选题三池、十九法、个人 IP 七站、营销八环节）、第三批（13 项定位报告、语言风格）和视频分析的方法正文未并入；十九法的“组合多个”可用多选但未接；流程第 5 站选题、第 7 站开头与写稿任务的选题、钩子怎么对应未定，只有 `flow link` 跳转。
- 清除一条很短的确认原话（如“好”“存”）会按文字匹配带走含这几个字的其他记录；原有行为，待单独评估。
- `modules suggest`（按需求推荐）未实现；视频号和 X 没有方法文档；R-021 第 2 至 4 条仍未处理。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.3.0 报告](v0.3.0-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。demo-results.json 和模块操作演示.md 是 v0.2.0 的合成演示，本版未重跑。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

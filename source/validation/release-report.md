# VV 内容工作台 v0.3.0 功能与验证报告

本版本改了数据格式（schema 0.2 → 0.3），处理需求池第 2 批：R-010 第 1 条（升级自动迁移）、R-013（收藏箱）、R-016（平台档案）、R-022（偏好专用命令）、R-024（事后改授权）；按本人要求提前的 R-001（Claude Code 宿主）、R-025 引擎部分（留言箱）、R-027 地基（方法目录、创作流程、候选）和 R-028 的方法目录。0.2 的工作区要迁移，见下文。

## 变更

- 数据格式 0.3：`scripts/schemas.py` 新增集合 consent_events、platform_profiles、saves、flows、candidate_groups。`migrate` 支持 0.2 → 0.3（0.1 → 0.3 一步完成）：dry-run 不写文件；apply 先备份 records 和工作区标记到 `backups/migration-v0.2-rev<旧版号>`，只追加一份新快照、空集合、`inbox`/`marks` 目录和一条 migrate 事件，旧快照不改写；失败自动回滚，目录与迁移前逐字节一致；`--rollback --confirm` 退回迁移前的快照链。数据格式已是 0.3 但缺后加集合的工作区按同一规则补齐。
- R-024：`consent update`（引用本人原话放宽或收回原话、事实的个性化与公开授权，只追加变更）和 `consent show`；所有读授权的地方统一读最新生效的授权；收回原话连带收回由它取得授权的事实，放宽要 `--with-facts` 才连带事实；存储授权不能用它改。
- R-022：`preference add`（一步写好确认事件、原话文件和偏好，可替代旧偏好，返回读回回执）和 `preference list`；缺原话文件时报错写明缺哪个文件、先跑哪条命令；平台和用途按 `/ 、 , ; |` 拆开做模糊匹配。
- R-025 引擎部分：留言箱 `inbox add / list / done`，留言放工作区 `inbox/`，不进 records；`context` 带未处理留言条数和前几条；target 只能是现有任务、版本、流程或候选组。
- R-013：收藏箱 `saves add / list / show`。必须有一句话要点、3 到 5 个标签和本人点头原话；只有链接拒收；host_reported 必须写明实际看到的范围；固定仅个人使用。`knowledge bundle` 最多带 3 条并标来源，沿用 24 字照搬门禁；版本可记 save_refs，用过的提示升格为学习条目（`learning save` from_save）。停用、清除沿用 privacy。
- R-016：平台档案 `platform list / show / init / save`。`init` 只返回 6 个问题和逐项标依据的建议值；`save` 要本人确认原话，再存是新版本，进行中的任务标需要重新核对；平台名归一为小红书、抖音、视频号、X、朋友圈。`context` 带入已确认档案及归在该平台的偏好、收藏、学习条目。方法卡按平台路由：小红书 02，抖音 04、05，视频号借抖音并注明，朋友圈 06，X 注明无方法文档。确认来源标记 `--via chat|workbench`，schemas 拒绝其他值。
- R-001：`install.py --host codex|claude|auto`（默认 codex）；claude 装到 `.claude/skills/vv-content-workbench`，备份在 `.claude/vv-content-workbench-backups`；auto 任一目标失败全部回滚。新增 `Install-Claude.ps1`、`双击安装.bat`，`Install-Codex.ps1 -Target`。`init` 同时写 AGENTS.md 和 CLAUDE.md（新模板 `assets/workspace-CLAUDE.md`）。SKILL.md 和安装说明的调用写法改成宿主中性。没有启用 `disable-model-invocation`，原因见 02_兼容性与来源.md。
- R-010 第 1 条：给了 `--workspace` 且资料需要迁移时，安装器默认预览、把 records 备份到 `<工作区>\backups\pre-upgrade-<日期-时间>`、再迁移；迁移失败由引擎回滚并核对资料与升级前逐字节一致，技能保持原版本；迁移成功但换技能失败时两边一起还原。`--no-migrate` 只预览不安装。不给工作区只装技能，不再新建 `文档\VV-Content-Workbench`。每个宿主的旧版本备份只保留最近 2 份。
- R-027 地基与 R-028 方法目录：`modules list`（`assets/module-catalog.json`，11 样本事的结构信息，署名“VVAI 调整整理”，无方法正文）；创作流程 `flow start / save-station / advance / wait / link / end / list / show`（四种成果块，一口气节奏必须有本人原话，一步步节奏下有没选的候选不能往下走）；候选 `candidates save / show / select / keep / reopen / merge`（选择记成确认原话并标来源，“留下来比”标记在 `marks/`、不改 revision，只能合本人选的那个）。`context` 带出进行中的流程，`privacy purge` 可清流程和候选组。本版新增的分发文件：模块手册 `references/modules/creation-flow.md`、`saves.md`、`platform-profile.md`，`assets/module-catalog.json`、`assets/workspace-CLAUDE.md`，脚本 `candidates_service.py`、`flow_service.py`、`inbox_service.py`、`modules_service.py`、`platform_service.py`、`saves_service.py`，外层 `Install-Claude.ps1`、`双击安装.bat`，以及对应的测试文件和 0.2.6 工作区夹具。
- 发版前补丁：安装器升级提示的中文栏目名补上 flows（创作流程）、candidate_groups（候选），UPG02 加断言：五个新增栏目都显示中文名、不出现英文键名。工作区模板 AGENTS.md、CLAUDE.md 各加一句创作流程，HOST04 同步检查。`00_安装与开始使用.md` 的迁移说明改为五个栏目和两个文件夹，补上 0.1 旧档、回滚的范围和限制，v0.2.2、v0.2.4 两段历史说明整理成“以前版本加入、现在仍然有效”。
- 归档 v0.2.6 的测试与发布报告，release-files.json 同步。

## 结果

自动测试 159 组通过，0 失败，0 跳过；测试时间 2026-11-25T06:26:48.707383+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818（本机没有 PowerShell 7）。比 v0.2.6 的 69 组多 90 组：MIG01—06（迁移与回滚）、CNS01—06（授权变更）、PREF01—06（偏好）、INBOX01—06（留言箱）、SAVE01—10（收藏箱）、PLAT01—09（平台档案）、VIA01—04（确认来源）、HOST01—05 与 CON11（Claude Code 宿主）、UPG01—08（升级自动迁移与备份清理）、MOD01—05（方法目录）、FLOW01—09（创作流程）、CAND01—15（候选）。原有 69 组全部保留并通过。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），与 v0.2.6 相同；A63 的原生子项新增 Claude_Code，标 NOT_TESTED。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区和中文空格假主目录中运行，覆盖上面每条命令的成功路径、拒绝路径（缺原话、缺授权、越界值、重复选择等）和故障注入（迁移写快照前后、改标记后失败回滚；安装器迁移失败、换技能失败时两边还原）。
- 命令行走查（开发仓库 `reports/`，不随包分发，每步是真实执行的命令和原样输出）：`v0.3-part1-walkthrough.md`（迁移、授权变更、偏好、留言箱，42 条命令）、`v0.3-part2-walkthrough.md`（收藏箱、平台档案、确认来源，55 条命令）、`v0.3-install-walkthrough.md`（Claude Code 首装、带 0.2 资料升级、迁移失败回滚、auto 双宿主、多次升级后备份清理、Claude Code 下的 connection diagnose，21 条命令）、`v0.3-flow-walkthrough.md`（方法目录、三条主线流程、候选的对话选择与网页式选择、清除，75 步）。每段的走查都配了一次全套测试复核（`reports/dev-tests-v0.3-*-recheck.json`）。
- 本次构建后的安装包：只读核对清单与哈希、私人数据和文件类型，再用含中文和空格的假主目录从新包运行 `install.py --host auto --upgrade --profile-root <假主目录>`。这一步在打包之后做，结果不在本文件里，记在开发仓库的 `reports/v0.3.0-install-verification.md`。

## 未测（NOT_TESTED）

- 真实宿主新会话里调用：Codex 输入 `$vv-content-workbench`、Claude Code 输入 `/vv-content-workbench` 后技能是否加载、宿主是否按 SKILL.md 和模块手册在合适时机调用本版新命令（收藏、平台档案、授权变更、偏好、留言、流程、候选），以及是否只在有本人原话时写确认。
- 装到真实主目录（`%USERPROFILE%\.agents\skills`、`%USERPROFILE%\.claude\skills`）和实际双击 `双击安装.bat`。
- 真实个人工作区的 0.2 → 0.3 迁移和回滚；迁移中进程被强制结束或断电（自动回滚只覆盖命令内部抛出的错误）；安装器备份删除失败、回滚后核对不一致这两个分支。
- macOS 和 Linux；PowerShell 7（见上方测试环境，只测了本机已有的 PowerShell）。
- Claude Code 下的 `connection check` 和 lark-cli 真实联网读取（只实测了 `connection diagnose` 返回 ready_to_check）；飞书成功、取消、失效、部分读取。
- 天机工作台网页对真引擎的点选（`--via workbench` 只用命令行传参测过）；网页不在本安装包内。
- 宿主真实读截图或网页再转述（host_reported）；条目很多时流程和候选的性能；生成质量的人工评分。
- 本地知识库版（local-edition）未同步本版改动。

## 已知限制

- 老师的 11 个创作方法只有目录和流程结构，方法正文未并入知识库；“两套方法各占一半”无字段；流程第 5 站、第 7 站与写稿任务的选题、钩子怎么对应未定，只有 `flow link` 跳转。
- 候选一组只能单选，内容升华的多选和十九法的组合暂不支持。
- 清除一条很短的确认原话（如“好”“存”）会按文字匹配带走含这几个字的其他记录，流程和候选文字多更容易被带上；原有行为，待单独评估。
- `modules suggest`（按需求推荐）未实现；视频号和 X 没有方法文档。
- R-021 第 2 至 4 条仍未处理，宿主是否先 bundle 再写稿仍靠手册约束。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.2.6 报告](v0.2.6-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。demo-results.json 和模块操作演示.md 是 v0.2.0 的合成演示，本版未重跑。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

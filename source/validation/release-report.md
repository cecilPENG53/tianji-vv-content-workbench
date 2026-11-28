# VV 内容工作台 v0.4.1 功能与验证报告

本版本是修复版，发出需求池 R-031（永久清除删过头）、R-032（写稿时个人材料被挤空，收回本地版的检索修复）和 R-033（开发仓库清理）。这三条来自 2026-11-28 的结构审查（开发会话分析加 Antigravity 独立审核，结论在合成工作区上复核）。数据格式没有改，仍是 schema 0.3：0.3 的工作区不需要迁移。

## 变更

- 永久清除（`scripts/privacy.py`、`scripts/interview_service.py`）：
  - 不再把被清除原话所在的整场采访放进清除集合（原第 71 行）。采访会话在级联里不被拖动，被清除的原话、问题只从 `turn_refs` 里拿掉；回答里指向被清除问题的 `question_ids` 去掉；已完成采访的人物报告或本人核对被清除时改为 `partial_completed`。直接清除采访（INT-ID）仍连同它的全部原话一起清除。
  - 采访原话序号的校验从“连续”改为“从 0 起严格递增”，允许清除后留空号；追加原话时序号取已有最大值加一。没有改 schema。
  - 不再清空所有存活记录和稿件版本的 `extensions`；只去掉指向被清除 ID 或原样引用被清除原文（至少 12 字）的条目。迁移留下的 `legacy_v01` 全文区照旧整体清除。`conflicts` 只去掉引用被清除对象的条目，不再整体清空。
  - 按文字连带只用被清除对象自己至少 12 字（不计空白）的原文；确认原话（review_confirmation）不按文字连带。
  - 向上追溯来源只用于事实和证据摘录；人物报告等综合材料被清除时，它引用的原话保留。
  - 任务、平台档案、人物报告里的 `positioning_id(s)` 当作指针：定位被清除时清成 null，对象本身保留（和原有的 platform_profile_id、save_refs 处理一致）。
  - 预览返回 `summary`（按集合计数和前 3 条摘要），只在预览里返回，不写进 `.privacy-pending.json`。
- 检索（`scripts/retrieval_service.py`）：
  - `personal_context` 先装本人的偏好和事实（只给任务和定位的短视图留位置），再装任务和定位：放得下全文给全文，放不下给 `view: compact`，再放不下不给，写在 `trimmed`。事实和偏好只带写作字段（事实：id、kind、section、text、status、source_refs，有值时加有效期和 previous_id；偏好：id、rule、platform、purpose），完整记录用 `status` 查。
  - `bundle` 收回本地知识库版 v0.3.0 的三处修复：已读证据和全部检索候选比对（`search(..., _all=True)`），同一来源只带最近一次读取，包内方法只带当前版本的读取。
- 选题候选排序（`scripts/workflow_service.py`）：topics 阶段读任务类型在 `assets/workflow-registry.json` 登记的预设，hooks 阶段照旧用 hooks；`ranking` 每项写明 `weight_preset`。
- `doctor`（`scripts/workbench.py`）读回探针后删除它，`receipt` 改为 `{path, removed_after_readback}`。
- 文档：`references/storage.md` 的清除一节写明新的范围规则，平台档案一节改为“清除定位时平台档案、任务、人物报告保留，只清空指针”；`references/retrieval.md` 写明 context 的装入顺序和 bundle 的去重、版本过滤。`00_安装与开始使用.md` 的“本版新增”改为本版内容，v0.4.0 的新增并进“以前版本加入”。
- 分发清单：移除过期的 `contracts/workflow-registry.json`、`contracts/source-weights.json`（以 `assets/` 为准；`contracts/acceptance-cases.json`、`implementation-tasks.json` 保留，验收矩阵仍按它重算）；新增测试 `tests/test_purge_scope.py`、`tests/test_retrieval_budget.py`；归档 v0.4.0 的测试与发布报告（`v0.4.0-automated-tests.json`、`v0.4.0-release-report.md`）。
- 开发仓库（不在安装包里）：`tools/prepare_source.py` 改为拒绝运行。

## 结果

自动测试 181 组通过，0 失败，0 跳过；测试时间 2026-11-28T01:23:00.314656+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818（本机没有 PowerShell 7）。比 v0.4.0 的 172 组多 9 组：

- R31P01—05：清除采访里的一条事实只带走它和它的回答，采访、同场其他原话和事实保留，之后还能接着追加；清除问题保留回答；已完成采访的报告被清除时改为 partial_completed；无关清除后稿件标题、试读秒数、钩子 method_set 保留，私密原文在工作区任何文件里都不再出现；清除“好”、短回复、确认原话只清它自己，30 字以上的私密原话照旧带走原样引用它的任务。
- R32B01—04：定位加完整简报接近个人预算时事实仍能带入，超出的部分给短视图并写进 trimmed；bundle 同一方法只带最近一次读取、旧版本读取不带；`_all` 不截在 30 名；选题按任务类型预设排序、钩子按 hooks。

原有 172 组全部保留并通过（其中 2 组在开发过程中因 context 输出新增的说明字段在 1024 字最小预算下超限而失败，已删去该字段后通过）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），与 v0.4.0 相同。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区运行。
- 开发过程中在合成工作区（8 条事实、29 段原话、59 个快照）上对照：改前清除一条采访事实，预览列出 44 个对象（8 条事实里的 7 条、29 段原话里的 17 段、定位和两个任务）；改后 8 条事实里 7 条只清除它自己和它的回答（各 2 个对象），被定位当作可信依据引用的那 1 条连同定位、引用它的 1 个任务和相关事件一起清除，另一个任务和三份平台档案保留。在这份工作区的副本上实际执行了两次清除，读回通过校验，采访和其余原话、平台档案保留。
- 同一合成工作区的口播稿任务：改前 bundle 分给个人的 2125 字里事实 0 条、偏好 0 条；改后事实 3 条、偏好 1 条，任务和定位给短视图。
- 天机工作台网页测试 125 组通过（对仓库引擎源码；网页不在本安装包里）。

## 未测（NOT_TESTED）

- 在真实个人工作区上执行清除；在真实宿主新会话里按手册写稿时，宿主是否会用 `trimmed` 提示去补读完整简报。
- 真实工作区规模（六十多条事实、七十多段原话）下个人预算能带入多少事实，没有在真实资料上测（不读个人资料）。
- 装到真实主目录、实际双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7。
- 飞书真实联网读取，本版未重跑。
- 本地知识库版（local-edition）未同步本版改动。

## 已知限制

- 每次命令仍全量读取并校验快照链，网页一页要等好几秒到二三十秒（R-034，下一版）。
- 私密原文拦截只做整段原样匹配，长原话改几个字会漏；很短的未公开事实会把整块定位或简报从上下文里抹掉（R-039，v0.5）。
- 流程里选的选题和开头还没接进写稿任务的门禁（R-038，v0.5）。
- 清除仍是保守级联：被定位、任务原样或按 ID 引用的事实被清除时，引用它的定位、任务会一起清除，预览的 summary 会列出来。
- 采访清除后序号允许空号；以前版本的引擎读到这样的工作区会报“采访事件序号不连续”。装了本版之后再做清除，就不要再退回 v0.4.0 及更早版本。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.4.0 报告](v0.4.0-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。demo-results.json 和模块操作演示.md 是 v0.2.0 的合成演示，本版未重跑。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

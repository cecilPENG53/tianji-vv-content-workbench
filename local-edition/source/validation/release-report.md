# 天机本地知识库版 v0.7.0 验证报告

## v0.7.0 变更：和原版 v0.7.0 同步（R-044）

不改数据格式。11 个 `tianji-*` 方法 skill 成为 VV 自己的版本：不再是“短入口 + `orig/` 原包”，方法正文和天机接线合成一份 `SKILL.md`，`references/` 等在旁边；每个方法多一节“和天机做法不一样的地方”（共 101 条），逐条写本方法怎么做、天机怎么做、这次怎么合。示例和案例照旧只当方法参考。引擎的方法库索引跟着改成直接读 skill 文件夹。本地版由 `derive.py` 从原版重新生成，随包知识库没有变化。

## 已完成验证

Windows 11 / Python 3.12.14，188 项自动测试：通过 188，失败 0，跳过 0；明细见 `automated-tests.json`，测试时间 2026-12-05T23:15:34.672244+00:00。

分发验收 `verify_distribution.py`：PASS（确定性打包、全包哈希清单、换位置安装后 doctor、安装后快照和读回、换资料升级不动 records、Codex 与 WorkBuddy 文件一致），见 `distribution-tests.json`。在开发仓库主目录里跑，路径没有超限。

## 未测（NOT_TESTED）

同 v0.5.0（见下文）。另外：方法 skill 里新加的“和天机做法不一样的地方”能不能让模型在真实对话里两边都参考、并在交付时提醒本人，没有在真机上试过；这是给模型的说明，自动测试只检查结构。

---

以下是 v0.6.0 的报告原文。

## 天机本地知识库版 v0.6.0 验证报告

## v0.6.0 变更：和原版 v0.6.0 同步（R-043）

不改数据格式。天机 Agent 文件 `agents/tianji.md` 加了一张 VV 方法表（小红书笔记、抖音口播、视频脚本和镜头表、朋友圈、起号计划、发布后复盘各走哪个任务类型、读哪几篇），天机本体 `SKILL.md` 的“方法目录”一条补一句：列完 11 样还要提到这几样。本地版由 `derive.py` 从原版重新生成，随包知识库没有变化。

## 已完成验证

Windows 11 / Python 3.12.14，188 项自动测试：通过 188，失败 0，跳过 0；明细见 `automated-tests.json`，测试时间 2026-11-29T11:18:26.754494+00:00。

分发验收 `verify_distribution.py`：PASS（确定性打包、全包哈希清单、换位置安装后 doctor、安装后快照和读回、换资料升级不动 records、Codex 与 WorkBuddy 文件一致），见 `distribution-tests.json`。这次在开发仓库主目录里跑，路径没有超限。

## 未测（NOT_TESTED）

同 v0.5.0（见下文）。另外：新加的 VV 方法表能不能让模型在真实对话里把“写小红书笔记”这类话叫到对的任务类型，没有在真机上试过。

---

以下是 v0.5.1 的报告原文。

## 天机本地知识库版 v0.5.1 验证报告

## v0.5.1 变更：和原版 v0.5.1 同步（R-042）

修复版。安装器两版共用：Claude Code 的 `~/.claude/agents` 是链接（符号链接或目录联接）时，v0.5.0 会把整组安装拦下；现在只跳过天机 Agent 文件 `tianji.md`，天机本体和 11 个方法 skill 照常装好，结果里写明原因和怎么手动放。知识库快照不变（114 篇文档、267 段，指纹 `9c59fc1c131a64f3…`）。

## 已完成验证

Windows 11 / Python 3.12.14，188 项自动测试：通过 188，失败 0，跳过 0（原版测试 164 项原样在本地版上跑，本地版自己的 24 项）；明细见 `automated-tests.json`，测试时间 2026-11-28T15:12:53.436443+00:00。新加的那项安装测试在原版的 `test_distribution.py` 里，本地版不跑这个文件，安装器是同一份代码。

分发验收见 `distribution-tests.json`。这次分发验收第一次在开发用的 worktree 里跑，假用户目录建在很深的路径下，装进去的最长路径 256 字符，超过安装器 250 的上限，环境自检停下；这是测试环境的问题，不是安装包的问题（包内最长路径 121 字符）。改为把本地版 `source/` 和 `verify_distribution.py` 原样复制到 `C:	jvd` 这个短路径里跑，结果拷回。

## 未测（NOT_TESTED）

同 v0.5.0（见下文）。

---

以下是 v0.5.0 的报告原文。

## 天机本地知识库版 v0.5.0 验证报告

## v0.5.0 变更：和原版 v0.5.0 同步（R-040、R-038、R-039、R-037 第 4 条、R-041）

本地版照旧由 `local-edition/derive.py` 从原版 v0.5.0 生成，版本号和原版一致。知识库快照不变（114 篇文档、267 段，指纹 `9c59fc1c131a64f3…`）。原版这一版的变化本地版同时都有，详见原版 `validation/release-report.md`：

- 天机本体 `vv-content-workbench-local` 旁边多 11 个 `tianji-*` 方法 skill，老师的原包整包原样放在各自的 `orig/`；方法 skill 和原版是同一份文件，入口说明会先找 `vv-content-workbench`、再找 `vv-content-workbench-local` 的引擎。安装包多 `agents/tianji.md`（Claude Code 的天机 Agent）。
- 第一批改写版 M07–M11 退役，方法以原包为准；原包示例只当写法参考；创作流程选的选题和开头能带进写稿任务；私密原话改标点也会被拦；`knowledge read --input` 一次读几节；定位很长时 `platform init` 不再报错。
- 安装包目录压平成 `skills/<名字>/`（包内最长路径 121 字符）。安装器整组装、整组备份、失败全部退回。同一宿主上本地版和飞书原版不能同时装，已经装了原版的电脑要加 `--switch-edition`（`-SwitchEdition`），原版整组移进备份；README 的“给 AI 的安装步骤”写了这种情况怎么跟用户说。
- 生成方式的变化：`derive.py` 按原版 `release-files.json` 的 `family` 带上 11 个方法 skill、按 `derive.json` 的 `root_files` 带上 `agents/tianji.md`；`prepare_source.py` 和本地版 `build_release.py` 给每个方法 skill 出清单，打包时整组放进 `skills/`；`verify_distribution.py` 改按新目录找文件。
- 搜索和方法卡：原包章节排在随包分段和 VV 方法之后，搜索结果里原包最多占一半；1024 字的最小预算里方法卡先去掉次要字段再整张删除（情境设计的原包入口卡在本地版里差十几个字放不下，测试抓到的）。

## 已完成验证

Windows 11 / Python 3.12.14，188 项自动测试：通过 188，失败 0，跳过 0（原版测试 164 项原样在本地版上跑，本地版自己的 24 项）；明细见 `automated-tests.json`，测试时间 2026-11-28T14:48:03.947233+00:00。

开发中本地版测试失败过 9 项、报错 1 项，已处理：本地版安装测试还按“技能目录里只有一个文件夹”检查（4 项）；`test_family` 写死了原版的技能文件夹名；1024 字预算下放不进方法卡（见上）；`read_method` 改读法后，测试里替换的技能目录不再生效；本地版遇到已装的原版现在要先停下，原来“装本地版时原版原样保留”的测试改成“不加 `--switch-edition` 什么都不改，加了原版整组进备份”；搜索被原包占满（见上）。

分发验收见 `distribution-tests.json`。

## 未测（NOT_TESTED）

- Codex、WorkBuddy 原生界面导入；新开宿主会话实际调用 `$vv-content-workbench-local`、`/vv-content-workbench-local` 和 `tianji-*`。
- 本地版装到本机真实主目录（本机只装原版）。
- PowerShell 自动安装 Python 的分支（本机已有 Python）；macOS 和 Linux。

## 已知限制

- 随包分段和包内方法按同一个分数排序，查询词在分段里命中更多时，分段会排在包内方法前面。
- 知识库是导出快照，不自动更新；图片未 OCR。

---

以下是 v0.4.3 的报告原文。

## 天机本地知识库版 v0.4.3 验证报告

## v0.4.3 变更：改由原版生成，和原版同一个版本号（R-035）

从这一版起，本地版不再靠三方合并移植，而是由开发仓库里的 `local-edition/derive.py` 从原版 v0.4.3 直接生成，版本号和原版一致（上一个本地版是 v0.3.0）。知识库快照不变（114 篇文档、267 段，指纹 `9c59fc1c131a64f3…`，与 v0.3.0 相同）。

- 生成方式：原版技能目录按原版白名单整份带过来，改名到 `vv-content-workbench-local`；不带飞书连接和同步（connection_service、library_sync、connection-onboarding.md、feishu.md、remote-library.json）。本地版自己的文件（local_library.py、local-library.md、edition.json、插件清单、三份说明、README、build_release.py）放在 overlay；共用文档里本地版的写法（技能名、启动步骤、检索说明等 18 处）写成锚定原文的补丁，原版改了那段原文时生成会停下，要人看过再改。
- 引擎是原版的同一份代码：以前本地版自己改过的 retrieval_service、workbench 收回原版，和知识来源有关的地方集中到 `knowledge_source.py`，按 `assets/edition.json`（本地版为 `local`）选随包导出。本地版的行为保持：`LKB-` 分段只在查询词命中时加入、整句命中加 8 分、图片资源、`knowledge library-status`、connection 只回 not_required、`knowledge sync` 拒绝（退出码 4）、doctor 发现资料损坏时退出码 5。一处小变化：方法卡只有 `LKB-` 分段带 locator（包内方法的定位就是标题），这样 1024 字的最小预算里也放得下方法卡。
- 安装器是原版的同一份：环境自检、`--check-only`、默认 auto、默认工作区、自动装 Python 都和以前一样；自检不再新建目录（只在最近的已存在目录里写探针）。安装包多了 `Install-Claude.ps1`。
- 由此带进本地版的原版功能（v0.4.0—v0.4.3）：道具设计、情境设计、内容升华、Vlog 设计四个模块和开头十六法（方法从 63 条到 99 条）、两套各半和多选候选、永久清除不再删过头、写稿时个人材料先装、读取提速和 batch。
- 测试：本地版不再保留原版测试的拷贝。原版 `source/tests` 原样在本地版上跑，不跑的只有 test_connection.py、test_distribution.py、test_library_sync.py（飞书连接、同步和原版自己的打包测试）；本地版自己的测试保留 4 个文件（知识库、安装器宿主、安装升级、工作区搬迁）。

## 已完成验证

Windows 11 / Python 3.12.14，174 项自动测试：通过 174，失败 0，跳过 0（原版测试 150 项，本地版自己的 24 项）；明细见 `automated-tests.json`，测试时间 2026-11-28T07:37:46.315121+00:00。

开发中在本地版上跑原版测试失败 3 项，已处理：两项读原版的 `release-files.json`（本地版的清单在 package-manifest 和 distribution-files，测试改为按版别取）；一项在 1024 字预算下放不进方法卡（见上面 locator 的变化）。另有一项原版断言“钩子检索‘反常’时开头十六法排第一”，在本地版上随包分段得分更高（13 比 11），前 30 个候选全是随包分段；测试改为在全部候选里只比包内方法的排序，这一点记在下面的限制里。

分发验收见 `distribution-tests.json`：PASS（codex_workbuddy_file_parity、deterministic_archive、full_archive_hash_inventory、installed_actual_readback、installed_snapshot、relocated_install_and_doctor、replacement_export_and_upgrade_preserve_records）。

## 未测（NOT_TESTED）

- Codex、WorkBuddy 原生界面导入；新开宿主会话实际调用 `$vv-content-workbench-local`、`/vv-content-workbench-local`。
- PowerShell 自动安装 Python 的分支（本机已有 Python）。
- macOS 和 Linux。

## 已知限制

- 随包分段和包内方法按同一个分数排序，查询词在分段里命中更多时，分段会排在包内方法前面（例如钩子检索“反常”，前 5 个候选都是随包分段，开头十六法第 3 节在后面）。
- 知识库是导出快照，不自动更新；图片未 OCR。

---

以下是 v0.3.0 的报告原文。

## 天机本地知识库版 v0.3.0 验证报告

## v0.3.0 变更：与原版 v0.3.0 功能对齐

按“新功能先做原版，本地版按 git 差异移植”的原则，以原版 v0.2.6（tag `v0.2.6`）为基线、原版 v0.3.0（tag `v0.3.0`）为目标，对本地版做三方合并。知识库快照不变（与 v0.2.10 相同）。

- 照原版整份带过来的（本地版此前与原版 v0.2.6 逐字相同）：schemas、record.schema.json、state_service、migration、privacy、interview/profile/learning/quality/workflow/repair 各服务、common、blank-record、core-policy 等手册。
- 新增文件，与原版相同：candidates_service、flow_service、inbox_service、modules_service、platform_service、saves_service，module-catalog.json，creation-flow / platform-profile / saves 三份模块手册，workspace-CLAUDE.md。
- 没有带过来的原版文件：connection_service、library_sync、connection-onboarding.md、feishu.md（本地版不连飞书）。
- 逐段合并的文件：
  1. `retrieval_service`：原版的平台路由（routed_methods、platform_route、route 标签）只作用于包内 63 条通用方法；`LKB-` 本地导出分段不属于任何模块或平台，仍只在查询词命中时加入，标 `route=bundled`，同分时与 general 同级。search 返回 platform_route，也保留本地版的 image_resources 和 bundled_local 检索计划。bundle 增加 saves 栏、按最新授权（effective_uses）筛证据，保留本地版“同一来源取最新读、旧版本证据不进包”的规则。
  2. `bundle` 的已读证据改为和**全部**候选比对，不再只看前 30 个。原因：本地版多了 267 段导出资料，查询“开头钩子”时这些分段占满前 30 名，已经读过的 M04 方法被挤出 bundle（移植来的 SAVE05 测试抓到的）。
  3. `workbench.py`：doctor 的 migration 改为当前数据格式 0.3，保留本地版 edition、library 状态和 connection 兼容命令。
  4. `SKILL.md`、architecture / retrieval / storage 手册：启动流程写入 0.3 迁移顺序，保留本地知识库入口；平台路由说明里加 bundled；storage 去掉原版残留的“完整可运行合成输入见 tools/run_demo.py”。
  5. 工作区说明 AGENTS.md / CLAUDE.md 里的调用名改为 `$vv-content-workbench-local`、`/vv-content-workbench-local`。
- 安装器（R-010）：`install.py` 由原版 v0.3.0 移植，保留本地版的环境自检、`--check-only`、默认 auto 宿主和默认工作区 `文档/VV-Content-Workbench-Local`。旧格式工作区先把 records 备份到 `backups/pre-upgrade-<时间>` 再迁移，失败自动还原；技能切换全有或全无；旧版本备份只保留最近 2 份，且只清理 `vv-content-workbench-local.previous-*`。`Install-Codex.ps1` 加 `-NoMigration`，显示安装器的中文说明；修了两个本地版原有问题：显式 `-Python` 时多包一层数组导致无法启动 Python、安装器没能启动时仍报错误码 0。
- 版本：version.json 为 0.3.0，base_version 0.3.0，数据格式 0.3；包清单的 base_version 改为从 version.json 读取。
- 文档：00/01/02 手册和 README 补上新功能和升级说明。

## 已完成验证

Windows 11 / Python 3.12.14，146 项自动测试通过，0 失败、0 跳过；明细见 `automated-tests.json`。其中 v0.2.10 原有 64 项（安装器回滚测试改为用 `fail_at='switch:claude'` 注入，不再依赖已删除的 install_one），新增 82 项：

1. 从原版 v0.3.0 原样移植的 10 个测试文件（候选、授权变更、创作流程、留言箱、0.2→0.3 迁移、方法目录、平台档案、偏好、收藏箱、确认来源），只把迁移夹具的路径改到 `local-edition/tests/fixtures/`。全部在本地版引擎上通过，包括平台路由、收藏箱带入 bundle、授权按最新生效状态读取。
2. 新增 `test_installer_upgrade.py`（UPG02、UPG04 至 08）：0.2 工作区升级前备份 records 并迁移到 0.3、旧文件逐字节保留；迁移失败时资料逐字节还原且旧技能不动；迁移后换技能失败时两边一起还原；`--no-migrate` 只预览；旧版本备份只留最近 2 份且原版的备份不动；Windows PowerShell 5.1 实际运行 `Install-Codex.ps1` 升级并迁移、`-NoMigration` 只预览（从安装包副本运行，不在源码目录写安装记录）。

开发阶段第一次完整运行 146 项里有 2 项失败，均已修复后重跑：SAVE05 暴露了 bundle 只比对前 30 个候选的问题（见变更第 2 条）；PowerShell 测试暴露了 `-Python` 数组和错误码 0 两个问题（见安装器一条）。

分发验收见 `distribution-tests.json`：PASS（重复构建 ZIP 哈希相同、Codex/WorkBuddy 包一致、完整包解压后逐文件哈希正确、在中文和空格目录实际安装并通过 doctor、安装后 CLI 实际读取知识、替换新导出并升级后个人记录不变）。

另在合成工作区手动核对：`init` 写入 AGENTS.md 和 CLAUDE.md；`doctor` 返回 local_ok、migration 0.3、267 段随包正文；`modules list` 返回方法目录；`context --platform 视频号` 返回“借用抖音方法，受众不同”和缺平台档案提示；`knowledge search` 候选带 route。

## 尚未覆盖的范围（NOT_TESTED）

- 没有在真实 Codex 或 Claude Code 会话里走一遍收藏箱、平台档案、创作流程和候选选择。
- 没有用学员的真实 v0.2.x 资料工作区升级；只用原版的合成 0.2.6 夹具和合成工作区验证。
- 没有重新实测“拖进 AI 窗口安装”的完整流程（README 命令未改，安装器改了）。
- 天机工作台网页（tianji-workbench）对本地版的支持没有验证。
- 无 Python 机器上的静默安装、PowerShell 7、Mac、SmartScreen、原生插件导入界面。
- 方法正文（R-027 的 11 个方法）原版也还没并入，本地版同样没有。

---

以下为 v0.2.10 记录（本版沿用）：

# 天机本地知识库版 v0.2.10 验证报告

## v0.2.10 变更：移植原版 v0.2.6 的 R-006 与 R-021 第 1 条

按“新功能先做原版，本地版按 git 差异移植”的原则，从原版 v0.2.6（git 58898f2）移植两项。数据格式仍为 schema 0.2，已有资料工作区无需迁移；知识库快照与 v0.2.6 相同（SHA256 `9c59fc1c…5bb9ee` 不变）。

- R-006 短确认原话误拦正文：`quality_service.private_literals` 只按本人陈述类原话（user_answer、user_volunteered）比对，选题编号之类的确认回复（review_confirmation）不再参与；原话去空白不足 6 个字符的不拦。未公开的事实仍逐字拦截。这段代码与原版逐行相同。
- R-021 第 1 条 context 带方法卡：`context` 新增 `--task-type`（给了 `--task` 则按任务自带的 task_type），返回 `method_cards`（最多 5 张，只有 source_id、heading、document_id、score、applicability、locator，read=false，不含正文）和 `knowledge`（task_type、status、cards_are_evidence=false、next_action 写明下一步的 `knowledge bundle` 命令）。没给 task_type 时按全部模块给卡并提示补上。方法卡计入 context 预算，预算只剩 1024 时先裁方法卡，不挤掉个人材料。
- 与原版实现的差别（本地版知识索引不同）：
  1. 方法卡多一个 `locator` 字段。包内 63 条通用方法的 locator 是章节标题；`LKB-` 本地导出分段的 locator 是“文件：第 x—y 行”，与 `knowledge search` 候选一致，可以直接交给 `knowledge read`。
  2. `LKB-` 本地导出分段不走 routes 的模块路由（它们没有 tasks 字段），只在查询词实际命中时入卡；空查询只给包内路由方法。这和本地版 `knowledge search` 的规则相同。
  3. 打分沿用本地版 search 的规则：查询原文整句出现在正文时加 8 分，所以同样命中的 LKB 分段会排在通用方法前面。
  4. next_action 多一句“LKB- 开头的卡用其 locator”。
- SKILL.md 第 5 条、references/retrieval.md 和 references/modules 下 16 份模块手册的“先用 context 取得获准材料”改为：context 带 --task-type 或 --task 取材料和方法卡，方法卡未读不算用过，按 next_action 跑 bundle 并 read 需要的卡，没有适用方法要向用户说明原因。
- 《01_与飞书原版的区别》对照表改为原版 v0.2.6 与本地版 v0.2.10。安装器、知识库快照、其余手册未变。
- R-021 第 2 至 4 条（保存版本时记录用了哪些方法卡、润色入口、交付清单）原版和本地版都未处理。

## 已完成验证

Windows 11 / Python 3.12.14，64 项自动测试通过，0 失败、0 跳过；明细见 `automated-tests.json`。其中原有 62 项，新增 2 项从原版移植并按本地索引调整：

1. R006：确认回复“6”和两字回答“可以”不再拦截含“16:30”“3毛6”的正文；私下陈述的原话和未公开事实仍拦。
2. R021：`context --task-type writing --query 开头` 返回最多 5 张卡，全部 read=false、无正文、带 locator，卡要么属于 writing 路由的文档、要么是 `LKB-` 分段，且至少一张 LKB 卡带行号；按 `--task` 调用时 task_type 取自任务，空查询的卡全部在路由文档内；不带 task_type 时提示补上；未注册模块报错；1024 预算仍在上限内；命令行 `--task-type rewrite` 调用成功。

开发阶段曾先跑一遍（`reports/local-dev-tests-v0.2.10.json` 的前一次运行）：两项新测试通过，另有 5 项安装器测试因手册改动后包清单哈希未刷新而失败；运行 `prepare_source.py` 刷新清单后全部通过。

分发验收见 `distribution-tests.json`（重复构建 ZIP 哈希相同、Codex/WorkBuddy 包一致、完整包解压后逐文件哈希正确、在中文和空格目录实际安装并通过 doctor、安装后 CLI 实际读取知识、替换新导出并升级后个人记录不变）。

## 尚未覆盖的范围（NOT_TESTED）

- 没有在真实 Codex 或 Claude Code 会话里验证宿主拿到 method_cards 后是否每次都先 bundle 和 read 再写稿；这仍靠手册约束，R-021 第 2 条的 schema 强制未做。
- 没有用学员的真实资料工作区验证；停在 blocked 的旧版本需要重新 add-version 才按新规则校验。
- 没有按 v0.2.9 的方式重新实测“拖进 AI 窗口安装”的 PowerShell 流程（安装器代码本版未改）。
- 无 Python 机器上的静默安装、Mac、SmartScreen、原生插件导入界面（同 v0.2.9）。
- 网页版未同步。

---

以下为 v0.2.9 记录（本版沿用）：

# 天机本地知识库版 v0.2.9 验证报告

## v0.2.9 变更：拖进 AI 窗口即可安装（需求池 R-011）

v0.2.8 是本需求的第一次构建，仅在开发端测试、未发布；按“release 不覆盖”规则保留在`release/local-v0.2.8`。测试中发现两个问题，修正后发布为 v0.2.9：

- README 给 AI 一条“解压＋找到安装器＋运行”的合并命令，AI 只需填入用户给的路径，不必读取解压后的中文目录名。实测：AI 工具经 bash 调用 PowerShell 列目录时，中文目录名显示为乱码，AI 按乱码路径会找不到安装器。
- `Install-Codex.ps1`第一步新增“安装包位置”检查：包内最长路径超过240字符时停止并提示把安装包移到短路径。实测：包解压在很深的目录时（包内路径约290字符），Python 导入包内模块失败，错误信息对学员不可读；加检查后在同一位置给出“安装包所在位置太深”和办法，错误码4。

以下为 v0.2.8 已包含、本版沿用的变更：

- 安装包根目录新增`README.md`，第一屏是给学员的一句话，紧接着是“给 AI 的安装步骤”：怎么解压、哪一层是包目录、Windows运行`Install-Codex.ps1`（含自检与自动装Python）、其他系统运行`install.py --host auto --upgrade`、被沙箱拒绝时请用户批准或改用双击、怎么用大白话汇报、不得手动复制文件代替安装器。
- `Install-Codex.ps1`启动时把控制台输出设为UTF-8。实测：中文Windows（控制台gb2312）下由AI工具捕获输出时，修改前中文全部乱码，修改后可读；同时避免Python返回的UTF-8 JSON被按gb2312解码。
- `--check-only`时“AI 工具”一项的提示从“已同时放进”改为“会同时放进”。
- 《00_安装与开始使用》《02_使用手册》改为“拖进AI窗口”优先、双击安装备用；常见问题补充AI没有权限时怎么办。
- 新增测试：README点名的文件都在分发清单里、提到的参数安装器确实支持、PS1含UTF-8设置。
- Skill业务代码与知识库快照同v0.2.6。

---

以下为v0.2.7记录（本版沿用）：

# 天机本地知识库版 v0.2.7 验证报告

## v0.2.7 变更：使用手册补充资料备份说明

- 《02_使用手册.md》第八节新增“记得备份”：资料只存在资料工作区一个文件夹里，建议每轮采访或定稿后复制备份。
- 常见问题“升级会丢资料吗”补充：命令行装过的重装时`-Workspace`指向同一文件夹；升级前顺手备份。
- 来源：需求池R-010的文档部分；R-010的迁移进双击安装、备份自动清理尚未开发。
- Skill业务代码、安装器、知识库快照与v0.2.6相同（快照SHA256不变）。以下v0.2.6的验证结论在本版重新执行了自动测试与分发验收，结果见`automated-tests.json`、`distribution-tests.json`；PowerShell 5.1实装对本版最终包重跑，见`reports/local-v0.2.7-install-verification.md`。

---

以下为v0.2.6验证记录（本版沿用）：

# 天机本地知识库版 v0.2.6 验证报告

基于原版v0.2.2，同步原版v0.2.4—v0.2.5的学习库与20字标题。Skill ID为`vv-content-workbench-local`，工作区schema仍为0.2，v0.2.5及原版0.2工作区可直接续接。对应需求池R-009。

## v0.2.6 变更

- 学习库（原版R-003）：`learning save/list`，`knowledge bundle`新增learnings栏，未获公开授权的方法和收藏标为guidance_only，质量门禁拦截连续24字以上照搬。按原版v0.2.2→v0.2.5的git差异移植；`SKILL.md`、`storage.md`、`retrieval_service.py`三处与本地版改动冲突，手工合并，保留本地导出（LKB-）分段的检索与摘录逻辑。
- 标题20字（原版R-005）：`tools title`，SKILL.md要求给出标题前先核对；三篇通用方法的标题说明随原版更新，方法索引同步原版哈希。
- 知识库快照换成2026-10-14用lark-cli（本人身份、只读命令）重新导出的完整内容，见下节。
- 首次安装环境自检：`双击安装.bat`先逐项检查安装包解压、Python 3.10+、包内文件校验、磁盘空间、安装路径长度、Codex/Claude Code、技能目录写入权限、资料工作区，每项显示“通过/需处理”和处理办法，结果另存`安装体检结果.txt`。缺Python时**不再询问，直接静默安装**（winget优先，python.org官方安装程序兜底并校验签名，仅当前用户）；`-NoInstallPython`可关闭。
- 安装目标：`install.py --host auto|codex|claude`，默认auto：检测到哪个装哪个，两个都检测到就都装，都没检测到则两边都放并给出下载地址。多目标安装任一失败时全部回滚。Claude Code装到`.claude/skills`，备份在`.claude/vv-content-workbench-backups`。`--check-only`只自检。
- `init`为工作区同时写`AGENTS.md`（Codex）和`CLAUDE.md`（Claude Code），已有文件不覆盖；已有工作区再次init也会补上缺的那个。
- 新增《02_使用手册.md》：能做什么、首次使用、完整示例路径、各功能示例说法、知识库内容、隐私、规则限制、常见问题。《00_安装与开始使用》《01_与飞书原版的区别》同步更新。
- 测试入口`tests/run_tests.py`新增`--output`，开发运行不再覆盖发布证据。

## 本次知识快照

- 2026-10-14 20:17 从固定入口`https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd`导出：113个页面，成功113、跳过0、失败0；83个图片资源全部下载，正文中没有残留飞书链接。导出工具为开发端`local-edition/export_feishu.py`，不进入安装包。
- 114个Markdown文件（113页加导出README）、83个图片文件，总计26,793,510字节。106篇文字内容生成267个最长1800字符的连续原文分段；7个目录/导出说明/短入口仅作导航；1个纯图片页面《100个情绪化标题模版》可按标题检索，未OCR。88个本地链接全部存在。
- 原版63条通用方法继续保留。
- 快照SHA256：`9c59fc1c131a64f3377ee5daa392d4e1e88b51f83e9055088b2d05e4245bb9ee`。
- 与2026-09-27快照相比：95个Markdown逐字节相同；17个有少量文字差异（正文相似度0.986—0.999）；一个文件名由`反认知_.md`改为`反认知.md`；图片相同。另外修正了导出格式：飞书正文开头的`<title>`标签改为Markdown一级标题，页面标题因此按真实页名进入索引（旧快照里部分页面以正文第一个小标题作为标题）。
- 导出过程中发现并修正：首次导出在Windows上写成CRLF换行，会使分段偏移失配（测试捕获）；已改为LF写出并按字节无损转回，转换前确认文件内没有独立的`
`。

## 已完成验证

Windows 11 / Python 3.12.14，60项自动测试通过，0失败、0跳过；明细见`automated-tests.json`。其中原有46项、移植原版学习库与标题测试8项（LRN01—LRN06、TTL01—TTL02）、新增安装器测试6项：

1. 按用户目录检测Codex/Claude Code，都没有时两边都装。
2. 自检报告覆盖Python、安装包、磁盘、路径、两个宿主、AI工具、工作区，每个未通过项都有处理办法。
3. 用户目录尚不存在时磁盘检查不崩溃（分发验收曾因此失败，已修复并加回归）。
4. 两边同时安装、各自校验，工作区生成AGENTS.md与CLAUDE.md，个人记录不变，重复安装保持不变。
5. 第二个宿主切换失败时，第一个宿主的新副本移除、旧副本恢复。
6. `--check-only`只输出报告，不写技能目录。

分发验收全部通过，见`distribution-tests.json`：重复构建ZIP哈希相同；Codex/WorkBuddy包内业务文件一致；完整包解压后逐文件哈希正确；在中文、空格目录实际安装并通过doctor；安装后CLI实际读取知识并生成保存回执；替换新导出并升级后个人记录和已读证据保持不变。

Windows PowerShell 5.1.26100实测：候选包按学员方式解压后运行`Install-Codex.ps1`（合成用户目录与合成工作区），自检9项输出正确（两宿主均未检测到时标“需处理”并给出下载地址），两边安装成功，显示知识库114篇/267段与两种开场白，`安装体检结果.txt`以UTF-8写出可读；再次运行显示“已是同一版本，保持不变”；安装后的副本中`tools title`对21字标题返回超限1字，`learning list`正常。

## 尚未覆盖的范围（NOT_TESTED）

- 没有在“电脑上完全没有Python”的机器上实测静默安装：winget分支、python.org下载分支、签名校验和装后继续均未真机执行（避免改动本机系统）；本版只把v0.2.5的询问改为默认直接安装，安装代码本身未改。
- 没有直接双击`双击安装.bat`实测（它会装进本人真实用户目录）；实测的是它调用的同一个`Install-Codex.ps1`，参数为合成用户目录。
- 没有在真实Codex或Claude Code会话里调用`$vv-content-workbench-local`、`/vv-content-workbench-local`，未验证宿主是否每次先跑`tools title`、是否按手册回答“能做什么”。
- Mac上`python3 install.py --host auto`未实测。
- 浏览器下载的压缩包双击bat时可能出现SmartScreen提示，未实测。

- 未在Codex/WorkBuddy原生插件导入界面逐个试装；通过的是独立安装器及CLI路径。
- 导出完整性以lark-cli返回的目录与正文为准；没有逐页人工比对飞书网页显示。
- 未OCR83张图片，不宣称图片内文字已进入全文检索。
- 未进行新一轮真实用户对话或成稿质量评估；自动测试证明状态、检索、引用和安装行为，不证明文案效果。
- 知识库读取无需网络；生成仍取决于宿主模型。云端宿主使用时，选取片段会进入该宿主上下文。

重建时传`--knowledge-dir`会重新验证该次导出的文件/链接/分段，包内历史自动测试报告仍对应本次原始受测快照，不能当作对任意新知识内容的质量验证。

## 历史版本

## v0.2.5 变更：双击安装与自动安装 Python

- 新增`双击安装.bat`；`Install-Codex.ps1`在未指定`-Python`时自动查找3.10+解释器（PATH、py启动器、常见安装目录、uv），失败给出中文指引；已装版本自动按升级处理。
- 没有Python时询问后自动安装：优先winget（Python.Python.3.12，仅当前用户），失败则下载python.org官方3.12.10安装程序，校验Authenticode签名为Python Software Foundation后静默安装；非交互运行不安装，可用`-InstallPython`显式允许。
- 脚本以UTF-8 BOM保存，避免中文Windows PowerShell 5.1乱码。
- 安装说明改为"解压→双击→重启Codex"，并提示不要让Codex代装。
- 知识库快照和Skill业务代码未变化。
- 实际验证结果和NOT_TESTED项见reports/local-v0.2.5-install-verification.md。

# VV 内容工作台 v0.5.1 功能与验证报告

本版本是修复版，发出需求池 R-042：v0.5.0 的安装器在 Claude Code 的 `~/.claude/agents` 是链接（符号链接或目录联接）时，会在预检阶段把整组安装拦下（退出码 4，“拒绝重解析点路径”，什么都没装）。这是把 v0.5.0 装到本机时实测发现的：本机的 agents 文件夹是指向另一个项目的目录联接。数据格式没有改，仍是 schema 0.3；功能和 v0.5.0 相同。

## 变更

- 安装器（`install.py`）：agents 文件夹是链接时跳过天机 Agent 文件 `tianji.md`，不往链接指向的地方写；天机本体和 11 个方法 skill 照常整组装好。安装结果的 `targets[].agent_skipped` 和说明写明原因，以及怎么自己把安装包里的 `agents/tianji.md` 放过去。
- 发布报告：v0.5.0 报告里有一句提到了两个原包旧标识的原名，违反“分发内容不出现原技能标识”，本版改成描述性的写法（v0.5.0 的安装包里带着那句原文）。
- 文档：CHANGELOG、`00_安装与开始使用.md`；归档 v0.5.0 的测试与发布报告。

## 结果

自动测试 205 组：通过 205，失败 0，跳过 0；测试时间 2026-11-28T15:37:29.242225+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818。比 v0.5.0 多 1 组：`test_distribution.test_linked_agents_folder_is_skipped_not_written_through`，在 Windows 上真建一个目录联接当 `~/.claude/agents`，确认技能照常装好、联接指向的文件夹里没有多出文件、结果里写明原因，重装时保持不变。

开发中第一次整套运行有 1 组失败：检查分发内容不出现原技能标识的测试抓到 v0.5.0 发布报告里的那句（见变更），改正后重跑整套。

本地版测试 188 组：通过 188，失败 0，跳过 0（原版测试 164 组原样在本地版上跑，加本地版自己的 24 组）。网页测试没有重跑：本版只改了安装器，网页只调用引擎命令，沿用 v0.5.0 的 127 组通过（`reports/v0.5.0-web-tests.json`）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），0 项失败。

## 已实际验证的范围

- 自动测试：全部在临时合成工作区运行，PowerShell 测试用 Windows PowerShell 5.1 实际运行 `Install-Codex.ps1`、`Install-Claude.ps1`。
- 装到本机和真实工作区 doctor 的结果见 `reports/v0.5.1-install-verification.md`。

## 未测（NOT_TESTED）

同 v0.5.0（见下文）：Codex 递归扫描和技能列表上限；`tianji.md` 只在 `--agent` 下生效；真机单独调用方法 skill 时不另写档案文件；用户名带空格时 `${CLAUDE_SKILL_DIR}`；PowerShell 自动安装 Python 的分支；双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7；飞书真实联网读取。另加：agents 文件夹是符号链接（不是目录联接）的情况，安装器走的是同一条路径，但没有单独实测。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.5.0 报告](v0.5.0-release-report.md)。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

---

以下是 v0.5.0 的报告原文。

## VV 内容工作台 v0.5.0 功能与验证报告

本版本发出需求池 R-040（天机改成“一个 Agent + 11 个方法 skill”，老师的 11 个授权方法包整包原样并入），以及原排在 v0.4.4、没有单独发版的三条修复：R-038（流程选题和开头接进写稿任务）、R-039（私密原文拦截改准）、R-037 第 4 条（knowledge read 一次读多节）；另有 R-041（定位较长时 platform init 崩溃）。数据格式没有改，仍是 schema 0.3：0.3 的工作区不需要迁移。原版和本地知识库版同一个版本号。

### 变更

- 方法 skill（R-040）：
  - 技能目录里天机本体 `vv-content-workbench` 旁边多 11 个 `tianji-*`。每个由一份短入口 `SKILL.md`、关闭 Codex 自动调用的 `agents/openai.yaml` 和 `orig/`（老师原包整包）组成。
  - 原包由开发仓库的 `tools/import_originals.py` 从原材料只读导入，只做本人定下的机械改动：老师名字换成 VVAI；原技能标识 an-* 换成 tianji-*（含定位报告模板和风格存档里两处不是技能名的旧标识）；按各包 `source-map.json` 去掉文件名水印；原包入口 `SKILL.md` 改名 `orig/METHOD.md`、`agents/openai.yaml` 改名 `openai.original.yaml`；四类存档脚本（10 份）换成拦截桩；指向原包入口和总规则的链接改到新位置；包内旧版总规则副本顶部加一行说明。每个文件的原始哈希、导入后哈希和做过的改动记在开发仓库 `docs/内部/原包锁定.json`（不分发）。
  - 总规则改名《VVAI创作方法项目规则》，放在天机本体 `references/方法总规则.md`。
  - Claude Code 的 Agent 文件 `agents/tianji.md`：只用于 `claude --agent tianji` 开主会话，正文写明不接受子 Agent 委派。Codex 本轮不装 Agent 文件。
- 引擎（R-040）：
  - 新增 `scripts/family.py`、`knowledge/family.json`：登记 11 个成员和它们对应的方法目录模块；原包 186 份 Markdown 按字符位置切成 1418 节（没有 `##` 的整篇一节，超过 1800 字的按 `###` 或段落再切），17 份内容相同的公共文件只收第一份。索引里的 `family:<成员>/orig/<文件>` 只能解析到登记过的兄弟 skill 文件夹。
  - `common.workspace_root` 也拒绝放在任何方法 skill 里的工作区。
  - 原包示例和案例（文件名或标题带示例、案例）读成证据时 `permitted_uses` 只有 analysis、personalization，不带 public_content；新证据回执不能自称有公开授权；正文连续 24 字照搬会被拦。
  - 方法卡只放原包入口（METHOD.md）那几节，排在 VV 方法之后；搜索结果里原包最多占一半；`knowledge bundle` 认得原包其余章节的已读证据。`modules list` 每个模块多 `skill`、`skill_dir`。
  - 第一批改写版 M07–M11 退役：`knowledge/07`–`11` 删除，`knowledge/index.json` 的 `retired` 把旧 ID 指到原包入口第一节，`read-method` 读旧 ID 时带 `retired_from`；引用退役文档的旧平台档案照常通过 schema 校验；`knowledge bundle` 把旧证据算到新章节上。四份模块手册（道具、情境、升华、Vlog）保留，只把“读哪里的方法”改成指向原包。
  - `doctor` 多两项：`knowledge.family`（每个方法 skill 是否在、清单是否对得上；缺了只影响对应方法，不影响 local_ok）和 `workspace_instructions`（工作区 CLAUDE.md / AGENTS.md 是不是不知道方法 skill 的旧版；`init` 不覆盖本人改过的说明）。
  - context 超预算时，方法卡先去掉次要字段，最后才整张删除。
- 打包和安装（R-040）：
  - `release-files.json` 加 `family`（每个方法 skill 的文件清单）；`root_files` 加 `agents/tianji.md`、`tests/test_family.py`。每个方法 skill 生成自己的 `package-manifest.json`；天机本体清单多 `family` 和 `agent_sha256`。
  - 安装包内目录压平成 `skills/<名字>/`，只有 Codex 插件源码 zip 保留插件目录。WorkBuddy zip 里每个 skill 一个顶层文件夹。
  - 唯一放行的非文本文件是 `tianji-vlog/orig/assets/storyboard-realistic.html`（三镜风格样张），打包时检查不含脚本、事件属性和外部链接。
  - 安装器整组：同一宿主的天机本体、11 个方法 skill 和（Claude Code）`~/.claude/agents/tianji.md` 先在一个和正式目录结构相同的暂存目录里装好、跑通自检，再一起切换；旧的整组移进同一个备份（仍是 `vv-content-workbench.previous-<时间>-<随机>`，里面分 `skills/`、`agent/`），任一步失败全部退回；Windows 上替换遇到占用时短暂重试。
  - 预检阶段就停下、什么都不改的情况：技能目录里有不是天机登记的同名 `tianji-*`；`tianji.md` 不是天机装的，或是天机装的但被改过。旧版登记过、新版不要的成员移进备份。
  - 同一宿主上原版和本地知识库版不再并存：装着另一版时退出码 6，加 `--switch-edition`（PowerShell `-SwitchEdition`）后另一版整组移进备份。`Install-Codex.ps1` 认新的 `skills` 目录。
- 创作流程接写稿任务（R-038）：新命令 `candidates promote --group --task --stage topic|hook`；`candidates reopen`、`candidates save --replaces` 把关联任务标成要复核；两条主线 `flow start` 可带 `--task-id` 或 `--platform`、`--purpose`；`flow end` 时没带进任务给提醒；网页首页三块显示流程和候选组。
- 私密原文拦截（R-039）：未公开的事实和本人原话，去空格标点后 6 字起查，整句或 24 字滑窗都拦；不到 6 字的事实只拦引用它的声明；context 拿掉定位或任务时写 `withheld`。
- 一次读多节（R-037 第 4 条）：`knowledge read --input`，最多 10 处，一次提交，全有或全无。
- 平台建档（R-041）：`platform init` 读完整定位，不走上下文预算。
- 文档：两份工作区说明模板加“天机的方法 skill”一段；`00_安装与开始使用.md`、CHANGELOG。
- 分发清单：新增 `scripts/family.py`、`knowledge/family.json`、`references/方法总规则.md`、`agents/tianji.md`、`tests/test_family.py` 和 11 个方法 skill；删除 `knowledge/07`–`11`；归档 v0.4.3 的测试与发布报告。

### 结果

自动测试 204 组：通过 204，失败 0，跳过 0；测试时间 2026-11-28T14:54:41.698570+00:00，Windows 11（10.0.26300），Python 3.12.14，PowerShell 5.1.26100.9818（本机没有 PowerShell 7）。比 v0.4.3 多 17 组：R-040 方法家族 9 组（原包和锁定文件逐字节核对，本机有原材料时重新导入比对；没有老师名字、旧标识和水印，拦截桩拒绝运行；索引覆盖全部成员；`family:` 路径跳不出去；工作区不能放进方法 skill；示例照搬被拦；退役 ID 能转到原包；方法卡和搜索能到原包）、整组安装 3 组（冲突和换版、中途失败全部退回、包内路径长度）、R-038 2 组、R-039 2 组、R-037 1 组、R-041 1 组，另把 R-027 第一批的方法测试改成检查退役后的状态（少了 1 组，合计净增 17）。

开发中整套运行时修过的问题：原包上千节占满搜索前 30 名，同步来的飞书资料被挤出（改成原包最多占一半）；本地版 1024 字预算下放不进方法卡（改成先去掉次要字段）；`read_method` 改读法后，测试里替换的技能目录不再生效（本体文件仍按原来的位置读）；几处安装测试还按“技能目录里只有一个文件夹”和旧的备份结构检查。

本地版测试 188 组：通过 188，失败 0，跳过 0（原版测试 164 组原样在本地版上跑，加本地版自己的 24 组）。网页测试 127 组全部通过（`reports/v0.5.0-web-tests.json`）。

验收矩阵 A01—A64 按同一映射规则用本次测试结果重算：40 项通过，24 项仍含未执行的宿主、语义或原生部分（NOT_TESTED），0 项失败。

### 已实际验证的范围

- 自动测试：全部在临时合成工作区运行，PowerShell 测试用 Windows PowerShell 5.1 实际运行 `Install-Codex.ps1`、`Install-Claude.ps1`。
- 开工前真机预检（`reports/r040-precheck.md`）：Claude Code 不会把子文件夹里的 `SKILL.md` 当成单独的 skill。
- 构建和装机结果见 `reports/v0.5.0-install-verification.md`。

### 未测（NOT_TESTED）

- Codex 会不会递归扫子文件夹里的 `SKILL.md`、多装 11 个关闭自动调用的 skill 后技能列表会不会挤掉别的：本机没有 `codex` 命令行。原包入口已改名 `METHOD.md`、`openai.yaml` 已改名，就算会扫也扫不到。
- Claude Code 桌面端和命令行里 `tianji.md` 只通过 `--agent` 生效、不被当子 Agent 委派。
- 真机单独调用方法 skill 时，模型确实走 `workbench.py`、不另写定位报告或风格档案文件。
- 用户名带空格时 `${CLAUDE_SKILL_DIR}` 路径正常执行。
- PowerShell 自动安装 Python 的分支；双击 `双击安装.bat`；macOS 和 Linux；PowerShell 7；飞书真实联网读取（本版未重跑）。

### 已知限制

- 原包方法按关键词和模块的任务类型进候选，没有语义检索；方法卡只给入口，其余章节要宿主按入口指引读。
- 原包里的示例只当写法参考，引擎靠 24 字滑窗拦照搬，改写过的近似照搬拦不住，仍要本人审阅。
- R-037 其余几条（确认一步写入、参数统一、`modules guide`）和改 schema 的那批顺延 v0.6.0。
- 原地改旧快照又把大小和修改时间改回原样，只有 `doctor` 能发现（v0.4.2 起）。

### 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [验收矩阵 A01—A64](acceptance-matrix.json) · [原生宿主清单](native-host-checklist.md) · [v0.4.3 报告](v0.4.3-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。demo-results.json 和模块操作演示.md 是 v0.2.0 的合成演示，本版未重跑。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

# 天机 Agent 化重构方案（草案，待本人确认）

> 2026-12-06 补记：R-044 起方法 skill 不再有 `orig/`、锁定文件和导入工具，方法正文和天机接线合成一个 `SKILL.md`，是 VV 自己的版本。本文里关于 `orig/` 原样搬运和哈希锁定的部分只作历史留档，见 `需求池.md` 的 R-044。

- 日期：2026-11-28
- 对应需求：R-040（见 `需求池.md`）
- 状态：方案阶段。本人确认范围和版本号之前，不改 `source/` 和 `local-edition/`。
- 审核：Antigravity 已独立审核（2026-11-28）。意见、回应和修订要点见第 11 节；和第 4–10 节不一致的地方以第 11.2 节为准。报告原文在 `scratch/antigravity-review-r040.md`。

## 0. 一句话

把天机从“一个大 skill”改成“一个天机 Agent + 一组能单独跑的方法 skill”。天机 Agent 负责记住本人、管档案、调度；11 个授权方法包整包原样放进各自的 skill，VV 自己的 6 份方法也各给一个入口。学员仍然只装一个安装包，安装器一次把整组装好。

---

## 1. 本人这次的要求（2026-11-28）

1. 原方法包整包复制，示例和案例都搬过来，例子保持原样，不再改写或自拟。
2. 天机不是一个 skill，而是一个 Agent，可以调用里面任何 knowledge。“定位与受众”“Vlog 设计”这些，每个都应该是能单独跑的 skill。现在 skills 目录里只有一个 `vv-content-workbench`，没有体现这个概念。
3. 方案要请 Antigravity 独立分析一遍，再定最好的办法。

---

## 2. 现状

### 2.1 现在装上以后是什么样

| 宿主 | 安装位置 | 用户看到的 |
|---|---|---|
| Claude Code | `%USERPROFILE%\.claude\skills\vv-content-workbench\` | 只有 `/vv-content-workbench` 一个 |
| Codex | `%USERPROFILE%\.agents\skills\vv-content-workbench\` | 只有 `$vv-content-workbench` 一个 |

skill 里面装了所有东西：

- `SKILL.md`：一个总入口，按需求跳到 17 个模块手册（`references/modules/*.md`）。
- `knowledge/00–11`：00 是导航；01–06 是 VV 自己的方法（定位与受众、小红书、选题与素材、抖音、视频脚本、朋友圈与私域）；07–11 是 R-027 第一批改写并入的 5 个授权方法（道具、情境、升华、Vlog、开头十六法）。示例全部是自拟的。
- `scripts/workbench.py`：引擎。records 是事实源，所有写入都走业务命令。
- `assets/module-catalog.json`：11 个授权方法的目录（`modules list`）。只有结构信息，没有正文。

源码目录其实已经是 Codex 插件的样子：`source/codex/vv-content-workbench/.codex-plugin/plugin.json` 里写的是 `"skills": "./skills/"`，只是 `skills/` 下面只有一个 skill。

### 2.2 打包和安装的约束（代码里强制检查）

- `source/release-files.json` 的 `files` 只描述一个 skill 目录，`build_release.py` 要求这个目录里的文件和清单完全一致。
- 分发文件类型只允许 `.py .md .json .yaml`。
- `install.py` 只装一个文件夹（`NAME`），先在旁边暂存，校验 `package-manifest.json`，再整体替换；旧版本移到备份，只留 2 份；指定了工作区就先备份 records 再迁移，失败全部还原。
- 本地版由 `local-edition/derive.py` 从原版生成：技能名换成 `vv-content-workbench-local`，去掉飞书连接，加随包知识库（26MB）。原版测试在本地版上原样跑。

### 2.3 授权方法包现在并到哪一步了

| 原包 | 中文名 | 原版本 | 文件数 | 大小 | 现在的状态 |
|---|---|---|---|---|---|
| an-deep-positioning | 深度定位 | 1.11.1 | 20 | 263KB | 没并（R-027 第三批） |
| an-language-style | 语言风格 | 1.5.15 | 18 | 188KB | 没并（第三批） |
| an-topic-recommendation | 选题日报 | 1.10.3 | 26 | 214KB | 没并（第二批） |
| an-personal-ip | IP人设视频全流程 | 1.12.0 | 36 | 336KB | 没并（第二批） |
| an-marketing | 引流获客视频全流程 | 1.14.0 | 39 | 370KB | 没并（第二批） |
| an-opening-design | 开头处理 | 1.4.0 | 9 | 48KB | 改写成 M11，例句全换自拟 |
| an-prop-design | 道具设计 | 1.4.1 | 8 | 41KB | 改写成 M07，`示例.md` 没搬 |
| an-situation-design | 情境设计 | 1.4.1 | 14 | 103KB | 改写成 M08 |
| an-content-uplift | 内容升华 | 1.2.4 | 11 | 65KB | 改写成 M09，`示例.md` 没搬 |
| an-vlog-design | Vlog设计 | 1.10.0 | 17 | 3.28MB | 改写成 M10，HTML 故事板模板和 `worked-example.md` 没搬 |
| an-video-analysis | 视频分析 | 1.5.7 | 33 | 490KB | 没并 |
| 总规则 | 《……创作方法项目规则》 | — | 1 | 78KB | 摘了部分规则 |

合计 231 个有效文件，约 5.4MB（其中 HTML 3MB）。另有带“(1)”的重复副本和 `.DS_Store`，没用。

原包之间的关系：

- 5 个包各带一份完全相同的 `audience-context.md`。7 个包各带一份相同的 `positioning-report-views.md`。`positioning_context.py`、`project_state.py` 也是几份一模一样的拷贝。
- 原包互相调用，比如 IP 第 7 站、获客第 8 环节调 `an-opening-design`，正文里写 `$an-xxx` 的地方有一百多处。
- 原包有自己的一套存档：`positioning/定位报告.md`、`style-memory/profile.md`、`创作成果/01_选题/…`，以及 `session_store.py`、`style_store.py`、`project_state.py` 三个存档脚本。这和天机“records 是事实源”冲突。

### 2.4 R-027 原来的约定和这次要求的冲突

R-027（2026-11-24）写的是：不作为独立技能分发，改写成天机自己的模块手册；技能列表里只出现天机一个；分发内容不出现老师名字和原技能标识。

这次本人要求整包原样、每个方法一个独立 skill，和 R-027 的第 1 条、场景里的“技能列表只出现天机一个”正面冲突。**以这次为准。** 取舍：

| R-027 原约定 | 这次的处理 | 理由 |
|---|---|---|
| 改写成天机的模块手册 | 不再改写。原包原样放进各自的 skill，天机只在外面加一层薄的“接入说明” | 本人要求原样；改写的成本高，老师更新后也难跟 |
| 技能列表只出现天机一个 | 列表里出现天机和各方法 skill，名字都用“天机·”开头，看得出是一家的 | 本人要求每个方法能单独跑 |
| 不出现原技能标识 | 技能名换成 `tianji-*`，原包里引用别的原包的写法机械替换（冲突 C3，待本人定） | 两个同名 skill 会互相干扰；也避免学员以为要另装原包 |
| 不出现老师名字 | 建议照旧：只把名字机械替换成“VVAI”，其余逐字不动（冲突 C2，待本人定） | 授权时老师说不署名 |
| 示例全部自拟 | 改成原样搬原示例；第一批的自拟示例退役 | 本人要求 |
| 第二、三批的分批计划 | 作废，11 个包这次一起原样并入；需要改 schema 的结构化部分（13 项定位报告、风格档案字段化）另排 | 原样搬不需要等 schema |
| “两套各半”（天机开头公式和十六法各出一半） | 保留在天机写稿链里；单独跑“开头处理”时照原包，十六法每法三案 | 这是本人 2026-11-24 确认的天机规则，不是改写原包 |
| 经历检查只提醒不拦截 | 保留，并扩到所有方法 skill | 和原包“材料保真”的意思一致 |

---

## 3. 两个宿主能怎么承载“Agent + 多个 skill”（2026-11-28 查证）

查证方式：Claude Code 官方文档（code.claude.com），Codex 官方文档（learn.chatgpt.com）加 openai/codex 源码。标“未证实”的没在文档里找到。

| 能力 | Claude Code | Codex |
|---|---|---|
| 个人 skill 位置 | `~/.claude/skills/<名字>/SKILL.md` | `~/.agents/skills/<名字>/SKILL.md` |
| skill 找到自己的目录 | 有变量 `${CLAUDE_SKILL_DIR}` | 没有变量，模型知道自己读的 SKILL.md 路径 |
| 同级 skill 共用一份脚本 | 文档没写，但只是读一个路径，可行（未证实为官方用法） | 同左 |
| 自定义 Agent | `~/.claude/agents/<名字>.md`。frontmatter 有 `skills`（启动时预载 skill 全文）、`tools`、`model`、`memory` 等。`claude --agent 名字` 或 settings 的 `"agent"` 让整个主会话就是这个 Agent（桌面版 Code 页是否支持未证实） | `~/.codex/agents/*.toml`，必填 `name`、`description`、`developer_instructions`。用自然语言叫它，或者由 AGENTS.md、skill 说明要求委派 |
| 子 Agent 能不能和本人多轮对话 | 不能。子 Agent 在自己的上下文里跑完，只交回一份结果 | 同左 |
| 插件 | `.claude-plugin/plugin.json` + `skills/` + `agents/` + hooks + MCP。skill 显示成 `/插件名:skill名`。不需要网上的商店：`claude plugin marketplace add <本地目录>` 加 `claude plugin install 名字@商店 --scope user`，都能非交互运行。需要 `claude` 命令在 PATH 上 | `.codex-plugin/plugin.json`（新格式是根目录 `plugin.json`）+ `skills/`，显示成 `插件名:skill名`。本地安装要写 `~/.agents/plugins/marketplace.json`；**插件不能带 agent** |
| skill 列表长度 | 每个 skill 的说明最多显示 1536 字；整个列表有预算，超出时截短说明 | 整个列表最多占上下文的 2%（不知道窗口大小时按 8000 字）。超出时先截短说明，**再丢掉一些 skill** |
| 不让模型自己调起 | SKILL.md 写 `disable-model-invocation: true`，但这样子 Agent 也不能预载它 | `agents/openai.yaml` 写 `allow_implicit_invocation: false`，`$名字` 仍可调 |

两点结论会影响设计：

1. **“天机 Agent”不能做成子 Agent。** 采访每次只问一个问题，选题、开头都要本人挑，这些都要和本人多轮对话。子 Agent 做不到这一点。所以“天机 Agent”必须是**主会话本身**，子 Agent 只能干一次性、不用问人的重活（批量分析视频、联网查热点）。
2. **skill 列表放不下太多。** 本人机器上 Claude Code 已有 80 多个 skill，Codex 有 32 个。再加 18 个，Codex 可能会丢掉一些。方法 skill 的说明要短，而且要有办法不依赖列表也能找到它们（见 4.3）。

---

## 4. 三个可选架构

### 方案 A：一个 skill 不动，里面加原包和 Agent 定义

`vv-content-workbench` 里加一个 `originals/` 目录装 11 个原包，再装一个 `~/.claude/agents/tianji.md`。

- 好处：改动最小；安装器、白名单、本地版生成基本不动。
- 坏处：**没满足本人第 2 条**。skills 目录里还是只有一个，没有一个方法能单独调用。
- 结论：只作对照，不推荐。

### 方案 B：技能家族（推荐）

一个安装包里有一组 skill，安装器把它们一起装进宿主的个人 skills 目录，并排放着：

```
.claude\skills\                          （Codex 是 .agents\skills\，内容一样）
  vv-content-workbench\                  天机本体：引擎、档案、调度、总规则、VV 知识库
  tianji-positioning\                    天机·深度定位        ← an-deep-positioning 整包
  tianji-language-style\                 天机·语言风格        ← an-language-style
  tianji-topic-daily\                    天机·选题日报        ← an-topic-recommendation
  tianji-ip-flow\                        天机·IP人设视频全流程 ← an-personal-ip
  tianji-marketing-flow\                 天机·引流获客视频全流程 ← an-marketing
  tianji-opening\                        天机·开头处理        ← an-opening-design
  tianji-prop\                           天机·道具设计        ← an-prop-design
  tianji-situation\                      天机·情境设计        ← an-situation-design
  tianji-uplift\                         天机·内容升华        ← an-content-uplift
  tianji-vlog\                           天机·Vlog设计        ← an-vlog-design
  tianji-video-analysis\                 天机·视频分析        ← an-video-analysis
  tianji-audience\                       天机·定位与受众      ← VV 01
  tianji-xiaohongshu\                    天机·小红书内容      ← VV 02
  tianji-topic-material\                 天机·选题与内容素材  ← VV 03
  tianji-douyin\                         天机·抖音短视频      ← VV 04
  tianji-video-script\                   天机·视频脚本与制作  ← VV 05
  tianji-moments\                        天机·朋友圈与私域    ← VV 06
.claude\agents\
  tianji.md                              天机 Agent（Claude Code 专属）
.codex\agents\
  tianji.toml                            天机 Agent（Codex 专属）
```

- 好处：两个宿主装法完全一样，都是官方写明的个人目录，不依赖 `claude` 或 `codex` 命令行，桌面版也能用。skills 目录里一眼看得见每个方法。每个方法 skill 都是一个完整的文件夹，拷走也能单独用（没有天机时只在对话里交付）。
- 坏处：安装器要从“装一个文件夹”改成“装一组”，备份、回滚、删掉旧版多出来的 skill 都要按组处理。列表里多 18 项。
- 和插件的关系：源码按插件的样子摆（见第 6 节），以后要做插件（方案 C）不用再搬一次。

### 方案 C：插件

Claude Code 做成插件 `tianji`（skill 显示成 `/tianji:prop` 这样），Codex 做成插件。

- 好处：列表里按命名空间成组，看起来最像“一个整体”；宿主自己管更新和卸载。
- 坏处：
  - Claude Code 要用 `claude plugin …` 命令安装。学员如果只装了桌面版、PATH 上没有 `claude`，就装不上。桌面版 Code 页加载插件的情况没证实。本地目录商店的插件“就地加载”，安装器还得找一个固定的地方长期放源码。
  - Codex 插件**不能带 agent**，天机 Agent 还是得另外装；Codex 插件的本地安装命令有一部分只在源码里，文档没写。
  - 老用户升级时，旧的 `skills\vv-content-workbench` 必须先挪走，否则同一个天机会加载两份。
- 结论：现在不做默认装法。放到 R-019 / R-020（子 agent 层、MCP 壳）一起做，作为 Claude Code 的可选装法。

### 对比

| | A 一个 skill | B 技能家族（推荐） | C 插件 |
|---|---|---|---|
| 满足“每个方法单独跑” | 否 | 是 | 是 |
| 满足“天机是 Agent” | 部分 | 是（见第 5 节） | 是（Codex 的 agent 另装） |
| 学员只装一个包 | 是 | 是 | 是 |
| 依赖宿主命令行 | 否 | 否 | 是 |
| 两个宿主装法一致 | 是 | 是 | 否 |
| 安装器改动 | 小 | 中 | 大 |
| 已知风险 | 不满足要求 | 列表变长；成组回滚 | 桌面版、PATH、Codex 命令未证实 |

---

## 5. 推荐方案 B 的细节

### 5.1 “天机 Agent”由三层组成

**第 1 层：工作区里的天机（两个宿主都适用，核心）**

`init` 写的工作区说明（`CLAUDE.md` 给 Claude Code，`AGENTS.md` 给 Codex）升级成“在这个文件夹里你就是天机”。里面写：

- 天机是谁，核心边界是什么。
- 一张路由表：本人说什么就用哪个 skill，比如“帮我定位”用 `tianji-positioning`，“设计个开头”用 `tianji-opening`，“整条 IP 视频”用 `tianji-ip-flow`。
- 先用 `vv-content-workbench` 取档案和上下文。

本人打开自己的工作区，这个会话就是天机，可以和本人多轮对话，随时调用任何一个方法 skill。

已有工作区的说明文件**不覆盖**（本人的真实工作区 CLAUDE.md 是手写的）。`doctor` 发现说明是旧版时提示；天机向本人展示新的那一段，本人同意后再追加。

**第 2 层：天机本体 skill `vv-content-workbench`（调度和档案）**

- 技术名不改，显示名是“天机”（2026-11-24 的命名规则）。
- 负责：引擎和 records、采访建档、三维授权、平台档案、收藏箱、留言箱、创作流程和候选、导出门禁。
- 新增**调度**：`modules list` 每一项多带 `skill`（技能名）和 `skill_dir`（相对位置）。天机做两条主线时按站调用对应方法 skill，例如 IP 主线第 7 站读 `tianji-opening`。
- “调用任何 knowledge”：引擎的知识索引覆盖所有方法 skill 里的原包文件（5.4 节），`knowledge search / read / bundle` 能搜到、读到每个原包的每一节。
- 总规则（原《……创作方法项目规则》）放在天机本体 `references/方法总规则.md`，管“按需求选哪个方法”“两种节奏”“局部任务边界”。

**第 3 层：宿主专属的 Agent 定义（可选，加分项）**

- Claude Code：`~/.claude/agents/tianji.md`。`skills:` 预载 `vv-content-workbench`。本人可以用 `claude --agent tianji` 让整个会话就是天机，工作区之外也能用。
- Codex：`~/.codex/agents/tianji.toml`，`developer_instructions` 写同样的调度规则。
- 两个“干重活的帮手”放第二步再做：视频分析员（批量读素材出报告）、选题检索员（联网查热点核来源）。它们只交草稿回来，**写入只由主会话的天机做**，保证只有一个写入者。

### 5.2 方法 skill 的样子（以 Vlog 为例）

```
tianji-vlog\
  SKILL.md                 天机写的薄入口（约 60 行）
  agents\openai.yaml       天机写的 Codex 显示名“天机·Vlog设计”，不让 Codex 自己调起
  package-manifest.json    本 skill 的文件清单和指纹（安装器校验）
  original\                原包整包，除冲突清单里的几处外逐字节不动
    SKILL.md
    使用说明.md
    references\*.md
    assets\storyboard-realistic.html   （冲突 C1，待本人定）
    agents\openai.yaml                 原包的，放在 original 里，宿主不会读
    user_meta.json
```

薄入口 `SKILL.md` 写这些（不改写方法）：

1. **方法本体**：先完整读 `original/SKILL.md`，按原包的流程、数量、停点、交付格式和示例做。原包怎么写就怎么做。
2. **找工作区**：
   - 当前文件夹（或本人指定的文件夹）有 `.vv-workbench.json`，就是**有档案模式**。
   - 没有就是**无档案模式**：只在对话里交付，不写任何文件，并提一句可以用天机建档。原包“没有定位也能开始”的规则照旧。
3. **有档案时怎么读写 records**：只走引擎命令。
   - 引擎位置：Claude Code 是 `${CLAUDE_SKILL_DIR}/../vv-content-workbench/scripts/workbench.py`；Codex 是“本 SKILL.md 所在目录的上一级的 `vv-content-workbench/scripts/workbench.py`”。
   - 读：`context --task-type <本方法的任务类型>` 取获准的定位、受众、偏好，再按原包规定的范围用（例如开头、道具、升华只读受众，不读语言风格，原包写得很细，照原包）。
   - 读方法：`knowledge read` 登记实际读了原包哪一节（留证据）。
   - 存：候选用 `candidates save`，本人挑选用 `candidates select`（带本人原话），成稿用 `workflow add-version`，在主线里用 `flow save-station`。
4. **和原包不同、以天机为准的地方**（这一段是覆盖规则，逐条列出）：
   - 原包的存档约定一律不用：`positioning/定位报告.md`、`style-memory/profile.md`、`创作成果/…`，以及 `session_store.py`、`style_store.py`、`project_state.py`、`positioning_context.py`。读档案用 `context`，存成果用上面的命令。
   - 原包说的“其他技能”“项目规则”，在天机里分别对应 `tianji-*` 和天机本体的《方法总规则》。
   - 天机的核心边界继续有效：三维授权、私人原文不进公开稿、他人案例和原包示例不能写成本人经历、不自动发布、不后台采集。
   - 原包示例是他人案例：可以参考结构和手法，不逐字进稿（引擎的 24 字照搬检查照旧管）。
5. **交付后**：如果这次是在天机主线里被调用，把结果交回主线的那一站。

各方法对应的任务类型（登记在 `workflow-registry.json`，**不改 schema**，v0.4.0 加四个任务类型时就是这样做的）：

| skill | 任务类型 | 备注 |
|---|---|---|
| tianji-positioning | `positioning_report`（新） | 13 项报告先整篇存成一个版本；字段化放到 v0.6 改 schema 时做 |
| tianji-language-style | `language_style`（新） | 风格规则落成 `preference add`；样文按收藏箱或学习库存，按原包授权写 |
| tianji-topic-daily | `topic_daily`（新） | 三池候选存一组 `candidates save` |
| tianji-ip-flow / tianji-marketing-flow | `ip_flow` / `marketing_flow`（新） | 走现有 `flow start / save-station / advance` |
| tianji-opening | 现有 `hooks` | 单独跑时十六法每法三案；在写稿链里按“两套各半” |
| tianji-prop / situation / uplift / vlog | 现有 `prop_design` / `situation_design` / `content_uplift` / `vlog_design` | |
| tianji-video-analysis | `video_analysis`（新） | `prepare_video.py` 要 ffmpeg，没有就降级，如实说明读了哪些素材 |
| tianji-audience 等 6 个 VV 入口 | 沿用现有任务类型（positioning、writing 等） | |

**VV 自己的 6 份方法（01–06）**：正文留在天机本体的 `knowledge/`，不搬家。原因是它们是引擎知识库的一部分（原版走飞书同步，本地版走 26MB 随包导出），挪走会牵动检索、同步和基线测试。6 个 skill 只是入口：薄入口写“读 `../vv-content-workbench/knowledge/0X_*.md`，按天机流程做”。本人如果觉得 6 个太多，可以合并或不做（决定 D6）。

### 5.3 不让列表挤爆

- 方法 skill 的 `description` 控制在 80 字以内，开头都是“天机·方法名：”。
- Codex：`agents/openai.yaml` 写 `allow_implicit_invocation: false`。本人用 `$tianji-vlog` 叫，天机调度时直接读文件，不靠列表。
- Claude Code：默认允许模型自己调起（这样天机 Agent 才能预载和调用它们）。如果本人觉得会和其他 skill 抢（比如本机已有 `vv-ai-video-workflow`），可以改成只能手动叫（决定 D8）。
- 天机调度**从不依赖列表**：`modules list` 直接给出每个 skill 的文件位置。即使 Codex 因为预算丢掉了某个方法 skill，天机仍然能读到它。

### 5.4 引擎改动（不改 schema）

1. **知识索引覆盖原包**：build 时把每个方法 skill 的 `original/**/*.md` 按 `##` 标题切节，生成索引条目。ID 用 `A-<方法>-<序号>`，`file` 写成 `family:tianji-vlog/original/references/…`；`source_type` 标 `original_package`，`示例.md`、`worked-example.md` 标 `example`。`knowledge_source.py` 认 `family:` 前缀，只允许读同一套安装里的方法 skill 目录，路径不能跳出。
2. **第一批改写退役**：`knowledge/07–11` 和 `references/modules/prop-design.md` 等四份手册删掉。索引里加 `retired`：M07–M11 的旧 ID 指向新的原包章节。已有 records 里引用旧 ID 的读记录是当时读到的正文的副本，不受影响。实现时要逐个确认没有命令按旧 ID 回读正文；有的话改成先查 `retired`。
3. **`modules list`** 加 `skill`、`skill_dir`；目录加 VV 6 个入口的分组。
4. **新任务类型** 5 个（见上表），都写 `experience_check: "remind"`。
5. **`doctor`** 加一项“家族完整”：每个方法 skill 都在、版本相同、清单校验通过。缺了说缺哪个，不影响天机本体使用。
6. **工作区说明**：`init` 写新版说明；`doctor` 报告说明是不是旧版。

---

## 6. 文件和目录变化

### 6.1 源码

```
source/
  codex/vv-content-workbench/            插件根（Codex 和以后的 Claude 插件共用）
    .codex-plugin/plugin.json            "skills": "./skills/"（不变），描述改成“天机”
    skills/
      vv-content-workbench/              天机本体（原来的 skill，去掉 07–11 和四份手册，加《方法总规则》）
      tianji-*/                          17 个方法 skill（11 个原包 + 6 个 VV 入口）
    agents/
      tianji.md                          Claude Code 天机 Agent
      tianji.toml                        Codex 天机 Agent
  release-files.json                     改成按 skill 分组：{"skills": {名字: [文件…]}, "agents": […], "root_files": […]}
  build_release.py                       按组校验；每个 skill 一份 package-manifest.json；家族清单 family.json 放天机本体
  install.py                             装一组（见 6.2）
tools/import_originals.py                开发用，一次性：从原材料目录只读拷贝，按冲突清单做替换，生成锁定文件
docs/内部/原包锁定.json                  不分发：每个原文件的原始 SHA256、搬过来的路径、做过哪几处替换
docs/内部/方法来源对照.md                更新：第一批改写退役，改成原样搬运
```

### 6.2 安装器（install.py）

- 安装单位从“一个文件夹”变成“一组”：天机本体、17 个方法 skill、宿主对应的 Agent 文件。
- 每个宿主：整组在 skills 目录旁边暂存，逐个校验清单，再逐个替换；任何一个失败，这个宿主和其他宿主都退回原样（沿用现有的全有或全无）。
- 旧版本备份按组移到 `vv-content-workbench-backups\<时间>\`，里面是整组，仍然只留 2 份。
- **只删自己的东西**：旧版本有、新版本没有的 `tianji-*`，只有在旧的 `family.json` 里登记过才删；本人自己的其他 skill 一律不碰。Agent 文件同理：只有带天机标记的 `tianji.md`、`tianji.toml` 才会被替换，同名但不是天机的文件就停下报错。
- 从 v0.4.3（单个 skill）升级：旧的 `vv-content-workbench` 照旧整个移到备份，新的一组装上。schema 没变，工作区不需要迁移，只跑 `doctor`。
- **一台电脑的一个宿主只装一种版本**：原版和本地版的方法 skill 同名。装本地版时发现已装原版（看 `family.json` 的 edition），停下来说明，加 `--switch-edition` 才换。本人自己开发测试用临时 profile，不受影响。
- 路径长度检查覆盖整组。原包里最深的相对路径去掉水印后约 110 个字符，装进 `C:\Users\<名字>\.claude\skills\tianji-ip-flow\original\` 以后约 170 个字符，在 Windows 260 的限制以内。
- WorkBuddy：每个 skill 一个 ZIP，另给一个整组 ZIP；WorkBuddy 没有 agent，只靠工作区说明。

### 6.3 本地版

- `derive.json` 的取舍规则从“一个 skill 目录”扩到“整组”。方法 skill 两版内容相同，只有薄入口里引擎的位置不同（`vv-content-workbench` 换成 `vv-content-workbench-local`），用 `patches.json` 的现有机制替换。
- 随包知识库（26MB）还在本地版天机本体里，不动。
- 本地版测试照旧：原版测试原样跑，再跑本地版自己的 4 个测试文件。

---

## 7. 冲突清单（每一处都要本人定）

| # | 冲突 | 涉及 | 建议 | 不这么做的后果 |
|---|---|---|---|---|
| C1 | `an-vlog-design/assets/storyboard-realistic.html`（3MB，内嵌一张 PNG，没有脚本、没有外链）不在允许的文件类型里 | 硬性规则 2 | **开一个窄口子**：白名单只允许这一个文件是 `.html`，打包时检查它没有 `<script>`、没有外部链接、指纹和锁定文件一致 | 不放进来：Vlog 故事板照旧做不了，和“整包”不符 |
| C2 | 老师的名字出现约 28 处：总规则标题和文件名、5 个 `SKILL.md` 的 `author: …AI`、“……小课堂”、“……技能”等 | 2026-11-24 授权说不署名、来源写“VVAI 调整整理” | **只把名字机械替换成“VVAI”**，总规则改名《VVAI创作方法项目规则》；每一处替换记进锁定文件；测试扫描分发内容不出现原名 | 完全原样：分发内容里出现老师的名字，和之前的约定不一致 |
| C3 | 原技能标识 `an-*`：`name: an-xxx`，`$an-xxx` 这类互相调用一百多处，`使用说明.md` 里的“内部标识” | 原样 vs 宿主里同名冲突 | **机械替换成新名字**（`an-opening-design` → `tianji-opening` 等，一张对照表），只换标识，不动别的字 | 不换：原包里“请调用 `$an-opening-design`”在天机里找不到；如果学员另装过原包还会重名 |
| C4 | `user_meta.json`（只有 `{"name": "内容升华"}`） | 无冲突 | 原样放在 `original/` 里 | — |
| C5 | 原包的 `agents/openai.yaml`（默认提示写 `$an-xxx`，有的允许模型自己调起） | 宿主可能读到 | 原样放在 `original/agents/` 里，宿主只读 skill 根目录的那份，不会读到；根目录放天机自己的一份 | — |
| C6 | 原包脚本：`session_store.py`、`style_store.py`、`project_state.py`、`positioning_context.py` 会另建一套档案；`prepare_video.py` 要 ffmpeg | “records 是事实源” | **文件原样带上，但薄入口明确不用前四个**，读写全走引擎；`prepare_video.py` 允许用（只读视频，输出到新目录，不写技能目录），没有 ffmpeg 就降级 | 拿掉：不是整包。不禁止：会出现第二份档案，和天机的授权门禁脱节 |
| C7 | **an-marketing、an-personal-ip 有 20 个文件名（含 1 个文件夹名）带资源站水印**（“【海量资源qicok.com】获取更多资源”之类，括号外还常跟着“获取更多资源”字样）。正文里引用的是干净名字，所以这些链接在原包里本来就是断的 | 分发给学员；路径过长、特殊字符 | **文件名去掉水印，恢复成正文里引用的干净名字**（这样链接反而通了）；内容不动；对照记进锁定文件 | 照搬：学员拿到的包里带资源站广告，链接也打不开 |
| C8 | 带“(1)”的重复副本、`.DS_Store` | — | 不搬 | — |
| C9 | 总规则第五、九节的文件存档约定（`positioning/…`、`style-memory/…`、`创作成果/…`） | 同 C6 | 原样保留在《方法总规则》里，天机本体的调度说明写明“存档以 records 为准” | — |
| C10 | 第一批改写版（M07–M11、四份手册、hooks.md 的改写部分）和自拟示例 | 本人这次的要求 | **退役**，以原包为准；“两套各半”这条天机规则保留 | 两套正文并存，模型不知道听哪个 |
| C11 | 原包示例是他人案例（可能有真实人物的案例） | 天机“他人案例不能回流为本人经历” | 引擎标 `example`，可以学结构和手法，不逐字进稿，不写成本人经历 | — |
| C12 | 列表变长：Claude Code 本机已有 80 多个 skill，Codex 有 32 个 | 宿主列表预算 | 说明控制在 80 字；Codex 关掉自动调起；天机调度不靠列表 | Codex 可能丢掉一部分 skill 不显示 |

**提醒本人一件事（C7 相关）**：文件名里的水印说明，这份材料在到本人手上之前经过了资源分享站。授权是老师本人给的，这一点不受影响；但建议本人向老师确认一下，手上这份是不是老师给学员的正式版本（版本号见 2.3 节的表），并按 R-027 的建议留一份老师同意的文字记录。

---

## 8. 数据格式和版本

- **不改 schema**（数据格式仍是 0.3）。新任务类型登记在 `workflow-registry.json`，成果存进现有的 tasks、versions、candidate_groups、flows。真实工作区升级时不需要迁移。
- 改的是**安装形态**：skill 列表、安装目录、Agent 文件。老用户第一次升级后会看到 18 个新入口。
- 版本号建议 **v0.5.0（天机 Agent 版）**。原定 v0.5 的 R-037、R-038、R-039 和改 schema 的那批（R-014、R-017、R-023、R-012、13 项定位报告字段化、语言风格档案）顺延到 **v0.6**。理由：这次不动数据、不碰确认和门禁，和那批互不依赖；先定好“一个 Agent + 多个 skill”的形态，那批再改接口时就不用为单 skill 做一遍、多 skill 再做一遍。
- 另一个选择：叫 v1.0。安装形态变了是个大变化，但数据没变，所以建议还是 v0.5.0。由本人定（决定 D1）。

### 8.1 老用户和真实工作区怎么升级

1. 跑新版安装器（`--upgrade --workspace <工作区>`）：
   - 旧的单个 skill 整个移到备份。
   - 新的一组装上，Agent 文件装上。
   - 工作区格式已经是 0.3，records 不动，只跑 `doctor`。
2. `doctor` 提示：
   - 工作区说明是旧版；
   - 家族完整（或者缺哪个）；
   - 旧记录里引用 M07–M11 的地方，已经由 `retired` 对应到新的原包章节。
3. 本人在新会话里说一句，天机展示新版工作区说明那一段，本人同意后追加。
4. 退回：安装器备份里有整组旧版，照旧可以恢复。

本次任务**不装机、不碰真实工作区**。上面的步骤在合成工作区里测，真实工作区等本人发版后自己决定什么时候升级。

---

## 9. 测试和白名单

**白名单（release-files.json）**

- 按 skill 分组列文件；`allowed_extra_types` 只登记 C1 那一个 HTML 文件。
- build 检查每个 skill 目录和清单完全一致、根目录 `agents/` 和清单一致。

**原版测试（`source/tests`）新增 `test_family.py`**

1. 原样：每个原包文件和 `docs/内部/原包锁定.json` 对得上，只有登记过的替换。拿不到锁定文件时（比如学员拿到的包里没有），这一项标 `NOT_TESTED`，不算通过。
2. 名字：分发内容不出现原作者名、不出现 `an-*` 标识、不出现资源站水印。
3. 薄入口：每个方法 skill 的 SKILL.md 都写了读 `original/SKILL.md`、引擎位置、覆盖规则；引擎位置在组里真实存在。
4. 索引：`knowledge search` 能搜到每个原包；`family:` 路径不能跳出家族目录；退役 ID 能找到新位置。
5. 安装：两个宿主装整组、重复安装、升级（从 v0.4.3 单 skill）、中途失败整组回滚、旧版多出来的 `tianji-*` 被删而别的 skill 不动、Agent 文件冲突时停下、原版和本地版互斥。
6. 无档案模式：不在工作区时，方法 skill 不写任何文件（用薄入口规则加引擎拒绝来测，宿主真实行为标 `NOT_TESTED`）。

**改动的现有测试**

- `test_r027_methods.py`：M07–M11 改成检查退役对应。
- `test_distribution.py`：一个 skill 改成一组。
- `test_modules.py`：`modules list` 的新字段。

**本地版测试**：derive 生成整组；原版测试原样跑；`test_installer_hosts.py` 加整组。

**只能在真宿主上验的（这轮都标 `NOT_TESTED`，发版前本人或我在真机上测）**

- Claude Code 新会话里列表出现 18 项、`/tianji-vlog` 能单独跑、`claude --agent tianji` 能用、桌面版 Code 页能用。
- Codex 里 `$tianji-vlog` 能单独跑、列表有没有因为预算丢掉一部分、`tianji.toml` 能叫起来。
- Codex 会不会把 `original/SKILL.md` 当成第二个 skill 扫进去（文档没说它会不会往下层找）。如果会，就把原包的入口文件改名，比如 `original/原包入口.md`，并在锁定文件里登记。

---

## 10. 实施步骤（本人确认后）

| 步 | 做什么 | 提交 |
|---|---|---|
| 1 | `tools/import_originals.py`：从原材料只读拷贝 11 个包进 `tianji-*/original/`，做冲突清单里定下的替换，生成锁定文件 | 1 次 |
| 2 | 17 个薄入口 SKILL.md 和 openai.yaml；《方法总规则》放进天机本体；两份 Agent 定义 | 1 次 |
| 3 | 引擎：`family:` 知识来源、索引生成、`retired`、`modules list` 新字段、新任务类型、doctor 家族检查、工作区说明 | 1 次 |
| 4 | 白名单、build、install.py 装整组 | 1 次 |
| 5 | 退役第一批改写；更新 `docs/内部/方法来源对照.md`、`docs/天机使用说明.md`、CLAUDE.md 目录地图 | 1 次 |
| 6 | 本地版：derive 规则、patches、本地版测试 | 1 次 |
| 7 | 两套测试全跑（输出到 `reports/`）；合成工作区走查；需求池标完成 | 1 次 |

不发版、不 push、不装机，除非本人另外说。

---

## 11. Antigravity 独立审核

状态（2026-11-28）：**已审核。** 本机没有 `agy`，oil-delegate 委托不了，所以由本人在 Antigravity 里按任务书 `scratch/antigravity-task-r040.md` 跑了一遍。报告原文在 `scratch/antigravity-review-r040.md`（不进 git）。

**总评**：方案 B（技能家族）能做，不换成插件；但不能按草案原样施工，要先改 4 处阻塞问题和 4 处高风险问题。

**我核对过的事实**（自己重新看过代码或重新统计过，不是照抄报告）：
- 引擎给所有方法条目写死了公开授权（`retrieval_service.py:138,171`），而 24 字照搬检查只查没有公开授权的证据（`quality_service.py:59-60`）。所以原包示例按草案并进来，照搬检查管不到。草案里“照搬检查照旧管”这句话**是错的**。
- 原包 186 份 md：24 份没有 `##` 标题，按 `##` 切共约 1,043 节（现在 99 节），47 节超过 2,500 字。
- `common.py:52-53` 的 `child()` 不允许路径里有冒号和 `..`，草案的 `family:` 写法会直接被拒。`workspace_root()` 只防工作区放进天机本体，没防放进兄弟 skill 文件夹。
- `Install-Codex.ps1:169` 包内最长路径超过 240 字符就停。路径长度的具体数字我没重算，标 NOT_TESTED，实施时由测试来卡。
- 旧平台档案里引用过 M07–M11 的会被 `schemas.py:248` 拒读；网页 `create_views.py:172-212` 写死了“知识库 M07–M10”；`test_acceptance.py:92`、`test_modules.py:28,58` 写死了 M07–M11、11 个模块、27 个任务类型。
- 11 份 `source-map.json` 都没有水印，可以拿来还原干净文件名。`an-language-style/assets/project-rules.md` 是另一份 76KB 的旧版总规则。
- 需求池里 R-037、R-038、R-039 都标着“不改 schema”，原来排在 R-027 第二批之前。

### 11.1 逐条回应

| 编号 | 审核意见（简述） | 回应 | 方案怎么改 |
|---|---|---|---|
| P0-1 | 原包示例默认带公开授权，24 字照搬检查失效 | 接受，核对属实 | 原包示例在索引里标 `source_type: example`，读取时授权只给“分析、个性化”，不给“公开使用”；示例证据不能放进稿件的 `evidence_refs`；加回归测试：读示例后正文连续照搬 24 字必须被拦 |
| P0-2 | 按 `##` 切节：24 份切不出、47 节太大被打包丢掉、节数暴涨、重复文件刷屏 | 接受 | 原包索引改按字符位置切，复用本地版 `local_library.py` 的做法：没有 `##` 的整篇算一节，太长的按 `###` 或段落再切；`A-` 前缀走“预算内摘录”；内容相同的公共文件只收一份；默认卡片只放各包主入口和核心方法，其余长参考只在带关键词搜索时出现；切好的节缓存起来，不拖慢 R-034 的提速 |
| P0-3 | Windows 默认解压会套两层目录，超过 240 字符 | 接受（具体数字 NOT_TESTED） | 安装包里的 `codex/<名字>/skills/` 压成 `skills/`，只在 Codex 插件源码包里保留原层级；skill 名缩短（见 D7）；`original/` 改成 `orig/`；加测试：模拟约 80 字符的解压前缀，包内最长路径加前缀必须不超过 240 |
| P0-4 | `family:` 和路径沙箱冲突；工作区可能落进兄弟 skill 文件夹 | 接受 | `common.py` 加一个统一的 `family_file()`：只认 `family.json` 登记过的成员名，再逐层做 `no_links()` 和 `child()` 检查，引擎和 build 共用；`workspace_root()` 和 install.py 都检查工作区不能落在整组任何一个目录里 |
| P1-1 | 原包存档脚本是真能跑的“后门”；没有工作区时会静默降级；单独跑 skill 时写档的命令链不全；引擎路径写死 | 接受 | ① 4 类存档脚本（10 份）换成同名“拦截桩”：一运行就退出（码 4），并提示改用 `workbench.py`；替换写进锁定文件（要本人定，见 D11）。② 没有工作区时，第一句必须先说明“当前目录不是天机工作区，没加载你的档案和授权边界；要用已有工作区请给路径，否则这次只在对话里交付”。③ 薄入口按顺序找 `../vv-content-workbench/` 或 `../vv-content-workbench-local/` 下的 `workbench.py`，都找不到就进无档案模式；本地版因此不用给每个方法 skill 打补丁。④ 薄入口写全最短的写档顺序：`status` → `flow start --module <id>` → `candidates save` → `workflow add-version` |
| P1-2 | Codex 的 `tianji.toml` 只是子 Agent，放全流程是错配；Claude 的 `tianji.md` 可能被当子 Agent 用；VV 6 个空壳 skill 让列表膨胀、名字易混 | 接受 | 天机 Agent 的主体就是“工作区 CLAUDE.md / AGENTS.md + 天机本体调度”；**本轮不装 Codex `tianji.toml`**；Claude `tianji.md` 的说明和正文写明“只用来以 `claude --agent tianji` 开主会话，不接受委派”；**本轮不做 VV 01–06 的 6 个入口**，先做 1 + 11 = 12 个 skill（D6 改了） |
| P1-3 | 整组安装 5 个坑：暂存目录结构不对导致自检必败、和 v0.4.3 双版并存的互斥盲区、整组“没变化”的判定、备份名不兼容清理、Windows 多次替换中途失败 | 全部接受 | 整组暂存到一个父目录，里面的结构和正式目录一样，先在暂存区跑通 `doctor` 和自检再切换；互斥检查同时看 `family.json` 和另一版本体的文件夹名，`--switch-edition` 把另一版整组移进备份；备份名沿用 `.previous-<时间>-<随机>`，里面分 `skills/`、`agent/`；所有成员先全部预检再动文件，遇到不是天机登记的同名 `tianji-*` 就停；Windows 替换失败时短暂重试；`Install-Codex.ps1` 和本地版 README 一起改。发版说明写明：从 v0.5.0 起，同一个宿主上原版和本地版不再并存 |
| P1-4 | 退役 M07–M11 有 4 处会坏：旧平台档案、进行中的旧任务、网页、两个测试 | 接受；报告里“旧快照不会坏”我也认同 | `schemas.py` 读旧记录时允许已退役的 ID，新建时只认现行 ID；`read-method` 自动转到新章节并注明 `retired_from`；`bundle` 通过 `retired` 映射认旧证据；网页 `create_views.py` 改文案；`test_acceptance.py`、`test_modules.py` 跟着改；另外跑网页测试 `tianji-workbench/tests/run_tests.py` |
| P2-1 | 冲突清单漏了 7 处 | 接受 | 新增 C13（包内旧版总规则：不进索引，文件顶部加一行指向《方法总规则》）、C14（`source-map.json`：不随包分发，由锁定文件代替）；C3 的替换表加上 `an-positioning-report`、`an-style-version`；修正跨包死链 `../安先生创作方法项目规则.md`；C7 去水印改用 `source-map.json` 作对照表，不靠正则，导入后断言全包没有断链；C2 次数按实测改成 29 处；C1 说法改为“这个 HTML 只是三镜风格样张，真做故事板还要出图工具，包会因此变大很多”；`original/SKILL.md` **这次就改名**为 `orig/METHOD.md`，`orig/agents/openai.yaml` 改名 `openai.original.yaml`，不留到发版前碰运气 |
| P2-2 | R-037/038/039 不改 schema，又是前置修复，顺延到 v0.6 是排期倒挂 | 接受 | 版本排法改成：**先出 v0.4.4**（R-038 闭合开头门禁、R-039 私密拦截、R-037 一次读多节），**再出 v0.5.0**（R-040）；改 schema 的那批进 v0.6.0。要本人定（D1） |
| P2-3 | 测试漏 5 类；有两项真机检查应在开工前做 | 接受 | 第 9 节加上：照搬门禁、大节打包和去重、解压路径长度、0 断链和拦截桩、跨目录安全和旧档兼容、网页测试。开工前做两项真机预检：Codex 多装 11 个关闭自动调用的 skill 后列表会不会挤掉别的；两个宿主会不会扫到子目录里的 `SKILL.md`（改名后仍检查 `openai.yaml`）。这两项要装到本机，需本人另外同意，否则标 NOT_TESTED |
| P3-1 | 本地版打包和 WorkBuddy 单包导入的细节 | 接受 | 第 6 步同时改 `local-edition/overlay/source/build_release.py` 和 `prepare_source.py`（多 skill、多 manifest、`family.json`、HTML 窄口子）；薄入口找不到引擎就进无档案模式 |

### 11.2 修订后的方案要点（以这里为准，和第 4–10 节不一致的地方按这里）

1. 装 **12 个 skill**：天机本体 `vv-content-workbench` + 11 个原包方法 skill。VV 01–06 暂不单独做 skill。
2. 天机 Agent = 工作区 CLAUDE.md / AGENTS.md + 天机本体调度；Claude 另有 `tianji.md`（只用于 `--agent` 开主会话）；Codex 本轮不装 Agent 文件。
3. 原包放在 `tianji-x/orig/` 下，原包入口改名 `orig/METHOD.md`；正文和示例逐字不动，只做 D2/D3/D5 定下的机械替换。
4. 4 类原包存档脚本换成拦截桩（待 D11）。
5. 原包示例只作写法参考，不带公开授权，照搬检查能管到。
6. 索引按字符位置切、去重、带摘录；`family_file()` 统一做路径检查。
7. 安装包目录压平，skill 名缩短；整组安装按 11.1 的 P1-3 做。
8. 版本：v0.4.4（R-037/038/039）→ v0.5.0（R-040）→ v0.6.0（改 schema）。待 D1。

实施步骤相应调整：第 2 步只写 11 个薄入口和一份 `tianji.md`；第 3 步加上照搬授权、切节、`family_file()`、退役兼容和网页文案；第 4 步加上目录压平和整组安装的 5 处加固；第 7 步加上 11.1 列出的测试。

### 11.3 实施记录（2026-11-28，本人确认“全按建议”之后）

先按 D1 做了 v0.4.4（R-038、R-039、R-037 第 4 条，提交 dee4493），再做 R-040。实际做法和上面写的不一致的地方：

| 地方 | 方案原文 | 实际 | 原因 |
|---|---|---|---|
| 四份模块手册（道具、情境、升华、Vlog） | 删掉 | 保留，只把“读哪里的方法”改成指向原包 | 手册里主要是天机引擎怎么存候选、在哪里等本人，原包里没有这些；方法正文已经以原包为准 |
| C14 `source-map.json` | 不随包分发 | 随包保留，只做同样的标识替换 | 原包正文里有 7 处链接指向它，不带就断链；里面的哈希记的是导入前的原包文件，锁定文件里写明了 |
| 新任务类型（5 个） | 新增 | 没加 | 11 个方法都能对上方法目录里已有的模块和任务类型，原包章节按模块的任务类型进方法卡，不需要新类型 |
| 原包章节进方法卡 | 未细说 | 方法卡只放原包入口（METHOD.md）那几节，排在 VV 自己的方法后面；原包其余章节靠关键词搜索和模块的任务类型进候选 | 不让长原包挤掉已有模块的方法卡（测试 R27M04 逐个比对过） |
| 版本号 | v0.4.4 → v0.5.0 | `version.json` 还是 0.4.3，没写 CHANGELOG 和发版报告 | 本轮不发版；改版本号、写发版记录留到发版那一步 |

没有实际验证、标 NOT_TESTED 的：Codex 会不会递归扫子文件夹里的 `SKILL.md`、多装 11 个 skill 后列表会不会挤掉别的（本机没有 `codex` 命令行，见 `reports/r040-precheck.md`）；Claude Code 桌面端和命令行里 `tianji.md` 只能通过 `--agent` 生效、不被当子 Agent 委派；真机单独调用方法 skill 时，模型是不是真的走 `workbench.py` 而不另写档案；用户名带空格时 `${CLAUDE_SKILL_DIR}` 路径能不能正常执行。这几项都要装到本机实测，留到发版前。

---

## 12. 需要本人定的事

（审核后已按第 11 节修订。）

| # | 问题 | 建议 |
|---|---|---|
| D1 | 版本号和先后 | 先出 v0.4.4（R-038、R-039、R-037 一次读多节，都不改 schema），再出 v0.5.0（R-040）；改 schema 那批进 v0.6.0。另一种做法：R-040 先做，R-037/038/039 紧跟着出 v0.5.1 |
| D2 | 老师名字（C2，实测 29 处） | 机械替换成“VVAI”，其余逐字不动 |
| D3 | 原技能标识 `an-*`（C3，含 `an-positioning-report`、`an-style-version`） | 机械替换成 `tianji-*` |
| D4 | Vlog 的 3MB HTML 故事板样张（C1） | 开窄口子只放行这一个文件。注意：它只是三镜风格样张，真做故事板还要出图工具。也可以不放，只留文字说明 |
| D5 | 资源站水印文件名（C7） | 按 `source-map.json` 恢复干净名字；另向老师确认版本 |
| D6 | VV 自己的 6 份方法要不要也各成 skill | **改为本轮不做**，先 1 + 11 = 12 个 |
| D7 | 技能名 | 天机本体保留 `vv-content-workbench`；11 个用短名：`tianji-positioning`、`tianji-style`、`tianji-topic`、`tianji-ip`、`tianji-marketing`、`tianji-opening`、`tianji-prop`、`tianji-situation`、`tianji-uplift`、`tianji-vlog`、`tianji-video` |
| D8 | 方法 skill 能不能由模型自己调起 | Claude Code 允许；Codex 关掉 |
| D9 | 装法 | 方案 B 技能家族；Claude 只加 `tianji.md`，Codex 本轮不装 Agent 文件；插件随 R-019 / R-020 再做 |
| D10 | 本轮范围 | 第 10 节 1–7 步，按 11.2 调整；子 Agent 帮手、插件、13 项报告字段化放后面 |
| D11 | 原包里 10 份存档脚本 | 换成同名拦截桩（这是对原包唯一的“非机械替换”改动，写进锁定文件）；不同意的话就原样保留，只靠说明禁止 |
| D12 | 开工前两项真机预检（要往本机装测试 skill） | 同意的话装到本机测完就删；不同意就标 NOT_TESTED，留到发版前 |

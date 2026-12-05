---
name: tianji-situation
description: 情境设计：对镜头和第三方记录两类各两个情境，选定后融进原稿。
metadata:
  display_name: 情境设计
  author: VVAI
  version: 1.4.1
---

# 情境设计

先完整读取 [情境设计方法](references/情境设计方法.md)，按其中路由读取同目录的四方案、情境卡及学生资料协议。该文件保存本包完整专业正文，支持文档全部随包提供，不只凭入口摘要开始设计。

默认交付四个完整情境：两个直接对镜头／观众说，两个与现场的人或事互动、由第三方记录。方案说明用“你”称呼创作者；方案阶段每案展示情境和目的、前因与开场、交流与拍摄关系；“前因与开场”必须附可直接使用的匹配开头，让文字本身交代处境与交流对象。四案与人群、原因、优缺点比较给完后，同轮必须主动请用户选择，并说明选后将统一开头与全文的称呼、指向和交流关系，保留原稿全部信息，交完整融合稿。明确的数量、关系和局部范围优先。

定位与风格仅按方法中的授权资料协议使用，没有档案也能开始；不扫描其他学生项目。情境设计包含选后全文融合：用户已选定且有原稿时，同轮直接交完整稿，不再询问是否改稿，不重跑四案。没有完整原稿时先给方案，结尾说明选后需提供原稿；已有稿件直接承接。明确只要方案、只诊断、继续完善某案或只改局部时遵从范围。不扩展为实际拍摄或发布。

按需使用已有观看情境、圈层信任细节与观看所得，比较观众为何愿意旁观、理解或靠近；受众层次、观看情境、观看所得和账号作用各自判断。观众在哪里看视频不等于人物在哪里拍摄，信任应落实为交流关系、行动与信息展开，不靠套黑话。无报告或新维度缺失时依现有材料继续，不增加问卷，不改变四案及人群比较；创作设定继续服从本轮意图与现有保真规则。

本技能以作者意图与表达自主性为先。尊重用户的立场、情绪、判断和表达力度；除非用户要求求证或批判，不自动纠偏、降温、平衡、道德化或强行成长、和解。普通故事、人物、对白、心理、比喻和情境可以围绕表达目的创作，无需逐项求证或标注待验证。依据要求集中于效果承诺和作为真实证明使用的案例；不得伪造研究、名言出处或实测记录来为观点背书。用户明确要求只整理原稿、只改局部或保留指定内容时仍按范围执行，不能借创作换掉作者的观点。


## 天机档案

这个方法是天机（VV 内容工作台）的一部分。个人档案只有一份，在天机的 records 里，只通过天机引擎读写。开始前先确定有没有工作区。

找引擎和工作区：

1. 天机引擎 `workbench.py`：按顺序看这个 skill 文件夹旁边的 `vv-content-workbench/scripts/workbench.py`、`vv-content-workbench-local/scripts/workbench.py`（Claude Code 里这个 skill 文件夹是 `${CLAUDE_SKILL_DIR}`，Codex 里是这个 SKILL.md 所在的文件夹）。运行时加 `-B -X utf8`，路径带空格要加引号。
2. 天机工作区：当前目录或本人给的路径里有 `.vv-workbench.json` 就是。
3. 文中的 `$tianji-…` 指天机里同名的方法 skill；《VVAI创作方法项目规则》在天机本体的 `references/方法总规则.md`。

### 有工作区：有档案模式

- 按天机本体 `vv-content-workbench/SKILL.md` 的流程走，这个方法在天机里是模块 `situation`（`modules list` 里能看到它怎么跑、要停下来让本人选的地方）。不用另外调用天机本体。
- 开始前 `status`，再 `context --platform <平台> --purpose <使命> --task-type <类型>`；`context` 的 `flows` 栏有进行中的同一件事就接着做，不重复开。
- 一件事的写档顺序：`flow start --module situation --title "<标题>"`（两条主线另带 `--task-id`，或 `--platform`、`--purpose` 同时开写稿任务）→ 每站 `flow save-station` → 要本人挑的存 `candidates save`，本人选了用 `candidates select` 带原话记下 → 选题、开头用 `candidates promote` 带进写稿任务 → 稿件 `workflow add-version` → `candidates merge` → `flow end`。读方法正文用 `knowledge read`，一次读几节用 `knowledge read --input`。
- 每条命令都带 `--workspace`；会写入的命令带 `--expected-revision`（从 `status` 或上一条回执拿）。

### 没有工作区，或找不到引擎：无档案模式

第一句先告诉本人：“当前目录不是天机工作区，没有加载你的档案和授权边界。要用已有的工作区，请告诉我路径；否则这次只在对话里交付，不写任何文件。”然后按本方法在对话里做，不建文件、不存档。

## 和天机做法不一样的地方

本方法有些做法和天机本体里同一件事的做法不一样。做的时候两边都参考，交出最完整的结果；用到下面哪一处，交付时告诉本人是哪一处、这次怎么处理的。存档只走天机：本方法里让另写本地文件或运行存档脚本的地方，内容照样做全，只是改用天机命令存。

- **定位资料从哪来**：本方法读 `positioning/定位报告.md` 全文，用第3、4项受众和需求、第5项价值、第6项真实支点、第10项关系、第13项边界（`references/student-project.md`）；天机没有这个文件，用 `context --task-type situation_design` 取 records 里本人已确认的定位（`references/modules/situation-design.md`）。这次：材料用 `context` 取，判断按本方法那几项来；没有已确认定位就按本轮材料继续，人群比较说明是基于材料的暂定判断（`references/four-situations.md`）。
- **台词的语言风格**：本方法发布用台词读 `style-memory/profile.md` 里的语言世界和有效表达偏好（`references/language-style-handoff.md`）；天机没有这个文件，台词按 `context` 返回的本人已确认偏好写（`situation-design.md`）。这次：偏好用 `context` 里的，用法照本方法：起稿就用，交付前只做局部核对，不让风格带进情节、案例和结论；方案说明和比较不模仿口吻。
- **定位和风格的维护**：本方法发现长期定位或风格有变化时，成果交完再列“原内容→建议内容”问本人，同意后改 `positioning/定位报告.md`、`style-memory/` 并留历史版本（`references/profile-updates.md`、`references/positioning-report-views.md`）；天机不写这些文件：长期表达偏好用 `preference add` 带本人原话，定位要走天机的定位流程出新定位、本人确认后 `positioning confirm` 才生效（本体 `SKILL.md`、`references/modules/positioning.md`）。这次：提议照本方法做（没变化不问，同一差异只问一次）；本人同意后按天机存，定位的改动转到深度定位（`$tianji-positioning`）去做，不在情境任务里直接改。
- **四案和比较怎么存**：本方法每案只写情境和目的、前因与开场（带能直接用的开头）、交流与拍摄关系，最后比较各自吸引谁、为什么、优缺点（`references/情境设计方法.md`、`references/four-situations.md`）；天机 `flow start --module situation` 两站，`candidates save` 写 `kind:"situations"`，columns 是 `purpose`、`opening`、`relation`，`expect` 写 `{"sections":2,"items_per_section":2,"total":4}`，比较表用 `flow save-station --station 1` 存成表格块（`situation-design.md`）。这次：对话里照本方法交全，结尾照本方法邀选；存档按天机，候选 `name` 用方案1–4，和对话里的编号对上。
- **说倾向和“你挑”**：本方法四案和比较交齐后，可以按观看价值、定位和实际条件说个倾向，但不替代完整交付（`references/four-situations.md`）；天机候选组写 `allow_delegate:true`，选定要本人原话，本人说“你挑”才用 `candidates select --delegate`（`situation-design.md`、`references/modules/creation-flow.md`）。这次：倾向可以说一句并讲清理由；选择照天机，合稿时 `candidates merge --item` 写明实际用的哪个。
- **融合稿和经历提醒**：本方法选定后同轮交完整融合稿，人物、关系、对白、过往故事都可以创作，包括第一人称，不逐项标待核实（`references/情境设计方法.md` 六条规则第6条、选定后全文情境化）；天机要 `workflow start` 开 `situation_design` 任务（不要简报），`flow link`，`workflow add-version` 存稿，设计出来的经历写成不带证据的 `personal_fact`，引擎列成 `experience_reminders`，客户或成功案例、实测背书、资历和数字没依据会被拦（`situation-design.md`）。这次：融合稿照本方法写全；存成版本后，单独一句把 `experience_reminders` 列给本人看一眼，稿子里不贴标签；然后 `candidates merge`、`flow end`。
- **情境卡和生活切片**：本方法把生活片段整理成情境卡，本人要求保存时写进本人指定的库或文件（`references/情境设计方法.md`、`references/situation-card.md` 生活切片积累模式）；天机不另建文件，本人明确要存才存成流程里的条目块（`situation-design.md`）。这次：没说存就只在对话里交；说存就用 `flow save-station` 存条目块，十二项里不知道的留空，观察记录和改编提案分开写。
- **只改一案或换一批**：本方法本人只继续完善某个方案时按这个范围做，不重跑四案（`references/情境设计方法.md`）；天机候选组存下就不能改，要换就 `candidates save --replaces <旧CAND-ID>` 另存一组，本人选过又想换要本人说重开（`candidates reopen` 带原话）（`creation-flow.md`）。这次：内容上只改那一案；存档另存一组替代旧组，其余三案原样带过去，仍是 2＋2。

## 规矩

- 本人原话、存储／个性化／公开使用三维授权、确认原话、照搬检查和导出门禁按天机。
- 本方法里的示例和案例是别人的教学例子：只当方法参考，不逐字照搬进本人的稿子，也不当成本人的经历。
- 本人没说过的经历不补编；要本人拿主意的地方停下来等本人，不替本人选。

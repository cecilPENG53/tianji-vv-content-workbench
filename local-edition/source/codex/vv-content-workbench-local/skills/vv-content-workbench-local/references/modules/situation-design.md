# 情境设计

## 解决什么
定下谁在哪、为什么此刻开口、对谁说、谁在拍。默认交4个完整情境：2个直接对镜头、对观众说，2个和现场的人或事互动、由第三方记录；每案配一段能直接用的开头，最后比较各自吸引谁、优缺点；本人选定后全文情境化，交完整融合稿。方法正文在方法 skill `tianji-situation` 里。

## 什么时候用
- 本人说“把这段口播放进情境里”“帮我设计情境”“看看这是不是只有背景”“帮我找黄金情境”，或网页“创作”页发来情境设计的留言。
- 单纯换背景、没有情境目标的润色、视觉特效不用。两条主线里不自动加情境。

## 要本人给什么
一个观点、一段稿子、一个生活片段或已有拍摄方案。知道人数、地点、设备和不想出现的元素时一起给；不让本人填十二项表，也不要求先完成定位。本人当轮指定数量、表达关系、全部单人可拍、只诊断、只整理切片时按本人的范围。

## 先读方法
1. `context --workspace <W> --platform <平台> --purpose <使命> --task-type situation_design`：取定位材料（情境设计读定位的完整内容，从中用受众、身份、关系、素材、场地和表达边界）和方法卡。
2. 方法正文读方法 skill `tianji-situation` 的 `SKILL.md`，再按它的指引读需要的文件；它和天机做法不一样的地方，按那份 `SKILL.md` 里“和天机做法不一样的地方”一节处理。要登记成证据就用`knowledge bundle --task-type situation_design ...`和`knowledge read`读方法卡上的 `A-situation-…` 节（一次读几节用`knowledge read --input`）。方法卡没读不算用过；方法里的示例只学写法，不照搬。
3. 发布用的台词（开头文案、融合稿）按`context`里本人已确认的偏好写；方案说明和比较不模仿口头禅。

## 交什么、在哪里等本人
1. `flow start --module situation --title "<这件事>" --station "四个情境与比较" --station "选定后的完整稿"`。
2. 第1站存候选组：
   ```json
   {"kind":"situations","title":"2 个对观众说 + 2 个第三方记录","allow_delegate":true,
    "columns":[{"key":"purpose","label":"情境和目的"},{"key":"opening","label":"前因与开场"},{"key":"relation","label":"交流与拍摄关系"}],
    "sections":[{"n":1,"name":"直接对镜头、对观众说","items":[{"name":"方案1","fields":{...}},{"name":"方案2","fields":{...}}]},
                {"n":2,"name":"现场互动、第三方记录","items":[{"name":"方案3","fields":{...}},{"name":"方案4","fields":{...}}]}],
    "expect":{"sections":2,"items_per_section":2,"total":4}}
   ```
   每案只写这三项；“前因与开场”里必须有能直接用的匹配开头。不写推进收尾、拍摄条件和事实边界。
3. 人群比较用`flow save-station --station 1`存成表格块：`{"type":"table","title":"四个情境比一比","columns":["方案","更可能吸引谁及原因","优点","缺点"],"rows":[...]}`。
4. 在对话里同一轮主动请本人选编号，说明选后会统一开头和全文的称呼、指向、时间和交流关系，不删原有信息，交完整融合稿。没有完整原稿时说明选后要原文。
5. 本人选定：网页点选，或`candidates select --group <CAND-ID> --item <候选ID> --quote "<本人原话>"`。

## 选定后怎么存
1. `workflow start --input {"task_type":"situation_design","mode":null,"platform":"<平台>","purpose":"<使命>"}`（不需要简报），`flow link --id <FLOW-ID> --task-id <任务ID>`。
2. 按方法的全文情境化要求写完整融合稿：保留原稿全部信息、数字、条件、例子、观点和情绪力度，让开头进入关系、整篇留在关系里。`workflow add-version`保存；为情境设计的人物经历、过往故事写成`claims`里的`personal_fact`、不带证据，引擎列进`experience_reminders`。
3. `candidates merge --group <CAND-ID> --version-id <版本ID>`，`flow advance`，存一句完成说明，`flow link --version-id <版本ID>`，`flow end`。

## 经历提醒
- 情境设计允许创作人物、关系、对白、心理、过往故事和事件结果，包括第一人称叙述。交稿时把`experience_reminders`列给本人看一眼，不拦截；这些经历不写回档案当事实。
- 当真实证明用的内容照旧要依据：效果承诺、客户或成功案例、实测背书、资历和数字，没有依据引擎照样拦。

## 不能做什么
- 不能四案全对观众说或全是第三方记录；不能把固定机位自拍冒称第三方记录；第三方记录不默认偷拍。
- 方案说明和比较不能把创作者写成“他／她”，一律用“你”。
- 不能交一个详案加三个标题；不能只换地点、机位、道具或台词凑差异。
- 不能用“更容易爆”承诺流量，不编年龄性别标签和转化比例。
- 不能只换第一句就贴回脱离情境的正文；不能删减原稿信息。
- 不扩展成实际拍摄、生成视频或发布，不自动建素材库。

## 保存与续接
同道具设计：流程、候选、选择和版本都在工作区 records 里，写入命令带`--expected-revision`。整理生活切片时，本人明确要求保存才存，可以存成一条流程的条目块。

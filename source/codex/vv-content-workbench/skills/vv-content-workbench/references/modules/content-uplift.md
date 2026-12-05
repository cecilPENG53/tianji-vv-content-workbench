# 内容升华

## 解决什么
给写好的文案补金句和理论拔高：按原文位置列出可以补的话（理性位置给理性金句和理论拔高，感性位置给感性金句，多用有递进的排比），问本人采用哪些、修改哪些，确认后融进原文交完整稿。方法正文在方法 skill `tianji-uplift` 里。

## 什么时候用
本人说“帮我升华一下”“补几句金句”“加深一下观点”“哪里可以补”，或网页“创作”页发来内容升华的留言。收到文案就处理，不展示模式菜单，不先问受众、数量或风格；当前没有文案时只请本人发来。

## 要本人给什么
一篇文案或明确的一段；本人可以限定只补理性、只补感性、只改某段、少用排比、只列几处。

## 先读方法
1. `context --workspace <W> --platform <平台> --purpose <使命> --task-type content_uplift`；只用定位里和观众有关的部分。不读语言风格偏好，新增的金句、理论段和整合稿都不套个人口吻；本人本轮明确的语气要求照用。
2. 方法正文读方法 skill `tianji-uplift` 的 `SKILL.md`，再按它的指引读需要的文件；它和天机做法不一样的地方，按那份 `SKILL.md` 里“和天机做法不一样的地方”一节处理。要登记成证据就用`knowledge bundle --task-type content_uplift ...`和`knowledge read`读方法卡上的 `A-uplift-…` 节（一次读几节用`knowledge read --input`）。方法卡没读不算用过；方法里的示例只学写法，不照搬。

## 交什么、在哪里等本人
1. `flow start --module uplift --title "<这篇稿>" --station "补充建议" --station "整合后的完整稿"`。
2. 第1站存候选组。每个补充位置是一个 section，锚点（原文里真实存在的片段）放在 section 的 lead；这个位置的理性金句、理论拔高、感性金句各是一个候选，这样本人可以只采用某一项：
   ```json
   {"kind":"uplift","title":"按原文位置的补充，可以选几项","multiple":true,
    "columns":[{"key":"text","label":"补充"}],
    "sections":[{"n":1,"name":"位置1","lead":[{"label":"在这句之后","text":"<原文片段>"}],
                 "items":[{"name":"理性金句","fields":{"text":"..."}},{"name":"理论拔高","fields":{"text":"..."}}]},
                {"n":2,"name":"位置2","lead":[{"label":"在这句之后","text":"<原文片段>"}],
                 "items":[{"name":"感性金句","fields":{"text":"..."}}]}]}
   ```
   `multiple: true`表示本人可以一次选几项；需要限制时加`"max_select": <最多几个>`。位置数量由材料决定，不凑数。
3. 列完在对话里问一次：“这些补充你想采用哪些？哪些想再改一下？可以直接说编号和修改要求，确认后我就把选定内容融入原文，给你完整文案。”

## 本人选择：一次选多个
- 网页上本人可以勾几项再点确认；对话里本人说“第1和第3”“第1只要理性金句，第2改口语一点”时，宿主把本人选的几项一次记下：
  ```text
  workbench.py candidates select --workspace <W> --group <CAND-ID> --item <候选ID> --item <候选ID> ... --quote "<本人原话>" --expected-revision <N>
  ```
  `--item`写几次就选几个；本人的修改要求原样在`--quote`里。回执和`candidates show`的`selected_items`列出选了哪些，`label`是这几项的称呼连起来。
- 一组只记一次选择；本人想换，`candidates reopen`（带本人原话）后重选。本人说“都不要”用`--none`；“你选合适的直接整理”用`--delegate`（带原话），合稿时用`--item`写明实际用了哪几项。
- 本人说“第2再给个版本看看，先别整合”：不记选择，另存一组`candidates save --replaces <旧CAND-ID>`，保留已确认的部分。

## 确认后怎么存
1. `workflow start --input {"task_type":"content_uplift","mode":null,"platform":"<平台>","purpose":"<使命>"}`（不需要简报），`flow link --task-id`。
2. 以本人最新的原稿为底稿，只加入选定的几项、落实本人的修改，做必要衔接；去掉编号和“理性金句”之类标签，交完整文案。`workflow add-version`保存；新写的故事细节如果是本人的经历，写成`personal_fact`、不带证据，引擎列进`experience_reminders`。
3. `candidates merge --group <CAND-ID> --version-id <版本ID>`：默认把本人选的几项都记为已合进；只合了其中一部分时用`--item`逐个写明（只能是本人选的）。然后`flow advance`、`flow link --version-id`、`flow end`。

## 经历提醒
补充里新写的故事、细节、心理可以服务本次表达；稿件里档案没有的经历在`experience_reminders`里列给本人看一眼，不拦截，也不写回档案。研究、数据、名言出处、效果承诺、真实证明案例不能编，没有依据引擎照样拦。

## 不能做什么
- 不先交分析报告、分类表或模式菜单；不固定位置数量；不在一个位置堆三五个候选。
- 不改锚点原文，不拼假原句。
- 不把作者的绝对、悲观或犹豫的表达改温和或改坚定，不自动加反方、平衡或积极结尾。
- 不把没选的候选全部叠进去，不顺手全面润色，不重复插入。
- “融入原文”是在对话里交完整稿并存成稿件版本，不自动覆盖本人的文件。

## 保存与续接
多选的字段（`multiple`、`max_select`、选择记录的`item_ids`）是可选的：旧的 0.3 工作区不用迁移，没声明多选的组照旧只能选一个。

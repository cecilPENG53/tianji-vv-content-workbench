# 道具设计

## 解决什么
把一句观点、一段文案、一个知识点或卖点，变成观众看得见的道具：比喻型、载体型、准备型各3个，共9个构思，逐个说优缺点；本人选定后把道具关系写进原稿，交完整融合稿。方法正文在方法 skill `tianji-prop` 里；本手册只讲在天机里怎么存、在哪里等本人。

## 什么时候用
- 本人说“给这篇想道具”“这个观点怎么拍得看得见”“用道具设计”，或天机工作台“创作”页发来道具设计的留言。
- 两条主线里不自动加道具；本人另外要求时才做。

## 要本人给什么
观点、文案、知识点或卖点之一（可以混合）。有受众、预算、场地、现成物品的限制一起给。没有拍摄条件时默认普通人容易取得、一个人能操作的道具，不发问卷。只有观点没有原稿也能先出方案，选定后再请本人给原稿。

## 先读方法
1. `context --workspace <W> --platform <平台> --purpose <使命> --task-type prop_design`：拿获准的受众材料和方法卡（方法 skill 入口的 `A-prop-…` 节，只有标题）。
2. 方法正文读方法 skill `tianji-prop` 的 `SKILL.md`，再按它的指引读需要的文件；它和天机做法不一样的地方，按那份 `SKILL.md` 里“和天机做法不一样的地方”一节处理。要登记成证据就用`knowledge bundle --task-type prop_design ...`和`knowledge read`读方法卡上的 `A-prop-…` 节（一次读几节用`knowledge read --input`）。方法卡没读不算用过；方法里的示例只学写法，不照搬。
3. 只用定位里和观众有关的部分；不读语言风格偏好，不借这次设计改定位或偏好。

## 交什么、在哪里等本人
1. 开流程：`flow start --module prop --title "<这件事>" --station "九个道具构思" --station "选定后的完整稿"`（目录没给道具定站点，自定两站即可）。
2. 第1站存候选组（`candidates save --flow <FLOW-ID> --input props.json`）：
   ```json
   {"kind":"props","title":"三类道具各 3 个，共 9 个","allow_delegate":true,
    "columns":[{"key":"prop","label":"道具"},{"key":"show","label":"怎么呈现"},{"key":"why","label":"为什么适合"},{"key":"pro","label":"优点"},{"key":"con","label":"缺点"}],
    "sections":[{"n":1,"name":"比喻型","items":[{"name":"A1","fields":{...}},{"name":"A2","fields":{...}},{"name":"A3","fields":{...}}]},
                {"n":2,"name":"载体型","items":[...3个...]},{"n":3,"name":"准备型","items":[...3个...]}],
    "expect":{"sections":3,"items_per_section":3,"total":9}}
   ```
   `expect`一定要写，少一个引擎就拒绝。开头那句“这段内容主要要让观众理解（或感受到）……”用`flow save-station`存成第1站的条目块。
3. 九个给完，在对话里同一轮主动请本人选编号，并说明选后会把道具关系写进开头和相关段落、保留原有信息、交完整融合稿。不排名、不推荐。step 流程这时自动停在等本人选。
4. 本人在网页上点选，或在对话里说了编号后`candidates select --group <CAND-ID> --item <候选ID> --quote "<本人原话>"`。本人说“你挑”时用`--delegate`（带本人原话）。

## 选定后怎么存
1. 建任务：`workflow start --input {"task_type":"prop_design","mode":null,"platform":"<平台>","purpose":"<使命>"}`（这个模块不需要简报），再`flow link --id <FLOW-ID> --task-id <任务ID>`。
2. 按方法的融合要求写完整融合稿，`workflow add-version --task-id <任务ID> --input <version.json>`。为表达设计的物品来历、人物经历写成`claims`里的`personal_fact`，`evidence_refs`留空，引擎会把它列进`validation.experience_reminders`（经历提醒）。
3. `candidates merge --group <CAND-ID> --version-id <版本ID>`，`flow advance`到第2站，`flow save-station`存一句“已交完整融合稿”，`flow link --version-id <版本ID>`，`flow end`。

## 经历提醒
道具设计允许按表达需要设计物品故事和人物经历：
- 交稿时把`experience_reminders`列给本人：“稿子里这几处经历档案里没有”，本人看一眼即可，不拦截。
- 这些经历不写回档案当事实（版本、候选、流程都不能做事实来源，引擎会拒绝）。
- 当真实证明用的内容照旧要依据：效果承诺、客户反馈、数字、资历、“已经做了一年实验”这类，没有依据引擎照样拦（`blockers`），不能用设计冒充。

## 不能做什么
- 不能少给、合并或跳过某一类；不能附“最推荐的两个”或排名。
- 不能只在拍摄备注里写比喻，台词里却没有道具关系；不能用“其余照旧”代替全文。
- 不能删减原稿的信息、数字、条件、例子、观点和情绪力度，不能擅自降温或纠偏。
- 不能把准备型的“先记录一周”写成已经完成的真实记录。
- 不扩展成采购、完整分镜或出图。

## 保存与续接
流程、候选组、选择和稿件版本都在工作区 records 里，写入命令都带`--expected-revision`，返回真实的`persistence_receipt`。下次`context`的`flows`栏会显示这条流程停在哪一站、本人选了什么。

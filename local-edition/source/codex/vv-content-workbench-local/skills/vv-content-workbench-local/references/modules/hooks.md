# 钩子

## 解决什么
钩子（开头），承接用户当前内容目标。天机有两套开头方法：天机现有的开头公式（知识库 M03“八、开头与标题思路”、M04“四、开头怎么写”）和开头十六法（在方法 skill `tianji-opening` 里，方法名保留原名）。输入足够就执行，缺口只问决定性问题。

## 最低输入
已选topic_id、语气与开头要求。已在档案中存在的信息不重复问。

## 怎么调用
用户自然说：“围绕这个题给我6种直击痛点的开头”。总控选择registry对应task_type/mode，按storage.md建立/续接任务。

## 本次实际读了什么
先用context（带--task-type hooks或--task）取得获准材料和方法卡（M03-08、M04-04 排在最前，十六法是方法 skill 入口的 `A-opening-…` 节），方法卡未读不算用过，按knowledge.next_action运行knowledge bundle并knowledge read需要的卡：用十六法时先读 `tianji-opening` 的 `SKILL.md`，再按它的指引读开头处理方法和开头执行规则（要登记成证据就 knowledge read 对应的 `A-opening-…` 节）。确实没有适用方法要向用户说明原因。向用户列实际原话/事实、方法章节、外部正文的用途与局限；只找到链接留retrieval_plan，不能当证据。采用preset与引用数量分别说明。十六法只读定位里和观众有关的部分，不读语言风格偏好。

## 两套各半：什么时候声明
在天机写稿链里要几个钩子时，两套方法各出一半，每个候选标明用的是哪套（本人已确认的落法）。例如要6个，3个用天机开头公式（method_set `tianji`），3个用开头十六法（method_set `sixteen`）。默认给4个（各2个），本人说的数量优先。

- 要声明：钩子任务（`task_type=hooks`或写稿链里的钩子阶段）本人要N个开头时，声明“两套各半”，引擎校验每个候选都标了套、两套数量相等：
  - 存成任务选项：`workflow options --task-id <T> --stage hooks --input <hooks.json>`，输入写成`{"rows":[<选项>...],"split_evenly":["tianji","sixteen"]}`，每个选项的`extensions.method_set`写`tianji`或`sixteen`，用十六法的那几个在`mechanism`里写所用的法名（例如“反常”）。
  - 存成候选组（在流程里给本人点选时）：`candidates save`的输入在`expect`里写`"split_evenly":["tianji","sixteen"]`（可以同时写`"total":6`），每个候选写`"method_set":"tianji"`或`"sixteen"`；用十六法的候选`name`写法名。
  - 少标一个、多出没声明的套、两套数量不等，引擎都拒绝并说明差在哪，什么都不写。
  - 本人要奇数个时，没法两套相等：多出的一个属于哪套要告诉本人，这时不声明`split_evenly`，但每个候选仍写`method_set`。
- 不声明：本人单独用“开头处理”（方法目录`opening`），或 IP 人设视频第7站、引流获客视频第8环节。这三处照完整做法出十六法各3案共48个，全部是十六法：候选组写`"expect":{"sections":16,"items_per_section":3,"total":48}`，十六个section按固定顺序、name写“编号．法名”，columns只有`text`（文案）和`scene`（画面），候选可写`"method_set":"sixteen"`。
- 方法套在`assets/workflow-registry.json`钩子模块的`method_sets`里登记（`tianji`天机开头公式、`sixteen`开头十六法），写别的名字引擎拒绝。

## 流程
候选（两套各半，或单独开头处理时48个）→不同场景/问题/成本比较→选定原文→继承简报。十六法的每个候选：开头文案里有针对这条观众的精准欲望词或关键词，文案独立体现该法，画面只写场景、氛围和灯光；48案按 `tianji-opening` 的开头执行规则逐案检查。单独开头处理交完48案就停，不评分不排名；主线分步交完后问选哪一案，选定后同轮交完整终稿；主线一口气在内部做完48案、择优整合直接交终稿。语义选择与内容由宿主生成，确定性字段与状态由业务CLI保存。输入/输出实体见schemas/record.schema.json。

## 怎么选或改
成果与有区别的选项先呈现。写稿链的钩子可以指出推荐理由和取舍；十六法的48案不评分、不排序、不推荐，由本人挑。一次只推进一个有效决策，用户已明确选择时直接复用。改选需要本人明确授权和新ID；不无提示替换。合稿或回改后，所选开头的精准词、所用构思法、文案独立成立、画面一致和正文兑现要重新检查。

## 保存与续接
保存的任务ID、选项ID、简报ID、版本ID连贯；使用当前revision提交，返回真实persistence_receipt。下次status/context按task_id续接，旧版本不覆盖。语义复核结果通过workflow review保留，公开稿与非公开sidecar分开。钩子和写稿仍按“不编造本人经历”核对，无依据的本人经历照旧拦截（经历只提醒不拦截的只有道具、情境、升华、Vlog 四个模块）。

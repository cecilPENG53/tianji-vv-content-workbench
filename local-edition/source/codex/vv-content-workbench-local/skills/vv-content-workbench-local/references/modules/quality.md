# 事实与表达质量

## 解决什么
事实与表达质量，承接用户当前内容目标。输入足够就执行，缺口只问决定性问题。

## 最低输入
正文、声明、证据、简报、用户选择。已在档案中存在的信息不重复问。

## 怎么调用
用户自然说：“检查这篇哪些句子没有依据”。总控选择registry对应task_type/mode，按storage.md建立/续接任务。

## 本次实际读了什么
先用context（带--task-type或--task）取得获准材料和方法卡，方法卡未读不算用过，按knowledge.next_action运行knowledge bundle并knowledge read需要的卡；确实没有适用方法要向用户说明原因。再knowledge search/read补查。向用户列实际原话/事实、方法章节、外部正文的用途与局限；只找到链接留retrieval_plan，不能当证据。采用preset与引用数量分别说明。

## 流程
脚本结构检查→宿主逐句事实/夸大/隐私核对→表达自然与可拍性→用户审阅→approved。语义选择与内容由宿主生成，确定性字段与状态由业务CLI保存。输入/输出实体见schemas/record.schema.json。

## 怎么选或改
成果与有区别的选项先呈现，指出推荐理由和取舍。一次只推进一个有效决策，用户已明确选择时直接复用。空声明不等于无事实；需要逐句覆盖检查和具体复核说明，留人工审阅。道具、情境、升华、Vlog 四个任务类型（`prop_design`、`situation_design`、`content_uplift`、`vlog_design`）里，档案没有的本人经历写成不带证据的`personal_fact`声明，引擎列进`experience_reminders`给本人看一眼，不拦截、不写回档案；当真实证明用的效果、客户反馈、数据和资历在所有任务里都照旧要依据，没有就拦。写稿、钩子、润色等其他任务不变，无依据的本人经历照旧拦截。

## 保存与续接
保存的任务ID、选项ID、简报ID、版本ID连贯；使用当前revision提交，返回真实persistence_receipt。下次status/context按task_id续接，旧版本不覆盖。语义复核结果通过workflow review保留，公开稿与非公开sidecar分开。

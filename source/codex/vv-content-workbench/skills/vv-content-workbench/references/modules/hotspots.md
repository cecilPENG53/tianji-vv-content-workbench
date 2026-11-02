# 热点检索与创作

## 解决什么
热点检索与创作，承接用户当前内容目标。输入足够就执行，缺口只问决定性问题。

## 最低输入
行业/公开主题、时间窗、时区、获准搜索正文工具。已在档案中存在的信息不重复问。

## 怎么调用
用户自然说：“找与我的定位有关的近期事件；无网就给常青题”。总控选择registry对应task_type/mode，按storage.md建立/续接任务。

## 本次实际读了什么
先用context（带--task-type或--task）取得获准材料和方法卡，方法卡未读不算用过，按knowledge.next_action运行knowledge bundle并knowledge read需要的卡；确实没有适用方法要向用户说明原因。再knowledge search/read补查。向用户列实际原话/事实、方法章节、外部正文的用途与局限；只找到链接留retrieval_plan，不能当证据。采用preset与引用数量分别说明。

## 流程
搜索候选→正文→事件卡与转载去重→发布时间/事件时间分开→相关选题→草稿。语义选择与内容由宿主生成，确定性字段与状态由业务CLI保存。输入/输出实体见schemas/record.schema.json。

## 怎么选或改
成果与有区别的选项先呈现，指出推荐理由和取舍。一次只推进一个有效决策，用户已明确选择时直接复用。event_time未知null；单源标single_source；方法不证明新闻；无网不编今日热搜。

## 保存与续接
保存的任务ID、选项ID、简报ID、版本ID连贯；使用当前revision提交，返回真实persistence_receipt。下次status/context按task_id续接，旧版本不覆盖。语义复核结果通过workflow review保留，公开稿与非公开sidecar分开。

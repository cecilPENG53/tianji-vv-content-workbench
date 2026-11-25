# 收藏箱：随手存，以后写的时候用得上

## 解决什么
本人看到一篇文章、一条帖子、一段书摘觉得好，随手丢过来说“这个好”“存一下”。收藏箱把它记下来，以后做选题、钩子、写稿时能翻出来当参考。它比[学习库](learning.md)轻：不用先拆解，不问授权细节，本人点个头就存。

## 什么时候用
- 本人丢来一段文字、一个链接加文字、一张截图或一个网页，说“存”“收藏”“这个不错”。
- 本人问“我收藏过关于开头钩子的东西吗”这类问题。
- 写稿前`knowledge bundle`的`saves`栏带出了相关收藏。
- 本人要系统地学一条内容（拆解机制、以后当方法用），走[学习库](learning.md)，不走这里。

## 能存什么
- 本人贴的一段文字：`access_mode=user_supplied`（默认）。
- 链接加文字：文字放`text`，链接放`origin`。
- 宿主实际读到的截图或网页：把看到的内容如实转述进`text`，`access_mode=host_reported`，`viewed_scope`写明实际看到的范围，例如“截图一张，只有正文前三段”。没看全不能当成看全，看不到的部分不补写。
- 只有链接、没有内容不能存。宿主打不开链接时，请本人贴正文或截图。

## 怎么问本人
存之前说一句你理解的要点，本人点头才存。例如：

> 我理解这条的要点是“开头先抛反常识结论，再用具体数字接住”，存进收藏箱？

- 本人回“好”“存”“嗯”都算点头，把这句原话原样放进`--quote`。本人没回应或说不用，就不存。
- 只有在看不出这条内容有什么用时，才多问一句“想留它的哪一点”。不要问授权，收藏一律按仅个人使用保存。
- 要点（gist）一句话，最长200字。标签3到5个，写成`类型:内容`，类型是题材、手法、平台、情绪，例如`题材:开头钩子`、`手法:反常识`、`平台:小红书`、`情绪:好奇`。标签由宿主根据内容拟，不用逐个问本人。

## 命令
```text
workbench.py saves add --workspace <W> --text "<原文或转述>" --gist "<一句话要点>" --tag 题材:<..> --tag 手法:<..> --tag 情绪:<..> [--tag 平台:<..>] [--platform <平台>] [--origin <链接>] [--author <作者或账号>] [--access-mode user_supplied|host_reported] [--viewed-scope "<实际看到的范围>"] --quote "<本人点头的原话>" [--via chat|workbench] --expected-revision <N>
workbench.py saves list --workspace <W> [--query <关键词>] [--tag <标签> ...] [--platform <平台>] [--all] [--limit <N>]
workbench.py saves show --workspace <W> --id <SAVE-ID>
```
- 内容长或带引号时用`--input <json>`，字段为text、gist、tags、platform、origin、author_or_owner、access_mode、viewed_scope、quote、via；命令行参数会覆盖文件里的同名字段。
- `--platform`不写时取平台标签；都没有就是`*`（各平台通用）。平台名写`xhs`、`小红书`都可以。
- `saves list`默认按时间从新到旧；带`--query`时按匹配程度排，匹配的是要点、标签、出处和原文里的词，不是语义检索，没搜到就换个说法或改用`--tag`、`--platform`。`--tag 钩子`匹配内容里含“钩子”的标签，`--tag 题材:开头钩子`精确匹配；多个`--tag`要同时满足。`--all`连停用的一起列。
- `saves show`返回原文、标签、点头的原话和确认来源、用过它的版本。

## 写稿时怎么用
- `knowledge bundle`的`saves`栏按平台、标签和词项相关度带入最多3条，每条有`source_id`（哪条收藏）、要点、标签、一小段原文和`match_reason`。它和学习条目、方法一起算在知识预算里：收藏最多占四分之一，学习条目最多一半，其余给方法。
- 每条都是`usage=guidance_only`：只借鉴角度、结构和手法，不逐字进稿，不列入稿件`evidence_refs`。正文连续24字以上照搬收藏原文会被质量门禁拦下。
- 收藏是别人的内容，不能写成本人经历，不能当本人事实的来源。对方的故事、客户、数据不移植。
- 实际用了哪条，保存稿件时在`workflow add-version`的输入里写`"save_refs":["<SAVE-ID>"]`，并告诉本人这篇参考了哪几条收藏。没用到的不写。
- `context`的`platform_materials.saves`列出归在当前平台名下的收藏（只有ID和要点）。

## 用过的条目提议升格
- 收藏被写进过已保存版本的`save_refs`，`saves list`、`saves show`和`knowledge bundle`里就会标`suggest_promote=true`，并给出下一步。
- 这时向本人提议：“这条收藏已经用过了，要不要拆解一下收进学习库？”本人同意才做：`saves show`读原文 → 按[学习库](learning.md)流程拆解给本人看 → 本人说“收藏”并给三维授权 → `interview append-turn`追加确认原话 → `learning save`，输入里写`"from_save":"<SAVE-ID>"`，原文、出处、来源方式会沿用这条收藏。
- 升格不会自动完成，也不能跳过拆解和确认。升格后这条收藏不再提示。

## 停用和删除
- 不想再被带入：`privacy disable --collection saves --object-id <SAVE-ID> --expected-revision <N>`。停用的收藏不进`bundle`，`saves list`默认不列，也不能再记进`save_refs`。
- 彻底删除：`privacy purge --object-id <SAVE-ID>`先预览，`--confirm`后连同原文、点头的原话一起清除；由它升格出来的学习条目也一并清除（那里存着同一份原文）。用过它的稿件保留，只是不再指向它。

## 不能做什么
- 没有本人点头不能存；不能替本人点头，不能把自己的转述当成本人说的话。
- 不能只存链接；不能把没看到的内容补全；宿主转述必须写明看到的范围。
- 不能把收藏标成可公开，不能绕过学习库直接把收藏原文用进公开稿。
- 不能后台批量采集内容塞进收藏箱。
- `--via workbench`只表示本人在天机工作台网页上点了确认按钮，宿主在对话里不要用。

## 保存与续接
收藏存在个人工作区的records里（集合`saves`），原文是一份证据文件。Codex和Claude Code指向同一工作区时，任一边存的收藏另一边都能查到和带入。已存的收藏不改写；要改要点或标签，停用旧的再存一条。

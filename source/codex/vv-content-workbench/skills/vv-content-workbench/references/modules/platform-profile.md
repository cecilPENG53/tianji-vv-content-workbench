# 平台档案：一个定位，每个平台一份

## 解决什么
人是同一个，定位是同一个，但小红书、抖音、视频号、X、朋友圈面对的是这群人的不同层次和心态，语气、形式、脚本写法都不同。平台档案把这些差别存下来，以后在这个平台写东西直接继承，不用每次当场发挥。

结构是三层：定位（一个，稳定）→ 平台档案（每个平台一份，可以出新版本）→ 任务和简报（继承平台档案，只记这一篇的例外）。

## 什么时候用
- 第一次要给某个平台写东西时。`context --platform <平台>`的`platform_profile.status`是`missing`，就先建档，不提前把五个平台都问一遍。
- 本人说“小红书以后都这样写”“抖音的语气要改”这类针对整个平台的话时，存一个新版本。
- 只针对某一条规则（例如“标题不用感叹号”）用`preference add --platform <平台>`；只针对这一篇，写进简报的`platform_exceptions`。

## 平台名
规范写法是小红书、抖音、视频号、X、朋友圈。`xhs`、`xiaohongshu`、`douyin`、`channels`、`twitter`、`推特`、`moments`、`pyq`等写法都会归到对应平台，命令里写哪种都行。偏好、收藏、学习条目按平台取用时用同一套归一。其他平台（例如B站、公众号）没有档案，`context`会标`unregistered`，按原样的文字处理。

## 流程
1. `platform init --workspace <W> --platform <平台>`。这条命令不写入任何东西，返回：
   - `questions`：建档要问本人的六个问题（受众切片、语气偏移、形式规范、CTA习惯、禁区、发布节奏）。
   - `suggested_defaults`：建议默认值，每一项都标了依据（`positioning`来自已确认的定位，`platform_method`来自该平台的方法文档，`borrowed_method`是借别的平台的方法）和来源ID。
   - `unanswered`：没有建议值、必须问本人的项。禁区可以确实没有，问过以后写成空列表。
   - `existing_profile`：已经有档案时给出当前版本和它的正文，改档案就在它上面改。
   - `method_cards`：该平台路由下的方法卡，只有标题和ID。要引用方法里的说法，先`knowledge read`实际读过。
   - `input_template`：`platform save`的输入结构，建议值已经填好，没答案的项是空的。
2. 问本人。一次只问一个问题；有建议值的把建议值说出来，让本人改或点头；没有建议值的直接问。本人说“不适用”就写“不适用”（例如朋友圈的标题风格）。
3. 把定稿念给本人确认，记下本人确认的那句原话。
4. `platform save --workspace <W> --platform <平台> --input <json> --quote "<本人确认原话>" --expected-revision <N>`。输入字段：
   - `audience_slice`受众切片；`tone_shift`相对基准语气的偏移；
   - `format`形式规范：`content_form`（图文或口播）、`length`、`title_style`、`cover`、`script_structure`；
   - `cta_habits`；`forbidden`（禁区，列表，可以为空）；`cadence`发布节奏；
   - `knowledge_route`可不填，默认按平台：`{"documents":[...],"borrowed_from":null或平台名,"note":"..."}`。
5. `platform show --platform <平台>`查看当前档案和历史版本（`--all-versions`带出每一版正文），`platform list`看五个平台各自有没有档案。

## 怎么继承
- `context --platform <平台>`（或带`--task`）在有档案时把档案放进`platform_profile.fields`，并在`platform_materials`里列出归在这个平台名下的偏好ID和学习条目（只是指针，正文在`active_preferences`和`knowledge bundle`里）。预算不够时档案正文会省掉并标`truncated`，用`platform show`读全文。
- `workflow start`和`workflow brief`会自动记下继承的是哪一版（`platform_profile_id`）。这一篇和档案不同的地方写进简报的`platform_exceptions`（字符串列表），不改档案。
- 再次`platform save`是新版本，旧版本保留。这个平台上还在进行的任务会被标`requires_revalidation`，回执的`requires_revalidation`列出是哪些；审阅时对照新档案核对，`workflow review`通过后任务改记当前版本。已通过、已导出、已归档的任务不动。

## 知识路由
方法卡（`context`的`method_cards`）、`knowledge search`和`knowledge bundle`按平台路由取方法：
- 小红书走02；抖音走04和05；朋友圈走06。
- 视频号借用抖音的04和05，输出里`platform_route.note`写着“借用抖音方法，受众不同”。转述给本人时要说明这一点，受众和语气以本人说的为准。
- X没有方法文档，`platform_route.note`写着“X没有方法文档，靠本人确认和收藏箱积累”。不要拿别的平台的方法当成X的方法；本人认可的写法记成偏好，看到的好内容用收藏箱存下来。
- 不属于任何平台的文档（01定位、03选题）各平台都能用，卡上标`general`。某个模块在该平台路由下一张卡都没有时，才给模块的通用方法，标`module_fallback`。
- 本人确认的档案里写了自己的`knowledge_route`就按档案的来。

## 不能做什么
- 不能没问本人就存档案，不能用建议默认值直接存；`unanswered`里的项不能替本人编。没有本人确认原话，`platform save`拒绝（退出码6）。
- 不能把视频号当成抖音、把借来的方法说成这个平台自己的方法。
- 不能手改或删除旧版本；改动一律存新版本。
- 档案里不写未获准公开的个人事实原文；写了的话`context`不会带出档案正文，并在`withheld`里说明。
- `--via workbench`只表示本人在天机工作台网页上点了确认按钮，宿主在对话里不要用。

## 保存与续接
档案存在个人工作区的records里（集合`platform_profiles`），每个版本一行，带确认原话。Codex和Claude Code指向同一工作区时，任一边建的档案另一边都能用。`privacy purge --object-id <PLAT-ID>`清除一个版本时，它之后的版本和对应的确认原话一起清除，继承过它的任务保留，只是不再指向它。

# 保存、迁移与恢复

运行Python3.10+。命令支持任意位置的`--json`；成功JSON写stdout，错误写stderr。退出码0成功、2输入/schema、3CAS冲突、4权限/能力、5存储完整性、6确认/质量门禁。

个人业务记录变更使用`--expected-revision`（兼容`--expected`），来自最近status。低层record_store CLI不能提交。普通commit同样运行schema、来源文件验证和深度不可变规则，不能跳过业务保护。连接状态是独立运行配置，使用同一工作区锁和原子写入/读回，不改变个人快照revision。

校验记号：读取时会在`indexes/verified-head.json`记下最近一次完整核对过的快照（编号和哈希）以及各快照、原话、证据、正文文件的大小和修改时间。之后的读取只读最新快照，核对它和记号里那份快照的哈希；大小和修改时间都没变、对应记录也没变的文件不再逐个重读，变了的、新增的照旧全部核对，记号缺失、损坏或对不上就整条快照链和全部文件重新核对。提交时只核对这次新增的文件，提交后更新记号。记号是可重建的运行文件，不进快照，删掉只会让下一次读取做完整核对。`doctor`始终做完整核对，不看记号：在原处改动旧快照又把大小和修改时间改回原样，平常的读取发现不了，doctor能发现；这和core-policy一样，不防拥有本机写权限的人。

`batch --input <calls.json>`在一个进程里跑多条只读命令，资料只加载和核对一次。输入是`{"calls":[["status"],["inbox","list","--status","pending"],["platform","list"]]}`，1到50条，每条是一条命令的参数，不写`--workspace`（统一用batch的）。只接受只读命令：status、context、consent show、preference list、inbox list、saves list/show、platform list/show/init、flow list/show、candidates show、modules list、learning list、artifact validate、knowledge sync-status、connection status、tools title/duration；写命令被拒，其他条照常返回。结果是`{"results":[{"ok":true,"result":…},{"ok":false,"error":…,"exit_code":2}]}`，顺序和输入一致，一条失败不影响其他条。天机工作台网页每页用它一次读完。

## 可运行接口

```text
workbench.py init --workspace <W> [--synthetic]
workbench.py status --workspace <W>
workbench.py batch --workspace <W> --input <calls.json>
workbench.py connection setup --workspace <W>
workbench.py connection diagnose --workspace <W>
workbench.py connection status --workspace <W>
workbench.py connection check --workspace <W>
workbench.py connection defer --workspace <W>
workbench.py connection verify-evidence --workspace <W> --evidence-id <E>
workbench.py knowledge sync --workspace <W> --consent-ref <TURN> --max-documents 20
workbench.py knowledge sync-status --workspace <W>
workbench.py interview start --workspace <W> --type initial --expected-revision 0
workbench.py interview append-turn --workspace <W> --input <turn.json> [--via chat|workbench] --expected-revision <N>
workbench.py interview transition --workspace <W> --session-id <ID> --input <state.json> --expected-revision <N>
workbench.py profile append --workspace <W> --collection facts --input <fact.json> --expected-revision <N>
workbench.py profile build --workspace <W> --expected-revision <N>
workbench.py positioning confirm --workspace <W> --id <ID> --confirmation-event <TURN> --expected-revision <N>
workbench.py preference add --workspace <W> --rule "<规则>" --quote "<本人原话>" [--platform <平台> ...] [--purpose <用途> ...] [--replaces <旧偏好ID>] [--no-public] [--no-personalization] [--via chat|workbench] --expected-revision <N>
workbench.py preference list --workspace <W> [--all]
workbench.py consent update --workspace <W> --target <原话或事实ID> [--target ...] [--session-id <采访ID>] [--with-facts] --quote "<本人原话>" [--personalization yes|no] [--public yes|no] [--via chat|workbench] --expected-revision <N>
workbench.py consent show --workspace <W> [--target <ID>]
workbench.py saves add --workspace <W> --text "<原文或转述>" --gist "<一句话要点>" --tag <类型:内容> [--tag ...] [--platform <平台>] [--origin <链接>] [--author <作者>] [--access-mode user_supplied|host_reported] [--viewed-scope "<实际看到的范围>"] --quote "<本人点头的原话>" [--via chat|workbench] --expected-revision <N>
workbench.py saves list --workspace <W> [--query <关键词>] [--tag <标签> ...] [--platform <平台>] [--all] [--limit <N>]
workbench.py saves show --workspace <W> --id <SAVE-ID>
workbench.py platform list --workspace <W>
workbench.py platform show --workspace <W> --platform <平台> [--all-versions]
workbench.py platform init --workspace <W> --platform <平台>
workbench.py platform save --workspace <W> --platform <平台> --input <profile.json> --quote "<本人确认原话>" [--via chat|workbench] --expected-revision <N>
workbench.py inbox add --workspace <W> --text "<留言>" [--target <任务、版本、流程或候选组的ID>]
workbench.py inbox list --workspace <W> [--status pending|done|all]
workbench.py inbox done --workspace <W> --id <INBOX-ID>
workbench.py modules list [--workspace <W>]
workbench.py flow start --workspace <W> --module <目录里的id> --title "<标题>" [--rhythm step|once] [--quote "<本人要求一口气做完的原话>"] [--via chat|workbench] [--task-id <任务ID> | --platform <平台> --purpose <使命>] [--station "<站名>" ...] --expected-revision <N>
workbench.py flow save-station --workspace <W> --id <FLOW-ID> [--station <第几站>] --input <blocks.json> --expected-revision <N>
workbench.py flow advance --workspace <W> --id <FLOW-ID> [--to <第几站>] --expected-revision <N>
workbench.py flow wait --workspace <W> --id <FLOW-ID> [--clear] --expected-revision <N>
workbench.py flow link --workspace <W> --id <FLOW-ID> [--task-id <任务ID>] [--version-id <稿件版本ID>] --expected-revision <N>
workbench.py flow end --workspace <W> --id <FLOW-ID> [--abandon] --expected-revision <N>
workbench.py flow list --workspace <W> [--all]
workbench.py flow show --workspace <W> --id <FLOW-ID> [--all-versions]
workbench.py candidates save --workspace <W> --flow <FLOW-ID> [--station <第几站>] --input <group.json> [--replaces <旧的CAND-ID>] --expected-revision <N>
workbench.py candidates show --workspace <W> --id <CAND-ID>
workbench.py candidates select --workspace <W> --group <CAND-ID> (--item <候选ID> [--item <候选ID> ...] | --delegate | --none) [--quote "<本人原话>"] [--via chat|workbench] --expected-revision <N>
workbench.py candidates keep --workspace <W> --group <CAND-ID> --item <候选ID> [--remove]
workbench.py candidates reopen --workspace <W> --group <CAND-ID> --quote "<本人原话>" [--via chat|workbench] --expected-revision <N>
workbench.py candidates promote --workspace <W> --group <CAND-ID> --task <任务ID> --stage topic|hook [--item <实际用的候选ID>] [--field text] [--quote "<本人要换的原话>"] [--via chat|workbench] --expected-revision <N>
workbench.py candidates merge --workspace <W> --group <CAND-ID> [--item <实际用的候选ID> ...] [--version-id <合稿后的版本ID>] --expected-revision <N>
workbench.py workflow start --workspace <W> --input <task.json> --expected-revision <N>
workbench.py workflow options --workspace <W> --task-id <T> --stage topics --input <options.json> --expected-revision <N>
workbench.py workflow select --workspace <W> --task-id <T> --stage topic --option-id <ID> --expected-revision <N>
workbench.py workflow brief --workspace <W> --task-id <T> --input <brief-fields.json> --expected-revision <N>
workbench.py workflow add-version --workspace <W> --task-id <T> --input <draft.json> --expected-revision <N>
workbench.py learning save --workspace <W> --input <learning.json> --expected-revision <N>
workbench.py learning list --workspace <W>
workbench.py artifact validate --workspace <W> --task-id <T> --version-id <V>
workbench.py workflow review --workspace <W> --task-id <T> --version-id <V> --input <review.json> --expected-revision <N>
workbench.py artifact export --workspace <W> --task-id <T> --version-id <V> --kind approved --expected-revision <N>
```

完整JSON字段见schemas/record.schema.json，与scripts/schemas.py由同一结构生成。调用脚本函数make_turn、blank可构造原话和空白默认值。事实追加接口接受完整Fact；定位完整Positioning；options是Option数组；简报输入是Brief.fields；draft至少含text，可带segments/shots/claims/evidence_refs/task_override/extensions/save_refs（这一版实际用到的收藏ID）；review包含confirmation_event、text_hash、claims_complete=true、semantic_review_note，档案变化时带revalidated_profile_revision。

确认原话为kind=review_confirmation，confirmation={action,target_id}。action分别为positioning、preference、interview_report、select_topic/select_hook/select_brief、approve_version、save_learning、consent_update、platform_profile、save_item、flow_once、select_candidate、reopen_candidates；target_id精确对应对象。`preference add`、`consent update`、`platform save`、`saves add`、`flow start --rhythm once`、`candidates select`和`candidates reopen`会自己把本人原话写成确认原话和raw文件，不需要先append-turn；其余确认仍然先用interview append-turn追加确认原话，再运行对应命令。不得根据模型猜测伪造用户确认。完整可运行合成输入见assets/demo-fixtures以及外层tests/与tools/run_demo.py。

## 确认来源（--via）

每句确认原话都记下它是在哪里给的，写在确认原话的`via`字段上（raw文件里同样有）：

- `chat`：本人在对话里打的字。这是默认值，对话里的宿主不用加参数。
- `workbench`：本人在天机工作台网页上点了确认按钮，按钮上显示的就是`--quote`这句话。只有网页壳调引擎时才传`--via workbench`。

自己写确认原话的命令（`preference add`、`consent update`、`platform save`、`saves add`）直接带`--via`；先追加确认原话、再引用它的命令（定位确认、改选、审阅、学习库收藏等），在`interview append-turn`追加那句确认原话时带`--via`，或者在turn.json里写`"via"`。回执里的`confirmed_via`、`preference list`和`consent show`都会读出来。

取值由scripts/schemas.py校验，只能是这两个；`via`只能出现在确认原话（kind=review_confirmation且带confirmation）上，写在别的原话上、或写成别的值，任何提交路径都拒绝。这个字段出现之前记录的确认原话没有`via`，读取时按`chat`处理，不需要迁移。宿主不能把自己代拟的话标成`workbench`，也不能把按钮文字以外的内容当成本人在网页上确认过。

## 长期偏好（preference add）

本人明确说“以后都这样”“记成偏好”时用。只是“这篇这样写”属于本次要求，放稿件的task_override，不记成长期偏好。

- 一条命令写好三样：本人原话的确认原话（review_confirmation，confirmation={action:preference,target_id:<偏好ID>}）、它的raw文件、一条kind=explicit、status=active的偏好。不需要先append-turn，也不要用commit提交整份快照来加偏好。
- `--rule`是以后照做的那句规则，`--quote`是本人原话，两样都必须有；没有原话就拒绝（退出码6），什么都不写。也可以用`--input <json>`，字段为rule、quote、platform、purpose、replaces、use_for_personalization、use_in_public_content、reference_id。
- 适用范围写在platform和purpose里，各自可以有多个值：`--purpose 口播稿 --purpose Vlog`，或者一个值里用`/`隔开，保存成`口播稿/Vlog`。不写就是`*`，表示全部。
- 匹配规则（context和bundle取偏好时用）：把偏好的platform、purpose按`/ 、 , ; |`（全角半角都算）拆成若干个值；值是`*`，或者其中一个和请求的平台、用途相同（不分大小写），这条偏好就适用。所以`context --purpose 口播稿`能读到purpose写成`口播稿/Vlog`的偏好。只做拆分后的整词比较，`口播`读不到`口播稿`。以前保存的偏好按同一规则匹配，不需要改数据。
- `--replaces <旧偏好ID>`在同一次提交里替代旧偏好：旧的变成superseded，并追加一条引用这句原话的supersede事件。旧ID不存在或已被替代、停用时拒绝，并提示用`preference list`查ID。
- 偏好是写作规则，本人确认记成长期偏好就按“可用于个性化和公开创作”保存；规则本身不会当正文发布。本人明确说只记不用时加`--no-public`或`--no-personalization`，这样的偏好context不会带出，回执里used_by_context为false。
- 返回里的readback是提交后重新读出来的：偏好和确认原话是否已保存、raw文件是否与快照一致、是否生效、适用范围、授权、被替代的旧偏好现在的状态、当前revision。`preference list`列出生效的偏好，`--all`连被替代和停用的一起列。
- 新偏好生效算档案变化：profile_revision加1，已有任务标requires_revalidation。

文件缺失时的报错会直接说缺哪个文件、该用哪条命令：
- “原话文件 raw/TURN-xxx.json 不存在”：快照引用了一条没写文件的原话，通常是直接commit了带新原话的快照。原话用interview append-turn追加，偏好用preference add，授权用consent update。
- “证据文件 … 不存在”用knowledge read或knowledge ingest登记；“作品正文文件 … 不存在”用workflow add-version保存。原来就有的文件丢了，从备份恢复。
- “找不到文件 xxx.json”是`--input`给的路径不对。只有JSON本身读不出来时才提示运行repair。

## 授权变更（consent update）

本人事后放宽或收回授权时用，例如采访开始只同意存储，几轮后说“都可以”，或者说“那段话别公开了”。不要把原话按原文重存一份，也不要替本人决定。

- 对象：本人陈述的原话（kind为user_answer、user_volunteered）和事实。`--target`可重复；`--session-id`把该场采访里本人的全部回答列为对象；`--with-facts`把由这些原话取得授权或作为来源的事实一并列入。提问、确认回复、偏好、知识源不在范围内，停用它们用privacy disable。
- 维度：`--personalization yes|no`、`--public yes|no`，至少给一项，没给的维度保持不变。存储授权不在这里改，不想再保存就privacy purge。
- 必须带`--quote`，即本人确认这次变更的原话；没有就拒绝（退出码6）。也可以用`--input <json>`，字段为quote、targets、session_id、with_facts、use_for_personalization、use_in_public_content。
- 写入：原话和事实本身一个字不改。命令在同一次提交里追加一条确认原话（confirmation={action:consent_update,target_id:<CONSENT-ID>}，连同raw文件）和consent_events的一条事件{id,targets,change,confirmation_ref,created_at}，change里null表示该维度不变。历史只能追加，commit改不了也删不了。
- 返回：每个对象变更前后的授权、确认原话ID和raw文件、facts_still_narrower（登记时授权更窄、这次没被放宽的相关事实）。`consent show`列出对象登记时的授权、现在生效的授权和每次变更引用的原话。

所有读授权的地方都按最新生效的授权判断：私人原文拦截（private_literals）、context与bundle的事实和偏好过滤、定位与简报引用的事实、事实声明的本人证据、档案视图里的“公开允许/未授权”。规则：
- 原话：登记时的consent_scope，再按时间顺序套用点名它的每次变更。
- 事实：有点名这条事实的变更，以最近一次为准；否则是登记时的授权，并受它取得授权的那条原话（permissions.consent_event_id）当前授权的限制。所以收回原话的授权，由它取得授权的事实、偏好、知识源也一并收回；之后再收回原话，会取消更早对事实的单独放宽。
- 证据回执：读取时拿到的用途，减去来源之后被收回的部分。放宽不会自动加到旧回执上，要把原话当公开证据引用需重新knowledge read。
- 新登记的事实可以引用放宽后的原话作为授权来源；放宽之前登记不了。
- 事实的生效授权变化算档案变化：profile_revision加1，已有任务标requires_revalidation。已保存的旧版本回执不变，重新add-version才按新授权校验。

私人原文怎么查（R-039）：未获准公开的事实和本人原话（确认回复不算），去掉空格和标点后不少于6个字的才查。
- 稿件和导出：整句出现就拦；24个字以上的，只要有连续24个字一样也拦，所以改个标点、截掉几个字照样拦下。别人的参考和方法原文的照搬检查不变。
- 不到6个字的事实（例如一个城市名）不在全文里查，免得误伤；改为拦“引用它的声明”：claims里个人事实声明的证据来自这条事实的原话时，blocker是“声明引用了未获准公开的事实”。简报的personal_material_refs引用未公开事实照旧拦。
- context：定位、当前任务、平台档案、流程用同一个查法；带不进来的部分不再悄悄消失，context的withheld写明是哪一块（active_positioning、task）和原因，平台档案和流程照旧在各自栏里写withheld。

经历提醒（R-027）：`assets/workflow-registry.json`里写了`experience_check: "remind"`的任务类型（`prop_design`道具设计、`situation_design`情境设计、`content_uplift`内容升华、`vlog_design`Vlog设计；它们也写了`brief_required: false`，不需要简报）按下面处理稿件版本的本人经历，其余任务类型不变：
- claims里`claim_type=personal_fact`、`evidence_refs`为空的声明：不是当真实证明用的，列进`workflow add-version`和`artifact validate`返回的`validation.experience_reminders`（`[{claim_id,text_span}]`，附`reminder_note`），同时存进版本的`validation_receipt.reminders`；不算blocker，不要求support_status。
- 当真实证明用的（text_span里有数字、百分比、倍数、客户或学员的反馈和评价、效果、保证、涨粉、成交、营收、录取、资历、团队、证书、获奖这类词）照旧拦截，另加一条“这句当真实证明用……设计稿里也要有依据”。判断是关键词启发式，宁可多拦。
- 带了证据的personal_fact照常核对证据类型和授权；“疑似本人资历或数量未经声明核对”这条句子检查不变。
- 返回里的`experience_check`写明这次按remind还是block；提醒的经历不写回档案，版本、候选、流程本来就不能作为事实来源。

## 收藏箱（saves）

本人看到好内容随手存，以后写的时候用。何时用、怎么问本人见[收藏箱手册](modules/saves.md)。

- `saves add`：`--text`是原文或宿主的如实转述，`--gist`是一句话要点（最长200字），`--tag`重复3到5次，写成`类型:内容`，类型为题材、手法、平台、情绪（存成topic、technique、platform、emotion），`--quote`是本人点头的原话，“好”“存”这样的短确认就行。也可以用`--input <json>`，字段为text、gist、tags、platform、origin、author_or_owner、access_mode、viewed_scope、quote、via。
- 拒绝的情况：没有`--quote`（退出码6）；text为空或只有链接、host_reported没写viewed_scope、access_mode不是user_supplied或host_reported、疑似密钥（退出码4）；没有要点、标签不是3到5个、标签没写类型或重复、同一段内容已经收藏过（退出码2）。拒绝时什么都不写。
- 写入：同一次提交里追加确认原话（confirmation={action:save_item,target_id:<SAVE-ID>}，连同raw文件）、一条reference_content证据（原文，evidence/E-….txt）和saves的一行{id,gist,tags[{type,value}],platform,origin,author_or_owner,access_mode,viewed_scope,evidence_id,content_hash,confirmation_ref,permissions,created_at}。platform取`--platform`，没给就取平台标签，都没有是`*`；平台名存规范写法。返回里的readback是提交后重新读出来的。
- 授权固定为仅个人使用：存储和个性化允许，公开不允许，不追问。要公开引用别人的内容，走学习库升格并单独授权。
- 校验（任何提交路径）：每条收藏必须有对应它自己ID的save_item确认原话；3到5个不重复的标签；公开授权必须为false；host_reported必须有viewed_scope；evidence_id必须指向来源是这条收藏、哈希一致、内容不只是链接的reference_content证据。收藏只能追加，commit改不了也删不了。收藏的原文证据和点头的那句原话都不能作为个人事实的来源。
- `saves list`返回items（id、gist、tags、platform、origin、access_mode、active、use_count、used_in、promoted_to、suggest_promote）、count、total、active_count、suggest_promote（建议升格的ID）。`--query`按词项和中文双字片段匹配要点、标签、出处和原文；`--tag`可重复，全部满足才算；`--platform`按规范写法比较，`*`的收藏对任何平台都算；`--all`带出停用的。`saves show --id`返回原文、标签明细、点头的原话和确认来源。
- 带入：`knowledge bundle`的saves栏，见retrieval.md。用到的收藏写进`workflow add-version`输入的save_refs（必须是现有且未停用的收藏），存在版本上；回执的saves_used给出每条的使用次数。
- 升格：被写进过save_refs的收藏标suggest_promote=true，并带promote_next_action。升格走`learning save`，输入里写from_save=<SAVE-ID>，原文、出处、平台、来源方式沿用这条收藏，拆解和本人的save_learning确认照旧必需；升格后学习条目的标签里带这条收藏的ID，收藏的promoted_to指向它，不再提示。
- 停用：`privacy disable --collection saves --object-id <SAVE-ID>`。清除：`privacy purge --object-id <SAVE-ID>`连同原文证据、点头的原话和由它升格的学习条目一起清除；用过它的任务和版本保留，版本的save_refs里去掉它。

存放位置的决定：收藏放在records的新集合saves里，原文走证据文件，不另设目录。理由：
1. “没有本人点头不能入库”要靠schemas在每次提交时强制。只有records里的记录每条提交路径都过校验；单独目录（像留言箱）只能在读的时候检查。
2. 确认原话、版本对收藏的引用（save_refs）、升格出来的学习条目都在records里。放在一起才能校验引用是否成立，privacy purge才能按ID级联。
3. 原文沿用证据机制，三条现成规则直接生效：连续24字照搬门禁、清除时删掉原文文件、参考内容不能当本人事实的来源。
4. 代价：和学习库、已读方法一样，每份快照都带着全部收藏的原文，条目很多以后快照会变大。现在不做过期清理，停用的收藏不参与检索和带入，要删用privacy purge；归档留到以后处理。

## 平台档案（platform）

结构：定位（一个，稳定）→ 平台档案（每个平台一份，逐版追加）→ 任务和简报（继承平台档案，只记本篇例外）。什么时候建、怎么问本人见[平台档案手册](modules/platform-profile.md)。

- 平台名：规范写法是小红书、抖音、视频号、X、朋友圈；`xhs`、`xiaohongshu`、`douyin`、`channels`、`twitter`、`推特`、`moments`、`pyq`等别名归到对应平台（登记在scripts/schemas.py的PLATFORMS）。平台匹配只有state_service.scope_matches一处，偏好、学习条目、知识源按平台取用时都按规范写法比较；已保存的记录不改写。其他平台名按原样的文字处理，没有档案。
- `platform list`列出五个平台各自有没有档案、当前版本、知识路由、任务数。`platform show --platform <平台>`返回当前档案、各版本的确认原话和确认来源、该平台的任务各自继承哪一版；`--all-versions`带出每一版正文。
- `platform init --platform <平台>`不写入任何东西（revision和文件都不变），返回questions（要问本人的六个问题）、suggested_defaults（建议默认值，逐项标basis：positioning、platform_method或borrowed_method，以及来源ID）、unanswered（没有建议值、必须问本人的项）、method_cards（该平台路由下的方法卡，未读）、input_template（save的输入结构）和next_action。
- `platform save --platform <平台> --input <json> --quote "<本人确认原话>"`：输入是字段对象本身或`{"fields":{...}}`，字段为audience_slice、tone_shift、format{content_form,length,title_style,cover,script_structure}、cta_habits、forbidden[]、cadence，knowledge_route{documents[],borrowed_from,note}可不填（按平台默认）。文字项都不能空，不适用就写“不适用”；缺项时报错列出缺哪几项。没有本人原话拒绝（退出码6），什么都不写。
- 写入：同一次提交里追加确认原话（confirmation={action:platform_profile,target_id:<PLAT-ID>}，连同raw文件）、platform_profiles的一行{id,platform,version,previous_id,positioning_id,fields,confirmation_ref,created_at}和一条confirm事件。再次保存是新版本（version加1，previous_id指向上一版），旧版本原样保留；commit改不了也删不了旧版本。
- 校验（任何提交路径）：platform必须是规范写法的五个平台之一；每个平台的version从1起连续；每一版都要有对应它自己ID的确认原话；知识路由只能指向存在的方法文档；任务和简报引用的档案必须属于任务自己的平台。
- 继承：`workflow start`和`workflow brief`自动记下当时继承的版本（任务和简报的platform_profile_id，没有档案时为null）；简报字段可带platform_exceptions（字符串列表），只写这一篇和档案不同的地方。这三个字段都是可选的，以前保存的任务和简报没有它们，不需要迁移。
- 档案更新：新版本保存时，该平台上状态为collecting、options_ready、selection_pending、drafting、review_pending、blocked的任务标requires_revalidation（回执的requires_revalidation列出任务ID）；其他平台和已通过、已导出、已归档的任务不动。`workflow review`通过后任务的platform_profile_id改记当前版本。平台档案不计入profile_revision，不影响其他平台的任务。
- `context --platform <平台>`的platform_profile栏：没有档案时status=missing并在next_action里写明先`platform init`；有档案时status=confirmed并带fields；带`--task`时task_inherits说明任务继承的是不是当前版本；五个平台以外是unregistered。platform_materials栏列出归在这个平台名下（不含`*`）的偏好ID、收藏（ID和要点）和学习条目，只是指针。预算不够时先省指针，再省档案正文（标truncated，用platform show读全文）。档案正文里含未获准公开的事实原文时不带出，withheld说明原因。
- 清除：`privacy purge --object-id <PLAT-ID>`连同它之后的版本和对应确认原话一起清除；继承过它的任务和简报保留，platform_profile_id清成null。清除定位时，基于它建的平台档案、任务和人物报告保留，只把指向它的positioning_id清成null。

## 留言箱（inbox）

留言箱放“等对话里来处理”的请求：天机工作台（网页）上需要AI做的事存成留言，用户也可以自己留。对话里读出来照做，做完标记已处理。

- `inbox add --text "<留言>" [--target <ID>]`返回`{"id":"INBOX-…","status":"pending"}`。留言不能为空，最长2000字，疑似密钥拒收；给了target就必须是现有的任务ID、版本ID、流程ID（`FLOW-…`）或候选组ID（`CAND-…`），`inbox list`原样返回。
- `inbox list [--status pending|done|all]`返回`{"items":[{"id","text","target","created_at","status"}]}`，按留下的时间从早到晚；不写`--status`只列未处理的。
- `inbox done --id <INBOX-ID>`标记已处理，返回id、status和done_at；重复标记不报错。
- `context`的输出带`inbox`栏：pending_count是未处理条数，items是最早的3条（每条正文最多120字，truncated标明是否截断），有未处理留言时next_action写明下一步。上下文预算不够时先减留言预览，条数保留。
- 存放：工作区`inbox/`目录，一条留言一个文件`INBOX-<16位十六进制>.json`，字段id、text、target、created_at、status、done_at，由scripts/schemas.py的INBOX_ITEM校验。留言不进records快照，所以写留言不改revision，这三条命令也不需要`--expected-revision`，网页留言不会让对话里正在进行的提交冲突。
- 只能用这三条命令写。手改出未知字段、非法状态或ID与文件名不符的留言文件，`inbox list`会报出是哪个文件（退出码5）；这时`context`照常返回，`inbox.error`里带同一句说明。
- 留言是工作区资料。`privacy purge --object-id <INBOX-ID> --confirm`只删这一个留言文件，不动档案快照；清除任务、版本、原话或事实时，指向它或原样引用它正文的留言一并删除。

## 方法目录（modules）

`modules list`列出天机能做的事，给对话里的宿主和天机工作台的“创作”页用。目录是安装包里的assets/module-catalog.json，不读工作区，`--workspace`可带可不带；不改revision。

- 返回`{"modules":[...],"groups":[...],"credit":"VVAI 调整整理","catalog_version","count","note"}`。每样本事的字段：id、name、group（base、topic、route、shared、addon、other）、use（一句话用途）、shape（交付形态）、gives（你给什么）、gets（你拿到什么）、stops（在哪里等你）、reads（它会看哪些档案）、prompt（复制给天机的那句话）、prompt_once和stops_once（只有两条主线有，一口气版本；其余为null）、placeholder（补一句要求时的示例）、stations、uses_modules、uses_note、credit。
- stations只有两条主线和Vlog有，其余是空列表。每站`{n,name,gives,you,stop}`：gives是这一站交什么，you是本人要做的，stop是none（给你看成果，不用选）、pick（等本人拿主意）或maybe（视情况才停）。
- uses_modules是这样本事对应或调用的现有模块，写成`[{task_type,name}]`，task_type来自assets/workflow-registry.json；空列表表示天机原来没有这个模块。目录只做对照，不改现有模块的任务类型和行为。
- 目录只有名称和一句话的结构信息，不含方法正文；署名统一是“VVAI 调整整理”。方法正文仍然要按知识库流程实际读取，目录不是证据。
- 校验（scripts/schemas.py的validate_catalog，每次读取都做）：署名必须是“VVAI 调整整理”；id不重复且是小写字母数字下划线；各段文字不超过网页显示的长度；stations从1起连续编号、最多12站；主线必须有stations、prompt_once和stops_once，其他本事不能有一口气版本；uses_modules只能写现有的task_type。文件不合格时`modules list`以退出码5报出，不返回半份目录。

## 创作流程（flow）

一件事按方法目录里的站点走：对话里的宿主开流程、存每一站的成果、往下走或标记在等本人、结束；天机工作台的“创作”页用`flow list`、`flow show`读出来展示。什么时候开、两种节奏怎么用见[创作流程手册](modules/creation-flow.md)。

- `flow start`：`--module`必须是`modules list`里的id；目录定了站点的本事（两条主线、Vlog）站点照目录来，其余默认一站，可用`--station`自定站名（最多12站）。`--rhythm`是step（默认）或once。once必须带`--quote`（本人要求一口气做完的原话），引擎把它写成确认原话（confirmation={action:flow_once,target_id:<FLOW-ID>}，连同raw文件）；没有原话拒绝（退出码6），什么都不写；只有目录里带一口气版本的本事可以once；step不收`--quote`和`--via`。两条主线（ip、marketing）开流程时关联写稿任务（R-038）：`--task-id`接已有任务，或`--platform`和`--purpose`一起写，同时开一个writing任务（回执task_created）；都不写也能开，next_action提醒之后用`candidates promote`带进任务。`--platform`/`--purpose`只给两条主线。`flow end`（不是`--abandon`）时，主线没有关联任务、或本人选的选题和开头没有promote进任务，回执reminders里提醒，不拦。返回flow_id、task_id、flow（同flow show）、readback和next_action。
- `flow save-station`：输入是`{"blocks":[...]}`或一个列表；`--station`不写就是当前站，只能存已经到了的站。每存一次是该站的新版本（version从1起连续），旧版本不改写。blocks四种：items（items[{label,text,warn}]）、table（title、columns、rows、note，每行格数等于列数）、links（title、items[{title,by,note,url}]、note，url只能留空或写http(s)链接）、group（group_id，指向已存的候选组）。上限：一站40块；items块60条、text 4000字、label 60字、warn 300字；table 6列、200行、每格600字、列名20字；links 40条；title 80字、note 300字。超过就拒绝。
- `flow advance`到下一站或`--to`指定的站，清掉在等本人的标记，并追加一条transition事件；最后一站之后没有下一站，用`flow end`。`flow wait`把当前站标成在等本人拿主意，`--clear`取消。`flow end`把流程记成done，`--abandon`记成abandoned；结束的流程保留，任何命令都不能再改。
- `flow link`：把流程关联到现有任务，再关联这个任务里的稿件版本；可选，只能加，不能改成别的任务。开流程时也可以用`--task-id`直接关联。
- `flow list`返回`{"flows":[{id,module,title,rhythm,current,total,waiting,updated_at,state}],"active_count","total"}`，只列进行中的，最近动过的在前；`--all`带出已结束的。`flow show --id`返回`{"flow":{id,module,title,rhythm,current,updated_at,stations,total,waiting,state,module_name,task_id,version_ids,rhythm_ref,created_at,ended_at,drafted_by,note}}`，stations每项`{n,name,state,waiting,blocks,result_id,version,saved_at}`：state是done、current或pending，blocks是这一站最新一版成果，还没到的站为空；`--all-versions`每站多一个versions列表。
- 写入：records的集合flows，一行`{id,module,title,rhythm,rhythm_ref,state,current,waiting,stations[{n,name}],results[{id,station,version,blocks,drafted_by,created_at}],task_id,version_ids,created_at,updated_at,ended_at}`。站点名在开流程时从目录抄一份存下，目录以后改名不影响已有流程。
- 校验（任何提交路径）：站点从1起连续、当前站在范围内；once流程必须有对应它自己ID的flow_once确认原话，step流程不能有；成果每站的version连续、drafted_by只能是host、blocks符合上面的形状和上限，group块指向的候选组必须存在且属于这条流程的这一站；关联的任务和版本必须存在，版本必须属于关联的任务。commit改不了也删不了已存的成果，改不了流程的本事、标题、节奏和站点，改不了已结束的流程。
- 流程成果是宿主生成的草稿，不是本人原话。要求一口气做完的那句确认原话不能作为个人事实的来源；流程、成果的ID不能登记成本人证据的来源。
- `context`的输出带`flows`栏：active_count是进行中的流程数，items是最近动过的3条，每条`{id,module,title,rhythm,current,total,station,waiting,open_groups,to_merge,updated_at,next_action}`。open_groups是当前站还等本人选的候选组；to_merge是本人已经选了（或交给天机挑）、宿主还没合稿的候选组，带selected、delegated和label；next_action写明下一步。有进行中的流程时先接着做，不重复开。流程标题或候选称呼里含未获准公开的事实原文时，这一条只带id和位置，withheld说明原因。上下文预算不够时排在留言预览之后舍弃：先把每条缩成id、current、total、waiting（标truncated），再减条数，active_count保留。

## 候选组（candidates）

宿主在某一站出的一组候选，本人在天机工作台上点选，或在对话里选。怎么存、选了之后怎么接着做见[创作流程手册](modules/creation-flow.md)。

- `candidates save --flow <FLOW-ID> [--station <N>] --input <json>`：输入字段kind（小写英文短名；网页认得openings、topics、choice、vlog_sets、props、situations、uplift）、title、columns[{key,label}]、row_columns[]、sections[{n,name,category,lead[{label,text}],items[{id,fields{},name,lead,rows[][]}]}]、extras[{id,label,note}]、allow_delegate、expect{sections,items_per_section,total}。候选和额外选项的id不写时生成`OPT-…`。只能存到已经到了的站；step流程存在当前站时把流程标成在等本人。`--replaces`指明这一组替代同一站的哪一组旧候选：旧的一组不再出现在`flow show`里，也不能再选。回执带group（不含候选正文的概况）、options（每个section的n、name和候选ID，顺序同输入）和extra_ids；候选全文用`candidates show`读。输入里写selected、delegated、status、history、merged、kept、drafted_by会被拒绝。
- 通用校验：候选和额外选项的id组内唯一；fields的key必须在columns里、值是文字；section的n从小到大不重复；候选不能是空的；带rows时组上要有row_columns，每行格数等于列数。上限：title 120字；columns和row_columns各6列、列名20字；40个section，每个30个候选，name 60字、category 40字；字段4000字、候选name 80字；lead 6条（label 40字、text 600字）；rows 200行、每格600字；extras 6个（label 40字、note 200字）。
- 期望结构：引擎不知道哪种方法该出几个（没有写死“十六法必须48个”）。输入里声明了expect就按它校验：sections是section数，items_per_section是每个section的候选数，total是总数，三项都可省；不符时拒绝并说明差在哪。
- 两套各半（R-027）：候选可以带`method_set`（小写短名），值必须是`assets/workflow-registry.json`某个模块`method_sets`里登记的套（现在是钩子的`tianji`天机开头公式、`sixteen`开头十六法）。`expect.split_evenly`列出2到4个套时，引擎要求每个候选都写了`method_set`、都在所列的套里、各套数量相等，否则拒绝。`workflow options`同样可以声明：输入写成`{"rows":[...],"split_evenly":[...]}`，每个选项的`extensions.method_set`标明套；仍可直接传选项列表，不声明就不校验。
- 多选（R-027）：输入可写`multiple: true`（本人可以一次选几个）和可选的`max_select`（2以上，不超过候选数）；写`max_select`必须同时写`multiple`。不写的组行为不变。这几个字段都是可选的，0.3 的旧工作区不用迁移。
- `candidates show --id <CAND-ID>`返回`{"group":{id,flow_id,station,kind,title,columns,sections,extras,allow_delegate,selected,delegated,status,declined,row_columns,count,kept_count,expect,replaces,replaced_by,selection,merged_item,merged_version_id,created_at,drafted_by,note,multiple,max_select,selected_items,merged_items,method_sets}}`。sections每项`{n,name,category,lead,items[{id,fields,kept,rows,name,lead,method_set}]}`。multiple是这一组能否多选，selected_items是本人选的全部候选（单选组就是selected那一个），merged_items是合进稿件的候选，method_sets是这一组用到的方法套`[{id,name}]`。status是open、selected（本人选了一个或交给天机挑）、declined（本人说都不要）或merged；selected是本人选的候选ID，没选或委托时为null；selection带确认原话、确认来源和by_rhythm（是否凭一口气流程的原话委托）。
- `candidates select --group <CAND-ID>`加`--item <ID>`、`--delegate`或`--none`三者之一。多选的组`--item`可以写几次（只能是候选，额外选项单独选，不超过max_select），history的这条记录多一个item_ids（item_id是其中第一个）；单选组写两个`--item`拒绝。写入：同一次提交里追加确认原话（confirmation={action:select_candidate,target_id:<CAND-ID>}，连同raw文件）、候选组history的一条select记录和一条select事件；当前站再没有等本人选的候选组时，流程的在等本人标记清掉。原话的来源：对话里选（via=chat）必须带`--quote`，没有就拒绝（退出码6）；网页点选（`--via workbench`）可以不带`--quote`，引擎写成“在天机工作台点选：<候选的称呼>（<CAND-ID>）”，网页传了按钮上的话就用网页传的。`--delegate`要求这一组allow_delegate=true；once流程里不带`--quote`的`--delegate`引用本人开流程时的flow_once原话，不另写原话。选择只能做一次，已经选过、已被替代、流程已结束都拒绝。
- `candidates keep --group <CAND-ID> --item <候选ID> [--remove]`：“留下来比一比”的标记，读回在候选的kept上。存放在工作区`marks/<CAND-ID>.json`（group_id、kept、updated_at，由scripts/schemas.py的KEEP_MARKS校验），不进records快照，不改revision，不需要`--expected-revision`。只能标这一组里的候选（额外选项不行），选定、合稿或被替代后不能再标。标记文件被手改坏时，`candidates show`照常返回，kept全为false，kept_error说明是哪个文件。
- `candidates reopen --group <CAND-ID> --quote "<本人原话>"`：本人明确要换时重开，追加确认原话（action:reopen_candidates）和一条reopen记录，之前的选择留在history里。只有selected、declined的组能重开，merged的不能。
- `candidates promote --group <CAND-ID> --task <任务ID> --stage topic|hook`（R-038）：把本人在流程里选定的那一个选题或开头复制成任务的选项并设为已选，导出门禁“正文必须以已选开头起头”从此也管流程稿。只能带本人选的（交给天机挑的组用`--item`写明实际用的哪个；多选的组不能带）；文字取候选的`--field`栏（默认text），没有就取候选的name。新选项的extensions记source_group、source_flow、source_item、method_set、delegated、selection_ref，选择事件引用`candidates select`那句确认原话。任务这一栏已经有选择时，要本人要换的原话`--quote`（写成select_topic/select_hook确认原话），否则退出码6。带进来以后，旧简报的选题或开头对不上就清掉（要按新选择重存简报），已有稿件时任务标成需要复核，旧稿件对不上新开头，要另存一版以这个开头起头的。流程还没关联任务时顺带关联。
- 重开或替代（R-038）：`candidates reopen`和`candidates save --replaces`时，如果这条流程关联了任务，任务标成需要复核（回执带task_requires_revalidation）；本人重新选好后再`candidates promote`，按“替换已有选择”处理。
- `candidates merge --group <CAND-ID> [--item <ID>] [--version-id <V>]`：合稿后把这一组标成merged。只有status=selected的组能标；本人选了哪个只能合哪个（`--item`可省），本人交给天机挑的必须用`--item`写明实际用的候选；多选的组默认合进本人选的全部，只用了一部分时`--item`逐个写明（只能是本人选的），merged多一个item_ids；`--version-id`可选，必须是现有的稿件版本。流程结束之前做。
- step流程的硬规则：当前站还有没选、没被替代的候选组时，`flow advance`和不带`--abandon`的`flow end`拒绝（退出码6）；once流程不受这条限制。
- 写入：records的集合candidate_groups，一行`{id,flow_id,station,kind,title,columns,row_columns,sections,extras,allow_delegate,expect,replaces,history[{action,item_id,delegated,declined,confirmation_ref,created_at}],merged{item_id,version_id,merged_at},drafted_by,created_at}`。内容存下以后不能改，history只能追加，merged只能设一次。
- 校验（任何提交路径）：候选组必须关联现有流程的某一站；每次选择都要有对应这一组ID的select_candidate确认原话（once流程里的委托可以引用这条流程的flow_once原话），一句确认只能用一次；选过不能再选，重开要有reopen_candidates确认原话；没有选择不能merged，merged的候选必须是本人选的那个或委托后宿主写明的那个；drafted_by只能是host。commit改不了候选内容、删不了候选组、改不了选择记录，也不能让step流程越过没选的候选组。
- 候选是宿主生成的草稿，不是本人原话：候选组、候选和流程成果的ID不能作为事实的来源，也不能登记成本人证据的来源；select_candidate、reopen_candidates这两类确认原话不能作为个人事实的来源，也不在consent update的范围内。
- 清除：`privacy purge --object-id <FLOW-ID>`连同这条流程的成果、候选组、选候选和重开的确认原话、相关事件、`marks/`里的标记和指向它们的留言一起清除；once流程的flow_once原话被清除时，这条流程也一起清除。`privacy purge --object-id <CAND-ID>`只清这一组及它的确认原话、标记和留言，所在流程保留，成果里指向它的group块去掉。清除任务时，关联它的流程保留，task_id和version_ids清空，候选组merged里指向它版本的version_id清空。流程成果或候选里原样引用了被清除的原话、事实时，整条流程或整组候选一起清除。预览里的flows_removed、candidate_groups_removed列出会整条清除的，flows_unlinked列出保留但清空关联的流程。


## 状态与恢复

采访：not_started→interviewing↔paused→review_pending→completed，用户提前结束为partial_completed。completed需非空回答、八维状态、报告引用与对应本人核对。首次30问、第30问核对；补充独立session。

任务收集→候选选择→drafting→review_pending→approved→exported；质量状态单列。正文和简报追加版本，上游变更触发requires_revalidation。profile_revision仅已确认事实、有效偏好、生效定位发生变化时递增；revision每次提交递增。

`repair --workspace <W>`只读。锁包含PID/主机/token/事务编号；仅本机已确认死亡进程可`repair --release-lock <token>`。未知或活锁不得按时间删除。初始化有日志可重试init。最新快照损坏不回退；保留现场，由明确核对后的受控恢复处理，不覆盖为新空档。

## 数据格式与迁移

当前数据格式0.3。打开0.1或0.2的工作区，业务命令会以退出码6提示先迁移，不读也不改资料。顺序固定：`migrate --workspace <W> --dry-run`→把结果给用户看→显式`migrate --workspace <W> --apply`。

0.2→0.3：
- dry-run不写任何文件，返回from_schema/to_schema、old_revision/new_revision、will_add（新快照文件名、新增集合、新增目录）、kept_unchanged（各集合原有条数）、steps、warnings、backup、rollback。
- apply先把records和工作区标记备份到`backups/migration-v0.2-rev<旧版号>`，再追加一份0.3快照。旧快照文件不改写；原话、事实、偏好、知识源、证据、稿件及其哈希原样带过去，授权不放宽。新增的只有：空集合consent_events、platform_profiles、saves、flows、candidate_groups，目录inbox、marks，一条migrate事件，工作区标记format_version。
- apply任何一步失败都自动回滚：删除新快照、还原标记、移除本次新建的备份和空目录，目录与迁移前逐字节一致。报错写明“已自动回滚到迁移前状态”和原因（退出码5），可以直接重试。
- 安装器（install.py、Install-Codex.ps1）在用户明确给出工作区路径时自动走这一套：先dry-run，再把records和工作区标记另存到`backups/pre-upgrade-<日期-时间>`，然后apply；失败时核对records与升级前逐字节一致后删掉这份临时备份，技能恢复成原来的版本。安装器的备份和上面的`backups/migration-*`互不覆盖；`--no-migrate`只给预览、什么都不改。没给工作区路径时安装器不碰资料，由宿主在第一次打开时按上面的顺序做。
- 迁移后0.2版引擎读不了这个工作区。要退回旧版引擎，先`migrate --rollback --confirm`：把迁移前的快照链放回，迁移后的快照另存到`backups/pre-rollback-*`。只回退最近一次迁移，不会连续退到更早的格式。
- 引擎开发：新集合登记到scripts/schemas.py的LISTS即可，blank自动带空集合，migrate会给缺这个集合的旧工作区补上；不需要为每个集合写迁移步骤。
- 数据格式已经是0.3、但缺少后来新增集合的工作区（例如用只有consent_events的0.3引擎建的，或在flows、candidate_groups加入之前建的），业务命令同样以退出码6提示“缺少本版本新增的集合”；`migrate --dry-run`、`migrate --apply`会同版本补齐空集合，规则与上面相同。

0.1→0.3一步完成：旧资料原样保留在extensions.legacy_v01及backups/migration-v01；无原始问答不补造；旧来源legacy_unverified，公开/个性化权限待重新确认。`migrate --rollback --confirm`保留当前快照到受控备份后恢复旧链。

发生隐私清除后，0.1备份禁止恢复；清除会连同backups一起清空，清除之前做的迁移备份也不再可用。

旧ID合法且不冲突时保持；跨任务重复版本ID或不适用于文件名的旧ID会有显式migration_id_map，原始完整对象保留在legacy_v01，dry-run列出映射。学员标识保持不变。失败回滚后可重新尝试同一旧档迁移，复用备份前先核对其内容和身份。

`privacy disable --collection facts|preferences|references|saves --object-id <ID> --expected-revision <N>`仅停用。`privacy purge --object-id <ID>`预览；`--confirm`永久清除相关原话、历史快照对象与依赖，清空所有可重建视图、输出、受控备份及legacy全文区。预览的summary按类别列出数量和前几条（只在预览里返回，不写进清除日志），范围过大时先和本人说明。范围规则：
- 事实、证据摘录连同它们的来源原话一起清除；人物报告、定位等综合材料被清除时，它引用的原话保留。
- 采访本身不随某段原话清除：被清除的原话、问题只从采访里拿掉，其余原话的序号不重排（允许有空号），回答里指向被清除问题的question_ids去掉；已完成采访的人物报告或本人核对被清除时，采访改为partial_completed。只有直接清除这场采访（INT-ID）才连同它的全部原话一起清除。
- 按文字连带只用被清除对象自己至少12字（不计空白）的原文，原样出现这段文字的其他对象一起清除；确认回复和更短的文字只按ID连带。
- 其他对象的extensions只去掉指向或原样引用被清除内容的条目，标题、方法套、试读秒数、同步映射照旧保留。
- 任务、平台档案、人物报告里记的“当时生效的定位”是指针：定位被清除时清成null，对象本身保留。清除授权变更的某个对象时，变更对其余对象继续有效；清除确认授权的那句原话会连带清除这次变更，预览里的consent_reverted列出授权将退回变更前状态的对象。中断时工作台封闭读取，`privacy resume --confirm`继续。清除日志只存ID；无法删除宿主聊天、模型日志、系统备份和外部副本。

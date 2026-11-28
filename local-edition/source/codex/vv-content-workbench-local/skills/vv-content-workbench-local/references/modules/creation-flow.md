# 创作流程：把一件事按站走完，成果和候选都存下来

## 解决什么
方法目录（`modules list`）里的本事，有的要走好几站，有的中间要等本人拿主意。创作流程把“这件事做到第几站、每一站交了什么、出了哪些候选、本人选了哪个”存进工作区。对话里的天机写入；天机工作台的“创作”页不带模型，只读出来展示，并记下本人在网页上点的选择。这份手册只讲引擎怎么用，不含任何方法的正文；每一站具体怎么做，按实际读到的方法来，没读到方法不能凭印象编步骤。

## 什么时候开流程
- 本人要做方法目录里的一件事：两条主线（`ip`、`marketing`）、Vlog（`vlog`），或者单独用开头处理、道具设计这类本事。先`modules list`确认是哪一样、它有几站。
- 留言箱里有网页发起的一件事（“一步步带我做一条 IP 人设视频”这类），处理这条留言时开流程。
- 一件事开一条流程。`context`的`flows`栏列出进行中的流程；同一件事接着做，用原来那条，不重复开。
- 只是问一句、改一句话、查资料，不开流程。

```text
workbench.py flow start --workspace <W> --module <目录里的id> --title "<这件事的标题>" [--rhythm step|once] [--quote "<本人要求一口气做完的原话>"] [--via chat|workbench] [--task-id <任务ID> | --platform <平台> --purpose <使命>] [--station "<站名>" ...] --expected-revision <N>
```
- `--module`必须是方法目录里的id。目录给这样本事定了站点的（两条主线、Vlog），站点照目录来，不能自定。目录没定站点的，默认只有一站（站名就是本事的名字）；确实要分几步时用`--station`自定站名，可重复，最多12站。
- 返回`flow_id`（`FLOW-`开头）、站数和`next_action`。

## 两种节奏
- `step`（默认）：一步步做。每一站做完存成果、给本人看，本人看过再往下；出了候选就停下来等本人选，本人没选不能往下走。
- `once`：一口气做完。路上不停，每一站该做的照样做、照样存，候选也照样存，由天机挑，最后只把成品交给本人。
- `once`必须带`--quote`，写本人要求一口气做完的原话，例如“一口气给我成品”。引擎把它记成确认原话（confirmation={action:flow_once,target_id:<FLOW-ID>}）。没有这句话拒绝（退出码6），什么都不写；本人没这样说就按`step`做，不能替本人决定。
- 只有方法目录里带一口气版本的本事（两条主线）可以`once`。
- 节奏不明时只问本人一次：一步步一起做，还是一口气给成品。流程开了以后节奏不能改；本人中途要换，结束这条（`flow end --abandon`）再开一条。

## 每一站做完怎么存
```text
workbench.py flow save-station --workspace <W> --id <FLOW-ID> [--station <第几站>] --input <blocks.json> --expected-revision <N>
```
- 输入是`{"blocks":[...]}`或直接一个列表。`--station`不写就是当前站。只能存已经到了的站（不超过当前站），还没到的站先`flow advance`。
- 同一站再存一次是新版本（version加1），旧版本原样保留，不改写。`flow show`显示最新一版，`--all-versions`带出每一版。
- blocks按顺序显示，四种：
  - 条目：`{"type":"items","items":[{"label":"你的原话 · 4 段","text":"…","warn":"提醒：这句是效果，要有依据"}]}`。label、warn可省。
  - 表格：`{"type":"table","title":"第 1 场 · 家里阳台","columns":["行动","景别","视角","语言"],"rows":[["…","全景","客观","—"]],"note":"可选"}`。每行的格数要等于列数。
  - 链接清单：`{"type":"links","title":"10 首参考音乐","items":[{"title":"歌名","by":"艺人／版本","note":"适配理由","url":"核验过的链接，可空"}]}`。url只能是核验过的http(s)链接，没核验过就留空，不能编。
  - 一组候选：`{"type":"group","group_id":"CAND-…"}`。一般不用自己写：候选组存好以后会自动排在这一站成果的后面；只有想把它插在别的块中间时才写这一块。
- 大小上限（超过就拒绝，不会悄悄截断）：一站最多40块；条目块最多60条，每条text最长4000字；表格最多6列、200行，每格最长600字；链接清单最多40条。整篇稿件不放在成果块里，存成稿件版本（`workflow add-version`），再用`flow link`关联。
- 成果是宿主生成的草稿，回执和`flow show`都标`drafted_by=host`。成果里可以引本人说过的话，但成果本身不是本人原话，不能当本人事实的来源。

## 出候选怎么存
这一站要本人从几个里面挑（开头、选题、道具、情境、几选一的方案、Vlog三套）时，把候选存成一组：
```text
workbench.py candidates save --workspace <W> --flow <FLOW-ID> [--station <第几站>] --input <group.json> [--replaces <旧的CAND-ID>] --expected-revision <N>
```
- 输入字段：
  - `kind`：这组候选是什么。网页认得openings、topics、choice、vlog_sets、props、situations、uplift，别的小写英文短名按普通的几选一显示。
  - `title`：一句话说明，例如“十六法各 3 案，共 48 个开头”。
  - `columns`：`[{"key":"text","label":"文案"},{"key":"scene","label":"画面"}]`，候选的`fields`只能用这里的key。
  - `sections`：`[{"n":1,"name":"法或类的名字","category":"可空","lead":[{"label":"…","text":"…"}],"items":[{"fields":{"text":"…","scene":"…"}}]}]`。一个section就是一法或一类；普通的几选一只写一个section。候选可以带`name`（这个候选叫什么）、`lead`（几句总述）和`rows`（多行内容，例如Vlog一套的15场）；用了`rows`，组上要写`row_columns`说明每列是什么。
  - `extras`：不属于任何一法的选项，例如`[{"id":"keep","label":"保留原题","note":"…"}]`。
  - `allow_delegate`：这一组能不能交给天机挑，默认false。方法不允许代选的（例如Vlog选套）就写false。
  - `expect`：可选的自查声明，例如`{"sections":16,"items_per_section":3,"total":48}`。声明了引擎就按它校验，少一个都拒绝并说明差在哪。引擎自己不知道哪种方法该出几个，所以要出满的候选请声明。
  - `expect.split_evenly`：候选由几套方法各出一半时声明，例如钩子的`["tianji","sixteen"]`；每个候选要写`method_set`标明用的是哪套，引擎校验每个都标了、各套数量相等。什么时候声明见[钩子](hooks.md)。方法套在`assets/workflow-registry.json`的`method_sets`里登记。
  - 候选的`method_set`：可选，这个候选用的是哪套方法；`candidates show`在候选上原样返回，组上的`method_sets`给出这一组用到的套和中文名，网页按它标注。
  - `multiple`：可选，写`true`表示本人可以一次选几个（例如内容升华“采用哪些”）；`max_select`可选，最多选几个（2以上）。不写就和以前一样只能选一个。
- 候选和额外选项的id不写时由引擎生成（`OPT-`开头），自己写的话组内不能重复。回执的`options`按输入顺序给出每个section里候选的id，之后记选择、标合稿用的就是这些id。
- 只能存到已经到了的站。`step`流程里存在当前站的候选，会把流程标成在等本人。
- 候选组存下以后内容不能改。要换一批（本人说“这一法再出三个”“都不满意”），另存一组并用`--replaces`指明替代哪一组：旧的一组从网页这一站撤下，不能再选。
- 选择、委托、合稿状态和“留下来比”的标记都不由宿主写进输入，写了会被拒绝。
- 上限：最多40个section，每个section最多30个候选，每个字段最长4000字；`columns`、`row_columns`最多6列；`extras`最多6个；`lead`最多6条；`rows`最多200行。

## 本人选了之后怎么接着做
- 本人在网页上点选，网页调用`candidates select --group <CAND-ID> --item <候选ID> --via workbench`（交给天机挑是`--delegate`）。引擎把这次点选记成本人的确认原话（confirmation={action:select_candidate,target_id:<CAND-ID>}，via=workbench）。
- 本人在对话里选，宿主来记，必须带本人的原话：
```text
workbench.py candidates select --workspace <W> --group <CAND-ID> --item <候选或额外选项的ID> --quote "<本人原话>" --expected-revision <N>
workbench.py candidates select --workspace <W> --group <CAND-ID> --delegate --quote "<本人说‘你决定’的原话>" --expected-revision <N>
workbench.py candidates select --workspace <W> --group <CAND-ID> --none --quote "<本人说都不要的原话>" --expected-revision <N>
```
  没有原话拒绝（退出码6）。宿主不能替本人选，不能替本人说“你决定”，对话里也不用`--via workbench`。
- 可以多选的组（`multiple: true`）：`--item`写几次就选几个，例如`candidates select --group <CAND-ID> --item <ID1> --item <ID2> --quote "<本人原话>"`；只能多选候选，额外选项只能单独选；超过`max_select`拒绝。读回的`selected_items`列出选了哪些（`selected`是其中第一个），`label`是这几项的称呼连起来。合稿时`candidates merge`默认把本人选的几个都记为合进去；只用了其中一部分时用`--item`逐个写明，只能是本人选的。没声明多选的组写两个`--item`会被拒绝。
- 一组只能选一次。已经选过再选会被拒绝；本人想换，要么本人明确说重开（`candidates reopen --group <CAND-ID> --quote "<本人原话>"`，之前的选择留在记录里），要么宿主另存一组（`--replaces`）。已经合稿的组不能重开，只能另存一组。
- 本人回到对话说“接着做”时：
  1. `context`的`flows`栏会写明哪一组已经选了、选的是什么；或`candidates show --id <CAND-ID>`读`selected`、`delegated`、`declined`。
  2. 照这个选择合稿。稿件走`workflow add-version`，质量门禁和审阅照旧。
  3. `candidates merge --group <CAND-ID> [--item <实际用的候选ID>] [--version-id <合稿后的版本ID>]`把这一组标成已合稿。本人选了哪个就只能合哪个；本人交给天机挑的，用`--item`写明实际用了哪个。
  4. `flow advance`到下一站，或`flow end`。
- 本人还没选时不能往下走：`step`流程里当前站有没选的候选组，`flow advance`和`flow end`都会被拒绝（退出码6）。本人说这一组都不要，用`--none`记下再往下。本人不做了，用`flow end --abandon`。
- `once`流程不停下来问：候选存好后`candidates select --group <CAND-ID> --delegate`（不用带原话，引用的是本人开流程时要求一口气做完的那句话；这一组要`allow_delegate=true`），然后`candidates merge --item <实际用的候选ID>`。在`once`流程里替本人选定某一个仍然不行。
- `candidates keep --group <CAND-ID> --item <候选ID> [--remove]`是网页上“留下来比一比”的标记，读回在候选的`kept`上。它不进档案快照，不改revision，也不需要`--expected-revision`；选定以后就不能再标。

## 往下走、等本人、结束
```text
workbench.py flow advance --workspace <W> --id <FLOW-ID> [--to <第几站>] --expected-revision <N>
workbench.py flow wait --workspace <W> --id <FLOW-ID> [--clear] --expected-revision <N>
workbench.py flow end --workspace <W> --id <FLOW-ID> [--abandon] --expected-revision <N>
```
- `flow advance`到下一站；`--to`直接去某一站（本人说“回第 4 站重做”时用）。往下走会清掉“在等本人”的标记。最后一站做完用`flow end`，不是`advance`。
- `flow wait`把当前站标成“在等本人拿主意”，网页上这条流程会显示在等本人。交了成果要等本人看、等本人补材料时用它；出候选时不用，`candidates save`会自己标。本人选完候选后引擎会清掉标记；别的情况`flow advance`会清，或用`--clear`只清标记。
- `flow end`结束流程：做完了是`done`；本人不做了加`--abandon`，记成`abandoned`。结束的流程保留，不能再改，也不再出现在`flow list`里（`--all`能看到）。候选的合稿标记要在结束之前做。

## 关联任务和稿件
```text
workbench.py flow link --workspace <W> --id <FLOW-ID> [--task-id <任务ID>] [--version-id <稿件版本ID>] --expected-revision <N>
```
- 流程里写出来的初稿、终稿，照旧走任务和稿件版本（`workflow start`、`workflow add-version`），质量门禁和审阅不变。
- 选题和开头要带进任务（R-038）：两条主线开流程时用`--task-id`或`--platform`、`--purpose`关联写稿任务；本人在选题站、开头站选定以后，用`candidates promote --group <CAND-ID> --task <任务ID> --stage topic`或`--stage hook`带进去。主线是先写初稿、后定开头：开头带进任务后，之前的稿件对不上，再存一版以这个开头起头的终稿，门禁才会放行。不带进任务，导出门禁查不到开头，`flow end`会提醒。
- 关联是可选的，只是让稿件页和创作页能互相跳转：流程可以关联一个任务（开流程时`--task-id`，或之后`flow link`），再关联这个任务里的稿件版本。关联只能加，不能改成别的任务。

## 网页读什么、留言带什么
```text
workbench.py flow list --workspace <W> [--all]
workbench.py flow show --workspace <W> --id <FLOW-ID> [--all-versions]
workbench.py candidates show --workspace <W> --id <CAND-ID>
```
- `flow list`返回进行中的流程：id、module、title、rhythm、current、total、waiting、updated_at、state。`waiting=true`表示停在等本人。
- `flow show`返回每一站的n、name、state（done、current、pending）、waiting和blocks；还没到的站blocks为空。
- `candidates show`返回这一组的全部候选，以及selected（本人选的那个）、delegated（交给天机挑）、status（open、selected、declined、merged）。
- 网页上针对一条流程或一组候选的留言（“这一法再出三个”“分镜第 2 场改成主观视角”），`inbox add --target`带的是`FLOW-…`或`CAND-…`。处理这类留言时在那条流程、那组候选上做，做完`inbox done`。

## 不能做什么
- 不能没有本人原话就开`once`流程，不能替本人选候选，不能替本人说“你决定”，不能把自己代拟的话当成本人说的。
- 不能在本人没选的时候把候选组标成已合稿，也不能合一个本人没选的候选。
- 不能改写或删除已经存下的成果和候选；要改就再存一版、另存一组。
- 候选和流程成果都是宿主生成的草稿：不能登记成本人原话、本人证据或本人事实，选候选的那句确认也不能当本人事实的来源。为了表达设计出来的故事、人物、情境不写回档案；当真实证明用的效果、案例、数据仍然要有依据。道具、情境、升华、Vlog 的稿件存进对应任务类型（`prop_design`、`situation_design`、`content_uplift`、`vlog_design`），档案里没有的经历由引擎列成提醒（`experience_reminders`），不拦截。
- 不能把没核验过的链接写进url。
- 不能凭印象编方法步骤：引擎只存流程和候选，方法正文要按知识库流程实际读到才算用过。道具设计、情境设计、内容升华、Vlog设计、开头十六法以及两条主线的正文是老师原包，在对应的方法 skill（`tianji-prop`、`tianji-situation`、`tianji-uplift`、`tianji-vlog`、`tianji-opening`、`tianji-ip`、`tianji-marketing`）的 `orig/` 里，用法见各自的模块手册（[道具设计](prop-design.md)、[情境设计](situation-design.md)、[内容升华](content-uplift.md)、[Vlog设计](vlog-design.md)、[钩子](hooks.md)）。

## 清除
`privacy purge --object-id <FLOW-ID 或 CAND-ID>`先预览。清除流程会连同它每一站的成果、它的候选组、选候选的确认原话、“留下来比”的标记和指向它的留言一起清除（预览的`flows_removed`、`candidate_groups_removed`）。只清除一组候选时，所在的流程保留。清除任务时，关联它的流程保留，只是关联清空（`flows_unlinked`）。流程成果或候选里原样引用了被清除的原话、事实时，整条流程或整组候选一起清除。

## 保存与续接
流程和候选组存在个人工作区的records里（集合`flows`、`candidate_groups`），“留下来比”的标记在工作区的`marks/`目录。写入命令都带`--expected-revision`（`candidates keep`除外），返回真实的`persistence_receipt`。Codex和Claude Code指向同一工作区时，任一边开的流程另一边都能接着做。用旧版引擎建的工作区第一次用时会提示缺少这两个集合，按`migrate --dry-run`、`migrate --apply`补齐。

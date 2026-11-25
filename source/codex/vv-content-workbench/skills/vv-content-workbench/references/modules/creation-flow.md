# 创作流程：把一件事按站走完，每一站的成果都存下来

## 解决什么
方法目录（`modules list`）里的本事，有的要走好几站，有的中间要等本人拿主意。创作流程把“这件事做到第几站、每一站交了什么、是不是在等本人”存进工作区。对话里的天机写入，天机工作台的“创作”页只读出来展示。这份手册只讲引擎怎么用，不含任何方法的正文；每一站具体怎么做，按实际读到的方法来，没读到方法不能凭印象编步骤。

## 什么时候开流程
- 本人要做方法目录里的一件事：两条主线（`ip`、`marketing`）、Vlog（`vlog`），或者单独用开头处理、道具设计这类本事。先`modules list`确认是哪一样、它有几站。
- 留言箱里有网页发起的一件事（“一步步带我做一条 IP 人设视频”这类），处理这条留言时开流程。
- 一件事开一条流程。同一件事接着做，用`flow list`找到原来那条继续，不重复开。
- 只是问一句、改一句话、查资料，不开流程。

```text
workbench.py flow start --workspace <W> --module <目录里的id> --title "<这件事的标题>" [--rhythm step|once] [--quote "<本人要求一口气做完的原话>"] [--via chat|workbench] [--task-id <任务ID>] [--station "<站名>" ...] --expected-revision <N>
```
- `--module`必须是方法目录里的id。目录给这样本事定了站点的（两条主线、Vlog），站点照目录来，不能自定。目录没定站点的，默认只有一站（站名就是本事的名字）；确实要分几步时用`--station`自定站名，可重复，最多12站。
- 返回`flow_id`（`FLOW-`开头）、站数和`next_action`。

## 两种节奏
- `step`（默认）：一步步做。每一站做完存成果、给本人看，本人看过再往下；要本人拿主意的地方停下来等。
- `once`：一口气做完。路上不停，每一站该做的照样做、照样存，最后只把成品交给本人。
- `once`必须带`--quote`，写本人要求一口气做完的原话，例如“一口气给我成品”。引擎把它记成确认原话（confirmation={action:flow_once,target_id:<FLOW-ID>}）。没有这句话拒绝（退出码6），什么都不写；本人没这样说就按`step`做，不能替本人决定。
- 只有方法目录里带一口气版本的本事（两条主线）可以`once`。
- 节奏不明时只问本人一次：一步步一起做，还是一口气给成品。流程开了以后节奏不能改；本人中途要换，结束这条再开一条。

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
  - 一组候选：`{"type":"group","group_id":"CAND-…"}`，指向已经存好的候选组。
- 大小上限（超过就拒绝，不会悄悄截断）：一站最多40块；条目块最多60条，每条text最长4000字；表格最多6列、200行，每格最长600字；链接清单最多40条。整篇稿件不放在成果块里，存成稿件版本（`workflow add-version`），再用`flow link`关联。
- 成果是宿主生成的草稿，回执和`flow show`都标`drafted_by=host`。成果里可以引本人说过的话，但成果本身不是本人原话，不能当本人事实的来源。

## 往下走、等本人、结束
```text
workbench.py flow advance --workspace <W> --id <FLOW-ID> [--to <第几站>] --expected-revision <N>
workbench.py flow wait --workspace <W> --id <FLOW-ID> [--clear] --expected-revision <N>
workbench.py flow end --workspace <W> --id <FLOW-ID> [--abandon] --expected-revision <N>
```
- `flow advance`到下一站；`--to`直接去某一站（本人说“回第 4 站重做”时用）。往下走会清掉“在等本人”的标记。最后一站做完用`flow end`，不是`advance`。
- `flow wait`把当前站标成“在等本人拿主意”，网页上这条流程会显示在等本人。`step`流程里，交了成果要等本人看、等本人补材料时用它；本人回话后`flow advance`会清掉，或用`--clear`只清标记。
- `flow end`结束流程：做完了是`done`；本人不做了加`--abandon`，记成`abandoned`。结束的流程保留，不能再改，也不再出现在`flow list`里（`--all`能看到）。

## 关联任务和稿件
```text
workbench.py flow link --workspace <W> --id <FLOW-ID> [--task-id <任务ID>] [--version-id <稿件版本ID>] --expected-revision <N>
```
- 流程里写出来的初稿、终稿，照旧走任务和稿件版本（`workflow start`、`workflow add-version`），质量门禁和审阅不变。
- 关联是可选的，只是让稿件页和创作页能互相跳转：流程可以关联一个任务（开流程时`--task-id`，或之后`flow link`），再关联这个任务里的稿件版本。关联只能加，不能改成别的任务。

## 网页读什么
```text
workbench.py flow list --workspace <W> [--all]
workbench.py flow show --workspace <W> --id <FLOW-ID> [--all-versions]
```
- `flow list`返回`{"flows":[{id,module,title,rhythm,current,total,waiting,updated_at,state}],"active_count","total"}`，只列进行中的，最近动过的在前。
- `flow show`返回`{"flow":{id,module,title,rhythm,current,updated_at,stations:[{n,name,state,waiting,blocks,…}],total,waiting,state,module_name,task_id,version_ids,…}}`。station的state是done、current或pending；还没到的站blocks为空。

## 不能做什么
- 不能没有本人原话就开`once`流程，不能把自己代拟的话当成本人的要求。
- 不能改写或删除已经存下的成果；要改就再存一版。
- 不能把流程成果里的文字登记成本人原话或本人事实。
- 不能把没核验过的链接写进url。
- 不能凭印象编方法步骤：这一版引擎只存流程，方法正文要按知识库流程实际读到才算用过。

## 保存与续接
流程存在个人工作区的records里（集合`flows`）。每条写入命令都带`--expected-revision`，返回真实的`persistence_receipt`。Codex和Claude Code指向同一工作区时，任一边开的流程另一边都能接着做。用旧版引擎建的工作区第一次用时会提示缺少`flows`集合，按`migrate --dry-run`、`migrate --apply`补齐。

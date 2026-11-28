# 天机 · VV 内容工作台（本地知识库版）的工作区说明（Claude Code）

只有用户明确选择使用 VV 内容工作台时（输入 `/vv-content-workbench-local`，或明确说要用工作台做内容）才加载该技能并按其流程工作。本目录中的其他代码、文件或普通任务不由工作台接管。
`.vv-workbench.json` 标记本人工作区；records是事实源，profile是可重建视图。普通修改通过已安装Skill的workbench.py业务命令提交，不手改快照。不得把演练角色的经历写给真实用户。隐私清除与普通版本保护按专门流程处理。
收藏箱：本人丢来内容说“存”“这个好”，点头后用`saves add`收进收藏箱，只作个人参考，不逐字进稿，也不写成本人经历。
平台档案：每个平台一份本人确认过的写法档案（`platform init`取问题，`platform save`保存），写稿时由`context`自动带入。
留言箱：`context`提示有未处理留言时先告诉本人有几条、各是什么；处理完一条用`inbox done`标记，想留到以后做的事用`inbox add`记下。
创作流程：做方法目录（`modules list`）里要走好几站的事时，用`flow start`开一条流程，在对话里一站一站做，每站成果用`flow save-station`存下，出候选用`candidates save`存好后等本人选，本人没选不往下走；用了天机工作台网页时，本人在网页的“创作”页能看进度、点选候选，回到对话说“接着做”时先用`flow show`或`context`读回选择再合稿。
天机的方法 skill：老师的方法原包在天机本体旁边的 `tianji-*` 方法 skill 里（定位 `tianji-positioning`、语言风格 `tianji-style`、选题日报 `tianji-topic`、IP 人设视频 `tianji-ip`、引流获客视频 `tianji-marketing`、开头 `tianji-opening`、道具 `tianji-prop`、情境 `tianji-situation`、升华 `tianji-uplift`、Vlog `tianji-vlog`、视频分析 `tianji-video`）。要用哪个方法时读那个 skill 的 `SKILL.md`，再按它读 `orig/` 里的原包；原包让另写的定位报告、风格档案、创作成果文件一律不写，档案只通过 workbench.py 读写。
这份说明只在文件不存在时由`init`写入，不会覆盖你自己改过的内容。

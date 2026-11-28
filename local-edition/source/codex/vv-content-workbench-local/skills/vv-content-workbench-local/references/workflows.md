# 任务模块路由

只加载当前模块。所有模块使用同一状态、权限、证据、检索和质量服务。

- [采访](modules/interview.md)：先采访我，保留原话，最多30问
- [平台档案](modules/platform-profile.md)：第一次给小红书写东西，先把这个平台的受众、语气、形式定下来
- [人物与内容资产报告](modules/profile-report.md)：先用已有资料整理人物报告
- [IP定位](modules/positioning.md)：给我三种内容定位供选择
- [选题](modules/topics.md)：围绕硕士申请给我10个信任选题
- [钩子](modules/hooks.md)：围绕这个题给我6种直击痛点的开头（天机开头公式和开头十六法各出一半）
- [创作简报](modules/content-brief.md)：用已选开头写一份信任使命简报
- [文案与口播](modules/writing.md)：按这个简报写65秒口播
- [分镜与拍摄](modules/storyboard.md)：给我能用单机位拍摄的版本
- [道具设计](modules/prop-design.md)：给这篇稿想道具，三类各三个，选了以后改进稿子里
- [情境设计](modules/situation-design.md)：把这段口播放进情境里，两个对观众说、两个第三方记录
- [内容升华](modules/content-uplift.md)：看看这篇哪里能补金句和理论拔高，我挑几条用
- [Vlog设计](modules/vlog-design.md)：给我三套 Vlog 方案，选一套出分镜和参考音乐
- [单篇与账号拆解](modules/benchmark.md)：拆解这一篇，再说明哪些机制适合我
- [收藏箱](modules/saves.md)：这段写得好，存一下；我收藏过关于开头钩子的东西吗
- [学习库](modules/learning.md)：收藏这条视频，学完以后写稿时用上
- [同行/跨行业仿写](modules/imitation.md)：把商业原作的表达机制迁移到留学申请
- [实质二创](modules/secondary-creation.md)：围绕同一问题加一个新观点进行二创
- [润色与格式适配](modules/rewrite.md)：只让这篇更口语化，不加观点
- [热点检索与创作](modules/hotspots.md)：找与我的定位有关的近期事件；无网就给常青题
- [起号计划](modules/launch.md)：每周只能拍两次，给我14天计划
- [运营复盘](modules/review.md)：复盘这条内容，缺失指标保持空
- [事实与表达质量](modules/quality.md)：检查这篇哪些句子没有依据
- [创作流程](modules/creation-flow.md)：一步步带我做一条 IP 人设视频；一口气给我成品

留言箱不是模块：`处理网页上的留言`时用`inbox list`读出未处理的留言，按内容进入上面对应的模块，处理完`inbox done --id <留言ID>`；用法见[保存接口](storage.md)。记长期偏好用`preference add`，本人事后改授权用`consent update`，建或改平台档案用`platform init`、`platform save`，随手收藏用`saves add`，都不建任务。

方法目录不是模块：本人问天机能做什么、或没想好用哪样方法时，`modules list`取目录（名字、用途、交付形态、停点、复制给天机的那句话、对应的现有模块），按目录回答；目录不含方法正文，用法见[保存接口](storage.md)。

道具、情境、升华、Vlog 四个模块允许按表达需要设计故事、人物和情境：稿件版本里档案没有的经历只列成提醒（`experience_reminders`），不拦截、不写回档案；当真实证明用的效果、客户反馈、数据和资历照旧要依据。其他模块照旧按“不编造本人经历”拦截。

旧script/shoot映射writing/storyboard，hotspots映射hotspot；title/cover沿用平台选题/标题方法；所有平台标题不超过20字，用`tools title`核对。原method ID不变。

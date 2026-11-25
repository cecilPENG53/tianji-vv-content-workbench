# 原生宿主验收操作

使用新的合成工作区，不触碰真实学员资料。每项记录客户端版本、模型可见版本、日期、输入、首次结果、重试次数、实际证据路径、人工评审者。

| 子项 | 操作 | 当前范围 |
|---|---|---|
| Codex显式调用 | 安装导入后在新任务输入$vv-content-workbench，提供S01资料，检查工具发现、原话、定位、钩子与新任务续接 | NOT_TESTED；当前实施对话不是新安装Skill触发实测 |
| Claude Code显式调用 | `install.py --host claude`装到真实主目录后新开会话，输入/vv-content-workbench，检查技能加载、工作区CLAUDE.md生效、doctor显示local_ok，以及与Codex指向同一工作区时的续接 | NOT_TESTED；安装、重装、升级、回滚只在中文空格假主目录里自动测试和走查过（HOST01—05、UPG01—08，以及开发仓库的reports/v0.3-install-walkthrough.md） |
| Claude Code下的connection | 在Claude Code执行环境里跑connection diagnose，再由本人授权后connection check只读一篇正文 | diagnose已在Claude Code桌面端的命令行工具里实测返回ready_to_check（v0.3安装器走查第21步）；connection check与lark-cli真实联网读取NOT_TESTED |
| WorkBuddy | 导入ZIP、确认相对资源可读、运行脚本、重启/新任务续接 | NOT_TESTED；未操作目标客户端 |
| PowerShell | 中文空格假HOME中安装、重复、升级及失败恢复；Install-Claude.ps1、Install-Codex.ps1 -Target auto | 实际自动测试结果见automated-tests.json（记录了本机实际的PowerShell版本）；未更改真实HOME。本机没有的PowerShell版本NOT_TESTED |
| 双击安装.bat | 在资源管理器里双击，看中文输出和装到的宿主 | NOT_TESTED；自动测试只检查它是纯ASCII文本，并单独跑过它调用的Install-Codex.ps1 -Target auto |
| 升级自动迁移（真实资料） | 给出本人真实工作区升级到0.3，核对pre-upgrade备份、新快照和doctor | NOT_TESTED；只用合成的0.2工作区测过成功、失败回滚和重复运行 |
| 天机工作台网页点选 | 网页上点选候选（含多选）、确认，引擎记成--via workbench | NOT_TESTED（随本包）；网页不在本安装包内，命令行直接传参已测。网页对仓库引擎源码的点选在开发仓库另有验证（reports/tianji-create-2026-11-27/验证说明.md），不算本包的验收 |
| v0.4四个创作模块与两套各半 | 新会话里分别说“用道具设计/情境设计/内容升华/Vlog设计……”和“给我6个开头”，看宿主是否先context取方法卡并实际读M07—M11、候选是否标method_set并声明split_evenly、内容升华是否让本人多选、设计的经历是否列成提醒而证明性内容被拦、Vlog没有联网能力时是否如实说明未核验音乐 | NOT_TESTED；只有合成工作区的命令行走查（开发仓库reports/r027-batch1-walkthrough.md）和自动测试R27E01—07、R27M01—06 |
| macOS / Linux | 用Python入口安装到Codex和Claude Code并跑doctor | NOT_TESTED；本机只有Windows |
| 飞书成功 | 本人授权后只读一篇正文、记录篇章/时间/范围；不要声称全库接通 | NOT_TESTED |
| 飞书取消 | 取消授权，确认可转本地且不循环催授权 | NOT_TESTED |
| 飞书失效 | 撤销/过期后再次读，显示needs_reauth和降级 | NOT_TESTED |
| 飞书部分 | 仅允许部分文档，结果只声明已读取范围 | NOT_TESTED |

语义质量：按S01—S05五类创作者以及私人故事、无依据业绩、已选钩子、跨行业、无网条件运行。本人适配、依据充分、表达自然、可执行各1—5分，附具体证据。未评分不能填写“达到4分”。每次保留首次输出；补救重写另记。最终发布前由使用者完成目标客户端验收。

v0.3新增命令（收藏箱、平台档案、授权变更、偏好、留言箱、创作流程、候选）的宿主侧验收：在真实会话里看宿主是否按手册在合适的时机调用、是否只在有本人原话时写确认、是否把候选和流程成果当草稿而不当本人事实。当前全部NOT_TESTED，只有开发仓库里的命令行走查（reports/v0.3-*-walkthrough.md，不随安装包分发）。

v0.4新增的四个创作模块和开头十六法：方法正文的生成质量（道具是否贴合、情境是否成立、升华是否自然、Vlog分镜是否可拍、48个开头是否各自体现该法）没有人工评分，NOT_TESTED；改写后的方法经本人看过，老师未审。

# 天机本地知识库版 v0.2.7 验证报告

## v0.2.7 变更：使用手册补充资料备份说明

- 《02_使用手册.md》第八节新增“记得备份”：资料只存在资料工作区一个文件夹里，建议每轮采访或定稿后复制备份。
- 常见问题“升级会丢资料吗”补充：命令行装过的重装时`-Workspace`指向同一文件夹；升级前顺手备份。
- 来源：需求池R-010的文档部分；R-010的迁移进双击安装、备份自动清理尚未开发。
- Skill业务代码、安装器、知识库快照与v0.2.6相同（快照SHA256不变）。以下v0.2.6的验证结论在本版重新执行了自动测试与分发验收，结果见`automated-tests.json`、`distribution-tests.json`；PowerShell 5.1实装对本版最终包重跑，见`reports/local-v0.2.7-install-verification.md`。

---

以下为v0.2.6验证记录（本版沿用）：

# 天机本地知识库版 v0.2.6 验证报告

基于原版v0.2.2，同步原版v0.2.4—v0.2.5的学习库与20字标题。Skill ID为`vv-content-workbench-local`，工作区schema仍为0.2，v0.2.5及原版0.2工作区可直接续接。对应需求池R-009。

## v0.2.6 变更

- 学习库（原版R-003）：`learning save/list`，`knowledge bundle`新增learnings栏，未获公开授权的方法和收藏标为guidance_only，质量门禁拦截连续24字以上照搬。按原版v0.2.2→v0.2.5的git差异移植；`SKILL.md`、`storage.md`、`retrieval_service.py`三处与本地版改动冲突，手工合并，保留本地导出（LKB-）分段的检索与摘录逻辑。
- 标题20字（原版R-005）：`tools title`，SKILL.md要求给出标题前先核对；三篇通用方法的标题说明随原版更新，方法索引同步原版哈希。
- 知识库快照换成2026-10-14用lark-cli（本人身份、只读命令）重新导出的完整内容，见下节。
- 首次安装环境自检：`双击安装.bat`先逐项检查安装包解压、Python 3.10+、包内文件校验、磁盘空间、安装路径长度、Codex/Claude Code、技能目录写入权限、资料工作区，每项显示“通过/需处理”和处理办法，结果另存`安装体检结果.txt`。缺Python时**不再询问，直接静默安装**（winget优先，python.org官方安装程序兜底并校验签名，仅当前用户）；`-NoInstallPython`可关闭。
- 安装目标：`install.py --host auto|codex|claude`，默认auto：检测到哪个装哪个，两个都检测到就都装，都没检测到则两边都放并给出下载地址。多目标安装任一失败时全部回滚。Claude Code装到`.claude/skills`，备份在`.claude/vv-content-workbench-backups`。`--check-only`只自检。
- `init`为工作区同时写`AGENTS.md`（Codex）和`CLAUDE.md`（Claude Code），已有文件不覆盖；已有工作区再次init也会补上缺的那个。
- 新增《02_使用手册.md》：能做什么、首次使用、完整示例路径、各功能示例说法、知识库内容、隐私、规则限制、常见问题。《00_安装与开始使用》《01_与飞书原版的区别》同步更新。
- 测试入口`tests/run_tests.py`新增`--output`，开发运行不再覆盖发布证据。

## 本次知识快照

- 2026-10-14 20:17 从固定入口`https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd`导出：113个页面，成功113、跳过0、失败0；83个图片资源全部下载，正文中没有残留飞书链接。导出工具为开发端`local-edition/export_feishu.py`，不进入安装包。
- 114个Markdown文件（113页加导出README）、83个图片文件，总计26,793,510字节。106篇文字内容生成267个最长1800字符的连续原文分段；7个目录/导出说明/短入口仅作导航；1个纯图片页面《100个情绪化标题模版》可按标题检索，未OCR。88个本地链接全部存在。
- 原版63条通用方法继续保留。
- 快照SHA256：`9c59fc1c131a64f3377ee5daa392d4e1e88b51f83e9055088b2d05e4245bb9ee`。
- 与2026-09-27快照相比：95个Markdown逐字节相同；17个有少量文字差异（正文相似度0.986—0.999）；一个文件名由`反认知_.md`改为`反认知.md`；图片相同。另外修正了导出格式：飞书正文开头的`<title>`标签改为Markdown一级标题，页面标题因此按真实页名进入索引（旧快照里部分页面以正文第一个小标题作为标题）。
- 导出过程中发现并修正：首次导出在Windows上写成CRLF换行，会使分段偏移失配（测试捕获）；已改为LF写出并按字节无损转回，转换前确认文件内没有独立的`
`。

## 已完成验证

Windows 11 / Python 3.12.14，60项自动测试通过，0失败、0跳过；明细见`automated-tests.json`。其中原有46项、移植原版学习库与标题测试8项（LRN01—LRN06、TTL01—TTL02）、新增安装器测试6项：

1. 按用户目录检测Codex/Claude Code，都没有时两边都装。
2. 自检报告覆盖Python、安装包、磁盘、路径、两个宿主、AI工具、工作区，每个未通过项都有处理办法。
3. 用户目录尚不存在时磁盘检查不崩溃（分发验收曾因此失败，已修复并加回归）。
4. 两边同时安装、各自校验，工作区生成AGENTS.md与CLAUDE.md，个人记录不变，重复安装保持不变。
5. 第二个宿主切换失败时，第一个宿主的新副本移除、旧副本恢复。
6. `--check-only`只输出报告，不写技能目录。

分发验收全部通过，见`distribution-tests.json`：重复构建ZIP哈希相同；Codex/WorkBuddy包内业务文件一致；完整包解压后逐文件哈希正确；在中文、空格目录实际安装并通过doctor；安装后CLI实际读取知识并生成保存回执；替换新导出并升级后个人记录和已读证据保持不变。

Windows PowerShell 5.1.26100实测：候选包按学员方式解压后运行`Install-Codex.ps1`（合成用户目录与合成工作区），自检9项输出正确（两宿主均未检测到时标“需处理”并给出下载地址），两边安装成功，显示知识库114篇/267段与两种开场白，`安装体检结果.txt`以UTF-8写出可读；再次运行显示“已是同一版本，保持不变”；安装后的副本中`tools title`对21字标题返回超限1字，`learning list`正常。

## 尚未覆盖的范围（NOT_TESTED）

- 没有在“电脑上完全没有Python”的机器上实测静默安装：winget分支、python.org下载分支、签名校验和装后继续均未真机执行（避免改动本机系统）；本版只把v0.2.5的询问改为默认直接安装，安装代码本身未改。
- 没有直接双击`双击安装.bat`实测（它会装进本人真实用户目录）；实测的是它调用的同一个`Install-Codex.ps1`，参数为合成用户目录。
- 没有在真实Codex或Claude Code会话里调用`$vv-content-workbench-local`、`/vv-content-workbench-local`，未验证宿主是否每次先跑`tools title`、是否按手册回答“能做什么”。
- Mac上`python3 install.py --host auto`未实测。
- 浏览器下载的压缩包双击bat时可能出现SmartScreen提示，未实测。

- 未在Codex/WorkBuddy原生插件导入界面逐个试装；通过的是独立安装器及CLI路径。
- 导出完整性以lark-cli返回的目录与正文为准；没有逐页人工比对飞书网页显示。
- 未OCR83张图片，不宣称图片内文字已进入全文检索。
- 未进行新一轮真实用户对话或成稿质量评估；自动测试证明状态、检索、引用和安装行为，不证明文案效果。
- 知识库读取无需网络；生成仍取决于宿主模型。云端宿主使用时，选取片段会进入该宿主上下文。

重建时传`--knowledge-dir`会重新验证该次导出的文件/链接/分段，包内历史自动测试报告仍对应本次原始受测快照，不能当作对任意新知识内容的质量验证。

## 历史版本

## v0.2.5 变更：双击安装与自动安装 Python

- 新增`双击安装.bat`；`Install-Codex.ps1`在未指定`-Python`时自动查找3.10+解释器（PATH、py启动器、常见安装目录、uv），失败给出中文指引；已装版本自动按升级处理。
- 没有Python时询问后自动安装：优先winget（Python.Python.3.12，仅当前用户），失败则下载python.org官方3.12.10安装程序，校验Authenticode签名为Python Software Foundation后静默安装；非交互运行不安装，可用`-InstallPython`显式允许。
- 脚本以UTF-8 BOM保存，避免中文Windows PowerShell 5.1乱码。
- 安装说明改为"解压→双击→重启Codex"，并提示不要让Codex代装。
- 知识库快照和Skill业务代码未变化。
- 实际验证结果和NOT_TESTED项见reports/local-v0.2.5-install-verification.md。

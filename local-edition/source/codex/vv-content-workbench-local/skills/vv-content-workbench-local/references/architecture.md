# 工作台结构

单一Skill入口与宿主模型 + 本地标准库服务。状态服务负责CAS/深度不可变/事务快照，采访服务负责原话和计数，档案服务负责定位确认，检索服务负责权限/正文/回执，流程服务负责选择和简报，质量服务负责确定性门禁。语义追问、候选质量、事实支持关系与表达由宿主模型完成，并留下复核记录。

records/rev_XXXXXX.json是唯一已提交事实源；raw/evidence/artifacts先写后引用，失败遗留文件不参与检索；profile/indexes可重建。输入保护不等同于防御拥有本机写权限的攻击者；不要手改文件。细节见storage.md。

仅本地模式也可创作；外部来源按需调用获准工具。无Python或无文件写权限降低能力并披露。通用权重25/55/20，具体配置与引用数分别展示。内容产出模块复用同一对象，不按模块复制个人档案。

inbox_service负责留言箱：`inbox/`下一条留言一个文件，受schema校验，独立于事实快照，不改变revision。授权变更是records里只追加的consent_events，授权一律按最新生效状态读取（state_service的effective_scope、effective_permissions、effective_uses）。

saves_service负责收藏箱：本人点头才入库的别人的内容，一行记录（records的saves）加一份原文证据，只作写作指导；被写进版本save_refs的条目提议升格为学习条目。

platform_service负责平台档案：定位一个，每个平台一份逐版追加的档案（records的platform_profiles），任务和简报记下继承的版本；平台名在schemas的PLATFORMS里归一，方法卡和检索按平台的知识路由取方法。

local_library负责随包资料的相对路径、完整性状态与编译索引；retrieval_service统一检索原版全部方法（M01—M11）、本地导出段落及获准个人知识源。原版全部方法（M01—M11）按模块和平台路由取，`LKB-`本地导出分段不属于任何模块或平台路由，只在查询词实际命中时作为route=bundled候选加入。连接与远程同步实现未随包分发。兼容connection命令只返回not_required，不创建或修改旧工作区的飞书状态。工作区kind仍为vv-content-workbench，数据格式0.3，和同版本原版的工作区互通；0.2工作区按迁移流程升级。安装Skill ID为vv-content-workbench-local，避免覆盖原版。

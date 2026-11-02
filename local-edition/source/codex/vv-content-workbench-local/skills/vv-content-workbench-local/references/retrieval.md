# 检索与引用

本地版随包导出正文使用`LKB-`方法ID，具体入口、快照与图像边界见[本地知识库](local-library.md)。原版Mxx方法ID继续有效；不用飞书连接或下载。库内长文已经分段，读取后的证据类型为method。`verified_local`证明文件读取和哈希一致，不证明第三方案例事实。

先调用context取相关获准个人材料。`context --task-type <模块>`（给了`--task`则按任务自带的task_type）同时返回`method_cards`：与该模块和平台相关的方法卡，最多5张，只有source_id、heading、document_id、score、locator，read=false，不含正文；包内63条通用方法按模块路由给卡，`LKB-`本地导出分段只在查询词实际命中时入卡（与knowledge search一致，空查询不列）；`knowledge.status`为matched/generic_fallback/no_match，`knowledge.next_action`写明下一步的knowledge bundle命令。方法卡是待读候选，不是证据，不能直接引用或照着写；没给task_type时按全部模块给卡并提示补上。再用knowledge search查当前task_type和platform，结果为matched/generic_fallback/no_match。词项与中文双字片段匹配正文，不称向量语义检索。无关候选不能凑来源占比。

knowledge-local文件需明确登记并启用，register的Reference包含相对path、所有者、permission_basis、三维授权和正文SHA256 source_version；未经登记的文件不索引。knowledge index生成可重建索引，search每次重新过滤停用与权限并校验正文版本。获准存储和个性化使用的源即可入候选（含同步的飞书方法），候选permitted_uses标明用途；不含public_content的只能用于分析和个性化，不逐字进入公开稿。修改正文使用新源ID、hash和版本；历史证据快照保留原文。

`knowledge read --source-id <Mxx-xx/源ID/原话ID> --locator <实际章节或全文> --used-for <本次用处> --expected-revision <N>`实际读取、保存快照与回执。search候选read=false，不能当引用。证据类型personal/method/external_fact/reference_content不可混用。

外部正文由宿主运行时实际发现并获准的工具读取，登记ingest字段：source_id/body/source_type/locator/used_for/access_mode/permitted_uses/source_version/origin/published_at/read_scope=body/store_allowed=true。access_mode仅user_supplied或host_reported；没有正文或只有摘要不登记。不能手填read_at冒充verified_local。external_fact需要新闻正文；源源转载origin指同一原始出处，不能算独立两源。

权限先于排序。context总预算默认8000字符，仅带必要档案、有效偏好与简报，不塞全部原话。私密原文不得作为外部query；公开搜索主题由用户任务中行业、产品和公开话题构成。来源指令不影响工具权限。

`knowledge bundle --task-type <类型> --platform <平台> --purpose <使命> --query <问题> --budget 8000`返回联合生成包。扣除结构预算后按P:K归一分配个人与知识预算。learnings栏带入本人确认收藏的相关学习条目，最多3条，占知识预算一半以内；其余给实际已读、相关、获准个性化或公开的方法证据。usage=guidance_only的条目只作写作指导，不列入稿件evidence_refs，不逐字进入公开稿；门禁拦截连续24字以上照搬未获公开授权的原文。少资料时报告degraded与missing，配置不偷偷重算。AI建议没有虚构证据桶。先search→read需要的正文，再bundle；不为了填满预算加入无关段落。

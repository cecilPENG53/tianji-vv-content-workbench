# 保存、迁移与恢复

运行Python3.10+。命令支持任意位置的`--json`；成功JSON写stdout，错误写stderr。退出码0成功、2输入/schema、3CAS冲突、4权限/能力、5存储完整性、6确认/质量门禁。

个人业务记录变更使用`--expected-revision`（兼容`--expected`），来自最近status。低层record_store CLI不能提交。普通commit同样运行schema、来源文件验证和深度不可变规则，不能跳过业务保护。连接状态是独立运行配置，使用同一工作区锁和原子写入/读回，不改变个人快照revision。

## 可运行接口

```text
workbench.py init --workspace <W> [--synthetic]
workbench.py status --workspace <W>
workbench.py connection setup --workspace <W>
workbench.py connection diagnose --workspace <W>
workbench.py connection status --workspace <W>
workbench.py connection check --workspace <W>
workbench.py connection defer --workspace <W>
workbench.py connection verify-evidence --workspace <W> --evidence-id <E>
workbench.py knowledge sync --workspace <W> --consent-ref <TURN> --max-documents 20
workbench.py knowledge sync-status --workspace <W>
workbench.py interview start --workspace <W> --type initial --expected-revision 0
workbench.py interview append-turn --workspace <W> --input <turn.json> --expected-revision <N>
workbench.py interview transition --workspace <W> --session-id <ID> --input <state.json> --expected-revision <N>
workbench.py profile append --workspace <W> --collection facts --input <fact.json> --expected-revision <N>
workbench.py profile build --workspace <W> --expected-revision <N>
workbench.py positioning confirm --workspace <W> --id <ID> --confirmation-event <TURN> --expected-revision <N>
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

完整JSON字段见schemas/record.schema.json，与scripts/schemas.py由同一结构生成。调用脚本函数make_turn、blank可构造原话和空白默认值。事实追加接口接受完整Fact；定位完整Positioning；options是Option数组；简报输入是Brief.fields；draft至少含text，可带segments/shots/claims/evidence_refs/task_override/extensions；review包含confirmation_event、text_hash、claims_complete=true、semantic_review_note，档案变化时带revalidated_profile_revision。

确认原话为kind=review_confirmation，confirmation={action,target_id}。action分别为positioning、preference、interview_report、select_topic/select_hook/select_brief、approve_version、save_learning；target_id精确对应对象。不得根据模型猜测伪造用户确认。完整可运行合成输入见assets/demo-fixtures以及外层tests/与tools/run_demo.py。

## 状态与恢复

采访：not_started→interviewing↔paused→review_pending→completed，用户提前结束为partial_completed。completed需非空回答、八维状态、报告引用与对应本人核对。首次30问、第30问核对；补充独立session。

任务收集→候选选择→drafting→review_pending→approved→exported；质量状态单列。正文和简报追加版本，上游变更触发requires_revalidation。profile_revision仅已确认事实、有效偏好、生效定位发生变化时递增；revision每次提交递增。

`repair --workspace <W>`只读。锁包含PID/主机/token/事务编号；仅本机已确认死亡进程可`repair --release-lock <token>`。未知或活锁不得按时间删除。初始化有日志可重试init。最新快照损坏不回退；保留现场，由明确核对后的受控恢复处理，不覆盖为新空档。

`migrate --workspace <W> --dry-run`→查看保留/降级/备份范围→显式`--apply`。旧资料原样保留在extensions.legacy_v01及backups/migration-v01；无原始问答不补造；旧来源legacy_unverified，公开/个性化权限待重新确认。`migrate --rollback --confirm`保留当前快照到受控备份后恢复旧链。发生隐私清除后禁止旧备份恢复。

旧ID合法且不冲突时保持；跨任务重复版本ID或不适用于文件名的旧ID会有显式migration_id_map，原始完整对象保留在legacy_v01，dry-run列出映射。学员标识保持不变。失败回滚后可重新尝试同一旧档迁移，复用备份前先核对其内容和身份。

`privacy disable --collection facts|preferences|references --object-id <ID> --expected-revision <N>`仅停用。`privacy purge --object-id <ID>`预览；`--confirm`永久清除相关原话、历史快照对象与依赖，清空所有可重建视图、输出、受控备份及legacy全文区。该保守范围可能使关联采访/稿件一并消失，应先说明。中断时工作台封闭读取，`privacy resume --confirm`继续。清除日志只存ID；无法删除宿主聊天、模型日志、系统备份和外部副本。

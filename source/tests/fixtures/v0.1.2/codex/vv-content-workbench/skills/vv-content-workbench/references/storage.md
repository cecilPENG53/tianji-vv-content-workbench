# 个人工作目录与记录协议

## 固定位置

技能/插件目录只保存流程和方法。用户的个人工作目录由本人指定或在首次启动时使用可写的固定位置，并在交付时给出绝对路径。换对话或换工具时继续使用该目录；换电脑需要由本人转移该目录或接入存储，本版不自动跨设备同步。

```text
VV内容工作台/
  .vv-workbench.json       工作区标记与记录格式
  AGENTS.md                本目录用途和恢复入口
  records/rev_000000.json  初始空白资料，后续版本追加
  outputs/                可交付作品及版本
  inbox/                  本人提供的待整理资料
  knowledge-local/        本人新增参考，不写入班级方法库
  receipts/               读写自检回执
```

同一目录使用一个 learner_id。换用户请建立另一个目录；账户访问隔离由电脑/宿主权限保证，脚本中的编号检查不等于跨用户鉴权。可以用原试用包的 schema_version=0.1 记录初始化一个空目录。

## 每次读取

优先使用 scripts/workbench.py：
```text
init --workspace "<目录>"
status --workspace "<目录>"
context --workspace "<目录>" --platform moments --purpose work_share
context --workspace "<目录>" --platform xhs --purpose work_share --task T002
```

读取时核对最高版本和学员编号；损坏的最高版本要报错，不能静默跳回较旧版本并继续覆盖。事实取相关部分，偏好按平台、用途、active 状态筛选。context 只是提供材料，最终仍由模型判断与本次任务的关系。

## 写入流程

1. 从刚读到的完整记录创建候选文件，如 inbox/pending-update.json，更新此次事实、偏好、任务版本和 change_log。
2. 保留所有已有集合与历史；事实发生变化用新状态和日期说明。不要用只含本轮差量的文件替换完整记录。
3. 执行 `commit --workspace "<目录>" --input "<候选文件>" --expected <刚读到的版本号>`。
4. 程序检查字段、引用关系、版本冲突、历史保留；成功后追加 rev_NNNNNN.json 并回读。旧版本不会覆盖。
5. 再读取需要继续的当前任务或保存作品，返回保存位置与版本。若作品导出失败，区分“记录已保存”与“文件未导出”。

作品可写入 outputs/<内容编号>/<任务编号>/<版本>.md，不覆盖旧稿。命名使用编号即可，避免把敏感身份写进文件名。

## 无 Python 时

使用宿主文件读写能力，按同一格式完成：

- 从 assets/blank-record.json 复制到 records/rev_000000.json；为新用户生成匿名 learner_id，并创建工作区标记。
- 先读最新版本再写下一版本新文件；不覆盖任何已有版本，写后再次读取核对。
- 同一目录此时每次只允许一个任务写入；发现新版本或文件同名冲突，重新读取后合并本次修改。
- 读写都不可用时提供完整可导出记录，明确尚未持久保存。不要把对话中展示 JSON 等同于外部保存。
- 权限限制由宿主处理，不要求关闭安全设置或扩大为全盘权限。

## 字段

顶层：schema_version、learner_id、revision、synthetic、updated_at、profile_sections、interview、facts、preferences、references、tasks、change_log。

- facts：id、section、text、status、source、date。status=confirmed/self_reported/pending/superseded。confirmed 表示本人确认，不表示第三方核验。目标与希望不写成已发生结果。
- preferences：id、rule、platform、purpose、kind、status、source、date、reference_id、replaces。kind=explicit/inferred；仅明确表达或确认的偏好可 active。状态 active/pending/superseded/disabled。
- references：id、origin、excerpt、liked_features、scope、date。原作者事实不能进入本人 facts。
- tasks：id、content_id、platform、purpose、audience、fact_ids、versions、selected_version、published_version、metrics。选题或定位也可保存为对应任务类型，稿件 text 可为结构化方案的可读文本。
- versions：id、text、title_candidates、selected_title_id、source_methods、preference_ids、task_override、feedback。候选标题各有 id；修改正文或标题均可追加版本。
- source_methods：本地方法填 id、file、heading、version、used_for；外部来源填 url、heading、read_at、used_for，并标明 external。实际读取后才引用。
- metrics：指标名、数值、单位/分母、观察窗口、来源、实际发布版本。没有数据保留空列表。
- change_log：revision、date、input、changes。保存本轮原话或简短可定位来源；不把全部聊天复制进去。

platform 例：moments、xhs、douyin、video_channel；purpose 例：work_share、service_intro。星号 * 仅表示本人确认跨范围适用。

首次采访保留 asked_count 和 question_log。追问、重问及最终核对均计数，第29问后进入集中核对。后续 supplement/deep_dive 有独立问题日志，不重置已完成的首次采访。

## 更新安装包

更新只涉及技能/插件代码与公共方法，个人工作目录独立保留。出现格式迁移需求应先备份，再明确转换规则。本版安装器遇到已有不同技能文件会停止，不擅自覆盖；更新可在宿主中卸载旧技能后安装新版，个人目录继续使用。


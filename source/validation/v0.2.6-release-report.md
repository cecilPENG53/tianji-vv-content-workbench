# VV 内容工作台 v0.2.6 功能与验证报告

本版本处理需求池中的 R-006 和 R-021 第 1 条。数据格式仍为 schema 0.2，已有工作区无需迁移。

## 变更

- R-006：`quality_service.private_literals` 原来把所有未公开的原话按子串比对，选题时回复的“6”会把正文里任何一个 6 拦下。现在只比对本人陈述类原话（user_answer、user_volunteered），确认回复（review_confirmation）不参与；原话去掉空白后不足 6 个字符的不拦。未公开的事实（facts）仍逐字拦截，导出门禁用同一个函数，行为一致。
- R-021 第 1 条：`context` 新增 `--task-type`，给了 `--task` 时按任务自带的 task_type。返回 `method_cards`（与模块和平台相关的方法卡，最多 5 张，只有 source_id、heading、document_id、score、applicability，read=false，不含正文，已登记的本地知识和同步方法命中时也入卡）和 `knowledge`（task_type、status、cards_are_evidence=false、next_action 写明下一步的 `knowledge bundle` 命令）。没给 task_type 时按全部模块给卡，next_action 提示补上。方法卡计入 context 预算，预算只剩 1024 时先裁方法卡，不挤掉个人材料。`knowledge bundle` 不受影响。
- SKILL.md、references/retrieval.md 和 references/modules 下 16 份模块手册的“先用 context 取得获准材料”一句改为：context 带 --task-type 或 --task 取材料和方法卡，方法卡未读不算用过，按 next_action 跑 bundle 并 read 需要的卡，没有适用方法要向用户说明原因。
- 没有新增分发文件；归档 v0.2.5 的测试与发布报告，release-files.json 同步。

## 结果

自动测试 69 组通过，0 失败，0 跳过；测试时间 2026-11-02T11:09:13.287478+00:00，PowerShell 5.1.26100.9711。新增 R006（“6”和“可以”不再拦含 16:30、3 毛 6 的正文；私下陈述的原话和未公开事实仍拦）和 R021（按 task_type、按任务、不带 task_type 三种调用的方法卡与提示；未注册模块报错；1024 预算仍在上限内；命令行 --task-type 调用）。

以下未测（NOT_TESTED）：在真实 Codex 与 Claude Code 会话中，宿主拿到 method_cards 后是否每次都会先 bundle 和 read 再写稿（这仍靠手册约束，R-021 第 2 条“保存版本时填写用了哪些方法卡”未实现，schema 不强制）；R-021 第 3、4 条未处理；PowerShell 7（本机未安装）；本地知识库版和网页版未随本版更新；用户真实工作区里停在 blocked 的那个版本需要重新 add-version 才会按新规则校验。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [v0.2.5 报告](v0.2.5-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

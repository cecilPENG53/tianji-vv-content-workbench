# VV 内容工作台 v0.2.5 功能与验证报告

本版本处理需求池中的 R-005。数据格式仍为 schema 0.2，已有工作区无需迁移。

## 变更

- R-005：所有平台的作品标题一律不超过 20 字。计数时汉字、英文字母、数字各算 1，标点、emoji、空格不算；封面文字、正文描述、话题标签不受此限。上限固定为 20，不提供参数修改。
- 新增 `tools title --input <json>`，输入 `{"titles":[...]}`，逐条返回 counted_characters、ok、over_by。代码放在 quality_service.py，没有新增分发文件。
- SKILL.md 要求给出标题或标题候选前先用 tools title 核对，超限的压缩后重新核对，不把超限标题交给用户；用户自己给的标题超限时，指出问题并给出压缩版。workflows.md 和选题、文案、润色模块的流程同步加上这一步。
- 小红书方法原来写“标题字数和平台限制应以实际发布界面为准”，与新规则冲突，已改为 20 字规则和压缩办法；选题方法的标题句式、抖音方法的交付清单也加上这条规则。三个方法文件的索引哈希随之更新。

## 结果

自动测试 67 组通过，0 失败，0 跳过；测试时间 2026-10-06T05:31:13.679886+00:00，PowerShell 5.1.26100.9168。新增 TTL01（计数规则、20 字与 21 字边界、错误输入、命令行调用）和 TTL02（SKILL.md 含规则；小红书标题章节可通过哈希校验读取，且不再含旧说法）。

以下未测（NOT_TESTED）：在真实 Codex 与 Claude Code 会话中，宿主是否每次都会先运行 tools title 再给标题；PowerShell 7（本机未安装）；本地知识库版和网页版未随本版更新。标题规则只对宿主生成的标题文字起约束，稿件记录中没有标题字段，质量门禁不会自动拦截超限标题。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [v0.2.4 报告](v0.2.4-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

# VV 内容工作台 v0.2.4 功能与验证报告

本版本处理需求池中的 R-002、R-003、R-004。0.2.3 已由本地知识库版使用，原版从 0.2.2 直接升到 0.2.4。数据格式仍为 schema 0.2，已有工作区无需迁移。

## 变更

- R-002：真实工作区同步 113 篇后，knowledge search 一篇也检索不到，原因是同步授权为“不公开整库”，而 search 只收录允许公开的源。现在只要获准存储和个性化使用，就能进入候选；候选标注 permitted_uses，检索回执 public_only=false，并如实写明排除原因。
- R-003 学习库：拆解结果经本人说“收藏”并给出授权后，用 learning save 保存。学习笔记存在个人工作区 knowledge-local/learnings，原始文字稿存为 reference_content 证据。schemas.validate 对所有带 VV-LEARNING 标签的条目检查 save_learning 确认，任何提交路径都绕不过。宿主直接读视频时必须写明实际看到的范围；只有链接不能收藏。knowledge bundle 新增 learnings 栏，按平台、关键词和适用任务带入最多 3 条，占知识预算一半以内；作品类附使用边界。
- 按本人决定，没有公开授权的已读方法证据（含同步的飞书方法）也进入 bundle，标为 guidance_only，只作写作指导，不列入稿件 evidence_refs。质量门禁拦截连续 24 字以上照搬未获公开授权原文的正文。
- R-004：Install-Codex.ps1 不带 BOM，含中文，Windows 自带的 PowerShell 5.1 解析失败。已加 UTF-8 BOM；安装测试改为对本机所有 PowerShell 各跑一遍，并新增静态检查，要求含非 ASCII 字符的 .ps1 带 BOM。

## 结果

自动测试 65 组通过，0 失败，0 跳过；测试时间 2026-09-30T10:23:37.558749+00:00，PowerShell 5.1.26100.9168。新增 SYNC06、LRN01—LRN06 和 BOM 静态检查。临时关掉逐字搬用拦截或收藏确认校验时，LRN05、LRN06 会失败，说明测试能发现回退。命令行在合成工作区完整走通 learning save、learning list，以及 knowledge bundle 带入收藏。

以下未测（NOT_TESTED）：本机未安装 PowerShell 7，本次只在 5.1 下验证（v0.2.2 用 7.6.5 验证的是不带 BOM 的旧脚本）；宿主直接看视频的流程；在真实 Codex 与 Claude Code 会话中调用学习库；真实个人工作区的 search 效果需安装后由本人复核。24 字门禁只能拦截逐字照搬，改写后的实质相似不在检测范围内，仍需本人审阅。本地知识库版和网页版未随本版更新，其安装脚本有同样的编码问题，已记入需求池。

## 证据

[自动测试](automated-tests.json) · [构建校验](build-verification.json) · [v0.2.2 报告](v0.2.2-release-report.md)。连接与同步专项（connection-feature-tests.json）沿用 v0.2.2 的结论，本版未重跑真实同步。历史报告保留原结论。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。

# 学习库：收藏与调用

## 解决什么
用户看到感兴趣的视频、爆款内容或教程，想收藏下来学习。拆解后由本人确认收藏，以后做选题、钩子、写稿、复盘时自动带入相关条目。

## 最低输入
实际读到的正文：字幕、转写、粘贴原文，或宿主实际读取的视频内容。kind=tutorial（教程）或 work（作品）。只有链接、标题或摘要不能收藏。

## 怎么调用
用户自然说：“收藏这条视频，学完以后写稿时用上”。不建任务，不进 registry；拆解思路沿用[单篇拆解](benchmark.md)。

## 本次实际读了什么
- 文字稿由用户提供的，access_mode=user_supplied。
- 宿主直接读取视频的，access_mode=host_reported，viewed_scope 必须写明实际看到的范围，例如“0:00—1:30，后半段未加载”。没读完不能假装看完。
- 宿主不能看视频时，请用户提供字幕或文字稿。

## 流程
1. 拆解：教程提炼方法和步骤；作品提炼开头、结构、节奏、转折、情绪、CTA 等可迁移机制。写明适用和不适用的场景，以及适用的 task_type（可选）。
2. 给用户看拆解结果。用户说“收藏”，同时问三维授权：存储、个性化、公开。建议默认“存储+个性化，不公开”。
3. 把用户这句原话用 interview append-turn 原样追加：kind=review_confirmation，confirmation={action:save_learning,target_id:<LRN-ID>}，consent_scope 按用户实际说的授权填写。LRN-ID 由宿主先定，格式 `LRN-` 加字母数字。
4. 运行 `learning save --input <learning.json> --expected-revision <N>`。字段：id、kind、title、source_text、access_mode、viewed_scope（仅 host_reported）、summary、mechanisms[]、confirmation_ref，可选 steps[]、applies_to[]、not_applies_to[]、task_types[]、topic_tags[]、platform、origin、author_or_owner、locator、published_at。
5. 脚本把学习笔记存到 `knowledge-local/learnings/<ID>.md`，原始文字稿存为 reference_content 证据，并登记带 VV-LEARNING 标签的知识源。没有对应确认原话的一律拒绝。
6. 从[收藏箱](saves.md)升格来的条目，在输入里写 `from_save: <SAVE-ID>`：source_text、access_mode、viewed_scope、origin、author_or_owner、platform 不写就沿用那条收藏的。拆解、给本人看、本人的 save_learning 确认和三维授权一步都不能少；收藏原先的“仅个人使用”不会带过来。
7. 用 `learning list` 查看。停用用 `privacy disable --collection references --object-id <ID>`；彻底删除用 `privacy purge --object-id <ID>`，笔记和原稿会一起删除。

## 怎么选或改
- 以后创作时，`knowledge bundle` 的 learnings 栏按平台、题材关键词和 task_type 带入最多3条，占知识预算一半以内。向用户说明用了哪几条收藏。
- usage=guidance_only 的只作写作指导，不列入稿件 evidence_refs，不逐字进入公开稿。质量门禁会拦截连续24字以上照搬未获公开授权原文的正文。
- 作品类条目带使用边界：只迁移结构和手法，不移植原作者的故事、客户、资历和数据，不写成本人经历。
- 收藏内容不能作为本人事实来源。

## 保存与续接
条目和原稿都存在个人工作区。GPT（Codex）和 Claude Code 指向同一工作区时，任一宿主收藏的条目，另一宿主都能读取和使用。已收藏条目不改写；要更正就收藏新条目，并停用旧条目。

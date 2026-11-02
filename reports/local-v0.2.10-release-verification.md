# 本地版 v0.2.10 发布验证（2026-11-02）

发布包：`release/local-v0.2.10/天机_VV内容工作台_本地知识库版_v0.2.10.zip`，76,651,347 字节，SHA256 `662e4f4944a1844951e38aeb451c0876e6bc889161bf1c71a33a5f02b4013ab8`。内容：从原版 v0.2.6（git 58898f2）移植 R-006 短确认原话误拦修复与 R-021 第 1 条 context 方法卡。知识库快照与 v0.2.6—v0.2.9 相同（SHA256 `9c59fc1c…5bb9ee`）。

## 已实测

- 自动测试 64 项通过，0 失败、0 跳过（`local-edition/source/validation/automated-tests.json`；开发阶段记录 `reports/local-dev-tests-v0.2.10.json`）。新增 R006、R021 两项从原版移植，R021 按本地索引调整：断言至少一张 `LKB-` 卡带文件和行号 locator，空查询的卡全部在模块路由的文档内。
- 开发阶段第一次运行时 5 项安装器测试失败，原因是手册改动后 `package-manifest.json` 哈希未刷新；运行 `local-edition/prepare_source.py` 刷新清单后全部通过。两项新测试在第一次运行就已通过。
- 分发验收 PASS（`distribution-tests.json`）：重复构建哈希相同、Codex/WorkBuddy 包一致、完整包逐文件哈希正确、中文和空格目录安装并通过 doctor、安装后 CLI 实际读取 LKB 分段、替换新导出并升级后个人记录不变。
- 用发布包内的 `workbench.py` 在合成工作区（`init --synthetic`）实测：`doctor` 报 package_version 0.2.10、local_ok；`context --task-type rewrite --platform douyin` 无查询时返回 5 张 M03 路由方法卡、status generic_fallback；源码版 `context --task-type writing --platform xhs --query 开头` 返回 3 张 `LKB-` 分段卡（短视频爆款开头公式、10种激发好奇开头文案、短视频爆款开头文案，均带行号）和 2 张通用方法卡，next_action 给出 `knowledge bundle` 命令。

## 与原版 v0.2.6 实现的差别

1. 方法卡多一个 `locator` 字段（通用方法为章节标题，`LKB-` 分段为“文件：第 x—y 行”），可直接交给 `knowledge read`。
2. `LKB-` 分段没有 tasks 字段、不走 routes 路由，只在查询词实际命中时入卡，空查询只列包内路由方法；与本地版 `knowledge search` 规则一致。
3. 打分沿用本地版 search：查询整句出现在正文时加 8 分。
4. next_action 多一句“LKB- 开头的卡用其 locator”。
5. `private_literals`、`--task-type` 参数与原版逐行相同。

## NOT_TESTED

- 真实 Codex / Claude Code 会话中宿主是否按 method_cards 先 bundle、read 再写稿。
- 学员真实资料工作区；停在 blocked 的旧版本需要重新 add-version。
- 拖进 AI 窗口安装的 PowerShell 流程未按 v0.2.9 方式重新实测（安装器本版未改）。
- 无 Python 机器、Mac、SmartScreen、原生插件导入界面。
- 网页版未同步。

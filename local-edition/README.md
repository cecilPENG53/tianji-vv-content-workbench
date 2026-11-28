# 天机 · VV 内容工作台本地知识库版

独立本地知识库分发版，Skill ID `vv-content-workbench-local`。从 v0.4.3 起由原版 `../source` 生成（R-035），版本号和原版一致，见 `source/version.json`。

## 目录

| 路径 | 内容 | 能否手改 |
|---|---|---|
| `source/` | 本地版源码，`derive.py` 生成，生成结果进 git 方便看差异 | **不手改**，改了下次 derive 会被覆盖；`derive.py --check` 能查出手改 |
| `source/.../knowledge/library/`、`library-index.json` | 随包知识库快照 | 只用 `prepare_source.py --knowledge-dir` 换 |
| `source/validation/` | 本地版历次测试与发布报告 | 只追加 |
| `overlay/source/` | 只有本地版才有的文件：`local_library.py`、`local-library.md`、`edition.json`、插件清单、三份说明和 README、`build_release.py` | 可以 |
| `overlay/patches.json` | 本地版在共用文档里的改写（名字、启动步骤、检索说明等）。每条的原文必须在原版当前文件里只出现一次 | 可以 |
| `derive.json` | 从原版取哪些文件、排除哪些（飞书连接和同步）、保留哪些、哪些原版测试不在本地版跑 | 可以 |
| `tests/` | 本地版自己的测试（知识库、安装器、搬迁）和测试入口 | 可以 |

## 流程

下文的 `python` 换成仓库 `CLAUDE.md` 里写的完整路径。

1. 改原版 `../source`（引擎、文档、安装器都只改那边）。本地版独有的东西改 `overlay/`。
2. 生成：`python -B -X utf8 local-edition/derive.py`。原版改了 `patches.json` 引用的那段文字时会停下报错，看过原版的新写法后再改 `patches.json`。
3. 测试：`python -B -X utf8 local-edition/tests/run_tests.py --output reports/<目录>/local-tests.json`。原版 `source/tests` 的测试原样在本地版上跑（`derive.json` 的 `test_exclude` 除外），再加本目录自己的测试。
4. 分发验收：`python -B -X utf8 local-edition/verify_distribution.py`。
5. 发布：`python -B -X utf8 local-edition/source/build_release.py --output "新的输出目录"`；替换资料时加 `--knowledge-dir "完整新版导出目录"`，不改输入目录和旧发布包。

引擎里和版别有关的地方都经过 `scripts/knowledge_source.py`：`assets/edition.json` 写 `local` 时读随包导出（`local_library.py`），从不连接；写 `original` 时走飞书连接和同步。安装器读包根目录 `version.json` 的 `edition`。

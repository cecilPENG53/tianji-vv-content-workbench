# 天机 · VV 内容工作台本地知识库版

独立本地知识库分发版，当前与原版 v0.3.0 功能对齐。源码、构建脚本、测试与发布说明保存在本目录；原版保留在 ../source。

- 源码：`source/`，独立Skill ID为`vv-content-workbench-local`，版本见 `source/version.json`（当前 0.3.0）。
- 回归测试：`python -B -X utf8 tests/run_tests.py`。
- 分发验收：`python -B -X utf8 verify_distribution.py`。
- 代码变更后审核文件再刷新白名单：`python -B -X utf8 prepare_source.py`。
- 发布：`python -B -X utf8 source/build_release.py --output "新的输出目录"`。
- 替换资料：在发布命令加`--knowledge-dir "完整新版导出目录"`，不改输入目录和旧发布包。

v0.3.0共146项自动测试：原版v0.3.0新增的10个业务测试文件原样移植（只改夹具路径），另有本地版自己的知识库、安装器、升级安全和搬迁测试。没有复用原版飞书联网测试作为本地版验收证据。从原版移植新功能时，以原版上一个发布tag为基线做三方合并（见source/validation/release-report.md）。

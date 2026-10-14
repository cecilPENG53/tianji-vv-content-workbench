# 天机 · VV 内容工作台本地知识库版

基于 v0.2.2 制作的独立本地知识库分发版。源码、构建脚本、测试与发布说明保存在本目录；原版保留在 ../source。

- 源码：`source/`，独立Skill ID为`vv-content-workbench-local`，版本0.2.5。
- 回归测试：`python -B -X utf8 tests/run_tests.py`。
- 分发验收：`python -B -X utf8 verify_distribution.py`。
- 代码变更后审核文件再刷新白名单：`python -B -X utf8 prepare_source.py`。
- 发布：`python -B -X utf8 source/build_release.py --output "新的输出目录"`。
- 替换资料：在发布命令加`--knowledge-dir "完整新版导出目录"`，不改输入目录和旧发布包。

原版的36个核心业务回归测试只适配了Skill安装路径、保留63条原方法的计数与本地版连接状态；额外增加10项本地版行为验证。没有复用原版飞书联网测试作为本地版验收证据。

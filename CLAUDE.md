# 天机 · VV 内容工作台（开发仓库）

这里是 VV 内容工作台的开发仓库，已经用 git 管理。这里只做四件事：开发 skill、测试、打包、安装。
用工作台写内容要在个人工作区里进行，不在这里；个人资料也不能放进这里。

## 目录地图

| 路径 | 内容 | 能否修改 |
|---|---|---|
| `source/` | 飞书原版 skill 的规范源码，`vv-content-workbench`，当前版本 0.2.6。**主要开发对象** | 可以，受白名单约束 |
| `source/codex/vv-content-workbench/skills/vv-content-workbench/` | skill 本体：SKILL.md、references、knowledge、scripts | 可以 |
| `local-edition/` | 本地知识库版，`vv-content-workbench-local`，当前版本 0.2.10（给学员用，不需要飞书；学员把安装包拖进 AI 窗口即可安装，入口是包根目录 README.md）。有自己的 README 和构建流程；`export_feishu.py` 从飞书只读导出知识库，导出放 `local-edition/exports/`（不进 git） | 可以，按它自己的 README 操作 |
| `web-workbench/` | 本地网页版，WebCompanion 1.0.0 验收版 | 可以 |
| `release/` | 历次构建产物（不进 git，安装包另传 GitHub Releases） | **只读**，不改、不覆盖 |
| `inputs/` | 原始基线，例如 v0.1.2 | **只读** |
| `reports/` | 测试报告、安装验证报告 | 只追加新文件 |
| `tests/`、`tools/` | 外层测试入口。在本目录运行时，会读取 `inputs/` 里的原始基线 | 与 `source/tests` 保持一致 |
| `scratch/`、`demonstrations/` | 演练用的合成工作区 | 可以 |
| `需求池.md` | 待开发的需求 | 可以 |

## 硬性规则（其中不少由打包脚本强制检查）

1. **`source/` 按白名单打包。**
   - skill 目录里的文件必须和 `source/release-files.json` 的 `files` 完全一致。
   - `source/` 根目录下 `codex/` 以外的文件，必须和 `root_files` 完全一致。
   - 新增或删除文件时要同步修改 `release-files.json`，否则 `build_release.py` 会报错。
   - 笔记、CLAUDE.md、临时文件一律不放进 `source/`。
2. **分发文件类型只允许 `.py`、`.md`、`.json`、`.yaml`。** 不得出现 records、raw、outputs、`__pycache__`、`.env` 或密钥。
3. **Python 只用标准库（3.10 及以上）。** 运行时加 `-B -X utf8`，不要生成 `__pycache__`。
   本机的 `python` 命令是微软商店占位符，不能用。下文所有 `python` 都换成：
   `C:\Users\Cecil Peng\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe`
4. **个人资料永远不进 `source/` 和 `release/`。** 包括 records、profile、raw、outputs、飞书凭证，以及 `knowledge-local` 里的同步正文。
5. **`release/` 里已有的版本不能覆盖。** 每次 build 都输出到一个新目录。
6. **不虚报结果。** 没实际执行的验证要标 `NOT_TESTED`，报告风格沿用 `source/validation/` 里的现有报告。

## 标准开发流程

1. 从 `需求池.md` 取一条需求，先和我确认范围。
2. 在 `source/` 里修改。
3. 在本目录运行测试：
   ```
   python -B -X utf8 tests/run_tests.py --output reports/dev-tests.json
   ```
   开发过程中一定要写 `--output`。不写的话，默认会覆盖 `source/validation/automated-tests.json`，而那个文件是发布证据。
4. 发布新版本时：
   1. 更新 `source/version.json`、`source/CHANGELOG.md`、`source/validation/release-report.md`。
   2. 再跑一次测试，这次输出到 `source/validation/automated-tests.json`。
   3. 运行打包：
      ```
      python -B -X utf8 source/build_release.py --output release
      ```
   build 会就地改写几个文件：SKILL.md 标题里的版本号、`knowledge/index.json`、`package-manifest.json`、`plugin.json`。这是正常现象，改动要一起提交。
   - 版本号注意：原版和本地版各自编号，互不对应（原版现在是 0.2.6，本地版是 0.2.10）。原版的下一个版本号先和我确认，按 `需求池.md` 的版本分批，下一个是 0.3.0。
5. 每条需求提交一次 git，并在 `需求池.md` 里把它标成已完成，同时写上版本号。
6. 安装或升级到 Claude Code，步骤见下一节。

## GitHub 留档

- 私有仓库：https://github.com/cecilPENG53/tianji-vv-content-workbench ，分支 `master`。git 管理开发核心和 `local-edition/` 源码；`release/`、网页版、演练工作区不进 git（见 `.gitignore`）。
- 每发布一个版本：
  1. 提交代码和需求池，`git push`。
  2. 打标签并上传安装包到 GitHub Releases，标签用 `local-vX.Y.Z`（本地版）或 `vX.Y.Z`（原版）：
     ```
     git tag local-v0.2.7 && git push origin local-v0.2.7
     gh release create local-v0.2.7 "<临时目录>/tianji-vv-local-v0.2.7.zip#天机_VV内容工作台_本地知识库版_v0.2.7.zip" --title "本地版 v0.2.7" --notes-file <说明文件>
     ```
     GitHub 会删掉附件文件名里的中文，所以先把 zip **复制**到临时目录并改成英文名再上传，`#` 后面是显示用的中文名。不要在 `release/` 里改名。
- 推送前确认没有个人资料、飞书凭证、token（硬性规则 4 同样适用于 GitHub）。

## 安装到 Claude Code

Claude Code 的个人 skill 目录是 `%USERPROFILE%\.claude\skills\<skill名>\`。
现在的 `install.py` 只会装到 Codex 的目录（`%USERPROFILE%\.agents\skills`）。需求 R-001 完成之前，按下面的方法临时安装。

**首次安装**：只复制经过清单和哈希校验的文件，不修改 `source/`。

```python
import sys
from pathlib import Path
pkg = Path(r'C:\Users\Cecil Peng\Documents\ChatGPT\天机\release\VV内容工作台_安装包_v0.2.6')
sys.path.insert(0, str(pkg))
import install                      # 安装包自带的 install.py（导入时不会自动执行）
dst = Path.home() / '.claude' / 'skills' / 'vv-content-workbench'
assert not dst.exists(), '已存在：按升级流程处理'
install.copy_verified(install.SOURCE, dst)   # 复制后会再校验一遍
print('installed', dst)
```

**升级**：
1. 先把旧目录整体移到 `%USERPROFILE%\.claude\vv-content-workbench-backups\<时间戳>`。备份不能留在 `skills` 目录里，否则会被重复加载。
2. 再用新版本的安装包执行上面的首次安装。
3. 如果工作区的 schema 版本有变化，先在个人工作区跑 `workbench.py migrate --dry-run`，查看结果后再执行。

**安装后验证**：
1. 新开一个 Claude Code 会话，skill 会在新会话启动时加载。
2. 确认 `/vv-content-workbench` 可以调用。
3. 在个人工作区执行 `workbench.py doctor --workspace <工作区>`，确认 `local_ok`。

## 个人工作区（使用端）

**我的真实工作区：`C:\Users\Cecil Peng\Documents\天机个人工作区`**，用飞书原版 `vv-content-workbench`。
这是 2026-09-30 新建的。`scratch/`、`demonstrations/` 里的都是演练工作区，不是真实工作区。

- 工作区不能放在 `天机/` 里面，也不能放在任何 skills 目录里面。
- 开发时不要读取或修改这个工作区里的个人资料。需要测试数据时，用 `init --synthetic` 另建一个合成工作区。

### 首次建立工作区

前提是 skill 已经装好。按下面的步骤做，不要跳步：

1. 创建目录 `C:\Users\Cecil Peng\Documents\天机个人工作区`。
2. 按 SKILL.md 的启动流程依次运行：
   1. `connection diagnose`
   2. `init`
   3. `connection setup`
   4. `doctor`

   每个命令都要带 `--workspace`，用已安装的那份 skill 里的 `workbench.py` 来跑。
3. 新建子文件夹 `00_待导入资料/`。用户会把简历之类的原始资料放在这里。这些资料只是待导入的材料，要通过 skill 的流程导入，并且每份都要确认三维授权。
4. 在工作区根目录写一份 `CLAUDE.md`，内容如下。它对应 Codex 版的 `assets/workspace-AGENTS.md`，init 生成的 `AGENTS.md` 保留不动：

```markdown
# 天机个人工作区

这是我本人使用 VV 内容工作台的真实工作区。

- 做内容相关的事（采访建档、定位、选题、钩子、写稿、复盘），使用 /vv-content-workbench skill，按它的流程工作。其他任务不由工作台接管。
- records 是事实源。所有修改都通过已安装 skill 的 workbench.py 业务命令提交，不要手改 records、profile 或快照。
- `00_待导入资料/` 里是我放进来的原始资料，例如简历、旧文案、笔记。
  - 读取后按 skill 的采访或资料流程登记，每份资料都要问我三维授权：存储、个性化、公开使用。
  - 资料里没写的经历不要补编。
  - 已经导入的资料，在对应的记录里注明来源文件。
- 这里不开发 skill。使用中如果发现 skill 不好用，或者需要新能力，就把需求追加到
  C:\Users\Cecil Peng\Documents\ChatGPT\天机\需求池.md，按其中的格式写清场景、期望和实际情况，不要贴隐私原文。然后继续当前工作。
```

5. 最后再运行一次 `doctor` 确认通过，然后告诉用户：可以把资料放进 `00_待导入资料/` 了。

# 天机 · VV 内容工作台（开发仓库）

这里是 VV 内容工作台的开发仓库，已经用 git 管理。这里只做四件事：开发 skill、测试、打包、安装。
用工作台写内容要在个人工作区里进行，不在这里；个人资料也不能放进这里。

## 目录地图

| 路径 | 内容 | 能否修改 |
|---|---|---|
| `source/` | 飞书原版 skill 的规范源码，`vv-content-workbench`，当前版本见 `source/version.json`（数据格式 0.3）。**主要开发对象** | 可以，受白名单约束 |
| `source/codex/vv-content-workbench/skills/vv-content-workbench/` | skill 本体：SKILL.md、references、knowledge、scripts | 可以 |
| `source/codex/vv-content-workbench/skills/tianji-*/` | 11 个方法 skill（R-040）。R-044 起是 VV 自己的版本：方法正文、天机档案、“和天机做法不一样的地方”都写在 `SKILL.md` 里，`references/` 等文件在它旁边，直接改。增删文件要同步 `release-files.json` 的 `family` 清单 | 可以 |
| `source/agents/tianji.md` | Claude Code 的天机 Agent 定义（只用于 `claude --agent tianji` 开主会话） | 可以 |
| `local-edition/` | 本地知识库版，`vv-content-workbench-local`（给学员用，不需要飞书；学员把安装包拖进 AI 窗口即可安装，入口是包根目录 README.md）。从 v0.4.3 起由 `local-edition/derive.py` 从原版生成，版本号和原版一致；`local-edition/source/` 是生成结果，不手改，本地版独有的东西放 `local-edition/overlay/`。有自己的 README 和构建流程；`export_feishu.py` 从飞书只读导出知识库，导出放 `local-edition/exports/`（不进 git） | 可以，按它自己的 README 操作 |
| `tianji-workbench/` | 天机工作台（本机网页，只用标准库，只调引擎命令）。启动：`python -B -X utf8 tianji-workbench/serve.py --workspace <资料文件夹>`，测试：`tianji-workbench/tests/run_tests.py --output <报告>` | 可以 |
| `docs/` | 使用说明 | 可以 |
| `web-workbench/` | 旧的本地网页版 WebCompanion 1.0.0（停在 v0.2.1，已被 `tianji-workbench/` 取代，不进 git） | 只作参考 |
| `release/` | 历次构建产物（不进 git，安装包另传 GitHub Releases） | **只读**，不改、不覆盖 |
| `inputs/` | 原始基线，例如 v0.1.2 | **只读** |
| `reports/` | 测试报告、安装验证报告 | 只追加新文件 |
| `tests/` | 只有 `run_tests.py`：测试入口，设好仓库根目录后调用 `source/tests/run_tests.py`，参数原样转发，会读取 `inputs/` 里的原始基线。测试本体只在 `source/tests` 里（R-036） | 只改入口；测试改 `source/tests` |
| `tools/` | 历次发布的一次性脚本 | 只作参考 |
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
   - 版本号注意：从 v0.4.3 起本地版和原版同一个版本号（本地版由原版生成，见 `local-edition/README.md`）；之前的本地版 v0.2.x、v0.3.0 是另外编的号。原版的下一个版本号先和我确认，按 `需求池.md` 的版本分批确定。
   - 原版发版后，本地版跟着重新生成、测试、发布：`local-edition/derive.py`，`local-edition/tests/run_tests.py`，`local-edition/source/build_release.py --output release/local-vX.Y.Z`。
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

## 安装到 Claude Code 和 Codex

从 v0.3.0 起安装器直接支持两个宿主（R-001 已完成）。在 `release/` 里对应版本的安装包目录运行：

```
python -B -X utf8 install.py --host auto --upgrade --workspace "C:\Users\Cecil Peng\Documents\天机个人工作区"
```

- `--host claude|codex|auto`：auto 检测到哪个装哪个。Claude Code 装到 `%USERPROFILE%\.claude\skills\vv-content-workbench`，Codex 装到 `%USERPROFILE%\.agents\skills\vv-content-workbench`。
- 旧版本自动移到各宿主的 `vv-content-workbench-backups`，只保留最近 2 份；备份不在 `skills` 目录里，不会被重复加载。
- 给了 `--workspace` 且资料需要升级格式时，先把 records 备份到 `<工作区>\backups\pre-upgrade-<时间>`，再迁移，失败自动退回。只想先看会发生什么，加 `--no-migrate`。
- 隐私清除会清空工作区的 `backups`，重要升级前建议另外把整个工作区复制一份到别处。
- PowerShell 入口：`Install-Claude.ps1`、`Install-Codex.ps1 -Target auto`、`双击安装.bat`。

**安装后验证**：
1. 新开一个 Claude Code 会话（Codex 也一样），skill 会在新会话启动时加载。
2. 确认 `/vv-content-workbench`（Codex 是 `$vv-content-workbench`）可以调用。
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

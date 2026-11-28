# 天机工作台

天机的网页那一面：在本机浏览器里看稿、点头、管理自己的档案。现在有六页：今天（`/`）、创作（`/create`）、稿件（`/drafts`）、收藏箱（`/saves`）、你的档案（`/profile`）、平台（`/platforms`）。

它是个薄壳。所有读写都是调用引擎的 `workbench.py` 命令拿 JSON，自己不读写 records，也不带引擎拷贝。不上云，不自带模型，只监听 127.0.0.1。

## 启动

下文的 `python` 换成仓库 `CLAUDE.md` 里写的那个完整路径。

```
python -B -X utf8 tianji-workbench/serve.py --workspace <资料文件夹>
```

启动后会自动打开浏览器。关掉启动它的窗口（或按 Ctrl+C）网页就停了。

| 选项 | 作用 |
|---|---|
| `--workspace` | 必填。天机的资料文件夹 |
| `--engine` | 引擎 `workbench.py` 的位置。不填按顺序找已安装的：Claude Code 的原版 `%USERPROFILE%\.claude\skills\vv-content-workbench`、Codex 的原版 `%USERPROFILE%\.agents\skills\vv-content-workbench`，再是本地知识库版（`vv-content-workbench-local`，两个宿主各一处）；都没有才用仓库 `source/` 里的。真实资料默认交给已安装、发过版的引擎；仓库里的引擎版本和它不同时，页脚会写出来 |
| `--demo` | 引擎还没有的板块（现在是画像，和创作页的流程进度、候选）用内置的虚构示例展示，页面标“示例数据”，点什么都不写进资料。引擎已有的板块照常显示真数据 |
| `--port` | 指定端口。不填自动找空闲的 |
| `--no-open` | 不自动打开浏览器 |

想先看看样子，可以灌一个合成工作区（虚构人物，只用引擎命令灌）：

```
python -B -X utf8 tianji-workbench/tools/seed_synthetic.py --workspace scratch/tianji-ws-demo
python -B -X utf8 tianji-workbench/serve.py --workspace scratch/tianji-ws-demo --demo
```

## 页面和引擎命令的对应

今天

| 板块 | 读 | 写 |
|---|---|---|
| 上次停在哪 | `status`（最近存过正文的那篇任务和它的最新版本） | 没有，按钮直达稿件页 |
| 等你点头 | `status`（等确认的偏好、没选的选题或开头、等你看的稿、等核对的人物报告、没确认的定位） | 选一个选题或开头：`workflow select`；偏好点头：`preference add --replaces`（要确认一句话）；不用记：`privacy disable` |
| 最近动态 | `status` 里的改动记录、版本、偏好、授权变更，加 `inbox list --status all` | 没有 |
| 给天机留言 | `inbox list --status pending` | `inbox add --text` |

稿件

| 板块 | 读 | 写 |
|---|---|---|
| 列表 | `status` | 没有 |
| 标题 | `status`，字数用 `tools title` 数 | 没有 |
| 正文 | `status`（段落、逐句声明和它的依据、上一版） | 自己改几段存成新版本：`workflow add-version` |
| 检查结果 | `artifact validate`，保存时用 `add-version` 返回的检查 | 没有 |
| 这一版用了什么 | `status`（版本和简报上记的依据、事实、偏好、收藏） | 没有 |
| 这篇的留言 | `inbox list --status pending`，只列指向这篇的 | 让天机改这段：`inbox add --text --target <版本编号>` |

引擎现在不单独存标题，标题板块显示的是这篇的选题方向；版本的 `extensions` 里有 `title` 或 `titles` 时改用它。定稿要逐句核对，网页不做，回到对话里说。

创作

| 板块 | 读 | 写 |
|---|---|---|
| 11 样本事、两条主线的路线 | 内置目录（`create_views.py`，只有名字、一句话用途、交付形态、每一站叫什么）；引擎有 `modules list` 时改用它的 | 没有 |
| 怎么开始 | `inbox list --status pending` | 把那句话存进留言箱：`inbox add --text`；或者复制这句话，不经过引擎 |
| 做到一半的 | `flow list` | 没有 |
| 一条流程（`/create#flow=<编号>`） | `flow show --id`；正在看的那一站有候选时再读 `candidates show --id` | 选定一个或交给天机挑：`candidates select --group --item` / `--delegate`，带 `--via workbench`；留下来比：`candidates keep --group --item [--remove]`；想让天机改什么：`inbox add --text --target <流程或候选组编号>` |

方法目录（`modules list`）、流程（`flow list` / `flow show`）和候选（`candidates show / select / keep`）引擎都已经有了，页面读写的是真数据。在网页上点选候选时带 `--via workbench`、不带 `--quote`，由引擎记一句“在天机工作台点选：……”；点完先标记、5 秒内可撤销，过了才写入。旧引擎没有这几组命令时：方法目录用内置的；“做到一半的”只留一句说明；有候选的那一站只留一句说明，不显示“选这个”。针对一条流程或一组候选的留言用 `inbox add --target <流程或候选组编号>`。网页认得的参数写在 `create_bridge.py` 的 `FUTURE` 里。带 `--demo` 且引擎的流程和候选还没到齐时，整块用 `create_demo.py` 的虚构示例（三条流程、48 个开头、三套 Vlog），走的是和真数据同一条整理路径，点选只改内存；到齐了就显示真数据。方法正文不在网页和仓库里；页面署名“VVAI 调整整理”。

收藏箱

| 板块 | 读 | 写 |
|---|---|---|
| 存下的内容 | `saves list`（按词 `--query`、标签 `--tag`、平台 `--platform`、含已停用 `--all`） | 停用：`privacy disable --collection saves` |
| 看原文 | `saves show --id` | 没有 |
| 可以升格为学习条目 | `saves list` 里的 `suggest_promote` | 升格要天机讲解、本人点头，网页只把一句话存进留言箱：`inbox add` |

平台

| 板块 | 读 | 写 |
|---|---|---|
| 五个平台 | `platform list` | 没有 |
| 档案和历史版本 | `platform show --platform --all-versions` | 没有。改档案回到对话里说 |
| 没建档的平台 | `platform init --platform`（6 个问题和带出处的建议起点，不写入） | 建档由对话里的天机来问，网页给一句可复制的话，或存进留言箱：`inbox add` |

你的档案

| 板块 | 读 | 写 |
|---|---|---|
| 人物事实 | `status` | 停用：`privacy disable --collection facts`；改授权：`consent update` |
| 长期偏好 | `status` | 停用：`privacy disable --collection preferences`；新增：`preference add` |
| 定位 | `status` | 只读 |
| 采访原话 | `status`，授权改过以后加 `consent show` | 改授权：`consent update` |
| 天机眼里的你 | `portrait list` | `portrait confirm / reject / edit / delete` |
| 给天机留言 | `inbox list --status pending` | `inbox add --text` |

启动时逐条探测引擎有没有这些命令（`<命令> --help`）。没有的，页面不显示对应的按钮，只留一句说明；引擎文件更新后，下次读取会自动重新探测。命令在但参数和网页预期的不一样时，同样不显示按钮并说明原因。网页认得的参数写法在 `bridge.py` 的 `FUTURE` 里。

读取：引擎有 `batch`（v0.4.2 起）时，一页要用的几条只读命令在一个引擎进程里跑完，资料只加载一次；改过授权的档案页再加一次 `consent show`。旧引擎没有 `batch` 就一条条跑。读取不排队：上一页没读完时切到别的页，新页面不用等它，页面也会放弃上一页的结果；写入仍然一次一个。第一次读到资料之前，页面顶上和空着的板块里写着“正在读取……”，读不到再显示原因。写入带上最近一次读到的快照编号，撞上别处刚写过（编号对不上）才重读一次 `status` 再试。

修改分两种，写完都从引擎重读一遍核对，再把结果告诉你：

- 停用、留言、选选题或开头、画像操作：点完先标记，5 秒内可以撤销，过了才调引擎写入。
- 存成新版本：改过的段落先只放在页面内存里，点“存成第 N 版”才写入。版本只能追加，存了就撤不回，所以没有 5 秒撤销；离开页面前会提醒还没存的改动。
- 改授权、记偏好、给天机猜的偏好点头：引擎要求引用本人原话。页面先显示一句完整的话（比如“我确认：这段话可以写进公开内容。”），点“确认”才写入，并把显示过的这句话原样作为 `--quote` 交给引擎；引擎认得 `--via` 时带上 `--via workbench`。对应接口是先 `/api/consent/prepare`、`/api/preferences/prepare` 或 `/api/preferences/prepare-pending` 拿到这句话和一张凭条，再 `/api/confirm` 交回凭条。

## 文件

- `serve.py`：网页服务和接口。
- `bridge.py`：调用引擎、探测命令、每个动作和读回核对、`--demo` 的示例数据。
- `views.py`：把引擎的 JSON 整理成档案页要显示的样子（纯函数）。`pages.py`：首页、稿件页、收藏箱页、平台页的同类整理，包括把引擎的检查原因翻成大白话。
- `create_views.py`、`create_bridge.py`、`create_demo.py`（加 `create_demo.json`）：创作页的目录和整理、调用引擎、虚构示例。挂在 `bridge.Workbench` 上，不改它。
- `web/`：六个页面（`home`、`create`、`drafts`、`saves`、`profile`、`platforms`）各一份 HTML 和 JS，公共部分在 `common.js`，样式在 `app.css`，创作页另有 `create.css`。原生写法，没有构建步骤，不引用任何在线资源。
- `tools/seed_synthetic.py`：灌合成工作区。`tools/shoot.py`：用本机 Chrome 或 Edge 真点一遍并截图；创作页用 `tools/shoot_create.py`。
- `tests/`：接口和整理层的测试。`tests/fake_engine.py` 和 `tests/fake_create_engine.py` 是测试替身，不是引擎。

## 测试

```
python -B -X utf8 tianji-workbench/tests/run_tests.py --output reports/<目录>/automated-tests.json
```

只用临时的合成工作区。想对另一份引擎跑同一套测试，设环境变量 `TIANJI_TEST_ENGINE=<workbench.py 的完整路径>`。

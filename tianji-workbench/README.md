# 天机工作台

天机的网页那一面：在本机浏览器里看和管理自己的档案。现在有一页，“你的档案”。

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
| `--engine` | 引擎 `workbench.py` 的位置。不填先找已安装的 `%USERPROFILE%\.claude\skills\vv-content-workbench\scripts\workbench.py`，没有再用仓库 `source/` 里的 |
| `--demo` | 引擎还没有的板块（现在是画像）用内置的虚构示例展示，页面标“示例数据”，点什么都不写进资料。引擎已有的板块照常显示真数据 |
| `--port` | 指定端口。不填自动找空闲的 |
| `--no-open` | 不自动打开浏览器 |

想先看看样子，可以灌一个合成工作区（虚构人物，只用引擎命令灌）：

```
python -B -X utf8 tianji-workbench/tools/seed_synthetic.py --workspace scratch/tianji-ws-demo
python -B -X utf8 tianji-workbench/serve.py --workspace scratch/tianji-ws-demo --demo
```

## 页面和引擎命令的对应

| 板块 | 读 | 写 |
|---|---|---|
| 人物事实 | `status` | 停用：`privacy disable --collection facts`；改授权：`consent update` |
| 长期偏好 | `status` | 停用：`privacy disable --collection preferences`；新增：`preference add` |
| 定位 | `status` | 只读 |
| 采访原话 | `status`，授权改过以后加 `consent show` | 改授权：`consent update` |
| 天机眼里的你 | `portrait list` | `portrait confirm / reject / edit / delete` |
| 给天机留言 | `inbox list --status pending` | `inbox add --text` |

启动时逐条探测引擎有没有这些命令（`<命令> --help`）。没有的，页面不显示对应的按钮，只留一句说明；引擎文件更新后，下次读取会自动重新探测。命令在但参数和网页预期的不一样时，同样不显示按钮并说明原因。网页认得的参数写法在 `bridge.py` 的 `FUTURE` 里。

修改分两种，写完都从引擎重读一遍核对，再把结果告诉你：

- 停用、留言、画像操作：点完先标记，5 秒内可以撤销，过了才调引擎写入。
- 改授权、记偏好：引擎要求引用本人原话。页面先显示一句完整的话（比如“我确认：这段话可以写进公开内容。”），点“确认”才写入，并把显示过的这句话原样作为 `--quote` 交给引擎；引擎认得 `--via` 时带上 `--via workbench`。对应接口是先 `/api/consent/prepare` 或 `/api/preferences/prepare` 拿到这句话和一张凭条，再 `/api/confirm` 交回凭条。

## 文件

- `serve.py`：网页服务和接口。
- `bridge.py`：调用引擎、探测命令、每个动作和读回核对、`--demo` 的示例数据。
- `views.py`：把引擎的 JSON 整理成页面要显示的样子（纯函数）。
- `web/`：页面，原生 HTML、CSS、JS，没有构建步骤，不引用任何在线资源。
- `tools/seed_synthetic.py`：灌合成工作区。`tools/shoot.py`：用本机 Chrome 或 Edge 真点一遍并截图。
- `tests/`：接口和整理层的测试。`tests/fake_engine.py` 是测试替身，不是引擎。

## 测试

```
python -B -X utf8 tianji-workbench/tests/run_tests.py --output reports/<目录>/automated-tests.json
```

只用临时的合成工作区。想对另一份引擎跑同一套测试，设环境变量 `TIANJI_TEST_ENGINE=<workbench.py 的完整路径>`。

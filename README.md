<div align="center">

# 天机 · VV 内容工作台

**一个记得你是谁的“内容大脑”：采访建档、定位、选题、开头、写稿、复盘，一条线做完。**

装进 Claude Code 或 Codex 里用，资料只存在你自己的电脑上。

![version](https://img.shields.io/badge/version-v0.6.0-2f6feb)
![schema](https://img.shields.io/badge/data_format-0.3-8250df)
![skills](https://img.shields.io/badge/skills-1_%2B_11-1a7f37)
![python](https://img.shields.io/badge/Python-3.10%2B_stdlib_only-3776ab?logo=python&logoColor=white)
![hosts](https://img.shields.io/badge/hosts-Claude_Code_%7C_Codex-d97757)
![repo](https://img.shields.io/badge/repo-private-6e7781)

[下载安装包](https://github.com/cecilPENG53/tianji-vv-content-workbench/releases) ·
[功能手册](docs/天机功能手册.md) ·
[使用说明](docs/天机使用说明.md) ·
[更新记录](source/CHANGELOG.md) ·
[需求池](需求池.md)

</div>

---

## 目录

- [天机是什么](#天机是什么)
- [由哪几部分组成](#由哪几部分组成)
- [两个版本：原版和本地知识库版](#两个版本原版和本地知识库版)
- [功能一览](#功能一览)
- [一条内容从头到尾怎么走](#一条内容从头到尾怎么走)
- [操作手册](#操作手册)
  - [安装](#安装)
  - [第一次使用](#第一次使用)
  - [日常怎么叫天机](#日常怎么叫天机)
  - [天机工作台（网页）](#天机工作台网页)
  - [升级](#升级)
  - [授权和隐私](#授权和隐私)
- [常见问题](#常见问题)
- [开发者区](#开发者区)

---

## 天机是什么

天机帮你做自媒体内容。和直接问 AI 比，它多了四样东西：

| | 天机怎么做 |
|---|---|
| 🗂️ **有你的档案** | 你说过的话一字不改地存着，写稿时只用你允许用的部分 |
| 📚 **有方法库** | 写稿前先翻方法库，告诉你这次参考了哪几条。VV 自己的 6 份方法，加上 11 个老师授权的方法包 |
| 🚫 **不替你编经历** | 稿子里讲你的事，必须能追到你说过的原话。追不到的会标出来、拦下来 |
| ✋ **你拿主意** | 候选、授权、偏好、定位，都要你的原话或你在网页上点的确认才算数，天机不替你选 |

---

## 由哪几部分组成

```mermaid
flowchart LR
    U(["🙋 你"])

    subgraph HOST["Claude Code / Codex"]
        A["🧭 天机 Agent<br/>claude --agent tianji"]
        B["⚙️ 天机本体<br/>vv-content-workbench"]
        M["🧩 11 个方法 skill<br/>tianji-*"]
    end

    E["🔧 引擎 workbench.py<br/>只用 Python 标准库"]
    W["🖥️ 天机工作台<br/>本机网页 127.0.0.1"]

    subgraph WS["📁 你的资料文件夹"]
        R[("records<br/>唯一事实源")]
        RAW["raw / evidence<br/>原话和读过的方法"]
        OUT["outputs<br/>定稿"]
    end

    K["📚 方法库<br/>VV 01–06 + 11 个方法"]

    U -- 对话 --> A
    A --> B
    A --> M
    B --> E
    M --> E
    U -- 点头、选候选、看稿 --> W
    W -- 只调引擎命令 --> E
    E --> R
    E --> RAW
    E --> OUT
    K -. 写稿前检索 .-> E
```

| 部分 | 是什么 | 装在哪 |
|---|---|---|
| **天机 Agent** | 你对话的对象。记得你，管你的档案，按你的需求挑方法 | `~/.claude/agents/tianji.md`（只有 Claude Code 有） |
| **天机本体** `vv-content-workbench` | 引擎 `workbench.py`、方法库、VV 自己的方法 01–06 | `~/.claude/skills/`（Codex 是 `~/.agents/skills/`） |
| **11 个方法 skill** `tianji-*` | 每个方法都能单独跑。方法正文和天机接线写在同一个 `SKILL.md` 里，是 VV 自己的版本，可以直接改 | 和天机本体放在同一个 skills 文件夹 |
| **天机工作台** | 本机网页，六页：今天、创作、稿件、收藏箱、你的档案、平台 | 目前在本仓库 `tianji-workbench/`，还没进安装包 |
| **资料文件夹** | 你的档案、原话、稿件。升级、重装、卸载技能都不会动它 | 你自己选的位置 |

> [!NOTE]
> 一句话分工：**要动脑子的在对话里做，点头、选择和查看在网页上做。** 两边读写的是同一个资料文件夹。

---

## 两个版本：原版和本地知识库版

|  | 🟦 原版 | 🟩 本地知识库版 |
|---|---|---|
| 技能名 | `vv-content-workbench` | `vv-content-workbench-local` |
| 给谁用 | VV 本人 | 学员 |
| 方法库从哪来 | 随包方法 + 飞书“VV_短视频时代知识库”（可暂缓不连） | 随包带知识库导出，**不需要飞书**，不联网也能查 |
| 缺 Python 时 | 报错，自己装 | 自动静默安装（要联网） |
| 不给资料文件夹时 | 只装技能，不碰资料 | 用默认的 `文档/VV-Content-Workbench-Local` |
| 版本号 | 从 v0.4.3 起两版同号，本地版由原版自动生成（`local-edition/derive.py`） | 同左 |
| 安装包 | `tianji-vv-vX.Y.Z.zip`，标签 `vX.Y.Z` | `tianji-vv-local-vX.Y.Z.zip`，标签 `local-vX.Y.Z` |

> [!IMPORTANT]
> 同一个 AI 工具里，两版**不能同时装**。要换版本时，安装器加 `--switch-edition`（PowerShell 用 `-SwitchEdition`），另一版会整组移进备份，个人资料不受影响。

---

## 功能一览

### 11 个方法 skill

在 Claude Code 里说出你要做的事，模型会自己调起对应方法；也可以直接输入 `/tianji-xxx`。Codex 里要点名 `$tianji-xxx`。

| | 方法 | 一句话 | 你会拿到 | 在哪儿停下来等你 |
|:-:|---|---|---|---|
| 🎯 | `tianji-positioning` 深度定位 | 账号做给谁看、给什么、凭什么 | 13 项定位报告，三层观众 | 十个主题逐个问你采不采用 |
| 🗣️ | `tianji-style` 语言风格 | 让稿子像你说的话 | 语言风格档案 | 每条长期偏好都先问你 |
| 📰 | `tianji-topic` 选题日报 | 今天拍什么 | 三池共 8 条选题，带口播草稿 | 不停，直接给 |
| 🧑‍🎤 | `tianji-ip` IP 人设视频 | 把经历做成立人设的视频 | 七站走完的完整终稿 | 热点、最终选题、48 选 1 的开头 |
| 💰 | `tianji-marketing` 引流获客视频 | 卖产品、引流的文案 | 八个环节走完的终稿 | 四项判断、方向、选题、开头 |
| 🪝 | `tianji-opening` 开头处理 | 设计、改写、诊断开头 | 十六法 × 3 = 48 个开头 | 给完就停，你自己挑 |
| 🧸 | `tianji-prop` 道具设计 | 把观点变成看得见的东西 | 3 类 × 3 = 9 个道具构思 | 9 个里选 1 个，再写进稿 |
| 🎬 | `tianji-situation` 情境设计 | 谁在哪、对谁说、谁在拍 | 4 个完整情境 | 4 个里选 1 个，全文跟着改 |
| ✨ | `tianji-uplift` 内容升华 | 补金句和理论拔高 | 按原文顺序的补充建议 | 你选采用哪几条 |
| 📹 | `tianji-vlog` Vlog 设计 | 策划一条日常 Vlog | 3 套方案 → 四列分镜 + 10 首参考音乐 | 选方案、改分镜、定画幅 |
| 🔍 | `tianji-video` 视频分析 | 拆一条现成视频 | 十一个观察面 + 可借鉴之处 | 只分析，不自动改稿 |

<details>
<summary><b>每个方法“怎么叫、要给什么”的完整说明（点开）</b></summary>

见 [功能手册 · 五、11 个方法 skill 怎么用](docs/天机功能手册.md#五11-个方法-skill-怎么用)。每个方法都写了 6 件事：怎么叫、你要给什么、你会拿到什么、在哪儿停、看你哪些资料、对应天机里哪个模块。

</details>

### VV 自己的方法 01–06

这 6 份不单独做成 skill，直接对天机说就行，天机会按任务读对应的篇章：

| 你想做 | 直接对天机说 | 主要用到 |
|---|---|---|
| 📕 小红书笔记 | “按小红书的方法写这篇” | 02 小红书内容方法、03 选题与内容素材 |
| 🎵 抖音口播 | “写一条抖音口播” | 04 抖音短视频方法、05 视频脚本与制作 |
| 🎞️ 视频脚本、镜头表 | “给这条做脚本和镜头表” | 05 |
| 💬 朋友圈 | “写一条朋友圈” | 06 朋友圈与私域内容 |
| 🚀 起号计划 | “帮我做起号计划” | 01–04、06 |
| 📊 发布后复盘 | “帮我复盘这条” | 02–06 |

01 定位与受众、03 选题与内容素材是基础方法，做定位、选题、写稿时会一起给。

### 基础功能

| 档案类 | 写稿类 | 收集类 | 工具类 |
|---|---|---|---|
| 采访建档 | 选题 | 收藏箱（存别人的好内容） | 估时长 |
| 人物与内容资产报告 | 钩子（开头） | 学习库（存拆解过的作品） | 标题 20 字检查 |
| 定位（你确认才生效） | 创作简报 | 平台档案（小红书、抖音等） | 时事热点辅助 |
| 长期偏好 | 写稿、改稿、润色 | 留言箱（网页上留的话） | 数据复盘 |
| 事后改授权 | 定稿导出（逐句核对） |  | 起号计划 |

---

## 一条内容从头到尾怎么走

天机有两种做法，可以混着用。

**做法一：基础链**，一步一步说：

```mermaid
flowchart TB
    subgraph P1["先认识你"]
        direction LR
        A["🎙️ 采访建档"] --> B["🎯 定位<br/>你确认才生效"] --> C["📰 选题"] --> D["🪝 开头"]
    end
    subgraph P2["再写稿"]
        direction LR
        E["📝 创作简报"] --> F["✍️ 写稿<br/>存成版本"] --> G["🔁 改稿"] --> H["✅ 定稿导出<br/>逐句核对事实"]
    end
    P1 --> P2

    style B fill:#fff4d6,stroke:#d4a72c
    style H fill:#dafbe1,stroke:#1a7f37
```

**做法二：按方法走流程**。比如说“一步步带我做一条 IP 人设视频”，天机开一条创作流程，一站一站往下走，⏸ 的站会停下来出候选等你选：

```mermaid
flowchart TB
    subgraph R1["找选题"]
        direction LR
        S1["① 材料与证据保真"] --> S2["② 需求与兴趣"] --> S3["③ 内容供给与原选题<br/>⏸ 碰上热点问你用不用"] --> S4["④ 选题强化<br/>十九法"]
    end
    subgraph R2["成稿"]
        direction LR
        S5["⑤ 最终选题<br/>⏸ 你来定"] --> S6["⑥ 信息点增补和完整初稿<br/>原来的材料一条不丢"] --> S7["⑦ 开头处理与最终整合<br/>⏸ 48 个开头里选 1 个"] --> DONE(["📄 完整终稿"])
    end
    R1 --> R2

    style S3 fill:#fff4d6,stroke:#d4a72c
    style S5 fill:#fff4d6,stroke:#d4a72c
    style S7 fill:#fff4d6,stroke:#d4a72c
    style DONE fill:#dafbe1,stroke:#1a7f37
```

> [!TIP]
> 不想一站站停，就说“**一口气给我一条 IP 人设视频的完整终稿**”，天机路上替你挑好、合稿。已经有稿子了，可以单独“加料”：开头、道具、情境、内容升华。

---

## 操作手册

### 安装

先到 [Releases](https://github.com/cecilPENG53/tianji-vv-content-workbench/releases) 下载对应的 zip。

**需要：** Windows（macOS / Linux 见下），Python 3.10+，Claude Code 或 Codex 至少装一个。

#### 方法 A：拖进 AI 窗口（推荐给学员）

1. 把 zip 拖进 Claude Code 或 Codex 的对话框。
2. 输入：

   > 安装这个 skill，按安装包里 README.md 的「给 AI 的安装步骤」来做。

3. 中途弹出“是否允许运行命令”时点允许。AI 会解压、做环境自检、安装，最后告诉你结果。

#### 方法 B：双击安装

完整解压后，双击 `双击安装.bat`。检测到哪个 AI 工具就装到哪个，两个都有就都装。它**只装技能，不碰资料**。

#### 方法 C：命令行（升级资料时用这个）

在解压后的安装包文件夹里打开 PowerShell：

```powershell
python -B -X utf8 install.py --host auto --upgrade --workspace "D:\我的天机资料"
```

| 参数 | 作用 |
|---|---|
| `--host claude\|codex\|auto` | 装到哪个 AI 工具。`auto` 检测到哪个装哪个 |
| `--upgrade` | 已有旧版本时换成新版本，旧版挪去备份（只留最近 2 份） |
| `--workspace` | 顺便检查资料文件夹；资料需要升格式时先备份再升级，失败自动退回 |
| `--no-migrate` | 只看会发生什么，先不升级资料 |
| `--switch-edition` | 从原版换成本地版（或反过来） |

PowerShell 的入口脚本也可以用：`Install-Claude.ps1`、`Install-Codex.ps1 -Target auto`。macOS / Linux 用 `python3 -B -X utf8 install.py --host auto --upgrade`。

#### 装完怎么确认

```mermaid
flowchart LR
    A["1 · 重开 AI 工具<br/>Claude Code 新开会话<br/>Codex 完全退出再打开"] --> B["2 · 叫一下天机<br/>/vv-content-workbench<br/>Codex 用 $"]
    B --> C["3 · 体检资料文件夹<br/>doctor 里 local_ok: true"]
```

```powershell
python -B -X utf8 "$env:USERPROFILE\.claude\skills\vv-content-workbench\scripts\workbench.py" doctor --workspace "D:\我的天机资料"
```

> 本机的 `python` 如果只是微软商店的占位符（运行后跳去商店），换成 Python 的完整路径。

### 第一次使用

1. **建资料文件夹。** 在 AI 里打开一个空文件夹，叫出天机，说“就在这个文件夹建我的天机资料”。天机会依次检查环境、建文件夹、体检。
2. **（原版可选）连飞书知识库。** 说“先连接默认飞书知识库”。不想现在连就说“先不连，稍后再说”，用随包方法照样能工作。
3. **采访建档。** 先聊十来个问题，让天机对你有个底。
4. **导入已有资料。** 在资料文件夹里建 `00_待导入资料/`，把简历、旧文案、笔记放进去，然后说“读一下登记进档案”。每份资料都会问你三项授权。
5. **不知道从哪开始？** 问“**天机能做什么？**”，它会列出方法目录。

> [!WARNING]
> 资料文件夹**不要**放在安装包里，也不要放在任何 `skills` 文件夹里。以后每次用天机，AI 打开的都应该是这个资料文件夹。

### 日常怎么叫天机

| 方式 | Claude Code | Codex | 适合 |
|---|---|---|---|
| 🧭 **天机 Agent**（推荐） | 在资料文件夹里运行 `claude --agent tianji` | — | 直接说想做什么，天机自己挑方法 |
| 🧩 **点名某个方法** | `/tianji-vlog` | `$tianji-vlog` | 已经知道要用哪个方法 |
| ⚙️ **叫天机本体** | `/vv-content-workbench` | `$vv-content-workbench` | 档案、写稿链、VV 方法 01–06 |

常用说法：

| 你说 | 天机做 |
|---|---|
| “你能做什么？” | 列方法目录（运行 `modules list`，不凭记忆答） |
| “用深度定位，帮我梳理账号方向” | 开 `tianji-positioning` 流程 |
| “用选题日报，给我今天的三池选题” | 出 8 条选题 |
| “用开头处理，给这篇稿设计开头” | 出 48 个开头 |
| “以后口播少用反问” | 问你确认后记成长期偏好 |
| “那段别公开了” | 收回那段话的公开授权 |
| “处理网页上的留言” | 照着网页留言箱里的话去改 |

### 天机工作台（网页）

本机网页，只监听 `127.0.0.1`，不上云，不带 AI 模型。所有读写都交给引擎命令。

```powershell
python -B -X utf8 tianji-workbench/serve.py --workspace "D:\我的天机资料"
```

| 页面 | 地址 | 用来 |
|---|---|---|
| 🏠 今天 | `/` | 上次停在哪、等你点头的事、最近动态、给天机留言 |
| 🛠️ 创作 | `/create` | 11 个方法和两条主线的路线；看流程走到哪一站，点选候选 |
| 📄 稿件 | `/drafts` | 看稿、每段的依据、经历提醒、和上一版的差别，自己改几段存新版 |
| 🔖 收藏箱 | `/saves` | 翻收藏、看原文、停用收藏 |
| 👤 你的档案 | `/profile` | 授权开关、长期偏好、事实 |
| 📱 平台 | `/platforms` | 各平台档案和历史版本 |

常用选项：`--port 8765` 固定端口，`--no-open` 不自动开浏览器，`--engine <路径>` 指定引擎，`--demo` 用虚构示例展示引擎还没有的板块。按 **Ctrl+C** 关闭。

想先拿假资料看看样子：

```powershell
python -B -X utf8 tianji-workbench/tools/seed_synthetic.py --workspace scratch/tianji-ws-demo
```

```powershell
python -B -X utf8 tianji-workbench/serve.py --workspace scratch/tianji-ws-demo --demo
```

### 升级

```mermaid
flowchart LR
    A["📦 下载新版 zip"] --> B["💾 建议先把整个<br/>资料文件夹另外复制一份"]
    B --> C["▶️ install.py --upgrade<br/>--workspace 资料文件夹"]
    C --> D{"资料要升格式？"}
    D -- 要 --> E["自动备份 records<br/>→ 迁移<br/>失败自动退回"]
    D -- 不要 --> F["只换技能"]
    E --> G["🔁 重开 AI 工具 + doctor"]
    F --> G
```

- 旧版技能自动移到 `vv-content-workbench-backups`，只留最近 2 份，不会被重复加载。
- 隐私清除会清空资料文件夹里的 `backups`，所以重要升级前另外复制一份。

### 授权和隐私

你告诉天机的每一段话都带三个开关：

| 开关 | 网页上叫 | 打开表示 | 默认 |
|---|---|---|:-:|
| 💾 存储 | 存下来 | 可以存进资料文件夹 | ✅ |
| 🧠 个性化 | 用来更懂你 | 可以用来理解你、给你出主意（只给你自己看） | ⬜ |
| 📢 公开使用 | 可以写进公开内容 | 可以写进要发出去的稿子 | ⬜ |

- 写公开稿时只用开了“公开使用”的材料。没开的那段话，哪怕原样出现在稿子里也会被拦下。
- 授权可以事后改。收回授权后，由那段话整理出的事实也跟着收回。
- 想停用或彻底删除资料，对天机说就行（`privacy disable / purge / resume`）。

---

## 常见问题

<details>
<summary><b>升级会不会丢资料？</b></summary>

不会。技能和资料文件夹是分开的，升级、重装、卸载技能都不碰资料文件夹。资料需要升格式时，安装器先把 records 备份到 `<资料文件夹>\backups\pre-upgrade-<时间>`，迁移失败自动退回。

</details>

<details>
<summary><b>装完叫不出 /vv-content-workbench？</b></summary>

技能在 AI 工具启动时加载。Claude Code 要新开一个会话；Codex 要完全退出再打开。

</details>

<details>
<summary><b>claude --agent tianji 用不了？</b></summary>

如果 `~/.claude/agents` 是一个链接文件夹（指向别的位置），安装器会跳过 `tianji.md` 并提示你手动放过去。放好之前，可以先用 `/vv-content-workbench`。

</details>

<details>
<summary><b>Codex 里方法 skill 不会自己调起？</b></summary>

这是故意的（`allow_implicit_invocation: false`），避免 11 个方法抢着响应。要用时点名 `$tianji-xxx`。

</details>

<details>
<summary><b>苹果电脑能用吗？</b></summary>

安装器支持 `python3 install.py`，但作者没有在 macOS 上实际验证过。

</details>

更多问题见 [使用说明 · 十、常见问题](docs/天机使用说明.md#十常见问题)。

---

## 开发者区

> 这一节写给维护这个仓库的人。完整规则见 [`CLAUDE.md`](CLAUDE.md)。

### 仓库结构

```text
天机/
├── source/                  原版 skill 的规范源码（主要开发对象）
│   ├── codex/vv-content-workbench/skills/
│   │   ├── vv-content-workbench/   天机本体：SKILL.md、references、knowledge、scripts
│   │   └── tianji-*/               11 个方法 skill：SKILL.md（方法 + 天机接线）+ references/
│   ├── agents/tianji.md     Claude Code 的天机 Agent
│   ├── tests/               测试本体
│   ├── release-files.json   打包白名单
│   └── build_release.py     打包脚本
├── local-edition/           本地知识库版：derive.py 从原版生成，独有内容放 overlay/
├── tianji-workbench/        天机工作台（本机网页，只用标准库）
├── docs/                    功能手册、使用说明、重构方案
├── tests/run_tests.py       测试入口（转发到 source/tests）
├── tools/                   历次发布的一次性脚本
├── reports/                 测试和安装验证报告（只追加）
└── 需求池.md                待开发需求
```

`release/`、`inputs/`、演练工作区和网页旧版不进 git，见 [`.gitignore`](.gitignore)。

### 开发和发版流程

```mermaid
flowchart TB
    subgraph DEV["每条需求"]
        direction LR
        R["📋 从需求池取一条<br/>先确认范围"] --> D["✏️ 在 source/ 里改"] --> T["🧪 跑测试<br/>--output reports/…"] --> C["📌 提交 git<br/>需求池标已完成"]
    end
    subgraph REL["发版时"]
        direction LR
        V["📝 更新 version.json<br/>CHANGELOG、release-report"] --> T2["🧪 再跑测试<br/>输出到 source/validation/"] --> B["📦 build_release.py<br/>--output release"] --> L["🟩 本地版<br/>derive.py → 测试 → 打包"]
    end
    subgraph SHIP["留档和安装"]
        direction LR
        G["🏷️ 打标签 vX.Y.Z / local-vX.Y.Z<br/>上传 GitHub Releases"] --> I["💻 装到本机<br/>真实工作区 doctor"]
    end
    DEV -- 要发版 --> REL --> SHIP
```

```powershell
python -B -X utf8 tests/run_tests.py --output reports/dev-tests.json
```

```powershell
python -B -X utf8 source/build_release.py --output release
```

> [!CAUTION]
> 开发时跑测试**一定要写 `--output`**。不写会覆盖 `source/validation/automated-tests.json`，那是发布证据。

### 硬性规则

| # | 规则 |
|:-:|---|
| 1 | `source/` 按白名单打包：增删文件要同步改 `release-files.json`，否则 build 报错 |
| 2 | 分发文件只允许 `.py`、`.md`、`.json`、`.yaml` |
| 3 | Python 只用标准库（3.10+），运行加 `-B -X utf8`，不生成 `__pycache__` |
| 4 | 个人资料、飞书凭证、token 永远不进 `source/`、`release/` 和 GitHub |
| 5 | `release/` 里已有的版本不覆盖，每次 build 输出到新目录 |
| 6 | 不虚报结果：没实际跑的验证标 `NOT_TESTED` |

### 引擎退出码

| 码 | 意思 |
|:-:|---|
| 0 | 成功 |
| 2 | 输入不对 |
| 3 | 版本号冲突（写入命令要带 `--expected-revision`） |
| 4 | 没权限 |
| 5 | 文件损坏 |
| 6 | 缺本人确认，或没过质量检查 |

### 文档索引

| 文档 | 内容 |
|---|---|
| [天机功能手册](docs/天机功能手册.md) | 组成、29 组引擎命令、records 里存了什么、11 个方法怎么用 |
| [天机使用说明](docs/天机使用说明.md) | 安装、第一次使用、升级、工作台逐页讲、常见问题 |
| [天机 Agent 化重构方案](docs/天机Agent化重构方案.md) | v0.5.0 改成“Agent + 方法 skill”的方案和决定 |
| [工作台 README](tianji-workbench/README.md) | 网页每个板块调用哪条引擎命令 |
| [本地版 README](local-edition/README.md) | 本地知识库版的生成和构建 |
| [CHANGELOG](source/CHANGELOG.md) | 每个版本改了什么 |

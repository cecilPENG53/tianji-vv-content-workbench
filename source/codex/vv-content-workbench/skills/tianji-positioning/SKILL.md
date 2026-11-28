---
name: tianji-positioning
description: 梳理个人 IP 或账号定位：深度探索、先建档、续做、局部修改和诊断。天机方法，老师原包原样。
---

# 深度定位（天机方法）

这是天机（VV 内容工作台）的一个方法 skill。方法正文是老师的原包（深度定位 1.11.1），整包原样放在 `orig/` 里，示例和案例都没改，只做了几处机械改动：老师名字换成 VVAI、原技能名换成天机的名字、文件名里的资源站水印去掉、原包的存档脚本换成拦截桩。

## 先做三件事

1. 完整读 `orig/METHOD.md`（原包入口），再按它的指引读 `orig/` 里的其他文件。原包里写的 `$tianji-…` 指天机里同名的方法 skill；《VVAI创作方法项目规则》在天机本体的 `references/方法总规则.md`。
2. 找天机引擎 `workbench.py`：按顺序看这个 skill 文件夹旁边的 `vv-content-workbench/scripts/workbench.py`、`vv-content-workbench-local/scripts/workbench.py`（Claude Code 里这个 skill 文件夹是 `${CLAUDE_SKILL_DIR}`，Codex 里是这个 SKILL.md 所在的文件夹）。运行时加 `-B -X utf8`，路径带空格要加引号。
3. 看有没有天机工作区：当前目录或本人给的路径里有 `.vv-workbench.json` 就是。

## 有工作区：有档案模式

- 按天机本体 `vv-content-workbench/SKILL.md` 的流程走，这个方法在天机里是模块 `positioning`（`modules list` 里能看到它怎么跑、要停下来让本人选的地方）。不用另外调用天机本体。
- 开始前 `status`，再 `context --platform <平台> --purpose <使命> --task-type <类型>`；`context` 的 `flows` 栏有进行中的同一件事就接着做，不重复开。
- 一件事的写档顺序：`flow start --module positioning --title "<标题>"`（两条主线另带 `--task-id`，或 `--platform`、`--purpose` 同时开写稿任务）→ 每站 `flow save-station` → 要本人挑的存 `candidates save`，本人选了用 `candidates select` 带原话记下 → 选题、开头用 `candidates promote` 带进写稿任务 → 稿件 `workflow add-version` → `candidates merge` → `flow end`。读方法正文用 `knowledge read`，一次读几节用 `knowledge read --input`。
- 每条命令都带 `--workspace`；会写入的命令带 `--expected-revision`（从 `status` 或上一条回执拿）。

## 没有工作区，或找不到引擎：无档案模式

第一句先告诉本人：“当前目录不是天机工作区，没有加载你的档案和授权边界。要用已有的工作区，请告诉我路径；否则这次只在对话里交付，不写任何文件。”然后按原包方法在对话里做，不建文件、不存档。

## 原包和天机不一致时，以天机为准

- 原包让你读写的本地档案（例如 `positioning/定位报告.md`、`style-memory/`、`创作成果/`、项目状态文件）一律不用。个人档案只有一份，在天机 records 里，只通过 `workbench.py` 读写。
- 原包 `scripts/` 里的存档脚本已经换成拦截桩，运行只会提示改用天机命令，不要运行。
- 本人原话、存储／个性化／公开使用三维授权、确认原话、照搬检查和导出门禁都按天机。《VVAI创作方法项目规则》里讲档案存放和续接的部分，以天机 records 为准。
- 原包的示例和案例是别人的教学例子：只学写法，不逐字照搬进本人的稿子，也不当成本人的经历。
- 本人没说过的经历不补编；要本人拿主意的地方停下来等本人，不替本人选。

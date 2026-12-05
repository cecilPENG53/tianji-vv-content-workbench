"""R-044 一次性脚本：11 个 tianji-* 方法 skill 去掉 orig/，原包和天机接线合成一份。

对每个方法 skill：
1. orig/ 里的文件用 git mv 上移到 skill 根目录（references/、assets/、scripts/prepare_video.py、使用说明.md、示例.md 等），
   路径不变，所以正文里的相对链接照样有效。
2. 删掉不再需要的：存档脚本拦截桩、user_meta.json、agents/openai.original.yaml、orig/METHOD.md（正文已合进 SKILL.md）。
3. 写新的 SKILL.md：frontmatter（name、description、metadata）+ 原 METHOD.md 正文 + 天机档案 + 和天机做法不一样的地方（先留占位，
   逐个 skill 补写）+ 规矩。
4. agents/openai.yaml 的说明去掉“老师原包原样”。

只在开发仓库根目录运行一次：python -B -X utf8 tools/merge_method_skills.py
"""
from __future__ import annotations
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / 'source/codex/vv-content-workbench/skills'
CATALOG = SKILLS / 'vv-content-workbench/assets/module-catalog.json'
STUBS = {'positioning_context.py', 'project_state.py', 'session_store.py', 'style_store.py'}
DROP = {'METHOD.md', 'user_meta.json', 'agents/openai.original.yaml'}
SUFFIX = re.compile(r'[。]?\s*天机方法，老师原包原样。?$')
PLACEHOLDER = '（待补：逐条写出本方法和天机本体做法不一样的地方。）'


def git(*args):
    subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True)


def front_matter(text):
    """(fields, body) of a METHOD.md. Some packages write the fences as '\\---' with trailing spaces."""
    lines = text.splitlines()
    fence = re.compile(r'^\\?---\s*$')
    if not lines or not fence.match(lines[0]):
        return {}, text
    end = next(i for i in range(1, len(lines)) if fence.match(lines[i]))
    fields, block = {}, None
    for line in lines[1:end]:
        line = line.rstrip()
        m = re.match(r'^(\s*)([A-Za-z_]+):\s*(.*)$', line)
        if not m:
            continue
        indent, key, value = m.groups()
        if not indent:
            block = key if not value else None
            fields[key] = value if value else {}
        elif block:
            fields[block][key] = value
    return fields, '\n'.join(lines[end + 1:]).lstrip('\n')


def module_of(name):
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    rows = catalog['modules'] if isinstance(catalog, dict) else catalog
    row = next((r for r in rows if r.get('skill') == name), None)
    if row is None:
        return name[len('tianji-'):]
    return row.get('id') or row.get('module')


def skill_md(name, short_description, meta, body, module):
    head = ['---', f'name: {name}', f'description: {short_description}', 'metadata:']
    for key in ('display_name', 'author', 'version'):
        if meta.get(key):
            head.append(f'  {key}: {meta[key]}')
    head.append('---')
    tianji = f'''

## 天机档案

这个方法是天机（VV 内容工作台）的一部分。个人档案只有一份，在天机的 records 里，只通过天机引擎读写。开始前先确定有没有工作区。

找引擎和工作区：

1. 天机引擎 `workbench.py`：按顺序看这个 skill 文件夹旁边的 `vv-content-workbench/scripts/workbench.py`、`vv-content-workbench-local/scripts/workbench.py`（Claude Code 里这个 skill 文件夹是 `${{CLAUDE_SKILL_DIR}}`，Codex 里是这个 SKILL.md 所在的文件夹）。运行时加 `-B -X utf8`，路径带空格要加引号。
2. 天机工作区：当前目录或本人给的路径里有 `.vv-workbench.json` 就是。
3. 文中的 `$tianji-…` 指天机里同名的方法 skill；《VVAI创作方法项目规则》在天机本体的 `references/方法总规则.md`。

### 有工作区：有档案模式

- 按天机本体 `vv-content-workbench/SKILL.md` 的流程走，这个方法在天机里是模块 `{module}`（`modules list` 里能看到它怎么跑、要停下来让本人选的地方）。不用另外调用天机本体。
- 开始前 `status`，再 `context --platform <平台> --purpose <使命> --task-type <类型>`；`context` 的 `flows` 栏有进行中的同一件事就接着做，不重复开。
- 一件事的写档顺序：`flow start --module {module} --title "<标题>"`（两条主线另带 `--task-id`，或 `--platform`、`--purpose` 同时开写稿任务）→ 每站 `flow save-station` → 要本人挑的存 `candidates save`，本人选了用 `candidates select` 带原话记下 → 选题、开头用 `candidates promote` 带进写稿任务 → 稿件 `workflow add-version` → `candidates merge` → `flow end`。读方法正文用 `knowledge read`，一次读几节用 `knowledge read --input`。
- 每条命令都带 `--workspace`；会写入的命令带 `--expected-revision`（从 `status` 或上一条回执拿）。

### 没有工作区，或找不到引擎：无档案模式

第一句先告诉本人：“当前目录不是天机工作区，没有加载你的档案和授权边界。要用已有的工作区，请告诉我路径；否则这次只在对话里交付，不写任何文件。”然后按本方法在对话里做，不建文件、不存档。

## 和天机做法不一样的地方

本方法有些做法和天机本体里同一件事的做法不一样。做的时候两边都参考，交出最完整的结果；用到下面哪一处，交付时告诉本人是哪一处、这次怎么处理的。存档只走天机：本方法里让另写本地文件或运行存档脚本的地方，内容照样做全，只是改用天机命令存。

{PLACEHOLDER}

## 规矩

- 本人原话、存储／个性化／公开使用三维授权、确认原话、照搬检查和导出门禁按天机。
- 本方法里的示例和案例是别人的教学例子：只当方法参考，不逐字照搬进本人的稿子，也不当成本人的经历。
- 本人没说过的经历不补编；要本人拿主意的地方停下来等本人，不替本人选。
'''
    return '\n'.join(head) + '\n\n' + body.rstrip() + '\n' + tianji


def merge(name):
    folder = SKILLS / name
    orig = folder / 'orig'
    if not orig.is_dir():
        print(f'{name}: 已合并，跳过')
        return
    old_entry = (folder / 'SKILL.md').read_text(encoding='utf-8')
    short = re.search(r'^description:\s*(.+)$', old_entry, re.M).group(1).strip()
    short = SUFFIX.sub('', short).rstrip('，,')
    if not short.endswith('。'):
        short += '。'
    meta, body = front_matter((orig / 'METHOD.md').read_text(encoding='utf-8-sig'))
    module = module_of(name)
    for path in sorted(orig.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(orig).as_posix()
        if rel in DROP or (rel.startswith('scripts/') and path.name in STUBS):
            git('rm', '-q', str(path.relative_to(ROOT)))
            continue
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        git('mv', str(path.relative_to(ROOT)), str(target.relative_to(ROOT)))
    (folder / 'SKILL.md').write_text(skill_md(name, short, meta.get('metadata', {}), body, module), encoding='utf-8', newline='\n')
    yaml = folder / 'agents/openai.yaml'
    text = yaml.read_text(encoding='utf-8')
    yaml.write_text(re.sub(r'(short_description: ".*?)[。]?天机方法，老师原包原样。(")', r'\1。\2', text), encoding='utf-8', newline='\n')
    leftover = [p for p in orig.rglob('*') if p.is_file()]
    if leftover:
        sys.exit(f'{name}: orig/ 里还剩文件：{leftover}')
    for d in sorted((p for p in orig.rglob('*') if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        d.rmdir()
    if orig.exists():
        orig.rmdir()
    print(f'{name}: 模块 {module}，版本 {meta.get("metadata", {}).get("version")}')


if __name__ == '__main__':
    for skill in sorted(p.name for p in SKILLS.glob('tianji-*') if p.is_dir()):
        merge(skill)

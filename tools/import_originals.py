"""R-040 第 1 步：把 11 个授权方法包原样导进天机的方法 skill（开发用，不进安装包）。

原材料只读。导入只做本人在方案第 12 节定下的机械改动，其余逐字不动：
- D2 老师名字换成 VVAI；D3 原技能标识 an-* 换成 tianji-*（含 an-positioning-report、an-style-version）
- D5 去掉文件名里的资源站水印，按原包 source-map.json 还原干净名字
- 原包入口 SKILL.md 改名 METHOD.md，agents/openai.yaml 改名 agents/openai.original.yaml（宿主不会把它们当成第二个 skill）
- D11 四类存档脚本换成同名拦截桩；C13 包内旧版总规则顶部加一行说明
- C14 source-map.json 照样保留（原包正文链接到它），只做同样的标识替换；里面的哈希记的是导入前的原包文件
- 指向原包入口和总规则的链接改到新位置；“(1)”副本和 .DS_Store 不要

用法（在仓库根目录）：
  python -B -X utf8 tools/import_originals.py --source "D:\\GoogleDownload\\安先生创作方法项目-1015"
写入 source/codex/vv-content-workbench/skills/tianji-*/orig/、天机本体 references/方法总规则.md 和 docs/内部/原包锁定.json。
--check 只比对不写：重新导一遍到临时目录，和仓库里现有的逐字节比较。
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / 'source/codex/vv-content-workbench/skills'
CORE = SKILLS / 'vv-content-workbench'
LOCK = REPO / 'docs/内部/原包锁定.json'
RULES_SOURCE = '安先生创作方法项目规则.md'
RULES_TARGET = 'references/方法总规则.md'

# 原包 → 天机方法 skill（D7 的短名）
PACKAGES = {
    'an-deep-positioning': 'tianji-positioning',
    'an-language-style': 'tianji-style',
    'an-topic-recommendation': 'tianji-topic',
    'an-personal-ip': 'tianji-ip',
    'an-marketing': 'tianji-marketing',
    'an-opening-design': 'tianji-opening',
    'an-prop-design': 'tianji-prop',
    'an-situation-design': 'tianji-situation',
    'an-content-uplift': 'tianji-uplift',
    'an-vlog-design': 'tianji-vlog',
    'an-video-analysis': 'tianji-video',
}
OTHER_IDS = {'an-positioning-report': 'tianji-positioning-report', 'an-style-version': 'tianji-style-version'}
ARCHIVE_SCRIPTS = {'session_store.py', 'style_store.py', 'project_state.py', 'positioning_context.py'}
TEXT = {'.md', '.json', '.yaml', '.py', '.html'}
JUNK = '丨·~_-. '
ID_PATTERN = re.compile(r'(?<![A-Za-z0-9_])(' + '|'.join(sorted(map(re.escape, list(PACKAGES) + list(OTHER_IDS)), key=len, reverse=True)) + r')(?![A-Za-z0-9_])')
LINK = re.compile(r'\]\(([^)\s]+)\)')
NOTICE = '> 天机说明：这是原包里附带的旧版总规则副本，保留原样只作对照；天机以天机本体 `vv-content-workbench/references/方法总规则.md`（《VVAI创作方法项目规则》）为准。\n\n'
STUB = '''"""天机拦截桩：原包这个存档脚本（{name}）在天机里不用。

原包让它把定位、风格或创作成果另存成本地文件。天机里个人档案只有一份，统一由天机本体的
workbench.py 读写（context、flow、candidates、workflow 等命令），并且每一条都要本人授权。
这个文件故意只做一件事：运行就停下，提示改用天机的命令。原文件的哈希记在开发仓库的原包锁定文件里。
"""
import json
import sys

print(json.dumps(dict(ok=False, exit_code=4, error='天机不用原包的存档脚本 {name}：个人档案统一用天机本体的 workbench.py 读写（context、flow、candidates、workflow 等命令），不要另写 positioning/、style-memory/、创作成果/ 这些文件。没有天机工作区时只在对话里交付，不写文件。'), ensure_ascii=False))
sys.exit(4)
'''


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def skipped(rel: PurePosixPath) -> bool:
    return any('(1)' in part or part == '.DS_Store' for part in rel.parts)


def clean_part(part: str, is_file: bool) -> str:
    """去掉一段路径里的水印：从“【”起到扩展名前都是水印，前面紧挨着的杂字符也去掉。"""
    if '【' not in part:
        return part
    stem, dot, ext = part.rpartition('.') if is_file and '.' in part else (part, '', '')
    if not dot:
        stem, ext = part, ''
    clean = stem.split('【', 1)[0].rstrip(JUNK)
    assert clean, part
    return clean + (dot + ext if dot else '')


def replace_text(text: str, target_skill: str) -> tuple[str, list]:
    done = []
    rules_link = '../../vv-content-workbench/' + RULES_TARGET
    for old, new, tag in (('](../' + RULES_SOURCE + ')', '](' + rules_link + ')', 'rules_link'),
                          ('../' + RULES_SOURCE, rules_link, 'rules_link'),
                          ('安先生创作方法项目规则', 'VVAI创作方法项目规则', 'author'),
                          ('安先生 AI', 'VVAI', 'author'), ('安先生AI', 'VVAI', 'author'), ('安先生', 'VVAI', 'author')):
        if old in text:
            text = text.replace(old, new)
            done.append(tag)
    new = ID_PATTERN.sub(lambda m: PACKAGES.get(m.group(1)) or OTHER_IDS[m.group(1)], text)
    if new != text:
        text = new
        done.append('skill_ids')
    return text, sorted(set(done))


def fix_links(text: str, here: PurePosixPath, renamed: dict) -> tuple[str, bool]:
    """链接指向改了名的原包入口（SKILL.md、agents/openai.yaml）时，改成新名字。here 是这个文件在 orig/ 里的位置。"""
    changed = False

    def sub(m):
        nonlocal changed
        target = m.group(1)
        path, hash_, anchor = target.partition('#')
        if not path or '://' in path or path.startswith('mailto:'):
            return m.group(0)
        resolved = normalize(here.parent / path)
        if resolved in renamed:
            changed = True
            new_path = relative(renamed[resolved], here.parent)
            return '](' + new_path + (hash_ + anchor if hash_ else '') + ')'
        return m.group(0)

    return LINK.sub(sub, text), changed


def normalize(p: PurePosixPath) -> PurePosixPath:
    parts = []
    for part in p.parts:
        if part == '..':
            parts.append('..') if not parts or parts[-1] == '..' else parts.pop()
        elif part != '.':
            parts.append(part)
    return PurePosixPath(*parts) if parts else PurePosixPath('.')


def relative(target: PurePosixPath, start: PurePosixPath) -> str:
    t, s = list(target.parts), [x for x in start.parts if x != '.']
    while t and s and t[0] == s[0]:
        t.pop(0), s.pop(0)
    return '/'.join(['..'] * len(s) + t) or '.'


def broken_links(root: Path) -> list:
    """orig/ 里所有 Markdown 相对链接，指向的文件不存在的（跨出 orig/ 的只查天机本体的总规则）。"""
    out = []
    for p in sorted(root.rglob('*.md')):
        here = PurePosixPath(p.relative_to(root).as_posix())
        for target in LINK.findall(p.read_text(encoding='utf-8')):
            path = target.partition('#')[0]
            if not path or '://' in path or path.startswith('mailto:'):
                continue
            resolved = normalize(here.parent / path)
            if resolved.parts and resolved.parts[0] == '..':
                ok = str(resolved).endswith('vv-content-workbench/' + RULES_TARGET)
            else:
                ok = (root / resolved).exists()
            if not ok:
                out.append(f'{here} -> {target}')
    return out


def import_package(source: Path, name: str, out: Path) -> dict:
    skill = PACKAGES[name]
    pkg = source / name
    smap_path = pkg / 'references/source-map.json'
    smap = json.loads(smap_path.read_text(encoding='utf-8')) if smap_path.exists() else None
    known = {f['target'] for f in smap['files']} if smap else None
    renamed = {PurePosixPath('SKILL.md'): PurePosixPath('METHOD.md'),
               PurePosixPath('agents/openai.yaml'): PurePosixPath('agents/openai.original.yaml')}
    rows, excluded = [], dict(duplicates=0, ds_store=0)
    files = sorted(p for p in pkg.rglob('*') if p.is_file())
    for p in files:
        rel = PurePosixPath(p.relative_to(pkg).as_posix())
        if skipped(rel):
            excluded['ds_store' if rel.name.endswith('.DS_Store') else 'duplicates'] += 1
            continue
        clean = PurePosixPath(*[clean_part(x, i == len(rel.parts) - 1) for i, x in enumerate(rel.parts)])
        if known is not None:
            listed = clean.as_posix() in known or (clean.as_posix() == 'user_meta.json' and '_user_meta.json' in known) or clean.as_posix() == 'references/source-map.json'
            assert listed, f'{name}: {clean} 不在 source-map.json 里，去水印规则要改'
        target = renamed.get(clean, clean)
        data = p.read_bytes()
        transforms = []
        if clean != rel:
            transforms.append('watermark_name')
        if target != clean:
            transforms.append('rename_entry')
        if clean.name in ARCHIVE_SCRIPTS and clean.parts[0] == 'scripts':
            body = STUB.format(name=clean.name).encode('utf-8')
            transforms.append('archive_stub')
        elif p.suffix.lower() in TEXT:
            text = data.decode('utf-8')
            text, done = replace_text(text, skill)
            transforms += done
            if p.suffix.lower() == '.md':
                text, changed = fix_links(text, target, renamed)
                if changed:
                    transforms.append('entry_link')
            if name == 'an-language-style' and clean.as_posix() == 'assets/project-rules.md':
                text = NOTICE + text
                transforms.append('old_rules_notice')
            body = text.encode('utf-8')
        else:
            raise SystemExit(f'{name}: 不认识的文件类型 {rel}')
        dest = out / skill / 'orig' / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        rows.append(dict(source=rel.as_posix(), target='orig/' + target.as_posix(), source_sha256=sha(data), target_sha256=sha(body), transforms=transforms))
    meta = smap or {}
    return dict(package=name, skill=skill, display_name=meta.get('display_name'), version=meta.get('version'), files=rows, excluded=excluded)


def build(source: Path, out: Path) -> dict:
    packages = [import_package(source, name, out) for name in PACKAGES]
    rules = (source / RULES_SOURCE).read_bytes()
    text, done = replace_text(rules.decode('utf-8'), 'vv-content-workbench')
    body = text.encode('utf-8')
    dest = out / 'vv-content-workbench' / RULES_TARGET
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    broken = {p['skill']: broken_links(out / p['skill'] / 'orig') for p in packages}
    broken = {k: v for k, v in broken.items() if v}
    leftovers = {}
    for p in packages:
        for f in p['files']:
            data = (out / p['skill'] / f['target']).read_bytes().decode('utf-8', 'replace')
            hits = [w for w in ('安先生', 'qicok', '海量资源') if w in data] + ID_PATTERN.findall(data)
            if hits:
                leftovers[p['skill'] + '/' + f['target']] = sorted(set(hits))
    return dict(lock_version=1, source_dir=str(source), note='R-040 原包锁定：每个文件的原始哈希、导入后的哈希和做过的机械改动。原材料不在仓库里；测试用它核对导入结果没被改动。',
                rules=dict(source=RULES_SOURCE, target='vv-content-workbench/' + RULES_TARGET, source_sha256=sha(rules), target_sha256=sha(body), transforms=done),
                packages=packages, broken_links=broken, leftovers=leftovers)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    source = Path(a.source)
    with tempfile.TemporaryDirectory(prefix='tianji-import-') as tmp:
        out = Path(tmp)
        lock = build(source, out)
        if lock['broken_links'] or lock['leftovers']:
            print(json.dumps(dict(ok=False, broken_links=lock['broken_links'], leftovers=lock['leftovers']), ensure_ascii=False, indent=1))
            sys.exit(1)
        if a.check:
            diffs = []
            for p in lock['packages']:
                for f in p['files']:
                    mine = SKILLS / p['skill'] / f['target']
                    if not mine.exists() or mine.read_bytes() != (out / p['skill'] / f['target']).read_bytes():
                        diffs.append(p['skill'] + '/' + f['target'])
                have = {x.relative_to(SKILLS / p['skill']).as_posix() for x in (SKILLS / p['skill'] / 'orig').rglob('*') if x.is_file()}
                diffs += sorted(p['skill'] + '/' + x + '（多出来的）' for x in have - {f['target'] for f in p['files']})
            print(json.dumps(dict(ok=not diffs, differences=diffs), ensure_ascii=False, indent=1))
            sys.exit(1 if diffs else 0)
        for p in lock['packages']:
            target = SKILLS / p['skill'] / 'orig'
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(out / p['skill'] / 'orig', target)
        rules = CORE / RULES_TARGET
        shutil.copyfile(out / 'vv-content-workbench' / RULES_TARGET, rules)
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        LOCK.write_text(json.dumps({k: v for k, v in lock.items() if k not in ('broken_links', 'leftovers')}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(json.dumps(dict(ok=True, packages=len(lock['packages']), files=sum(len(p['files']) for p in lock['packages'])), ensure_ascii=False))


if __name__ == '__main__':
    main()

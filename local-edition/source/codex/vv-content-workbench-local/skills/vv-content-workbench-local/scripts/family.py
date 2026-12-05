"""R-040 天机方法家族：天机本体旁边的 tianji-* 方法 skill，和它们方法正文的分节索引。

knowledge/family.json 登记成员（谁、对应哪个模块、方法版本），并带方法正文的分节索引（build 生成）。
R-044 起方法 skill 就是 VV 自己的版本，没有 orig/ 这一层：索引整个 skill 文件夹里的 .md，入口是 SKILL.md。
索引条目的 file 写成 family:<成员>/<文件>，只能解析到登记过的兄弟 skill 文件夹里，跳不出去。
分节按字符位置记（start/end），和本地版的导出分段一样，不靠 ## 标题回查：没有 ## 的文件整篇一节，太长的节再按 ### 或段落切开。
每节的版本是“方法版本-文件哈希前 12 位”：改了哪个文件，那个文件各节的旧读取就自动作废，不用手动改版本号。
内容相同的公共文件（几个方法 skill 各带一份的）只收第一份。示例和案例文件标 example：读到的证据只能当写法参考，不带公开授权。
"""
from __future__ import annotations
import hashlib
import re
from pathlib import Path, PurePosixPath
from common import SKILL, child, no_links, require, read_json

FAMILY_FILE = 'knowledge/family.json'
PREFIX = 'family:'
SPLIT_AT = 1800
EXAMPLE = re.compile(r'示例|案例|范例|样例|example', re.I)
LINK = re.compile(r'\]\(([^)\s#]+)')
_cache = {}


def registry():
    if 'registry' not in _cache:
        path = SKILL / FAMILY_FILE
        _cache['registry'] = read_json(path) if path.exists() else dict(members={}, sections=[], duplicates={})
    return _cache['registry']


def members():
    return registry()['members']


def sections():
    return registry()['sections']


def member_dir(name, root=None):
    """A registered sibling skill folder. root is the skills folder (default: the one this skill sits in)."""
    require(isinstance(name, str) and re.fullmatch(r'tianji-[a-z0-9-]{1,40}', name or '') is not None, f'不是方法 skill 的名字：{name}', 4)
    if root is None:
        require(name in members(), f'{name} 不是天机登记的方法 skill', 4)
    base = no_links(Path(root) if root else SKILL.parent).resolve()
    path = no_links(base / name).resolve()
    require(path.parent == base, '方法 skill 路径越界', 4)
    return path


def family_file(spec, root=None):
    """family:<成员>/<成员里的相对路径> → 文件路径。成员必须登记过，相对路径不能带 ..、盘符或冒号。"""
    require(isinstance(spec, str) and spec.startswith(PREFIX), '不是方法家族路径（family:<成员>/<文件>）', 4)
    name, sep, inner = spec[len(PREFIX):].partition('/')
    require(bool(sep) and bool(inner), '方法家族路径格式是 family:<成员>/<文件>', 4)
    return child(member_dir(name, root), inner)


def resolve(file):
    """An index row's file: family: rows live in a sibling method skill, the rest inside this skill."""
    return family_file(file) if file.startswith(PREFIX) else child(SKILL, file)


def inside_family(path):
    """True when a path lies in this skill or in any registered sibling method skill (a workspace may not live there)."""
    path = Path(path).resolve()
    if path.is_relative_to(SKILL.resolve()):
        return True
    base = SKILL.parent.resolve()
    return any(path.is_relative_to(base / name) for name in members())


# ---------- index building (build_release and the tests) ----------

def _headings(text):
    """(level, title, offset) of Markdown headings outside fenced code."""
    out, fence, pos = [], False, 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith('```') or stripped.startswith('~~~'):
            fence = not fence
        elif not fence:
            m = re.match(r'(#{1,3}) +(.+?)\s*#*\s*$', line.rstrip('\r\n'))
            if m:
                out.append((len(m.group(1)), m.group(2).strip(), pos))
        pos += len(line)
    return out


def _paragraph_cuts(text, start, end, limit):
    """Cut [start,end) at blank lines, or before a top-level list item, into pieces of at most limit characters (a single longer paragraph stays whole).
    R-044: a long bullet list has no blank lines, so list items are cut points too."""
    cuts, piece = [start], start
    for m in re.finditer(r'\n[ \t]*\n|\n(?=(?:[-*+]|\d+[.)]) )', text[start:end]):
        at = start + m.end()
        if at - piece > limit and at != cuts[-1]:
            pass
        if at - cuts[-1] >= limit:
            cuts.append(at)
    if end - cuts[-1] < limit // 4 and len(cuts) > 1:
        cuts.pop()
    return list(zip(cuts, cuts[1:] + [end]))


def split(text, fallback_title):
    """Sections of one file as (heading, start, end). A file without ## is one section; a section longer than SPLIT_AT is cut at ### or at paragraphs."""
    heads = _headings(text)
    title = next((t for level, t, _ in heads if level == 1), fallback_title)
    h2 = [(t, p) for level, t, p in heads if level == 2]
    blocks = []
    if not h2:
        blocks.append((title, 0, len(text)))
    else:
        if text[:h2[0][1]].strip() and len(text[:h2[0][1]].strip()) > 80:
            blocks.append((title, 0, h2[0][1]))
        for i, (t, p) in enumerate(h2):
            blocks.append((t, p, h2[i + 1][1] if i + 1 < len(h2) else len(text)))
    out = []
    for heading, start, end in blocks:
        if end - start <= SPLIT_AT:
            out.append((heading, start, end))
            continue
        h3 = [(t, p) for level, t, p in heads if level == 3 and start < p < end]
        parts = []
        if h3:
            edges = [start] + [p for _, p in h3] + [end]
            names = [heading] + [heading + ' · ' + t for t, _ in h3]
            parts = list(zip(names, edges, edges[1:]))
        else:
            parts = [(heading, start, end)]
        for name, a, b in parts:
            if b - a <= SPLIT_AT:
                out.append((name, a, b))
            else:
                pieces = _paragraph_cuts(text, a, b, SPLIT_AT)
                for k, (x, y) in enumerate(pieces, 1):
                    out.append((name + (f'（{k}/{len(pieces)}）' if len(pieces) > 1 else ''), x, y))
    return [(h, a, b) for h, a, b in out if text[a:b].strip()]


def linked_from(text, here):
    """Relative files a Markdown file links to, as paths inside the same package."""
    out = set()
    for target in LINK.findall(text):
        if '://' in target:
            continue
        parts = []
        for part in (PurePosixPath(here).parent / target).parts:
            if part == '..':
                if parts:
                    parts.pop()
            elif part != '.':
                parts.append(part)
        out.add('/'.join(parts))
    return out


def build_index(skills_root, plan):
    """plan: {member: dict(module=…, task_types=[…], display_name=…, version=…)}. Returns the family.json content."""
    skills_root = Path(skills_root)
    rows, seen, duplicates = [], {}, {}
    for member, info in plan.items():
        folder = member_dir(member, skills_root)
        require((folder / 'SKILL.md').is_file(), f'{member} 缺少 SKILL.md', 5)
        # core: the skill's entry. Method cards show these; the rest of the skill joins a search by its words or by the module's task types.
        core = {'SKILL.md'}
        short = member[len('tianji-'):]
        n = 0
        for path in sorted(folder.rglob('*.md'), key=lambda p: p.relative_to(folder).as_posix()):
            rel = path.relative_to(folder).as_posix()
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            spec = f'{PREFIX}{member}/{rel}'
            if digest in seen:
                duplicates[spec] = seen[digest]
                continue
            seen[digest] = spec
            text = data.decode('utf-8-sig')
            example_file = bool(EXAMPLE.search(PurePosixPath(rel).stem))
            for heading, start, end in split(text, PurePosixPath(rel).stem):
                n += 1
                rows.append(dict(id=f'A-{short}-{n:03d}', document_id=f'A-{short}', member=member, module=info['module'], file=spec, heading=heading[:120],
                                 start=start, end=end, line_start=text.count('\n', 0, start) + 1, line_end=text.count('\n', 0, max(start, end - 1)) + 1,
                                 sha256=digest, version=f"{info['version']}-{digest[:12]}", platform='*', tasks=list(info['task_types']), keywords=[],
                                 source_type='example' if example_file or EXAMPLE.search(heading) else 'original_package', core=rel in core))
    return dict(members=plan, sections=rows, duplicates=duplicates)

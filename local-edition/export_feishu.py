"""Export the fixed VV Feishu wiki to a local Markdown + assets folder (read-only, user identity).

Dev-side tool: produces the input for `build_release.py --knowledge-dir`. Not shipped in the package.
Layout matches the 2026-09-27 export: <collection>.md at the root, child pages under <collection>/,
images in assets/<file_token>.<ext>, links rewritten to relative paths, README.md with counts.
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT.parent / 'source/codex/vv-content-workbench/skills/vv-content-workbench/knowledge/remote-library.json'
FILE_LINK = re.compile(r'(!?)\[([^\]\n]*)\]\(https://[a-z0-9.-]*feishu\.cn/file/([A-Za-z0-9_-]+)\)')
ALLOWED = {'.png', '.webp', '.jpg', '.jpeg', '.gif', '.svg', '.pdf'}
EXE = shutil.which('lark-cli')


def run(args, retries=3):
    for attempt in range(retries):
        proc = subprocess.run([EXE, *args, '--as', 'user'], capture_output=True, text=True, encoding='utf-8', timeout=180)
        try:
            data = json.loads(proc.stdout)
        except ValueError:
            data = dict(ok=False, error=(proc.stdout + proc.stderr)[-400:])
        if data.get('ok') is True:
            if data.get('identity') != 'user':
                raise SystemExit('必须用当前用户身份读取')
            return data['data']
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(json.dumps(data, ensure_ascii=False)[:400])


def safe(name):
    name = re.sub(r'[\\/:*?"<>|\r\n\t]', '_', (name or '').strip()).rstrip(' .')
    return name or '未命名'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, help='新的空目录')
    a = p.parse_args()
    if not EXE:
        raise SystemExit('找不到 lark-cli')
    out = Path(a.output).resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit('输出目录已存在且非空：' + str(out))
    (out / 'assets').mkdir(parents=True, exist_ok=True)
    lib = json.loads(LIBRARY.read_text(encoding='utf-8'))
    entry_token = lib['url'].rsplit('/', 1)[-1]
    entry = run(['wiki', '+node-get', '--node-token', entry_token, '--format', 'json'])
    space = str(entry['space_id'])

    # node_token -> (row, relative markdown path)
    pages, skipped, failed, used = [], [], [], set()

    def place(folder, title):
        base = (folder + '/' if folder else '') + safe(title)
        rel, n = base + '.md', 2
        while rel.lower() in used:
            rel, n = f'{base}_{n}.md', n + 1
        used.add(rel.lower())
        return rel

    used.add('readme.md')
    pages.append((entry, place('', entry['title'])))
    queue = deque()
    for token in lib['sync_roots']:
        node = run(['wiki', '+node-get', '--node-token', token, '--format', 'json'])
        if str(node['space_id']) != space:
            raise SystemExit('集合不属于固定知识空间：' + token)
        rel = place('', node['title'])
        pages.append((node, rel))
        if node.get('has_child'):
            queue.append((token, rel[:-3]))
    while queue:
        parent, folder = queue.popleft()
        data = run(['wiki', '+node-list', '--space-id', space, '--parent-node-token', parent,
                    '--page-all', '--page-limit', '100', '--format', 'json'])
        if data.get('has_more'):
            failed.append(dict(node=parent, reason='目录分页未取完'))
        for row in data['nodes']:
            rel = place(folder, row['title'])
            pages.append((row, rel))
            if row.get('has_child'):
                queue.append((row['node_token'], rel[:-3]))

    assets, asset_fail = {}, []

    def asset(token):
        if token in assets:
            return assets[token]
        try:
            got = run(['docs', '+media-download', '--token', token, '--output', str(out / 'assets' / token), '--format', 'json'])
            path = Path(got['saved_path'])
            if path.suffix.lower() not in ALLOWED:
                path.unlink(missing_ok=True)
                assets[token] = None
            else:
                assets[token] = path.name
        except RuntimeError as e:
            asset_fail.append(dict(token=token, reason=str(e)[:200]))
            assets[token] = None
        return assets[token]

    exported = []
    for i, (node, rel) in enumerate(pages, 1):
        url = 'https://my.feishu.cn/wiki/' + node['node_token']
        if node.get('obj_type') not in ('doc', 'docx'):
            skipped.append(dict(title=node['title'], url=url, type=node.get('obj_type')))
            continue
        try:
            doc = run(['docs', '+fetch', '--doc', url, '--doc-format', 'markdown', '--format', 'json'])['document']
        except RuntimeError as e:
            failed.append(dict(title=node['title'], url=url, reason=str(e)[:200]))
            continue
        body = doc.get('content') or ''
        up = '../' * rel.count('/')

        def link(m):
            name = asset(m[3])
            if not name:
                return m[0]
            return f'{m[1]}[{m[2]}]({up}assets/{name})'

        body = FILE_LINK.sub(link, body)
        # Feishu returns the page title as a leading <title> tag; make it the Markdown H1 the index reads.
        body = re.sub(r'\A\s*<title>(.*?)</title>\s*', lambda m: f'# {m[1].strip()}\n\n', body, flags=re.S)
        if not body.lstrip().startswith('# '):
            body = f"# {node['title']}\n\n" + body
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        # LF only: the library index stores character offsets that read_method checks byte-for-byte.
        target.write_bytes((body.rstrip() + '\n').encode('utf-8'))
        exported.append(dict(title=node['title'], file=rel, url=url, node_token=node['node_token'],
                             revision_id=doc.get('revision_id'), obj_edit_time=node.get('obj_edit_time')))
        print(f'[{i}/{len(pages)}] {rel}', flush=True)

    leftovers = sorted({m for f in out.rglob('*.md') for m in re.findall(r'https://[a-z0-9.-]*feishu\.cn/[^\s)]+', f.read_text(encoding='utf-8'))})
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    roots = [r for _, r in pages[1:len(lib['sync_roots']) + 1]]
    readme = [f"# {entry['title']}", '', f'本地导出时间：{stamp}', f"来源：{lib['url']}",
              f"知识空间：{entry['title']}（{space}）",
              f'页面数：{len(pages)}；成功导出：{len(exported)}；跳过（非文档）：{len(skipped)}；失败：{len(failed)}', '', '## 主题', '']
    readme += [f'- [{Path(r).stem}](<./{r}>)' for r in roots]
    n_assets = sum(1 for v in assets.values() if v)
    readme += ['', f'所有正文按 Wiki 层级保存为 Markdown；{n_assets} 个图片/附件资源已保存到 assets 文件夹，文内引用已改为本地相对路径。']
    if skipped:
        readme += ['', '## 未导出的非文档页面', ''] + [f"- {s['title']}（{s['type']}）" for s in skipped]
    (out / 'README.md').write_bytes(('\n'.join(readme) + '\n').encode('utf-8'))
    manifest = dict(exported_at=stamp, source=lib['url'], space_id=space, pages=len(pages), exported=exported,
                    skipped=skipped, failed=failed, assets=n_assets, asset_failures=asset_fail, remaining_feishu_links=leftovers)
    out.with_name(out.name + '.manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in manifest.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()

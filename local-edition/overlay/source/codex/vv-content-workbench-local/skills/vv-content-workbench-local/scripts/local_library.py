"""Portable, byte-preserving Markdown library with bounded, verifiable excerpts."""
from __future__ import annotations
import re
import shutil
from pathlib import Path
from urllib.parse import unquote, urlsplit
from common import SKILL, child, digest, no_links, read_json, require, write_json

INDEX = 'knowledge/library-index.json'
CORPUS = 'knowledge/library'
CHUNK_SIZE = 1800
LOCAL_ID = 'VV-LOCAL'


def chunks(text):
    """Cover every character exactly once; prefer paragraph/newline boundaries."""
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            boundary = text.rfind('\n', start + CHUNK_SIZE // 2, end)
            if boundary != -1:
                end = boundary + 1
        yield start, end
        start = end


def local_links(text, relative, corpus):
    found, missing = [], []
    for match in re.finditer(r'!?\[[^\]\n]*\]\((?:<([^>]+)>|([^\s)]+)(?:\s+"[^"]*")?)\)', text):
        value = (match[1] or match[2]).strip()
        if not value or value.startswith('#') or urlsplit(value).scheme:
            continue
        value = unquote(value.split('#', 1)[0].split('?', 1)[0])
        target = (corpus / relative).parent / value
        resolved = target.resolve()
        require(resolved.is_relative_to(corpus.resolve()), '知识库引用越出资料目录：' + relative)
        no_links(resolved)
        entry = dict(from_file=relative, target=resolved.relative_to(corpus.resolve()).as_posix())
        found.append(entry)
        if not resolved.is_file():
            missing.append(entry)
    return found, missing


def compile_export(source, skill):
    """Import an explicitly supplied export into a new corpus directory only."""
    source = no_links(source).resolve()
    skill = no_links(skill).resolve()
    require(source.is_dir(), '本地导出目录不存在')
    dest = child(skill, CORPUS)
    require(not dest.is_relative_to(source), '输出不能位于导入资料内部')
    paths = sorted(source.rglob('*'))
    files = []
    for path in paths:
        no_links(path)
        if path.is_file():
            require(path.suffix.lower() in ('.md', '.png', '.webp', '.jpg', '.jpeg', '.gif', '.svg', '.pdf'),
                    '未支持的导出文件类型：' + path.name)
            files.append(path)
    require(any(p.suffix.lower() == '.md' for p in files), '没有可索引的 Markdown 正文')
    if dest.exists():
        expected={p.relative_to(source).as_posix():p for p in files}
        actual={p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}
        require(actual==set(expected) and all(child(dest,n).read_bytes()==p.read_bytes() for n,p in expected.items()),
                '目标已有不同资料；请构建到新输出目录')
    dest.mkdir(parents=True,exist_ok=True)
    # Copy the complete tree first; linked attachments may sort after Markdown pages.
    for path in files:
        out=child(dest,path.relative_to(source).as_posix())
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,out)
    inventory, documents, sections, links, missing = [], [], [], [], []
    for path in files:
        rel = path.relative_to(source).as_posix()
        out = child(dest, rel)
        out.parent.mkdir(parents=True, exist_ok=True)
        data = out.read_bytes()
        inventory.append(dict(path=rel, sha256=digest(data), bytes=len(data)))
        if path.suffix.lower() != '.md':
            continue
        text = data.decode('utf-8-sig')
        title = next((line.lstrip('#').strip() for line in text.splitlines() if line.startswith('# ')), path.stem)
        # Export README and root entry pages are retained but not offered as methods.
        content = re.sub(r'!?\[[^\]]*\]\([^\n]*?\)', '', text)
        content = re.sub(r'(?m)^#+ .*$', '', content).strip()
        kind = 'content' if len(Path(rel).parts) > 1 and len(content) >= 30 else 'navigation_or_short'
        docid = 'LKB-' + digest(rel)[:16]
        doc = dict(id=docid, file=CORPUS+'/'+rel, title=title, category=Path(rel).parts[0],
                   sha256=digest(data), characters=len(text), kind=kind, section_ids=[])
        documents.append(doc)
        refs, absent = local_links(text, rel, dest)
        links.extend(refs); missing.extend(absent)
        doc['image_assets']=[CORPUS+'/'+r['target'] for r in refs if Path(r['target']).suffix.lower() in ('.png','.webp','.jpg','.jpeg','.gif','.svg')]
        if kind != 'content' and len(Path(rel).parts)>1 and doc['image_assets']:
            doc['kind']='image_only'
        if kind != 'content':
            continue
        for number, (start, end) in enumerate(chunks(text), 1):
            if not text[start:end].strip():
                continue
            sid = docid + '-' + str(number).zfill(3)
            line_start = text[:start].count('\n') + 1
            line_end = text[:end].count('\n') + 1
            heading = f'{title} · 第{number}段'
            row = dict(id=sid, document_id=docid, file=doc['file'], heading=heading,
                       keywords=[title, doc['category']], platform='*', tasks=[],
                       sha256=doc['sha256'], version='local-'+doc['sha256'][:16],
                       source_type='bundled_local_export', start=start, end=end,
                       line_start=line_start, line_end=line_end, category=doc['category'])
            sections.append(row); doc['section_ids'].append(sid)
    require(not missing, '本地引用缺失：' + str(missing[:5]), 5)
    require(sections, '没有可供创作检索的正文')
    value = dict(id=LOCAL_ID, mode='bundled_local', source='user_provided_local_export',
                 corpus_sha256=digest(inventory), markdown_files=len(documents),
                 content_documents=sum(d['kind']=='content' for d in documents),
                 navigation_or_short_documents=sum(d['kind']=='navigation_or_short' for d in documents),
                 image_only_documents=sum(d['kind']=='image_only' for d in documents),
                 attachment_files=len(files)-len(documents), bytes=sum(f['bytes'] for f in inventory),
                 section_count=len(sections), chunk_size=CHUNK_SIZE, ocr_performed=False,
                 freshness='export_snapshot_not_live', files=inventory, documents=documents,
                 sections=sections, local_link_count=len(links), missing_local_links=missing)
    write_json(child(skill, INDEX), value)
    return {k:v for k,v in value.items() if k not in ('files','documents','sections')}


def catalog():
    return read_json(SKILL / INDEX)


def status(verify=True):
    value = catalog()
    failures = []
    if verify:
        for row in value['files']:
            try:
                data = child(SKILL, CORPUS+'/'+row['path']).read_bytes()
                if digest(data) != row['sha256']:
                    failures.append(row['path'])
            except (OSError, ValueError):
                failures.append(row['path'])
    return dict(mode='bundled_local', status='ready' if not failures else 'integrity_failed',
                library_id=LOCAL_ID, corpus_sha256=value['corpus_sha256'],
                markdown_files=value['markdown_files'], content_documents=value['content_documents'],
                navigation_or_short_documents=value['navigation_or_short_documents'],
                image_only_documents=value.get('image_only_documents',0),
                attachment_files=value['attachment_files'], section_count=value['section_count'],
                verified=verify, failures=failures, onboarding_required=False,
                network_required=False, freshness=value['freshness'], ocr_performed=False)


def connection_status(path=None):
    # Compatibility response only. Never reads credentials or old remote status files.
    return dict(mode='bundled_local', status='not_required', connected=False,
                onboarding_required=False, independently_verified=False,
                next_action='直接运行 knowledge search/read/bundle；本地完整性用 doctor 检查')

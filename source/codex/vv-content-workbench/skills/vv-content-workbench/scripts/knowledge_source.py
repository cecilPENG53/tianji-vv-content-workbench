"""Where packaged knowledge comes from, by edition. assets/edition.json names it: 'original' reads the fixed Feishu library (entry check and body sync in connection_service and library_sync); 'local' reads a Markdown export bundled in the package (local_library, LKB- segments) and never connects. Shared scripts ask here instead of importing either side, so one copy of each script serves both editions."""
from __future__ import annotations
from common import SKILL, digest, read_json

EDITION = read_json(SKILL/'assets/edition.json')['edition']
LOCAL = EDITION == 'local'
# Evidence read from a synced or bundled library body, or from an original method package (A-, R-040): bundle shows an excerpt around the query instead of the whole read.
LIBRARY_PREFIXES = ('REF-FEISHU-', 'LKB-', 'A-') if LOCAL else ('REF-FEISHU-', 'A-')


def sections():
    """Bundled export segments (local edition only). They are on no module or platform route."""
    if not LOCAL: return []
    from local_library import catalog
    return catalog()['sections']


def family_sections():
    """Sections of the original method packages in the tianji-* skills beside this one (R-040, knowledge/family.json)."""
    import family
    return family.sections()


def query_sections(terms):
    """Segments that join a search or the method cards: only when real query words are given, since there are hundreds."""
    return sections() + family_sections() if terms else []


def search_fields(terms, tokens):
    """The edition's part of a search result: corpus version for the receipt, where the library is, and (local) image-only pages whose title matches."""
    methods = read_json(SKILL/'knowledge/index.json')
    if not LOCAL:
        remote = read_json(SKILL/'knowledge/remote-library.json')
        return digest(methods), dict(retrieval_plan=dict(library_id=remote['id'], url=remote['url'], status='not_read', next_action='宿主发现并调用获准正文工具；链接不能充当证据'), note='正文词项检索，不是向量语义检索；候选仍需实际读取和判断适用性')
    from local_library import catalog
    library = catalog(); images = []
    for doc in library['documents']:
        if doc['kind'] != 'image_only': continue
        if terms & tokens(doc['title']):
            images.append(dict(source_id=doc['id'], title=doc['title'], source_file=doc['file'], image_files=doc['image_assets'], read=False, ocr_performed=False,
                               next_action='由宿主实际看图；未看图不能声称知道图中文字，不使用knowledge read冒充图片正文'))
    return digest(dict(methods=methods, library=library['corpus_sha256'])), dict(
        image_resources=images,
        retrieval_plan=dict(library_id=library['id'], mode='bundled_local', status='not_read', network_required=False, next_action='knowledge read读取相关分段并登记证据，再knowledge bundle；搜索候选不等于已读'),
        note='本地正文词项检索，不是向量语义检索；图片保留但未OCR；候选仍需实际读取和判断适用性')


def doctor_fields(path):
    """doctor's remote block, the local library check (local only) and whether that check failed."""
    if LOCAL:
        from local_library import connection_status, status
        library = status()
        return connection_status(path), library, bool(library['failures'])
    from connection_service import status as connection_status
    from library_sync import status as sync_status
    remote = connection_status(path); remote['library_sync'] = sync_status(path)
    return remote, None, False


def connection(action, path, evidence_id=None):
    if LOCAL:
        from local_library import connection_status
        return connection_status(path)
    import connection_service as m
    if action == 'verify-evidence': return m.verify_evidence(path, evidence_id)
    return getattr(m, action)(path)


def sync(action, path, max_documents=20, refresh=False, consent_ref=None):
    """knowledge sync / sync-status (both editions) and library-status (local)."""
    if LOCAL:
        from common import require
        from local_library import status
        require(action != 'sync', '本地版不连接飞书；用 build_release.py --knowledge-dir <新版导出目录> 构建新资料快照', 4)
        return status()
    import library_sync
    return library_sync.sync(path, max_documents, refresh, consent_ref) if action == 'sync' else library_sync.status(path)

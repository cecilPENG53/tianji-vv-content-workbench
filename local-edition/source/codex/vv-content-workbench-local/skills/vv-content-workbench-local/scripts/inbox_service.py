"""Inbox: requests left for the conversation to pick up (by the web workbench or the person). One schema-checked file per note under inbox/; not part of the records chain, so leaving a note never moves the revision."""
from __future__ import annotations
import re
from common import *
from state_service import workspace
from schemas import check,INBOX_ITEM

FOLDER='inbox'
TEXT_LIMIT=2000
PREVIEW_COUNT=3
PREVIEW_CHARS=120
FIELDS=('id','text','target','created_at','status')

def note_path(root,identifier):
    require(isinstance(identifier,str) and re.fullmatch(r'INBOX-[0-9a-f]{16}',identifier) is not None,'留言ID格式不正确，应为 INBOX- 加16位十六进制字符')
    return child(root,FOLDER+'/'+identifier+'.json')

def load(path):
    """One note, checked against the schema; a hand-edited or damaged file is reported by name."""
    item=read_json(path)
    try:
        check(item,INBOX_ITEM,'留言')
        require(item['id']==path.stem,'ID与文件名不一致')
        require((item['status']=='done')==(item['done_at'] is not None),'done_at与状态不一致')
    except WorkbenchError as error:
        raise WorkbenchError(f'留言文件 {FOLDER}/{path.name} 不符合格式（{error}）；留言只能用 inbox add、inbox done 写入',5) from None
    return item

def items(root):
    folder=child(root,FOLDER)
    rows=[load(p) for p in sorted(folder.glob('INBOX-*.json'))] if folder.exists() else []
    return sorted(rows,key=lambda x:(x['created_at'],x['id']))

def loose_items(root):
    """Notes as they are on disk, without schema checks, for privacy purge: [(path, parsed value or None)]."""
    folder=child(root,FOLDER);out=[]
    for path in sorted(folder.glob('*')) if folder.exists() else []:
        if not path.is_file():continue
        try:value=json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError,UnicodeError,json.JSONDecodeError):value=None
        out.append((path,value))
    return out

def add(path,text,target=None):
    root,_,state=workspace(path)
    text=str(text or '').strip()
    require(text,'留言内容不能为空')
    require(len(text)<=TEXT_LIMIT,f'留言最长{TEXT_LIMIT}字；更长的内容请直接在对话里说')
    reject_secrets(text)
    if target is not None:
        known={t['id'] for t in state['tasks']}|{v['id'] for t in state['tasks'] for v in t['versions']}|{f['id'] for f in state['flows']}|{g['id'] for g in state['candidate_groups']}
        require(target in known,f'留言指向的 {target} 不是现有的任务ID、版本ID、流程ID或候选组ID')
    item=dict(id=uid('INBOX'),text=text,target=target,created_at=now(),status='pending',done_at=None)
    check(item,INBOX_ITEM,'留言')
    destination=note_path(root,item['id'])
    write_json(destination,item,True)
    require(load(destination)==item,'留言读回不一致',5)
    return dict(id=item['id'],status=item['status'])

def listing(path,status='pending'):
    require(status in ('pending','done','all'),'status只能是pending、done或all')
    root,_,_=workspace(path)
    return dict(items=[{k:x[k] for k in FIELDS} for x in items(root) if status in ('all',x['status'])])

def done(path,identifier):
    root,_,_=workspace(path);target=note_path(root,identifier)
    require(target.exists(),f'留言 {identifier} 不存在；用 inbox list --status all 查看现有留言')
    item=load(target)
    if item['status']!='done':
        item.update(status='done',done_at=now())
        check(item,INBOX_ITEM,'留言');write_json(target,item)
        require(load(target)==item,'留言读回不一致',5)
    return dict(id=item['id'],status=item['status'],done_at=item['done_at'])

def summary(root):
    """For context: how many notes are waiting and the oldest few, shortened. A damaged note is reported here without blocking the rest of the context."""
    try:pending=[x for x in items(root) if x['status']=='pending']
    except WorkbenchError as error:
        return dict(pending_count=None,items=[],error=str(error),next_action='留言箱读取失败；运行 inbox list 查看是哪个文件')
    out=dict(pending_count=len(pending),items=[dict(id=x['id'],text=x['text'][:PREVIEW_CHARS],truncated=len(x['text'])>PREVIEW_CHARS,target=x['target'],created_at=x['created_at']) for x in pending[:PREVIEW_COUNT]])
    if pending:out['next_action']='有未处理的留言：先告诉用户有几条、各是什么，再用 inbox list 读全文；处理完一条就 inbox done --id <留言ID>'
    return out

"""Explicit purge with conservative dependency cascade and resumable cleanup."""
import copy
import shutil
from common import *
from state_service import workspace,mutate,event,derive,read_records,CHAINED
from schemas import LISTS,validate,CURRENT_VERSION

UNCONTROLLED=['宿主聊天历史','模型服务日志','工作台目录外自行复制的文件或系统备份','用户手工保存且未登记的输入源文件（含工作区根目录）','已外发内容；请到对应服务处理']

def disable(path,expected,collection,identifier):
    require(collection in ('facts','preferences','references','saves'),'只能停用事实、偏好、知识源或收藏')
    def op(root,s):
        find(s[collection],identifier)
        event(s,{'facts':'fact','preferences':'preference','references':'reference','saves':'save'}[collection],identifier,'disable')
        return dict(disabled=identifier)
    return mutate(path,expected,op)

def identifier(row):return row.get('id',row.get('evidence_id',row.get('event_id')))

def strings(value):
    if isinstance(value,str):return {value}
    if isinstance(value,list):return set().union(*(strings(x) for x in value)) if value else set()
    if isinstance(value,dict):return set().union(*(strings(x) for x in value.values())) if value else set()
    return set()

def cascade_view(key,row):
    """A row as the ID cascade sees it. A task holds many objects, so two kinds of pointer must not drag the whole task into a purge: the platform profile a task or brief inherited, and the saves a version drew on (someone else's content, used as guidance only). Purge clears such pointers instead."""
    if key=='flows':
        # A flow keeps its own work when the task it points at, or a candidate group one of its blocks points at, is purged.
        view=copy.deepcopy(row);view['task_id']=None;view['version_ids']=[]
        for r in view['results']:r['blocks']=[b for b in r['blocks'] if b.get('type')!='group']
        return view
    if key=='candidate_groups':
        view=copy.deepcopy(row);view['replaces']=None
        if view.get('merged'):view['merged']['version_id']=None
        return view
    if key!='tasks':return row
    view=copy.deepcopy(row);view.pop('platform_profile_id',None)
    for b in view.get('briefs',[]):b.pop('platform_profile_id',None)
    for v in view.get('versions',[]):v.pop('save_refs',None)
    return view

def plan(root,object_id):
    snapshots=[read_json(p) for p in sorted(child(root,'records').glob('rev_*.json'))]
    latest=snapshots[-1];require(latest.get('schema_version')==CURRENT_VERSION,'旧档请先迁移')
    ids={object_id};texts=set();found=False
    pairs=[(k,x) for s in snapshots if s.get('schema_version') in CHAINED for k in LISTS for x in s.get(k,[])]
    rows=[x for _,x in pairs]
    for row in rows:
        if identifier(row)==object_id:
            found=True
            texts.update(row[k] for k in ('text','raw_text','excerpt') if isinstance(row.get(k),str))
            if row in latest.get('facts',[]): ids.update(row['source_refs'])
    from inbox_service import loose_items
    notes=[v for _,v in loose_items(root) if isinstance(v,dict) and isinstance(v.get('id'),str)]
    # A note's own text never seeds the text cascade: notes are short and would match too much.
    in_records=found;found=found or any(v['id']==object_id for v in notes)
    require(found,'清除对象不存在')
    changed=True
    available_ids={identifier(row) for row in rows}
    while changed:
        changed=False
        for key,row in pairs:
            rid=identifier(row);serialized=json.dumps(row,ensure_ascii=False)
            if key=='consent_events':
                # A consent change covers several objects: it goes only with its confirming words or once all its objects go.
                if rid not in ids and (row['confirmation_ref'] in ids or set(row['targets'])<=ids):ids.add(rid);changed=True
                continue
            if rid in ids or strings(cascade_view(key,row))&ids or any(t in serialized for t in texts if t):
                if rid not in ids:ids.add(rid);changed=True
                if row.get('session_id') and row['session_id'] not in ids:ids.add(row['session_id']);changed=True
                if rid in ids:
                    upstream=set(row.get('source_refs',[]))
                    if row.get('source_id') in available_ids:upstream.add(row['source_id'])
                    for ref in upstream & available_ids:
                        if ref not in ids:ids.add(ref);changed=True
    # Notes that point at, or quote, something being purged go with it.
    for v in notes:
        if v['id'] not in ids and (strings(v)&ids or any(t in json.dumps(v,ensure_ascii=False) for t in texts if t)):ids.add(v['id'])
    paths=[]
    for s in snapshots:
        for r in s.get('references',[]):
            if r.get('id') in ids and r.get('path'):paths.append(r['path'])
    reverted=sorted({t for e in latest['consent_events'] if e['id'] in ids for t in e['targets']}-ids)
    # Creation flows: what goes whole, and which flows stay but lose a pointer to something purged.
    flows=latest.get('flows',[]);groups=latest.get('candidate_groups',[])
    flows_removed=sorted(f['id'] for f in flows if f['id'] in ids);groups_removed=sorted(g['id'] for g in groups if g['id'] in ids)
    unlinked=sorted(f['id'] for f in flows if f['id'] not in ids and (f['task_id'] in ids or any(b.get('group_id') in ids for r in f['results'] for b in r['blocks'])))
    if not in_records and ids=={object_id}:
        # Only an inbox note: delete that one file and leave the records chain alone.
        return dict(object_ids=[object_id],knowledge_paths=[],consent_reverted=[],inbox_only=True,scope=['只删除这条留言文件；档案快照、备份和导出都不动'],uncontrolled=UNCONTROLLED)
    return dict(object_ids=sorted(ids),knowledge_paths=sorted(set(paths)),consent_reverted=reverted,flows_removed=flows_removed,candidate_groups_removed=groups_removed,flows_unlinked=unlinked,scope=['所有历史快照的相关对象与依赖','原话/证据/稿件中被清除对象','全部可重建档案、索引、导出、事务暂存和受控备份','迁移legacy全文保留区会被整体清除以避免残留','清除授权确认原话会连带清除对应的授权变更，consent_reverted里的对象回到变更前的授权','流程（flows_removed）会连同它每一站的成果、它的候选组、选候选的确认原话、“留下来比”的标记和指向它的留言一起清除；候选组（candidate_groups_removed）被清除时所在的流程保留；成果或候选里原样引用了被清除的原话、事实的，整条流程或整组候选一起清除','只是关联了被清除任务或候选组的流程（flows_unlinked）保留，关联清空'],uncontrolled=UNCONTROLLED)

def remove_notes(root,ids):
    from inbox_service import loose_items
    for note,value in loose_items(root):
        if note.stem in ids or (isinstance(value,dict) and value.get('id') in ids):note.unlink()

def remember(root,ids):
    """Tombstones hold IDs only."""
    tomb=child(root,'.privacy-tombstones.json')
    old=read_json(tomb) if tomb.exists() else dict(object_ids=[],created_at=now())
    old['object_ids']=sorted(set(old['object_ids'])|ids);old['updated_at']=now();write_json(tomb,old)

def check_snapshot(s):
    """A snapshot written before a migration keeps its own shape; validate it as it would look once migrated."""
    validate(s if s['schema_version']==CURRENT_VERSION else {**s,'schema_version':CURRENT_VERSION,**{k:s.get(k,[]) for k in LISTS}})

def purge(path,object_id=None,confirm=False,resume=False):
    root=workspace_root(path);pending=child(root,'.privacy-pending.json')
    if resume:
        require(pending.exists(),'没有待恢复清除事务')
        require(confirm,'继续清除需要--confirm',6)
        preview=read_json(pending)
    else:
        workspace(root);preview=plan(root,object_id)
        if not confirm:return dict(dry_run=True,**preview)
        if preview.get('inbox_only'):
            with locked(root):
                # No tombstone: notes are never inside a records backup, so nothing could bring this one back.
                remove_notes(root,set(preview['object_ids']))
            return dict(purged=True,object_ids=preview['object_ids'],revision=workspace(root)[2]['revision'],inbox_only=True,uncontrolled=UNCONTROLLED,backup_restore_blocked=False)
    with locked(root):
        if not resume:
            # Persist IDs only; never put deleted text into a purge log.
            write_json(pending,preview,True)
        ids=set(preview['object_ids']);previous=None;latest=None
        for path in sorted(child(root,'records').glob('rev_*.json')):
            original=read_json(path)
            if original.get('schema_version')=='0.1':
                # Privacy takes precedence over old-format recovery; keep chain slots/identity.
                from state_service import blank
                s=blank(original['learner_id'],original['synthetic']);s['revision']=original['revision']
            else:
                s=copy.deepcopy(original)
                kept=[key for key in LISTS if key in s]
                for key in kept:s[key]=[x for x in s[key] if identifier(x) not in ids]
                for e in s.get('consent_events',[]):e['targets']=[t for t in e['targets'] if t not in ids]
                s['extensions']={}
                for key in kept:
                    for row in s[key]:
                        if 'extensions' in row:row['extensions']={}
                s['conflicts']=[]
                if s['active_positioning_id'] in ids:s['active_positioning_id']=None
                for task in s['tasks']:
                    task['requires_revalidation']=True
                    for holder in [task,*task['briefs']]:
                        if holder.get('platform_profile_id') in ids:holder['platform_profile_id']=None
                    for v in task['versions']:
                        v['extensions']={}
                        if 'save_refs' in v:v['save_refs']=[x for x in v['save_refs'] if x not in ids]
                tasks={t['id'] for t in s['tasks']};versions={v['id'] for t in s['tasks'] for v in t['versions']};groups={g['id'] for g in s.get('candidate_groups',[])}
                for flow in s.get('flows',[]):
                    if flow['task_id'] not in tasks:flow['task_id']=None
                    flow['version_ids']=[v for v in flow['version_ids'] if flow['task_id'] and v in versions]
                    for r in flow['results']:
                        # A block that pointed at a purged group goes; a result is never left empty.
                        r['blocks']=[b for b in r['blocks'] if b['type']!='group' or b['group_id'] in groups] or [dict(type='items',items=[dict(text='这一站原来指向的候选组已被清除。')])]
                for group in s.get('candidate_groups',[]):
                    if group['replaces'] not in groups:group['replaces']=None
                    if group['merged'] and group['merged']['version_id'] not in versions:group['merged']['version_id']=None
            s['parent_hash']=digest(previous) if previous else None
            derive(s);check_snapshot(s);write_json(path,s)
            previous=s;latest=s
        # Recreate only surviving material, removing failed/unreferenced writes as well.
        for folder in ('raw','evidence','artifacts','profile','outputs','indexes','receipts','backups','.transactions'):
            target=child(root,folder)
            if target.exists():shutil.rmtree(target)
            target.mkdir()
        for relative in preview['knowledge_paths']:child(root,relative).unlink(missing_ok=True)
        remove_notes(root,ids)
        from candidates_service import remove_marks
        remove_marks(root,ids)
        for turn in latest['raw_turns']:write_json(child(root,'raw/'+turn['id']+'.json'),turn,True)
        for e in latest['evidence']:
            write_bytes(child(root,e['snapshot_ref']),e['excerpt'].encode('utf-8'),True)
            write_json(child(root,e['receipt_ref']),{k:e[k] for k in ('evidence_id','source_id','content_hash','accessed_at','access_mode','verification_state')},True)
        for t in latest['tasks']:
            for v in t['versions']:write_bytes(child(root,v['text_ref']),v['text'].encode('utf-8'),True)
        remember(root,ids)
        # Log only IDs/scope. A regular commit still cannot delete historical data.
        new=copy.deepcopy(latest);new['revision']+=1;new['parent_hash']=digest(latest);new['updated_at']=now()
        event(new,'system','SYSTEM','purge',details=dict(object_ids=sorted(ids)))
        validate(new);write_json(child(root,f"records/rev_{new['revision']:06d}.json"),new,True)
        pending.unlink()
    workspace(root)
    return dict(purged=True,object_ids=sorted(ids),revision=new['revision'],uncontrolled=UNCONTROLLED,backup_restore_blocked=True)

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

# Words shorter than this (spaces not counted) are too common to find copies by: "好" or "存" would match half the archive. Such objects still go by ID.
MIN_TEXT=12

def own_texts(row):
    """The text an object holds that a copy elsewhere could repeat. A confirmation reply is only ever pointed at by ID, never quoted, so it seeds nothing."""
    if row.get('kind')=='review_confirmation':return set()
    return {row[k] for k in ('text','raw_text','excerpt') if isinstance(row.get(k),str) and len(re.sub(r'\s+','',row[k]))>=MIN_TEXT}

def mentions(value,ids,texts):
    serialized=json.dumps(value,ensure_ascii=False)
    return any(i in serialized for i in ids) or any(t in serialized for t in texts)

def scrub(value,ids,texts):
    """Drop only the extension entries that point at, or quote, something being purged; everything else an extension holds (titles, method sets, sync mappings) stays."""
    if isinstance(value,list):
        for item in value:scrub(item,ids,texts)
    elif isinstance(value,dict):
        ext=value.get('extensions')
        if isinstance(ext,dict):value['extensions']={k:v for k,v in ext.items() if not mentions(v,ids,texts)}
        for k,v in value.items():
            if k!='extensions':scrub(v,ids,texts)

def strings(value):
    if isinstance(value,str):return {value}
    if isinstance(value,list):return set().union(*(strings(x) for x in value)) if value else set()
    if isinstance(value,dict):return set().union(*(strings(x) for x in value.values())) if value else set()
    return set()

def cascade_view(key,row):
    """A row as the ID cascade sees it. A task holds many objects, so three kinds of pointer must not drag the whole task into a purge: the platform profile a task or brief inherited, the positioning that was in force, and the saves a version drew on (someone else's content, used as guidance only). Purge clears such pointers instead."""
    if key=='flows':
        # A flow keeps its own work when the task it points at, or a candidate group one of its blocks points at, is purged.
        view=copy.deepcopy(row);view['task_id']=None;view['version_ids']=[]
        for r in view['results']:r['blocks']=[b for b in r['blocks'] if b.get('type')!='group']
        return view
    if key=='candidate_groups':
        view=copy.deepcopy(row);view['replaces']=None
        if view.get('merged'):view['merged']['version_id']=None
        return view
    if key=='raw_turns':
        # A turn is not dragged in because another turn of the same interview goes.
        view=dict(row);view['session_id']=None
        return view
    if key in ('platform_profiles','profile_reports'):
        # Which positioning was in force is a pointer, not content: a purged positioning is cleared from it.
        view=dict(row);view.pop('positioning_id',None);view.pop('positioning_ids',None)
        return view
    if key=='interview_sessions':
        # An interview is never purged by cascade: purged turns and a purged report are taken out of it instead.
        view=dict(row);view['turn_refs']=[];view['confirmed_report_id']=None
        return view
    if key!='tasks':return row
    view=copy.deepcopy(row);view.pop('platform_profile_id',None);view['positioning_id']=None;view['selected_refs']=dict(view['selected_refs'],positioning_id=None)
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
            texts|=own_texts(row)
            if row in latest.get('facts',[]): ids.update(row['source_refs'])
            # Purging a whole interview on purpose takes all of its turns.
            if row in latest.get('interview_sessions',[]): ids.update(row['turn_refs'])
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
                # A fact or an evidence excerpt restates its source, so the source goes with it. A report or other summary draws on many answers; purging it leaves them.
                if rid in ids and key in ('facts','evidence'):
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
    return dict(object_ids=sorted(ids),knowledge_paths=sorted(set(paths)),consent_reverted=reverted,flows_removed=flows_removed,candidate_groups_removed=groups_removed,flows_unlinked=unlinked,scope=['所有历史快照的相关对象与依赖','原话/证据/稿件中被清除对象','全部可重建档案、索引、导出、事务暂存和受控备份','迁移legacy全文保留区会被整体清除以避免残留','清除授权确认原话会连带清除对应的授权变更，consent_reverted里的对象回到变更前的授权','流程（flows_removed）会连同它每一站的成果、它的候选组、选候选的确认原话、“留下来比”的标记和指向它的留言一起清除；候选组（candidate_groups_removed）被清除时所在的流程保留；成果或候选里原样引用了被清除的原话、事实的，整条流程或整组候选一起清除','只是关联了被清除任务或候选组的流程（flows_unlinked）保留，关联清空','采访本身保留：被清除的原话只从采访里拿掉，同一场采访的其他原话、由它们整理的事实照旧保留；已完成采访的人物报告或本人核对被清除时，采访改为partial_completed（结束但未核对）','按文字连带只用被清除对象自己至少12字（不计空白）的原文；确认回复和更短的文字只按ID连带','其他对象的extensions只去掉指向或原样引用被清除内容的条目，标题、方法套、同步映射等照旧保留'],uncontrolled=UNCONTROLLED)

def summary(root,preview):
    """How many objects of each kind go, with the first few, so a purge that reaches too far shows at a glance."""
    ids=set(preview['object_ids']);latest=workspace(root)[2];out={}
    for key in LISTS:
        rows=[r for r in latest.get(key,[]) if identifier(r) in ids]
        if not rows:continue
        def gist(r):
            text=next((r[k] for k in ('text','raw_text','excerpt','title','gist','rule') if isinstance(r.get(k),str) and r[k]),'')
            return dict(id=identifier(r),text=text[:30]+('…' if len(text)>30 else ''))
        out[key]=dict(count=len(rows),first=[gist(r) for r in rows[:3]])
    rest=len(ids-{identifier(r) for key in LISTS for r in latest.get(key,[])})
    if rest:out['other']=dict(count=rest,note='只在历史快照或留言箱里的对象')
    return out

def completion_intact(s,session):
    turns=[t for t in s['raw_turns'] if t['id'] in session['turn_refs']]
    report=session['confirmed_report_id']
    return bool(report) and any(r['id']==report for r in s['profile_reports']) and any(t['kind'] in ('user_answer','user_volunteered') for t in turns) and any(t['kind']=='review_confirmation' and t['confirmation']==dict(action='interview_report',target_id=report) for t in turns)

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
        # The summary shows text so the person can see what goes; it is returned only, never written to the pending file.
        if not confirm:return dict(dry_run=True,**preview,summary=summary(root,preview))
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
        # Text that goes, gathered before any snapshot is rewritten (so a resumed purge still sees it), to find copies inside extensions; held in memory only.
        gone_texts=set();gone_questions=set()
        for path in sorted(child(root,'records').glob('rev_*.json')):
            for key in LISTS:
                for row in read_json(path).get(key,[]):
                    if identifier(row) in ids:
                        gone_texts|=own_texts(row)
                        if key=='raw_turns' and row.get('kind')=='assistant_question':gone_questions|=set(row['question_ids'])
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
                # The migration's full-text keep area always goes; every other extension entry stays unless it points at or quotes what is purged.
                s['extensions'].pop('legacy_v01',None)
                scrub(s,ids,gone_texts)
                s['conflicts']=[c for c in s['conflicts'] if not set(c['source_refs'])&ids and c.get('resolution_ref') not in ids]
                # Interviews keep their other turns: the purged ones, a purged report and questions that went are taken out.
                for turn in s['raw_turns']:
                    if turn['kind']=='user_answer':turn['question_ids']=[q for q in turn['question_ids'] if q not in gone_questions]
                for session in s.get('interview_sessions',[]):
                    session['turn_refs']=[t for t in session['turn_refs'] if t not in ids]
                    if session['confirmed_report_id'] in ids:session['confirmed_report_id']=None
                    if session['state']=='completed' and not completion_intact(s,session):
                        # Its checked report or the person's check went: the interview counts as ended without a check, as when the person declines one.
                        session['state']='partial_completed'
                if s['active_positioning_id'] in ids:s['active_positioning_id']=None
                for row in s.get('platform_profiles',[]):
                    if row['positioning_id'] in ids:row['positioning_id']=None
                for row in s.get('profile_reports',[]):row['positioning_ids']=[x for x in row['positioning_ids'] if x not in ids]
                for task in s['tasks']:
                    task['requires_revalidation']=True
                    if task['positioning_id'] in ids:task['positioning_id']=None
                    if task['selected_refs']['positioning_id'] in ids:task['selected_refs']['positioning_id']=None
                    for holder in [task,*task['briefs']]:
                        if holder.get('platform_profile_id') in ids:holder['platform_profile_id']=None
                    for v in task['versions']:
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

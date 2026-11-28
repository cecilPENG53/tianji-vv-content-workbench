"""Single business transaction boundary, CAS, immutable history and readback."""
from __future__ import annotations
import copy
import os
import re
from pathlib import Path
from common import *
from schemas import validate, DIMENSIONS, confirmation, CURRENT_VERSION, LISTS, canonical_platform, platform_name, open_groups

FOLDERS = ('records','raw','evidence','artifacts','profile','outputs','knowledge-local','indexes','receipts','.transactions','backups','inbox','marks')
# Snapshots of these formats carry a parent hash; 0.1 snapshots do not.
CHAINED = ('0.2',CURRENT_VERSION)

def blank(learner_id=None, synthetic=False):
    # Every registered collection starts empty, so a collection added to LISTS needs no change here.
    return dict({k:[] for k in LISTS},schema_version=CURRENT_VERSION, learner_id=learner_id or uid('learner'),revision=0,parent_hash=None,synthetic=synthetic,updated_at=now(),profile_revision=0,active_positioning_id=None,profile_sections={k:None for k in DIMENSIONS},interview=dict(mode='not_started',asked_count=0,confirmation_reserved=True),conflicts=[],settings=dict(timezone='Australia/Sydney',context_budget=8000,weight_preset='general',speaking_rate=4.0,pause_seconds=8.0),capabilities={},extensions={})

def read_records(folder):
    folder=no_links(folder)
    files=sorted(folder.glob('rev_*.json'))
    require(bool(files),'没有快照；请初始化或修复',5)
    previous=None
    for expected,path in enumerate(files):
        require(re.fullmatch(r'rev_\d{6}\.json',path.name) is not None,'快照文件名不合法',5)
        value=read_json(path)
        require(type(value.get('revision')) is int and value['revision']==int(path.stem[4:]),'快照编号与文件名不一致',5)
        require(value['revision']==expected,'快照链有缺失',5)
        if value.get('schema_version') in CHAINED:
            require(value.get('parent_hash')==(digest(previous) if previous else None),'快照父版本哈希不一致',5)
        if previous:
            require((value.get('learner_id'),value.get('synthetic'))==(previous.get('learner_id'),previous.get('synthetic')),'快照身份不一致',5)
        previous=value
    return previous

# A rebuildable note of what the last full check proved: the newest snapshot's hash and the size and modification time of every snapshot and referenced file. Later reads trust what is unchanged since then and check only the rest; doctor always checks everything. It guards against accidents and half-written files, not against someone with write access to this folder (see core-policy).
MARK='indexes/verified-head.json'
MARK_FORMAT=1
SCANNED=('records','raw','evidence','receipts','artifacts')

def scan(root):
    """relative path -> (size, mtime_ns) of the plain files in the folders snapshots point into. Links and reparse points are left out, so a file that became one is no longer "unchanged" and gets the full check (which rejects it)."""
    out={}
    for folder in SCANNED:
        try:entries=os.scandir(root/folder)
        except FileNotFoundError:continue
        with entries:
            for e in entries:
                if not e.is_file(follow_symlinks=False):continue
                st=e.stat(follow_symlinks=False)
                if getattr(st,'st_file_attributes',0) & 1024:continue
                out[folder+'/'+e.name]=(st.st_size,st.st_mtime_ns)
    return out

def referenced(state):
    """Every file a snapshot points at, keyed to the row that points at it."""
    refs={}
    for t in state['raw_turns']:refs['raw/'+t['id']+'.json']=('raw',t['id'])
    for e in state['evidence']:refs[e['snapshot_ref']]=refs[e['receipt_ref']]=('evidence',e['evidence_id'])
    for task in state['tasks']:
        for v in task['versions']:refs[v['text_ref']]=('version',v['id'])
    return refs

def rows(state):
    return {**{('raw',t['id']):t for t in state['raw_turns']},**{('evidence',e['evidence_id']):e for e in state['evidence']},**{('version',v['id']):v for task in state['tasks'] for v in task['versions']}}

def read_mark(root,config):
    try:mark=read_json(child(root,MARK))
    except WorkbenchError:return None
    ok=isinstance(mark,dict) and mark.get('format')==MARK_FORMAT and mark.get('learner_id')==config['learner_id'] and isinstance(mark.get('records'),dict) and isinstance(mark.get('files'),dict) and type(mark.get('revision')) is int
    return mark if ok else None

def remember(root,state,stamps):
    """Best effort: a read never fails because the note could not be written."""
    files=referenced(state)
    mark=dict(format=MARK_FORMAT,learner_id=state['learner_id'],revision=state['revision'],head=digest(state),
              records={k[8:]:list(v) for k,v in stamps.items() if k.startswith('records/rev_')},
              files={k:list(stamps[k]) for k in files if k in stamps},checked_at=now())
    try:write_json(child(root,MARK),mark)
    except (OSError,WorkbenchError):pass

def trusted_head(root,mark,stamps):
    """The newest snapshot the note vouches for, if no snapshot up to it changed since; else None (full check)."""
    names=sorted(k[8:] for k in stamps if k.startswith('records/rev_'))
    vouched=sorted(mark['records'])
    if not vouched or len(vouched)!=mark['revision']+1 or names[:len(vouched)]!=vouched:return None
    if any(tuple(mark['records'][n])!=stamps['records/'+n] for n in vouched):return None
    head=read_json(child(root,'records/'+vouched[-1]))
    if digest(head)!=mark['head'] or head.get('revision')!=mark['revision']:return None
    return head,names[len(vouched):]

def extend_chain(root,previous,names):
    """Snapshots written after the vouched one: the same checks read_records makes, from there on."""
    for name in names:
        require(re.fullmatch(r'rev_\d{6}\.json',name) is not None,'快照文件名不合法',5)
        value=read_json(child(root,'records/'+name))
        require(type(value.get('revision')) is int and value['revision']==int(name[4:10]),'快照编号与文件名不一致',5)
        require(value['revision']==previous['revision']+1,'快照链有缺失',5)
        if value.get('schema_version') in CHAINED:
            require(value.get('parent_hash')==digest(previous),'快照父版本哈希不一致',5)
        require((value.get('learner_id'),value.get('synthetic'))==(previous.get('learner_id'),previous.get('synthetic')),'快照身份不一致',5)
        previous=value
    return previous

# Set to a dict only while a read-only batch runs: each workspace is then loaded once and handed out as copies.
_MEMO=None

def workspace(path,full=False):
    """Load and check the newest snapshot (see load). Inside a read-only batch the same workspace is loaded once."""
    if _MEMO is None or full:return load(path,full)
    key=str(workspace_root(path))
    if key not in _MEMO:_MEMO[key]=load(path)
    return copy.deepcopy(_MEMO[key])

def load(path,full=False):
    """Load and check the newest snapshot. full=True re-reads the whole chain and every referenced file (doctor does); otherwise what the verification note vouches for and is unchanged on disk is trusted."""
    root=workspace_root(path)
    require(not child(root,'.privacy-pending.json').exists(),'隐私清除未完成；运行 privacy resume，暂不读取资料',5)
    config=read_json(child(root,'.vv-workbench.json'))
    require(config.get('kind')==NAME,'不是VV工作区',5)
    stamps=scan(root)
    mark=None if full else read_mark(root,config)
    trusted=trusted_head(root,mark,stamps) if mark else None
    if trusted:
        head,newer=trusted
        state=extend_chain(root,head,newer)
    else:
        head=None
        state=read_records(child(root,'records'))
    require(state['learner_id']==config['learner_id'],'工作区标记与身份不符',5)
    require(state.get('schema_version')==CURRENT_VERSION,f"工作区数据格式是{state.get('schema_version')}，本版本需要{CURRENT_VERSION}：旧档需要先 migrate --dry-run 查看将发生什么，再显式 migrate --apply",6)
    lacking=[k for k in LISTS if k not in state]
    require(not lacking,'工作区缺少本版本新增的集合（'+'、'.join(lacking)+'）：先 migrate --dry-run 查看将发生什么，再显式 migrate --apply',6)
    validate(state)
    if head is None:
        validate_files(root,state)
    else:
        # A file is skipped only when it is unchanged on disk and the row pointing at it is the same row the note's snapshot held.
        vouched=rows(head);refs=referenced(state);current=rows(state)
        def unchanged(rel):
            key=refs.get(rel)
            return key is not None and rel in mark['files'] and stamps.get(rel)==tuple(mark['files'][rel]) and vouched.get(key)==current.get(key)
        validate_files(root,state,unchanged)
    if head is None or mark['revision']!=state['revision']:remember(root,state,stamps)
    return root,config,state

def effective_status(state, collection, row):
    status=row.get('status','active')
    for event in state['change_log']:
        if event['entity_id']==row.get('id') and event['action'] in ('disable','supersede'):
            status='disabled' if event['action']=='disable' else 'superseded'
    predecessor='previous_id' if collection=='facts' else 'replaces'
    if any(x.get(predecessor)==row['id'] for x in state.get(collection,[])): status='superseded'
    return status

def active(state, collection, row):
    return effective_status(state,collection,row) not in ('disabled','superseded','retracted','disputed')

DIMS = ('use_for_personalization','use_in_public_content')

def effective_scope(state, turn):
    """Consent on a raw turn as it stands now: the scope recorded with the words, then every later consent change in order. The turn itself is never rewritten."""
    scope=dict(turn['consent_scope'])
    for e in state.get('consent_events',[]):
        if turn['id'] in e['targets']:
            for k in DIMS:
                if e['change'][k] is not None: scope[k]=e['change'][k]
    return scope

def effective_permissions(state, row):
    """Permissions of a fact, preference or knowledge source as they stand now.
    A change that names the row is the person's latest word on it. Otherwise the row keeps what it was recorded with, limited by the current consent of the raw turn it took its authority from, so withdrawing consent on those words also withdraws it from what was derived; a later withdrawal on the words also cancels an earlier direct grant."""
    perm=dict(row['permissions']);events=state.get('consent_events',[])
    if not events: return perm
    source=next((t for t in state['raw_turns'] if t['id']==perm['consent_event_id']),None)
    for k in DIMS:
        granted=source['consent_scope'][k] if source else True;direct=None
        for e in events:
            value=e['change'][k]
            if value is None: continue
            if source and source['id'] in e['targets']:
                granted=value
                if not value: direct=None
            if row.get('id') in e['targets']: direct=value
        perm[k]=direct if direct is not None else (perm[k] and granted)
    return perm

def effective_uses(state, evidence):
    """Uses an evidence receipt still carries: what was granted when it was read, minus what its source has withdrawn since. Widened consent needs a new read."""
    uses=list(evidence['permitted_uses'])
    if not state.get('consent_events'): return uses
    turn=next((t for t in state['raw_turns'] if t['id']==evidence['source_id']),None)
    ref=None if turn else next((r for r in state['references'] if r['id']==evidence['source_id']),None)
    scope=effective_scope(state,turn) if turn else effective_permissions(state,ref) if ref else None
    if scope:
        for k,use in (('use_for_personalization','personalization'),('use_in_public_content','public_content')):
            if not scope[k] and use in uses: uses.remove(use)
    return uses

# R-039: what may not reach public text, and one way of finding it there, shared by the gates and every context view.
PRIVATE_MIN_SPAN=6
PRIVATE_SPAN=24

def plain(text):
    """Letters, digits and CJK only: spaces and punctuation are dropped, so changing a comma does not hide a quote."""
    return re.sub(r'[\W_]+','',text)

def private_texts(state):
    """Facts and the person's own statements not cleared for public use, of at least PRIVATE_MIN_SPAN letters. Shorter ones (a city, a number, a reply like '可以')
    would match half of any text; they are guarded where they are cited (claims and briefs that name them) instead."""
    long_enough=lambda x:len(plain(x))>=PRIVATE_MIN_SPAN
    facts=[f['text'] for f in state['facts'] if not effective_permissions(state,f)['use_in_public_content'] and long_enough(f['text'])]
    turns=[t['raw_text'] for t in state['raw_turns'] if t['kind'] in ('user_answer','user_volunteered') and not effective_scope(state,t)['use_in_public_content'] and long_enough(t['raw_text'])]
    return facts+turns

def private_facts(state):
    """The facts part of private_texts: what context views hold back from derived positionings, tasks, platform profiles and flows."""
    return [f['text'] for f in state['facts'] if not effective_permissions(state,f)['use_in_public_content'] and len(plain(f['text']))>=PRIVATE_MIN_SPAN]

def short_private_facts(state):
    """IDs of facts not cleared for public use that are too short to look for in text."""
    return {f['id'] for f in state['facts'] if not effective_permissions(state,f)['use_in_public_content'] and 0<len(plain(f['text']))<PRIVATE_MIN_SPAN}

def private_hits(text,private):
    """Which of the private texts this text repeats: whole (ignoring spaces and punctuation), or for one of PRIVATE_SPAN letters or more,
    any PRIVATE_SPAN in a row, so a quote that was trimmed or re-punctuated is still caught."""
    body=plain(text);grams=None;hits=[]
    for p in private:
        q=plain(p)
        if not q:continue
        if q in body:hits.append(p);continue
        if len(q)>=PRIVATE_SPAN:
            if grams is None:grams={body[i:i+PRIVATE_SPAN] for i in range(len(body)-PRIVATE_SPAN+1)}
            if any(q[i:i+PRIVATE_SPAN] in grams for i in range(len(q)-PRIVATE_SPAN+1)):hits.append(p)
    return hits

def scope_values(value):
    """Alternatives in a preference's platform or purpose: '口播稿/Vlog' -> ['口播稿','Vlog']. Separators are / 、 , ; | in half or full width."""
    parts=re.split(r'[/／、,，;；|｜]',value) if isinstance(value,str) else [str(x) for x in (value or [])]
    return list(dict.fromkeys(p.strip() for p in parts if p.strip()))

def scope_matches(stored, requested, platform=False):
    """A preference (or save, learning, knowledge source) applies when its platform or purpose is '*' or shares one alternative with the request, ignoring case.
    platform=True compares platform names in their canonical spelling, so xhs, 小红书 and xiaohongshu are one platform. This is the only place platforms and purposes are matched."""
    norm=(lambda v:platform_name(v).casefold()) if platform else str.casefold
    have={norm(p) for p in scope_values(stored)}
    return '*' in have or bool(have & {norm(p) for p in scope_values(requested)})

def platform_profile(state, platform):
    """The current (latest confirmed) profile of a registered platform, or None. Earlier versions stay in platform_profiles."""
    name=canonical_platform(platform)
    rows=[p for p in state.get('platform_profiles',[]) if p['platform']==name] if name else []
    return rows[-1] if rows else None

def profile_signature(state):
    return digest(dict(facts=[{**f,'permissions':effective_permissions(state,f)} for f in state['facts'] if f['status']=='confirmed' and active(state,'facts',f)],preferences=[p for p in state['preferences'] if p['status']=='active' and active(state,'preferences',p)],positioning=state['active_positioning_id']))

def derive(state, previous=None):
    from interview_service import question_count
    initials=[s for s in state['interview_sessions'] if s['session_type']=='initial']
    state['interview']=dict(mode=initials[0]['state'] if initials else 'not_started',asked_count=question_count(state,initials[0]) if initials else 0,confirmation_reserved=True)
    state['profile_sections']={k:'\n'.join(f['text'] for f in state['facts'] if f['section']==k and active(state,'facts',f)) or None for k in DIMENSIONS}
    if previous:
        changed=profile_signature(state)!=profile_signature(previous)
        state['profile_revision']=previous['profile_revision']+int(changed)
        if changed:
            for t in state['tasks']:
                if t['source_profile_revision'] < state['profile_revision']: t['requires_revalidation']=True
    return state

def preserve(old,new):
    require((new['learner_id'],new['synthetic'])==(old['learner_id'],old['synthetic']),'拒绝跨学员或切换synthetic',4)
    for key in ('raw_turns','facts','preferences','references','evidence','positionings','profile_reports','change_log','consent_events','platform_profiles','saves','conflicts'):
        require(new[key][:len(old[key])]==old[key],key+' 历史深度不可变；更正请追加新ID')
    require(new['extensions']==old['extensions'],'顶层历史扩展只允许迁移写入')
    require(len(new['interview_sessions'])>=len(old['interview_sessions']),'不能删除采访会话')
    transitions={'not_started':{'interviewing','partial_completed'},'interviewing':{'paused','review_pending','partial_completed'},'paused':{'interviewing','partial_completed'},'review_pending':{'interviewing','completed','partial_completed'},'completed':set(),'partial_completed':set()}
    for o in old['interview_sessions']:
        n=find(new['interview_sessions'],o['id'])
        require(n['session_type']==o['session_type'] and n['extensions']==o['extensions'],'采访身份不可改变')
        require(n['turn_refs'][:len(o['turn_refs'])]==o['turn_refs'],'采访原始日志不能删除')
        require(n['state']==o['state'] or n['state'] in transitions[o['state']],'采访状态转换非法')
        if o['state'] in ('completed','partial_completed'): require(n==o,'已结束采访请建立补充会话')
    for o in old['tasks']:
        n=find(new['tasks'],o['id'])
        for key in ('content_id','task_type','mode','platform','purpose','extensions'):
            require(n[key]==o[key],'任务身份与范围不可改变')
        for key in ('versions','topics','hooks','briefs'):
            require(n[key][:len(o[key])]==o[key],key+' 全字段不可改写；请追加版本')
        additions=new['change_log'][len(old['change_log']):]
        task_events=[e for e in additions if e['entity_id']==o['id'] and e['entity_type']=='task']
        for field in ('selected_refs','brief_ref','selected_version','published_version','state','quality_state'):
            if n[field]!=o[field]:
                require(task_events,'任务选择或状态更改缺少追加事件')
        transitions={
            'collecting':{'options_ready','selection_pending','drafting','review_pending','blocked','archived'},
            'options_ready':{'selection_pending','drafting','blocked','archived'},
            'selection_pending':{'options_ready','drafting','review_pending','blocked','archived'},
            'drafting':{'selection_pending','review_pending','blocked','archived'},
            'review_pending':{'drafting','selection_pending','approved','blocked','archived'},
            'approved':{'exported','review_pending','drafting','selection_pending','blocked','archived'},
            'exported':{'approved','review_pending','drafting','selection_pending','blocked','archived'},
            'blocked':{'collecting','drafting','review_pending','selection_pending','archived'},'archived':set()}
        require(n['state']==o['state'] or n['state'] in transitions[o['state']],'任务状态转换非法')
        if n['source_profile_revision']!=o['source_profile_revision'] or (o['requires_revalidation'] and not n['requires_revalidation']):
            require(any(e['action']=='approve' and e['details'].get('profile_revision')==new['profile_revision'] for e in task_events),'重新验证需对应当前档案的审阅事件',6)
        if n['state']=='approved' and o['state']!='approved':
            require(any(e['action']=='approve' and e['related_id']==n['selected_version'] for e in task_events),'approved需对应稿件审阅事件',6)
    for o in old['flows']:
        n=find(new['flows'],o['id'])
        for key in ('module','title','rhythm','rhythm_ref','stations','created_at','extensions'):
            require(n[key]==o[key],'流程的身份、节奏和站点不可改变；要换就结束这条再开一条')
        require(n['results'][:len(o['results'])]==o['results'],'流程每一站的成果只能追加新版本，不改写历史')
        require(n['version_ids'][:len(o['version_ids'])]==o['version_ids'] and o['task_id'] in (None,n['task_id']),'流程已关联的任务和稿件版本不能改掉')
        require(o['state']=='active' or n==o,'已结束的流程不能再改；要接着做请新开一条')
        # One step at a time: a station with candidates the person has not chosen from cannot be left or closed as done.
        if o['rhythm']=='step' and o['state']=='active' and (n['current']!=o['current'] or n['state']=='done'):
            require(not open_groups(new,o['id'],o['current']),'这一站还有本人没选的候选组：一步步做（step）的流程要等本人选了才能往下走或结束',6)
    for o in old['candidate_groups']:
        n=find(new['candidate_groups'],o['id']);fixed=lambda g:{k:v for k,v in g.items() if k not in ('history','merged')}
        require(fixed(n)==fixed(o),'候选组存下以后内容不能改；要换就另存一组并写明替代哪一组')
        require(n['history'][:len(o['history'])]==o['history'],'候选的选择记录只能追加，不能改写')
        require(o['merged'] is None or n['merged']==o['merged'],'已合稿的候选组不能再改')
    if old['active_positioning_id']!=new['active_positioning_id']:
        events=[e for e in new['change_log'][len(old['change_log']):] if e['entity_type']=='positioning' and e['action']=='confirm' and e['entity_id']==new['active_positioning_id']]
        require(events,'生效定位必须有本人确认',6)
        confirmation(new,events[-1]['confirmation_ref'],'positioning',new['active_positioning_id'])

def validate_new_evidence(root,old,state):
    from retrieval_service import read_method,methods
    historic={e['evidence_id'] for e in old['evidence']}
    method_ids={m['id'] for m in methods()}
    for e in state['evidence']:
        if e['evidence_id'] in historic:continue
        require(e['access_mode']!='legacy','legacy证据仅允许迁移产生')
        if e['access_mode']!='local':continue
        raw=next((r for r in state['raw_turns'] if r['id']==e['source_id']),None)
        ref=next((r for r in state['references'] if r['id']==e['source_id']),None)
        if e['source_id'] in method_ids:
            m=read_method(e['source_id']);require(e['source_type']=='method' and e['source_version']==m['version'] and e['content_hash']==digest(m['body']),'本地方法回执与实际正文不符',5)
            # R-040: an original package's example is guidance only; a receipt may not claim public use of it.
            require(m.get('source_type')!='example' or 'public_content' not in e['permitted_uses'],'原包示例只能当写法参考，证据不得带公开授权',4)
        elif raw:
            require(e['source_type']=='personal' and raw['kind']!='assistant_question' and e['content_hash']==digest(raw['raw_text']),'本人读取回执与原话不符',5)
            require('public_content' not in e['permitted_uses'] or effective_scope(state,raw)['use_in_public_content'],'证据不得扩大公开授权',4)
        elif ref and ref['path']:
            require(active(state,'references',ref) and ref['enabled'],'知识源已停用',4)
            body=child(root,ref['path']).read_text(encoding='utf-8-sig')
            require(e['source_type']=='reference_content' and e['content_hash']==digest(body)==ref['source_version'],'知识回执与登记正文不符',5)
            require('public_content' not in e['permitted_uses'] or effective_permissions(state,ref)['use_in_public_content'],'证据不得扩大公开授权',4)
        else:require(False,'verified_local必须解析到实际本地原文，链接不算正文',4)

def validate_files(root,state,unchanged=None):
    """Check that every file a snapshot points at exists and matches it. unchanged(relative path) may vouch for a file already checked."""
    skip=unchanged or (lambda rel:False)
    for turn in state['raw_turns']:
        if skip('raw/'+turn['id']+'.json'):continue
        path=child(root,'raw/'+turn['id']+'.json')
        require(path.exists(),f"原话文件 raw/{turn['id']}.json 不存在：快照引用了这条原话，但文件没有写入。原话请先用 interview append-turn 追加（它同时写文件和快照）；记长期偏好用 preference add，改授权用 consent update，这两条命令会自己写确认原话。不要直接 commit 带新原话的整份快照；如果是原有文件丢失，请从备份恢复",5)
        require(read_json(path)==turn,f"原话文件 raw/{turn['id']}.json 与快照不一致",5)
    for e in state['evidence']:
        if skip(e['snapshot_ref']) and skip(e['receipt_ref']):continue
        for name in (e['snapshot_ref'],e['receipt_ref']):
            require(child(root,name).exists(),f"证据文件 {name} 不存在：新证据请用 knowledge read 或 knowledge ingest 登记，不要直接 commit；如果是原有文件丢失，请从备份恢复",5)
        body=child(root,e['snapshot_ref']).read_bytes()
        require(digest(body)==e['content_hash'],'证据快照哈希不一致',5)
        require(e['excerpt'] in body.decode('utf-8'),'摘录不在读取快照内',5)
        receipt=read_json(child(root,e['receipt_ref']))
        require(receipt=={k:e[k] for k in ('evidence_id','source_id','content_hash','accessed_at','access_mode','verification_state')},'来源读取回执不一致',5)
    for task in state['tasks']:
        for v in task['versions']:
            if skip(v['text_ref']):continue
            require(child(root,v['text_ref']).exists(),f"作品正文文件 {v['text_ref']} 不存在：新稿件版本请用 workflow add-version 保存，不要直接 commit；如果是原有文件丢失，请从备份恢复",5)
            require(child(root,v['text_ref']).read_text(encoding='utf-8')==v['text'],'作品正文文件与快照不一致',5)

def commit(path,incoming,expected_revision,_token=None,_old=None):
    """_old: the state the caller loaded under this same lock (mutate passes it), so it is not read again."""
    root=workspace_root(path)
    with transaction_lock(root,_token):
        old=_old if _old is not None and _token is not None else workspace(root)[2]
        require(type(expected_revision) is int and old['revision']==expected_revision,'资料已更新；重新读取后合并',3)
        state=copy.deepcopy(incoming)
        validate(state)
        preserve(old,state)
        projected=derive(copy.deepcopy(state),old)
        require(state['interview']==projected['interview'],'采访计数必须由原始事件计算')
        state=projected
        state['revision']=old['revision']+1
        require(state['revision']<=999999,'快照编号耗尽；需要归档工具',5)
        state['parent_hash']=digest(old)
        state['updated_at']=now()
        reject_secrets(state)
        validate(state)
        # Rows already in the previous snapshot were checked when it was loaded and cannot change (preserve); only new ones are checked here.
        before=rows(old);after=rows(state);refs=referenced(state)
        validate_files(root,state,lambda rel:refs.get(rel) in before and before[refs[rel]]==after.get(refs[rel]))
        validate_new_evidence(root,old,state)
        from quality_service import validate_version
        old_versions={v['id'] for t in old['tasks'] for v in t['versions']}
        for t in state['tasks']:
            for v in t['versions']:
                if v['id'] not in old_versions and v['validation_receipt'] is not None:
                    outcome=validate_version(state,t,v);receipt=v['validation_receipt']
                    require(receipt['text_hash']==digest(v['text']) and receipt['blockers']==outcome['blockers'] and receipt['status']==outcome['status'],'质量回执必须对应本次实际检查',5)
        for e in state['change_log'][len(old['change_log']):]:
            if e['action']=='approve':
                t=find(state['tasks'],e['entity_id']);v=find(t['versions'],e['related_id'])
                require(not validate_version(state,t,v)['blockers'],'审阅不能绕过确定性质量门禁',6)
        destination=child(root,f"records/rev_{state['revision']:06d}.json")
        require(not destination.exists(),'目标快照已存在',5)
        write_json(destination,state)
        saved=read_json(destination)
        require(saved==state,'提交后读回不一致',5)
        remember(root,saved,scan(root))
        receipt=dict(workspace_id=state['learner_id'],previous_revision=old['revision'],committed_revision=state['revision'],state_hash=digest(saved),readback_ok=True,created_at=now())
        try: write_json(child(root,f"receipts/write-{state['revision']:06d}.json"),receipt,True)
        except OSError: receipt['warning']='已提交并读回；独立回执文件写入失败，请先status再继续'
    return receipt

# Codex reads AGENTS.md, Claude Code reads CLAUDE.md. A file the person already has is never overwritten.
INSTRUCTIONS = (('AGENTS.md','assets/workspace-AGENTS.md'),('CLAUDE.md','assets/workspace-CLAUDE.md'))

def write_instructions(root):
    written=[]
    for name,template in INSTRUCTIONS:
        if not child(root,name).exists(): write_bytes(child(root,name),(SKILL/template).read_bytes(),True);written.append(name)
    return written

def initialize(path,learner_id=None,synthetic=False,imported=None):
    root=workspace_root(path)
    if child(root,'.vv-workbench.json').exists():
        require(imported is None,'导入只能到空工作区')
        _,_,s=workspace(root)
        require(learner_id is None or learner_id==s['learner_id'],'工作区属于其他学员',4)
        return dict(initialized=False,existing_preserved=True,learner_id=s['learner_id'],revision=s['revision'],instructions_written=write_instructions(root))
    root.mkdir(parents=True,exist_ok=True)
    with locked(root):
        journal=child(root,'.transactions/init.json')
        records=child(root,'records')
        if journal.exists():
            staged=read_json(journal)
            state=staged['state']; config=staged['config']
            require(learner_id is None or learner_id==state['learner_id'],'恢复身份不一致',4)
            if records.exists() and any(records.glob('rev_*.json')):
                require(read_records(records)==state,'初始化残留与日志不一致',5)
        else:
            require(not records.exists() or not any(records.iterdir()),'已有记录但缺标记；运行repair，不覆盖旧档',5)
            state=copy.deepcopy(imported) if imported is not None else blank(learner_id,synthetic)
            validate(state)
            require(state['revision']==0 and state['parent_hash'] is None,'导入快照必须是新链起点')
            if imported is not None:
                validate_files(root,state)
                validate_new_evidence(root,blank(state['learner_id'],state['synthetic']),state)
            config=dict(kind=NAME,format_version=CURRENT_VERSION,learner_id=state['learner_id'],workspace_id=uid('WS'))
            for folder in FOLDERS: child(root,folder).mkdir(exist_ok=True)
            write_json(journal,dict(state=state,config=config),True)
        write_json(child(root,'records/rev_000000.json'),state,True)
        write_json(child(root,'.vv-workbench.json'),config,True)
        journal.unlink()
    written=write_instructions(root)
    _,_,saved=workspace(root)
    return dict(initialized=True,learner_id=saved['learner_id'],revision=0,saved_and_reread=True,instructions_written=written)

def event(state,entity_type,entity_id,action,related_id=None,confirmation_ref=None,details=None):
    e=dict(event_id=uid('EV'),entity_type=entity_type,entity_id=entity_id,action=action,related_id=related_id,confirmation_ref=confirmation_ref,created_at=now(),details=details or {})
    state['change_log'].append(e)
    return e

def mutate(path,expected,fn):
    root=workspace_root(path)
    with locked(root) as transaction:
        _,_,state=workspace(root)
        require(state['revision']==expected,'资料已更新',3)
        old=copy.deepcopy(state)
        result=fn(root,state)
        derive(state)
        receipt=commit(root,state,expected,_token=transaction['token'],_old=old)
    return dict(result=result,persistence_receipt=receipt)

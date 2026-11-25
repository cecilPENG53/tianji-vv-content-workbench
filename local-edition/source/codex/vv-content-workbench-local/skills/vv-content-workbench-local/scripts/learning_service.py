"""Learning library: breakdowns of tutorials and works that the user confirmed to keep."""
from __future__ import annotations
from common import *
from state_service import workspace,mutate,active,scope_matches
from schemas import confirmation
from retrieval_service import materialize,tokens,local_sources,source_uses

TAG='VV-LEARNING'
KINDS=dict(tutorial='教程',work='作品')
WORK_BOUNDARY='只迁移结构和手法；不移植原作者的故事、客户、资历和数据，不写成本人经历。'
GUIDANCE_ONLY='只作写作指导：不列入稿件evidence_refs，不逐字进入公开稿。'

def is_learning(row):return TAG in row['topic_tags']
def kind_of(row):return next((t.split(':',1)[1] for t in row['topic_tags'] if t.startswith('learning:')),None)

def render(d,kind):
    lines=['# '+d['title'],'','- 类型：'+KINDS[kind],'- 平台：'+(d.get('platform') or '*'),'- 出处：'+(d.get('origin') or '未提供链接'),'- 作者或账号：'+(d.get('author_or_owner') or '未注明'),
           '- 来源：'+('用户提供的文字稿' if d['access_mode']=='user_supplied' else '宿主直接读取，实际范围：'+d['viewed_scope'])]
    if d.get('task_types'):lines.append('- 适用任务：'+'、'.join(d['task_types']))
    lines+=['','## 概要',d['summary'].strip()]
    for title,items in (('可借鉴机制',d['mechanisms']),('步骤',d.get('steps',[])),('适用场景',d.get('applies_to',[])),('不适用场景',d.get('not_applies_to',[]))):
        if items:lines+=['','## '+title,*('- '+x.strip() for x in items)]
    if kind=='work':lines+=['','## 使用边界',WORK_BOUNDARY]
    return '\n'.join(lines)+'\n'

def from_save(state,data):
    """Promotion from the save box: the save's original text, origin, platform and how it was read carry over unless the input says otherwise. The breakdown and the person's save_learning confirmation are still required."""
    sid=data['from_save'];row=next((x for x in state['saves'] if x['id']==sid),None)
    require(row is not None,f'要升格的收藏 {sid} 不存在；用 saves list 查看收藏的ID')
    require(active(state,'saves',row),f'收藏 {sid} 已停用，不能升格',4)
    body=next(e['excerpt'] for e in state['evidence'] if e['evidence_id']==row['evidence_id'])
    merged=dict(source_text=body,access_mode=row['access_mode'],viewed_scope=row['viewed_scope'],origin=row['origin'],author_or_owner=row['author_or_owner'],platform=row['platform'])
    merged.update({k:v for k,v in data.items() if v is not None})
    merged['topic_tags']=[t for t in merged.get('topic_tags',[]) if t!=sid]+[sid]
    return merged

def save(path,expected,data):
    if data.get('from_save'):data=from_save(workspace(path)[2],data)
    lid=data['id'];kind=data['kind']
    require(lid.startswith('LRN-'),'学习条目ID须以LRN-开头')
    require(kind in KINDS,'kind只能是tutorial或work')
    require(data['access_mode'] in ('user_supplied','host_reported'),'来源只能是用户提供或宿主实际读取',4)
    if data['access_mode']=='host_reported':require(str(data.get('viewed_scope') or '').strip(),'宿主直接读取视频须写明实际看到的范围，不能假装看完',4)
    require(data['source_text'].strip(),'需要实际读到的文字稿或正文；只有链接不能收藏',4)
    require(data['summary'].strip() and data['mechanisms'] and all(x.strip() for x in data['mechanisms']),'学习笔记至少需要概要和一条可借鉴机制')
    registered={r['task_type'] for r in read_json(SKILL/'assets/workflow-registry.json')['modules']}
    require(set(data.get('task_types',[]))<=registered,'适用任务未注册')
    def op(root,s):
        require(all(r['id']!=lid for r in s['references']),'学习条目ID已存在')
        if data.get('from_save'):
            origin_save=next((x for x in s['saves'] if x['id']==data['from_save']),None)
            require(origin_save is not None and active(s,'saves',origin_save),'要升格的收藏不存在或已停用',4)
        turn=confirmation(s,data['confirmation_ref'],'save_learning',lid)
        perm={**turn['consent_scope'],'consent_event_id':turn['id']}
        require(perm['store_allowed'],'未获准存储，不能收藏',4)
        body=render(data,kind);reject_secrets(body)
        relative='knowledge-local/learnings/'+lid+'.md'
        # The ID is not in state, so any file here is an orphan of a failed earlier attempt.
        write_bytes(child(root,relative),body.encode('utf-8'))
        uses=source_uses(dict(permissions=perm))
        source=materialize(root,s,lid,data['source_text'],'reference_content',data.get('locator') or '全文','收藏学习的原始文字稿',data['access_mode'],uses,digest(data['source_text']),data.get('origin'),data.get('published_at'))
        tags=[TAG,'learning:'+kind]+['task:'+t for t in data.get('task_types',[])]+[t for t in data.get('topic_tags',[]) if t.strip()]
        s['references'].append(dict(id=lid,title=data['title'],path=relative,origin=data.get('origin'),author_or_owner=data.get('author_or_owner') or '未注明',
                                    permission_basis='本人收藏确认 '+turn['id'],platform=data.get('platform') or '*',topic_tags=tags,source_version=digest(body),
                                    created_at=now(),enabled=True,permissions=perm,extensions={}))
        return dict(learning_id=lid,kind=kind,note_path=relative,source_evidence_id=source['evidence_id'],permitted_uses=uses,from_save=data.get('from_save'))
    return mutate(path,expected,op)

def listing(path):
    _,_,s=workspace(path)
    rows=[dict(id=r['id'],title=r['title'],kind=kind_of(r),platform=r['platform'],tags=[t for t in r['topic_tags'] if t!=TAG and not t.startswith('learning:') and not t.startswith('SAVE-')],from_save=next((t for t in r['topic_tags'] if t.startswith('SAVE-')),None),
               active=r['enabled'] and active(s,'references',r),permitted_uses=source_uses(r,s),origin=r['origin'],created_at=r['created_at']) for r in s['references'] if is_learning(r)]
    return dict(learnings=rows,count=len(rows),active_count=sum(r['active'] for r in rows))

def relevant(root,state,task_type,platform,query,budget,limit=3):
    """Pick the few confirmed learnings that match this task; returns rows and characters used."""
    terms=tokens(query);ranked=[]
    for r,body in local_sources(root,state,public=False):
        if not is_learning(r) or (platform and not scope_matches(r['platform'],platform,True)):continue
        matched=terms & tokens(r['title']+' '+body);task_match='task:'+task_type in r['topic_tags']
        if matched or task_match:ranked.append((len(matched)+3*task_match,r,body,matched,task_match))
    ranked.sort(key=lambda x:x[1]['created_at'],reverse=True);ranked.sort(key=lambda x:-x[0])
    rows=[];used=0
    for _,r,body,matched,task_match in ranked[:limit]:
        public='public_content' in source_uses(r,state)
        row=dict(source_id=r['id'],title=r['title'],kind=kind_of(r),usage='citable_after_read' if public else 'guidance_only',permitted_uses=source_uses(r,state),
                 locator=r['path'],excerpt='',content_hash=r['source_version'],verification_state='verified_local',match_reason=sorted(matched),task_match=task_match,
                 boundary=WORK_BOUNDARY if kind_of(r)=='work' else None,rule=None if public else GUIDANCE_ONLY)
        size=lambda:len(json.dumps(row,ensure_ascii=False))
        room=budget-used-size();n=min(800,room)
        if n<200:continue
        row['excerpt']=body[:n]
        while size()>budget-used and n>200:n-=100;row['excerpt']=body[:n]
        if size()>budget-used:continue
        rows.append(row);used+=size()
    return rows,used

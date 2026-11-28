"""Stable options, inherited briefs, append-only versions and bounded workflows."""
import copy
from datetime import datetime,timezone
from common import *
from state_service import mutate,event,workspace,platform_profile,active
from schemas import confirmation,check,BRIEF_FIELDS

def profile_id(state,platform):
    """ID of the platform profile version a task or brief on this platform inherits now; None while the platform has no confirmed profile."""
    profile=platform_profile(state,platform)
    return profile['id'] if profile else None

def new_task(s,data):
    """Build and add one task inside a transaction that is already open (workflow start, or flow start opening a main-line flow together with its writing task)."""
    registry=read_json(SKILL/'assets/workflow-registry.json')['modules']
    require(any(r['task_type']==data['task_type'] and r['mode']==data.get('mode') for r in registry),'模块或子模式未注册')
    t=dict(id=data.get('id',uid('TASK')),content_id=uid('CONTENT'),task_type=data['task_type'],mode=data.get('mode'),platform=data['platform'],purpose=data['purpose'],state='collecting',source_profile_revision=s['profile_revision'],positioning_id=s['active_positioning_id'],selected_refs=dict(topic_id=None,hook_id=None,positioning_id=s['active_positioning_id'],brief_version_id=None),brief_ref=None,versions=[],topics=[],hooks=[],briefs=[],requires_revalidation=False,quality_state='not_checked',selected_version=None,published_version=None,extensions={},platform_profile_id=profile_id(s,data['platform']))
    s['tasks'].append(t)
    return t

def start(path,expected,data):
    return mutate(path,expected,lambda root,s:new_task(s,data))

def options(path,expected,task_id,stage,rows):
    require(stage in ('topics','hooks'),'选项阶段必须为topics或hooks')
    # Input is a list of options, or {"rows":[...],"split_evenly":["tianji","sixteen"]} when the options come from two method sets in equal shares; each row then names its set in extensions.method_set.
    if isinstance(rows,dict):
        unknown=sorted(set(rows)-{'rows','split_evenly'})
        require(not unknown,'选项输入含未知字段：'+'、'.join(unknown)+'；写成选项列表，或 {"rows":[...],"split_evenly":[...]}')
        split=rows.get('split_evenly');rows=rows.get('rows')
        require(isinstance(rows,list) and rows,'rows 要写成选项列表')
        if split is not None:
            from schemas import check_split
            check_split([(r.get('extensions') or {}).get('method_set') if isinstance(r,dict) else None for r in rows],split,'这一组'+('钩子' if stage=='hooks' else '选题'))
    def op(root,s):
        t=find(s['tasks'],task_id)
        if stage=='hooks': require(t['selected_refs']['topic_id'],'先选定选题')
        from retrieval_service import weights
        # Hooks always rank by the hooks preset; topics by the preset the task's own type registers (general when it registers none).
        preset='hooks' if stage=='hooks' else next((r.get('weight_preset') for r in read_json(SKILL/'assets/workflow-registry.json')['modules'] if r['task_type']==t['task_type'] and r['mode']==t['mode']),None) or 'general'; w=weights(preset)
        scores=[]
        for row in rows:
            require(all(0<=n<=5 for n in row['scores'].values()),'候选评分范围0—5')
            for ref in row['evidence_refs']: find(s['evidence'],ref)
            for ref in row['personal_refs']: find(s['facts'],ref)
            scores.append(dict(id=row['id'],score=round(sum(w[k]*row['scores'][k] for k in w),3),weight_preset=preset,meaning='仅本轮适配排序，不是爆款概率'))
        t[stage].extend(copy.deepcopy(rows)); t['state']='selection_pending'
        event(s,'task',task_id,'transition',details=dict(stage=stage))
        return dict(option_ids=[r['id'] for r in rows],ranking=scores,mechanism_count=len({r['mechanism'] for r in rows}),semantic_diversity_review_required=True)
    return mutate(path,expected,op)

def select(path,expected,task_id,stage,option_id,confirmation_event=None):
    require(stage in ('topic','hook','brief'),'未知选择阶段')
    def op(root,s):
        t=find(s['tasks'],task_id); pool={'topic':'topics','hook':'hooks','brief':'briefs'}[stage]
        find(t[pool],option_id)
        key={'topic':'topic_id','hook':'hook_id','brief':'brief_version_id'}[stage]
        old=t['selected_refs'][key]
        if old and old!=option_id:
            require(confirmation_event,'替换已有选择需要明确确认',6)
            confirmation(s,confirmation_event,'select_'+stage,option_id)
        t['selected_refs'][key]=option_id
        if stage=='brief': t['brief_ref']=option_id
        if old and old!=option_id:
            t['requires_revalidation']=True
            if stage=='topic': t['selected_refs']['hook_id']=None
            if stage in ('topic','hook'): t['brief_ref']=None;t['selected_refs']['brief_version_id']=None
        t['state']='drafting'; t['quality_state']='not_checked'
        event(s,'task',task_id,'select',option_id,confirmation_event,dict(stage=stage,previous_id=old))
        return dict(task_id=task_id,selected_refs=t['selected_refs'])
    return mutate(path,expected,op)

def brief(path,expected,task_id,fields):
    def op(root,s):
        t=find(s['tasks'],task_id); f=copy.deepcopy(fields)
        if f['mission']=='忠诚使命': f['mission_original']=f['mission'];f['mission']='trust'
        check(f,BRIEF_FIELDS)
        require(f['selected_topic_id']==t['selected_refs']['topic_id'] and f['selected_hook_id']==t['selected_refs']['hook_id'],'简报必须继承已选选题和钩子',6)
        b=dict(id=uid('BRIEF'),created_at=now(),parent_id=t['brief_ref'],fields=f,platform_profile_id=profile_id(s,t['platform']))
        t['briefs'].append(b); t['brief_ref']=b['id'];t['selected_refs']['brief_version_id']=b['id'];t['state']='drafting'
        if t['versions']: t['requires_revalidation']=True
        event(s,'task',task_id,'select',b['id'],details=dict(stage='brief'))
        return b
    return mutate(path,expected,op)

def add_version(path,expected,task_id,data):
    def op(root,s):
        t=find(s['tasks'],task_id)
        module=next((r for r in read_json(SKILL/'assets/workflow-registry.json')['modules'] if r['task_type']==t['task_type'] and r['mode']==t['mode']),{})
        # Modules that work on an existing draft (props, situations, uplift, Vlog) need no brief of their own.
        require(t['brief_ref'] or t['task_type'] in ('benchmark','launch','review','hotspot','profile_report','positioning') or module.get('brief_required') is False,'创作任务需保存简报')
        vid=data.get('id',uid('V')); text=data['text']; reject_secrets(text)
        segments=data.get('segments') or [dict(id=uid('SEG'),text=text)]
        claims=copy.deepcopy(data.get('claims',[]))
        # Saves this version actually drew on. Counted per save; a save that was used is proposed for the learning library.
        require(isinstance(data.get('save_refs',[]),list),'save_refs 要写成收藏ID的列表，例如 ["SAVE-…"]')
        used=list(dict.fromkeys(data.get('save_refs',[])))
        for sid in used:
            row=next((x for x in s['saves'] if x['id']==sid),None)
            require(row is not None,f'save_refs 里的 {sid} 不是收藏箱里的条目；用 saves list 查看收藏的ID')
            require(active(s,'saves',row),f'收藏 {sid} 已停用，不能记成这篇用到的收藏',4)
        for c in claims: c['version_id']=vid
        version=dict(id=vid,created_at=now(),parent_version_id=t['versions'][-1]['id'] if t['versions'] else None,text=text,text_ref='artifacts/'+vid+'.txt',artifact_refs=[],claim_refs=[c['id'] for c in claims],claims=claims,evidence_refs=data.get('evidence_refs',[]),preference_ids=data.get('preference_ids',[]),task_override=data.get('task_override',{}),validation_receipt=None,segments=segments,shots=data.get('shots',[]),brief_id=t['brief_ref'],selected_refs=copy.deepcopy(t['selected_refs']),extensions=data.get('extensions',{}),save_refs=used)
        t['versions'].append(version);t['selected_version']=vid;t['state']='review_pending';t['quality_state']='needs_semantic_review'
        from quality_service import validate_version
        outcome=validate_version(s,t,version)
        version['validation_receipt']=dict(status='blocked' if outcome['blockers'] else 'needs_semantic_review',blockers=outcome['blockers'],checked_at=now(),text_hash=digest(text),semantic_checked=False)
        if 'experience_reminders' in outcome:version['validation_receipt']['reminders']=[dict(r) for r in outcome['experience_reminders']]
        if outcome['blockers']: t['quality_state']='blocked'
        write_bytes(child(root,version['text_ref']),text.encode('utf-8'),True)
        event(s,'task',task_id,'transition',vid,details=dict(state='review_pending'))
        result=dict(version_id=vid,validation=outcome)
        if used:
            from saves_service import usage,promoted,view
            counted=usage(s);up=promoted(s)
            result['saves_used']=[{k:v for k,v in view(s,find(s['saves'],sid),counted,up).items() if k in ('id','gist','use_count','suggest_promote','promoted_to','promote_next_action')} for sid in used]
        return result
    return mutate(path,expected,op)

def review(path,expected,task_id,version_id,data):
    def op(root,s):
        t=find(s['tasks'],task_id);v=find(t['versions'],version_id)
        confirmation(s,data['confirmation_event'],'approve_version',version_id)
        require(data.get('claims_complete') is True and data.get('semantic_review_note'),'需要语义声明覆盖检查和具体复核说明',6)
        require(data.get('text_hash')==digest(v['text']),'语义复核不是当前正文版本',6)
        from quality_service import validate_version
        outcome=validate_version(s,t,v)
        require(not outcome['blockers'],'确定性质量门禁未通过；先保存修改版本',6)
        if t['requires_revalidation']:
            require(data.get('revalidated_profile_revision')==s['profile_revision'],'请明确核对当前档案版本',6)
        t['requires_revalidation']=False;t['source_profile_revision']=s['profile_revision'];t['positioning_id']=s['active_positioning_id']
        # Re-checked against the platform profile in force now.
        t['platform_profile_id']=profile_id(s,t['platform'])
        t['state']='approved';t['quality_state']='review_complete';t['selected_version']=version_id
        event(s,'task',task_id,'approve',version_id,data['confirmation_event'],dict(text_hash=digest(v['text']),semantic_review_note=data['semantic_review_note'],claims_complete=True,profile_revision=s['profile_revision'],selected_refs=t['selected_refs'],reviewer=data.get('reviewer','user_and_host')))
        return dict(version_id=version_id,status='approved',meaning='用户审阅通过，不代表独立第三方事实核验')
    return mutate(path,expected,op)

def hotspot_cards(state,items,window_start,window_end,timezone_name):
    from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
    try: zone=ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError: zone=None
    start=datetime.fromisoformat(window_start.replace('Z','+00:00'));end=datetime.fromisoformat(window_end.replace('Z','+00:00'))
    require(start.tzinfo is not None and end.tzinfo is not None and start<=end,'时间窗口必须有时区且有序')
    cards=[];seen={}
    for row in items:
        require(all(k in row for k in ('event_id','headline','event_time','published_at','retrieved_at','source_refs','primary_source_ref','verified_claims','disputed_or_unknown','relation_to_positioning')),'事件卡字段不全')
        evidence=[find(state['evidence'],i) for i in row['source_refs']]
        require(evidence and all(e['source_type']=='external_fact' for e in evidence),'新闻事实必须引用正文事实来源')
        require(row['primary_source_ref'] is None or row['primary_source_ref'] in row['source_refs'],'一手来源不在读取集合内')
        origins={e['origin'] or e['source_id'] for e in evidence}
        check_times={}
        for field in ('event_time','published_at','retrieved_at'):
            value=row[field]
            if value is not None:
                dt=datetime.fromisoformat(value.replace('Z','+00:00'));require(dt.tzinfo is not None,'事件时间缺少时区');check_times[field]=dt
        require('retrieved_at' in check_times,'检索时间不能为空')
        published=check_times.get('published_at')
        event_time=check_times.get('event_time')
        freshness='publication_unknown' if published is None else ('within_window' if start<=published<=end else 'outside_window')
        card={**row,'timezone':timezone_name,'timezone_conversion_available':zone is not None,'freshness_status':freshness,'event_is_old':event_time is not None and event_time<start,'independence':'single_source' if len(origins)==1 else 'multiple_origins_needs_review','verification':'host_or_user_material_not_independent_truth','origin_count':len(origins)}
        # Stable event ID merges reposts. Host must resolve different IDs for same event.
        if row['event_id'] in seen:
            existing=seen[row['event_id']];existing['source_refs']=sorted(set(existing['source_refs']+row['source_refs']))
        else: cards.append(card);seen[row['event_id']]=card
    if not cards: return dict(status='degraded',cards=[],alternatives=['待核实热点方向','常青替代题'],warnings=['未读取新闻正文；不得生成今日热榜'])
    return dict(status='host_material_review_required',cards=cards,query_rule='仅行业及公开主题；不得拼接私人档案')

def review_metrics(data):
    require(all(k in data for k in ('platform','version_id','window_start','window_end','metric_definition','numerator','denominator')),'指标需要平台、版本、时间窗口和口径')
    for k in ('window_start','window_end'):
        dt=datetime.fromisoformat(data[k].replace('Z','+00:00'));require(dt.tzinfo is not None,'指标窗口缺少时区')
    require(datetime.fromisoformat(data['window_start'].replace('Z','+00:00'))<=datetime.fromisoformat(data['window_end'].replace('Z','+00:00')),'指标时间窗口倒置')
    n,d=data['numerator'],data['denominator']
    require(all(x is None or type(x) in (int,float) and x>=0 for x in (n,d)),'指标应是非负数或null')
    rate=n/d if n is not None and d is not None and d>0 else None
    return dict(**data,rate=rate,status='hypothesis_only',positioning_changed=False,warning='单篇数据不能证明因果或自动改变定位')

def launch_plan(data):
    days=data['days'];slots=data['sessions_per_week'];minutes=data['minutes_per_session']
    require(days in (7,14,30) and type(slots) is int and 1<=slots<=7 and minutes>0,'计划时长或投入不正确')
    require(data.get('topic_ids'),'起号计划需关联已选题ID')
    tasks=[]
    for day in range(days):
        if day%7 >= slots: continue
        tid=uid('PLAN');topic=data['topic_ids'][len(tasks)%len(data['topic_ids'])]
        tasks.append(dict(id=tid,day=day+1,topic_id=topic,material_refs=data.get('material_refs',[]),mission=data.get('mission','trust'),action='准备并拍摄一个已选题；按素材实际完成度决定发布',depends_on=[tasks[-1]['id']] if tasks else [],estimated_minutes=minutes,review_day=min(days,day+7),assumption='时间为计划预算，发布时点由本人确认'))
    return dict(days=days,tasks=tasks,weekly_minutes=slots*minutes,outcome='验证内容方向的假设，不保证涨粉或成交')

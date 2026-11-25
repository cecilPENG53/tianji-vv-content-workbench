"""Personal facts, explicit positioning and rebuildable profile views."""
from common import *
from state_service import mutate,workspace,active,event,effective_status,effective_scope,effective_permissions,scope_values,DIMS
from schemas import confirmation,DIMENSIONS,check_via,confirmed_via

def append(path,expected,collection,row):
    require(collection in ('facts','preferences','positionings','profile_reports','conflicts'),'不支持的档案集合')
    def op(root,s):
        reject_secrets(row)
        s[collection].append(row)
        return dict(id=row['id'],collection=collection)
    return mutate(path,expected,op)

def confirm_positioning(path,expected,identifier,confirmation_event):
    def op(root,s):
        p=find(s['positionings'],identifier)
        confirmation(s,confirmation_event,'positioning',identifier)
        require(p['profile_revision']==s['profile_revision'],'档案已变化，请生成新定位版本后再确认',6)
        s['active_positioning_id']=identifier
        event(s,'positioning',identifier,'confirm',confirmation_ref=confirmation_event)
        return dict(active_positioning_id=identifier,affected_tasks=[t['id'] for t in s['tasks']])
    result=mutate(path,expected,op)
    try: result['profile_view']=build(path,expected+1)['path']
    except (OSError,ValueError): result['warning']='定位已提交；视图待重建，运行profile build'
    return result

def build(path,expected):
    root,_,s=workspace(path)
    require(s['revision']==expected,'资料已更新，请重新读取',3)
    lines=['# 个人内容档案',f"档案版本：{s['profile_revision']}；快照：{s['revision']}",'本文件是可重建视图；编辑本文件不会更改事实源。','']
    for section in DIMENSIONS:
        lines += ['## '+section]
        rows=[f for f in s['facts'] if f['section']==section and active(s,'facts',f)]
        lines += [f"- [{f['status']}/{f['kind']}] {f['text']}（{f['id']}；来源 {', '.join(f['source_refs'])}；公开 {'允许' if effective_permissions(s,f)['use_in_public_content'] else '未授权'}）" for f in rows] or ['未知／待补充；不自动补编。']
    lines += ['## 当前生效定位',s['active_positioning_id'] or '尚未确认；候选不会自动生效。','## MBTI','可选本人自述。未自报时不生成确定类型，不推断商业资格。']
    for p in s['positionings']:
        lines += ['## '+p['id'],json.dumps(p['fields'],ensure_ascii=False,indent=2),'待验证：'+'；'.join(p['assumptions'])]
    dest=child(root,'profile/个人总档案.md')
    write_bytes(dest,('\n\n'.join(lines)+'\n').encode('utf-8'))
    for report in s['profile_reports']:
        write_bytes(child(root,'profile/reports/'+report['id']+'.md'),report['text'].encode('utf-8'))
    return dict(path=str(dest),rebuilt=True,profile_revision=s['profile_revision'],state_changed=False)

STORE_ONLY=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None)

def confirmation_turn(root,state,quote,action,target_id,scope=None,input_channel='text',via='chat'):
    """Write the person's confirming words as a review_confirmation turn (snapshot row and raw file) inside the caller's transaction.
    via says where the words were given: chat (typed in the conversation) or workbench (a confirm button on the workbench page showing exactly these words)."""
    from interview_service import make_turn
    from schemas import check,TURN
    turn=make_turn(quote,dict(scope or STORE_ONLY),kind='review_confirmation',confirmation_value=dict(action=action,target_id=target_id),input_channel=input_channel,via=check_via(via or 'chat'))
    reject_secrets(turn);check(turn,TURN)
    state['raw_turns'].append(turn)
    write_json(child(root,'raw/'+turn['id']+'.json'),turn,True)
    return turn

def consent_of(state,identifier):
    """Current consent of one raw turn or fact, plus the trail that led to it."""
    turn=next((t for t in state['raw_turns'] if t['id']==identifier),None)
    fact=None if turn else next((x for x in state['facts'] if x['id']==identifier),None)
    require(turn is not None or fact is not None,f'找不到原话或事实 {identifier}；授权变更只支持这两类')
    recorded=turn['consent_scope'] if turn else fact['permissions'];current=effective_scope(state,turn) if turn else effective_permissions(state,fact)
    history=[dict(consent_event_id=e['id'],change=e['change'],confirmation_ref=e['confirmation_ref'],confirmed_by=find(state['raw_turns'],e['confirmation_ref'])['raw_text'],confirmed_via=confirmed_via(find(state['raw_turns'],e['confirmation_ref'])),created_at=e['created_at']) for e in state['consent_events'] if identifier in e['targets']]
    return dict(id=identifier,type='raw_turn' if turn else 'fact',recorded={k:recorded[k] for k in ('store_allowed',)+DIMS},effective={k:current[k] for k in ('store_allowed',)+DIMS},history=history)

def update_consent(path,expected,data):
    """Widen or withdraw personalization/public consent on the person's own statements or facts, citing their confirming words. Nothing recorded earlier is rewritten; the change is an appended event."""
    quote=str(data.get('quote') or '').strip()
    require(quote,'需要本人确认这次授权变更的原话（quote）；助手不能替本人决定',6)
    require(data.get('store_allowed') is None,'存储授权不在这里改；不想再保存的内容用 privacy purge 清除',4)
    change={k:data.get(k) for k in DIMS};via=check_via(data.get('via') or 'chat')
    require(all(v is None or type(v) is bool for v in change.values()) and any(v is not None for v in change.values()),'至少指明个性化（use_for_personalization）或公开（use_in_public_content）中的一项，取值为true或false')
    def op(root,s):
        targets=list(dict.fromkeys(data.get('targets') or []))
        if data.get('session_id'):
            session=find(s['interview_sessions'],data['session_id'])
            targets+=[t['id'] for t in s['raw_turns'] if t['id'] in session['turn_refs'] and t['kind'] in ('user_answer','user_volunteered') and t['id'] not in targets]
        require(targets,'没有指定要变更授权的原话或事实（targets 或 session_id）')
        turns={t['id']:t for t in s['raw_turns']}
        for identifier in targets:
            consent_of(s,identifier)
            require(identifier not in turns or turns[identifier]['kind'] in ('user_answer','user_volunteered'),f'{identifier} 是提问或确认回复，不是本人陈述的原话；停用偏好或收藏请用 privacy disable',4)
        if data.get('with_facts'):
            chosen=set(targets)
            targets+=[x['id'] for x in s['facts'] if x['id'] not in chosen and (x['permissions']['consent_event_id'] in chosen or chosen&set(x['source_refs']))]
        before={i:consent_of(s,i)['effective'] for i in targets}
        cid=data.get('id') or uid('CONSENT')
        turn=confirmation_turn(root,s,quote,'consent_update',cid,input_channel=data.get('input_channel','text'),via=via)
        s['consent_events'].append(dict(id=cid,targets=targets,change=change,confirmation_ref=turn['id'],created_at=now(),extensions={}))
        rows=[dict(id=i,type='raw_turn' if i in turns else 'fact',before=before[i],after=consent_of(s,i)['effective']) for i in targets]
        chosen=set(targets)
        narrower=[x['id'] for x in s['facts'] if x['id'] not in chosen and x['permissions']['consent_event_id'] in chosen and any(change[k] and not x['permissions'][k] for k in DIMS)]
        return dict(consent_event_id=cid,confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',confirmed_via=via,change=change,targets=rows,
                    facts_still_narrower=narrower,
                    note='原话和事实本身没有改写；之后的过滤、检索和质量门禁都按最新授权判断。放宽后要把原话当公开证据引用，需重新 knowledge read 取得新回执。'+('facts_still_narrower里的事实登记时授权更窄，要一并放宽请把它们列入targets或加--with-facts。' if narrower else ''))
    return mutate(path,expected,op)

def show_consent(path,targets=None):
    _,_,s=workspace(path)
    chosen=list(dict.fromkeys(targets or [i for e in s['consent_events'] for i in e['targets']]))
    return dict(items=[consent_of(s,i) for i in chosen],consent_event_count=len(s['consent_events']))

def preference_view(state,p):
    perm=effective_permissions(state,p);status=effective_status(state,'preferences',p)
    return dict(id=p['id'],rule=p['rule'],platform=p['platform'],purpose=p['purpose'],applies_to=dict(platforms=scope_values(p['platform']),purposes=scope_values(p['purpose'])),
                status=status,active=p['status']=='active' and active(state,'preferences',p),replaces=p['replaces'],confirmation_ref=p['confirmation_ref'],confirmed_via=next((confirmed_via(t) for t in state['raw_turns'] if t['id']==p['confirmation_ref']),None),created_at=p['created_at'],
                permissions={k:perm[k] for k in ('store_allowed',)+DIMS},used_by_context=p['status']=='active' and active(state,'preferences',p) and all(perm[k] for k in DIMS))

def add_preference(path,expected,data):
    """Record a long-term preference in one step: the person's confirming words (snapshot row and raw file), the confirmation they carry, and the preference itself; then read everything back."""
    rule=str(data.get('rule') or '').strip();quote=str(data.get('quote') or '').strip()
    require(rule,'需要偏好规则（rule），写成一句以后都照做的话')
    require(quote,'需要本人确认这条长期偏好的原话（quote）。只是“这篇这样写”属于本次要求，放稿件的task_override，不记成长期偏好',6)
    scope={}
    for key in ('platform','purpose'):
        values=scope_values(data.get(key) or '*')
        require(values,key+' 不能为空；不限就写 *')
        scope[key]='*' if '*' in values else '/'.join(values)
    flags={k:data.get(k,True) for k in DIMS}
    require(all(type(v) is bool for v in flags.values()),'use_for_personalization、use_in_public_content 取值为true或false')
    replaces=data.get('replaces');via=check_via(data.get('via') or 'chat')
    def op(root,s):
        pid=data.get('id') or uid('PREF')
        if replaces:
            old=next((p for p in s['preferences'] if p['id']==replaces),None)
            require(old is not None,f'要替代的偏好 {replaces} 不存在；用 preference list 查看现有偏好的ID')
            require(effective_status(s,'preferences',old) not in ('superseded','disabled'),f'偏好 {replaces} 已经被替代或停用，不能再被替代；用 preference list 查看当前生效的偏好',6)
        if data.get('reference_id'):find(s['references'],data['reference_id'])
        granted=dict(store_allowed=True,consent_event_id=None,**flags)
        turn=confirmation_turn(root,s,quote,'preference',pid,scope=granted,input_channel=data.get('input_channel','text'),via=via)
        s['preferences'].append(dict(id=pid,platform=scope['platform'],purpose=scope['purpose'],rule=rule,kind='explicit',status='active',source_refs=[turn['id']],confirmation_ref=turn['id'],
                                     reference_id=data.get('reference_id'),replaces=replaces,created_at=now(),permissions={**granted,'consent_event_id':turn['id']},extensions={}))
        if replaces:event(s,'preference',replaces,'supersede',related_id=pid,confirmation_ref=turn['id'])
        return dict(preference_id=pid,confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',replaced=replaces)
    outcome=mutate(path,expected,op);result=outcome['result']
    # Readback receipt: what the committed snapshot and the raw file actually hold now.
    root,_,saved=workspace(path)
    pref=find(saved['preferences'],result['preference_id']);turn=find(saved['raw_turns'],result['confirmation_turn_id'])
    view=preference_view(saved,pref)
    result['preference']=pref
    result['readback']=dict(preference_saved=True,confirmation_saved=turn['confirmation']==dict(action='preference',target_id=pref['id']),confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),
                            raw_file_matches=read_json(child(root,result['raw_file']))==turn,active=view['active'],applies_to=view['applies_to'],permissions=view['permissions'],used_by_context=view['used_by_context'],
                            replaced_status=effective_status(saved,'preferences',find(saved['preferences'],replaces)) if replaces else None,revision=saved['revision'])
    if not view['used_by_context']:result['readback']['note']='这条偏好没有同时获准个性化和公开创作，context不会带出它'
    return outcome

def list_preferences(path,include_inactive=False):
    _,_,s=workspace(path)
    rows=[preference_view(s,p) for p in s['preferences']]
    return dict(items=[r for r in rows if include_inactive or r['active']],total=len(rows),active_count=sum(r['active'] for r in rows))

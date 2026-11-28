"""Platform profiles (R-016): one positioning, one versioned profile per platform; tasks and briefs inherit it and record only what one piece does differently."""
from __future__ import annotations
import copy
from common import *
from state_service import workspace,mutate,event,platform_profile,scope_matches,scope_values,active,effective_permissions,private_facts,private_hits
from schemas import PLATFORMS,PLATFORM_CONFIRMATION,PLATFORM_FIELDS,canonical_platform,platform_name,check,check_via,confirmed_via

# Tasks still being worked on; a new profile version asks these to be checked again.
IN_PROGRESS=('collecting','options_ready','selection_pending','drafting','review_pending','blocked')
POINTER_LIMIT=5
LEAVES=('audience_slice','tone_shift','format.content_form','format.length','format.title_style','format.cover','format.script_structure','cta_habits','cadence')
QUESTIONS=[
    dict(field='audience_slice',question='在{platform}上，你面对的是定位受众里的哪一层？年龄段、所处阶段、刷到你时是什么心态？'),
    dict(field='tone_shift',question='和你平时说话的基准语气比，在{platform}上要更怎样、更不怎样？比如更口语、更克制、更短。'),
    dict(field='format',question='在{platform}主要发什么形式：图文还是口播？一条大概多长？标题、封面有什么固定做法？正文或脚本有没有固定结构？'),
    dict(field='cta_habits',question='在{platform}结尾一般让对方做什么？哪些引导你不愿意用？'),
    dict(field='forbidden',question='在{platform}上哪些内容、说法、话题不碰？'),
    dict(field='cadence',question='{platform}打算多久发一次？每周能稳定投入多少时间？'),
]
# Starting points taken from the packaged method documents; every one still needs the person's own answer. Fields a document says nothing about stay empty.
METHOD_DEFAULTS={
    '小红书':('M02',{'format.content_form':'图文笔记为主','format.length':'按“开头、主体、依据、结尾”写完为止，不凑字数','format.title_style':'说明内容和读者的关系，不超过20字；数字、对比、悬念要由正文兑现',
              'format.cover':'封面只放一个重点（结果、问题、对比、步骤或人物），缩略图大小下能读懂','format.script_structure':'开头（读者遇到什么情况）→主体（步骤、判断标准、对比或案例）→依据→结尾（一个能完成的下一步）',
              'cta_habits':'给一个和内容目标一致、读者能完成的下一步，例如保存清单、试一步、回答一个具体问题','cadence':'按实际时间定每周数量，质量和完成能力优先'}),
    '抖音':('M04',{'format.content_form':'口播短视频','format.length':'按理解成本和素材定时长，不套固定秒数','format.title_style':'不超过20字，点明对象和问题',
            'format.script_structure':'五段式：开头→情境→主体→证据→收束，可以在叙事里自然组合','cta_habits':'结尾只给一个和本次目标一致的下一步，不让观众同时做几件事'}),
    '朋友圈':('M06',{'format.content_form':'朋友圈图文','format.length':'短；一条只做一个主要任务','format.title_style':'不适用（朋友圈没有标题）','format.cover':'不适用（配图按内容需要）',
             'format.script_structure':'一条一个主要任务：让人认识本人、展示能力和思考、说明产品或活动、回应疑问、分享反馈','cta_habits':'没有商业目标时不加产品入口；有的话给一个具体的了解方式',
             'cadence':'有真实内容时发；日常片段和完整的方法、案例交替，不为数量重复'}),
    'X':(None,{}),
}
METHOD_DEFAULTS['视频号']=METHOD_DEFAULTS['抖音']

def resolve(platform):
    name=canonical_platform(platform)
    require(name is not None,f'不认识的平台“{platform}”。平台档案支持：'+'、'.join(f"{n}（{PLATFORMS[n]['key']}）" for n in PLATFORMS)+'；别的写法先归到其中一个，其他平台暂时没有档案')
    return name

def default_route(name):
    row=PLATFORMS[name]
    return dict(documents=list(row['documents']),borrowed_from=row['borrowed_from'],note=row['note'])

def identity(name):
    return dict(platform=name,key=PLATFORMS[name]['key'],aliases=list(PLATFORMS[name]['aliases']))

def confirming(state,row):
    turn=find(state['raw_turns'],row['confirmation_ref'])
    return dict(confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn))

def view(state,row,current=True):
    return dict(id=row['id'],platform=row['platform'],version=row['version'],is_current=current,previous_id=row['previous_id'],positioning_id=row['positioning_id'],created_at=row['created_at'],confirmation_ref=row['confirmation_ref'],**confirming(state,row),fields=row['fields'])

def tasks_on(state,name):
    return [t for t in state['tasks'] if canonical_platform(t['platform'])==name]

def listing(path):
    _,_,s=workspace(path);rows=[]
    for name in PLATFORMS:
        profile=platform_profile(s,name);mine=tasks_on(s,name)
        rows.append(dict(**identity(name),has_profile=profile is not None,profile_id=profile['id'] if profile else None,version=profile['version'] if profile else None,confirmed_at=profile['created_at'] if profile else None,
                         knowledge_route=profile['fields']['knowledge_route'] if profile else default_route(name),tasks=len(mine),tasks_in_progress=sum(t['state'] in IN_PROGRESS for t in mine)))
    return dict(platforms=rows,confirmed_count=sum(r['has_profile'] for r in rows),note='平台档案在第一次要给某个平台写东西时再建：platform init 取问题和建议默认值，问过本人后 platform save')

def show(path,platform,all_versions=False):
    _,_,s=workspace(path);name=resolve(platform)
    versions=[p for p in s['platform_profiles'] if p['platform']==name];current=versions[-1] if versions else None
    out=dict(**identity(name),status='confirmed' if current else 'missing',profile=view(s,current) if current else None,
             versions=[view(s,p,p is current) if all_versions else dict(id=p['id'],version=p['version'],is_current=p is current,created_at=p['created_at'],**confirming(s,p)) for p in versions],
             knowledge_route=current['fields']['knowledge_route'] if current else default_route(name),
             tasks=[dict(id=t['id'],state=t['state'],platform_profile_id=t.get('platform_profile_id'),inherits_current=bool(current) and t.get('platform_profile_id')==current['id'],requires_revalidation=t['requires_revalidation']) for t in tasks_on(s,name)])
    if not current:out['next_action']=missing_action(name)
    return out

def missing_action(name):
    return f'{name}还没有本人确认的平台档案。先运行 platform init --platform {name} 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承'

def positioning_for(state,name):
    """The active positioning as the person allowed it to be used for personalization, or None.
    R-041: read whole, without the writing context's budget; a long positioning used to come back in its compact view, which has no feasibility, and init crashed."""
    from retrieval_service import personal_context
    return personal_context(copy.deepcopy(state),name,'*',budget=10**9,public=False)['active_positioning']

def init(path,platform):
    """Nothing is written. Returns what to ask the person and where each suggested starting value comes from; the profile exists only after platform save with their confirming words."""
    from retrieval_service import methods
    _,_,s=workspace(path);name=resolve(platform);current=platform_profile(s,name);route=default_route(name)
    position=positioning_for(s,name);document,method=METHOD_DEFAULTS[name]
    basis='borrowed_method' if route['borrowed_from'] else 'platform_method'
    suggested={}
    for leaf in LEAVES:
        if leaf in method:suggested[leaf]=dict(value=method[leaf],basis=basis,source=document)
    if position:
        f=position['fields']
        suggested['audience_slice']=dict(value=f['audience'],basis='positioning',source=position['id'])
        suggested['forbidden']=dict(value=[f['boundaries']],basis='positioning',source=position['id'])
        suggested.setdefault('format.content_form',dict(value=f['feasibility'],basis='positioning',source=position['id']))
    template=dict(audience_slice='',tone_shift='',format=dict(content_form='',length='',title_style='',cover='',script_structure=''),cta_habits='',forbidden=[],cadence='',knowledge_route=route)
    for leaf,row in suggested.items():
        holder=template;parts=leaf.split('.')
        for part in parts[:-1]:holder=holder[part]
        holder[parts[-1]]=copy.deepcopy(row['value'])
    unanswered=[leaf for leaf in (*LEAVES,'forbidden') if leaf not in suggested]
    cards=[dict(source_id=m['id'],heading=m['heading'],document_id=m['document_id'],read=False) for m in methods() if m['document_id'] in route['documents']]
    notes=['建议默认值只是起点，不是本人的答案：每一项都要说给本人听，由本人改或点头。','没有建议值的项（unanswered）必须问本人；确实不适用就写“不适用”，不能空着也不能替本人编。']
    if route['note']:notes.append(route['note']+'。')
    if route['borrowed_from']:notes.append(f"建议值来自{route['borrowed_from']}的方法文档，{name}的受众不同，受众和语气必须由本人说。")
    if not route['documents']:notes.append(f'{name}没有方法文档可推建议值；问本人认可的写法，并用收藏箱（saves add）积累这个平台的好内容。')
    if not position:notes.append('还没有本人确认的定位（或定位未获准用于个性化），受众和禁区没有建议值；可以先做定位，也可以直接问本人。')
    return dict(**identity(name),writes_nothing=True,existing_profile=dict(id=current['id'],version=current['version'],created_at=current['created_at'],fields=current['fields']) if current else None,
                positioning=dict(id=position['id'],audience=position['fields']['audience'],boundaries=position['fields']['boundaries'],feasibility=position['fields']['feasibility']) if position else None,
                knowledge_route=route,method_cards=cards,cards_are_evidence=False,
                questions=[dict(field=q['field'],question=q['question'].format(platform=name)) for q in QUESTIONS],
                suggested_defaults=suggested,unanswered=unanswered,input_template=template,notes=notes,
                next_action=('已有第%d版档案（existing_profile.fields是它的正文，可以在它上面改），再次保存会成为新版本，旧版本保留。'%current['version'] if current else '')+f'方法卡先用 knowledge read 实际读过再转述。一次只问本人一个问题；本人确认后把定稿写成JSON（结构同input_template），运行 platform save --platform {name} --input <json> --quote "<本人确认原话>" --expected-revision <N>')

def missing_leaves(fields):
    out=[]
    for leaf in LEAVES:
        value=fields
        for part in leaf.split('.'):value=value.get(part) if isinstance(value,dict) else None
        if not isinstance(value,str) or not value.strip():out.append(leaf)
    return out

def save(path,expected,platform,data,quote=None,via=None):
    """Record a confirmed profile version for one platform: the person's confirming words (snapshot row and raw file), the profile row, and a revalidation mark on that platform's tasks in progress. Saving again appends a new version; earlier versions stay."""
    name=resolve(platform);data=copy.deepcopy(data)
    require(isinstance(data,dict),'平台档案输入必须是JSON对象')
    quote=str(quote or data.pop('quote','') or '').strip();via=check_via(via or data.pop('via',None) or 'chat')
    for key in ('quote','via'):data.pop(key,None)
    given=data.pop('platform',None)
    require(given is None or canonical_platform(given)==name,f'输入里的平台“{given}”和 --platform {name} 不是同一个平台')
    fields=data['fields'] if 'fields' in data else data
    require(isinstance(fields,dict),'平台档案输入要么是字段对象本身，要么是 {"fields":{...}}')
    fields.setdefault('knowledge_route',default_route(name))
    missing=missing_leaves(fields)
    require(not missing,'平台档案还缺：'+'、'.join(missing)+'。这些要问过本人再存，确实不适用就写“不适用”；建档问题见 platform init')
    require(isinstance(fields.get('forbidden'),list),'forbidden（禁区）要写成列表，没有就写 []')
    fields['forbidden']=list(dict.fromkeys(x.strip() for x in fields['forbidden'] if isinstance(x,str) and x.strip()))
    check(fields,PLATFORM_FIELDS,'平台档案')
    from retrieval_service import methods
    route=fields['knowledge_route'];known={m['document_id'] for m in methods()}
    require(len(set(route['documents']))==len(route['documents']) and set(route['documents'])<=known,'知识路由里的方法文档只能是：'+'、'.join(sorted(known))+'，不能重复')
    require(route['borrowed_from']!=name,'知识路由不能标成借用自己')
    require(quote,'需要本人确认这份平台档案的原话（quote）；助手不能替本人确认',6)
    def op(root,s):
        from profile_service import confirmation_turn
        previous=platform_profile(s,name);pid=uid('PLAT')
        turn=confirmation_turn(root,s,quote,PLATFORM_CONFIRMATION,pid,via=via)
        row=dict(id=pid,platform=name,version=previous['version']+1 if previous else 1,previous_id=previous['id'] if previous else None,positioning_id=s['active_positioning_id'],fields=fields,confirmation_ref=turn['id'],created_at=now(),extensions={})
        s['platform_profiles'].append(row)
        event(s,'platform_profile',pid,'confirm',related_id=row['previous_id'],confirmation_ref=turn['id'],details=dict(platform=name,version=row['version']))
        # Same idea as a profile change: work in progress on this platform was written against the earlier profile (or none) and is checked again at review.
        affected=[]
        for t in tasks_on(s,name):
            if t['state'] in IN_PROGRESS:t['requires_revalidation']=True;affected.append(t['id'])
        return dict(profile_id=pid,platform=name,version=row['version'],previous_id=row['previous_id'],confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',confirmed_via=via,requires_revalidation=affected)
    outcome=mutate(path,expected,op);result=outcome['result']
    # Readback receipt: what the committed snapshot and the raw file actually hold now.
    root,_,saved=workspace(path)
    row=find(saved['platform_profiles'],result['profile_id']);turn=find(saved['raw_turns'],result['confirmation_turn_id'])
    result['profile']=row
    result['readback']=dict(profile_saved=True,is_current=platform_profile(saved,name)['id']==row['id'],confirmation_saved=turn['confirmation']==dict(action=PLATFORM_CONFIRMATION,target_id=row['id']),confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),
                            raw_file_matches=read_json(child(root,result['raw_file']))==turn,versions_kept=[p['id'] for p in saved['platform_profiles'] if p['platform']==name],revision=saved['revision'])
    result['next_action']='之后在这个平台新建的任务和简报会自动记下继承的是这一版；这篇和档案不同的地方写进简报的 platform_exceptions。'+('requires_revalidation 里的任务是按旧档案（或没有档案时）做的，审阅时要对照新档案核对。' if result['requires_revalidation'] else '')
    return outcome

def context_view(state,platform,task=None):
    """The platform part of context: the confirmed profile to inherit, or a clear notice that this platform has none yet and what to run next."""
    name=canonical_platform(platform)
    if not name:
        return dict(status='unregistered',platform=platform_name(platform),note='平台档案只支持'+'、'.join(PLATFORMS)+'；这个平台按原样的文字处理，没有档案可继承')
    profile=platform_profile(state,name)
    if not profile:return dict(status='missing',platform=name,next_action=missing_action(name))
    out=dict(status='confirmed',platform=name,id=profile['id'],version=profile['version'],confirmed_at=profile['created_at'],fields=profile['fields'],inherit_rule='这篇按档案写；只有和档案不同的地方才写进简报的 platform_exceptions')
    # A fact the person has not cleared for public use must not reach a public draft through the profile either.
    if private_hits(json.dumps(profile['fields'],ensure_ascii=False),private_facts(state)):
        out['fields']=None;out['withheld']='档案正文含未获准公开的事实原文，没有带进上下文；请本人确认后用 platform save 存一版不含它的档案'
    if task:
        out['task_inherits']=dict(profile_id=task.get('platform_profile_id'),is_current=task.get('platform_profile_id')==profile['id'])
        if not out['task_inherits']['is_current']:out['task_inherits']['note']='这个任务开始时继承的不是当前这版档案，审阅时按当前档案核对'
    return out

def materials(root,state,platform):
    """Pointers to what was filed under this platform by name (not under '*'): preference IDs, saves and learning entries. Bodies come from active_preferences, knowledge bundle, saves show and learning list."""
    name=canonical_platform(platform)
    if not name:return None
    named=lambda value:'*' not in scope_values(value) and scope_matches(value,name,True)
    prefs=[p['id'] for p in state['preferences'] if p['status']=='active' and active(state,'preferences',p) and named(p['platform'])]
    learnings=[dict(id=r['id'],title=r['title']) for r in state['references'] if 'VV-LEARNING' in r['topic_tags'] and r['enabled'] and active(state,'references',r) and named(r['platform'])]
    saves=[dict(id=x['id'],gist=x['gist']) for x in state['saves'] if active(state,'saves',x) and named(x['platform'])]
    return dict(platform=name,preferences=prefs[-POINTER_LIMIT:],saves=saves[-POINTER_LIMIT:],learnings=learnings[-POINTER_LIMIT:],counts=dict(preferences=len(prefs),saves=len(saves),learnings=len(learnings)),pointers_only=True)

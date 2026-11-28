"""Creation flows: one piece of work walked through the stations of a method. The host saves what each station produced (append-only versions of display blocks), moves the flow on or marks it as waiting for the person; the workbench page only reads. Method bodies are not here."""
from __future__ import annotations
import copy
from common import *
from state_service import workspace,mutate,event,effective_permissions,private_facts,private_hits
from schemas import FLOW,FLOW_ONCE_CONFIRMATION,RHYTHMS,STATION_MAX,check,check_blocks,check_via,confirmed_via,group_status,replaced_groups,open_groups
import modules_service

DRAFT_NOTE='流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。'
TITLE_LIMIT=120
STATION_NAME_LIMIT=60

def touch(flow):flow['updated_at']=now()

def get(state,identifier):
    row=next((f for f in state['flows'] if f['id']==identifier),None)
    require(row is not None,f'流程 {identifier} 不存在；用 flow list --all 查看现有流程的ID')
    return row

def active_flow(state,identifier):
    flow=get(state,identifier)
    require(flow['state']=='active',f"流程 {identifier} 已经结束（{flow['state']}），不能再改；要接着做请新开一条")
    return flow

def station_number(flow,station):
    """The station a command refers to; the current one when none is named."""
    number=flow['current'] if station is None else station
    require(type(number) is int and 1<=number<=len(flow['stations']),f"没有第{number}站；这条流程共{len(flow['stations'])}站")
    return number

def module_name(identifier):
    return next((m['name'] for m in modules_service.catalog()['modules'] if m['id']==identifier),identifier)

def station_state(flow,n):
    if n<flow['current']:return 'done'
    if n>flow['current']:return 'pending'
    return 'done' if flow['state']=='done' else 'current'

def station_blocks(state,flow,n,result):
    """What the page draws for one station: the blocks of its latest saved result, then every candidate group of that station the result does not place itself. A group that was replaced is left out."""
    replaced=replaced_groups(state)
    blocks=[b for b in copy.deepcopy(result['blocks'] if result else []) if b['type']!='group' or b['group_id'] not in replaced]
    placed={b['group_id'] for b in blocks if b['type']=='group'}
    return blocks+[dict(type='group',group_id=g['id']) for g in state['candidate_groups'] if g['flow_id']==flow['id'] and g['station']==n and g['id'] not in placed and g['id'] not in replaced]

def hold(state,flow,doing):
    """One step at a time: a station with candidates the person has not chosen from cannot be left."""
    waiting=open_groups(state,flow['id'],flow['current']) if flow['rhythm']=='step' else []
    require(not waiting,f"第{flow['current']}站还有本人没选的候选组（{'、'.join(g['id'] for g in waiting)}），一步步做的流程不能{doing}：等本人在网页上选，或把本人在对话里的选择用 candidates select 记下（本人说这一组都不要就 --none）。助手不能替本人选",6)

def row(flow):
    """One line of flow list."""
    return dict(id=flow['id'],module=flow['module'],title=flow['title'],rhythm=flow['rhythm'],current=flow['current'],total=len(flow['stations']),waiting=flow['waiting'],updated_at=flow['updated_at'],state=flow['state'])

def view(state,flow,all_versions=False):
    saved={}
    for r in flow['results']:saved.setdefault(r['station'],[]).append(r)
    stations=[]
    for s in flow['stations']:
        n=s['n'];versions=saved.get(n,[]);latest=versions[-1] if versions else None
        item=dict(n=n,name=s['name'],state=station_state(flow,n),waiting=flow['waiting'] and n==flow['current'],blocks=station_blocks(state,flow,n,latest),
                  result_id=latest['id'] if latest else None,version=latest['version'] if latest else 0,saved_at=latest['created_at'] if latest else None)
        if all_versions:item['versions']=[dict(id=r['id'],version=r['version'],created_at=r['created_at'],blocks=copy.deepcopy(r['blocks'])) for r in versions]
        stations.append(item)
    return dict(id=flow['id'],module=flow['module'],title=flow['title'],rhythm=flow['rhythm'],current=flow['current'],updated_at=flow['updated_at'],stations=stations,
                total=len(flow['stations']),waiting=flow['waiting'],state=flow['state'],module_name=module_name(flow['module']),task_id=flow['task_id'],version_ids=list(flow['version_ids']),
                rhythm_ref=flow['rhythm_ref'],created_at=flow['created_at'],ended_at=flow['ended_at'],drafted_by='host',note=DRAFT_NOTE)

def start(path,expected,data):
    """Open one flow for a capability from the method catalog. step shows every station to the person; once runs through and needs the person's own words asking for that."""
    module=modules_service.find_module(str(data.get('module') or '').strip())
    title=str(data.get('title') or '').strip()
    require(title,'需要标题（title）：一句话说明这条流程做的是哪件事')
    require(len(title)<=TITLE_LIMIT,f'标题最长{TITLE_LIMIT}字')
    rhythm=data.get('rhythm') or 'step'
    require(rhythm in RHYTHMS,'节奏（rhythm）只能是 step（一步步做，每一站都给本人看）或 once（一口气做完，只交最后的成果）')
    quote=str(data.get('quote') or '').strip();via=check_via(data.get('via') or 'chat')
    if rhythm=='once':
        require(module.get('prompt_once'),f"{module['name']}没有一口气的做法：只有两条主线（"+'、'.join(m['name'] for m in modules_service.catalog()['modules'] if m.get('prompt_once'))+'）可以 once')
        require(quote,'一口气做完（once）需要本人这样要求的原话（quote），例如“一口气给我成品”；本人没这样说就按 step 一步步做，助手不能替本人决定',6)
    else:require(not quote and data.get('via') is None,'--quote 和 --via 只在 --rhythm once 时用：记的是本人要求一口气做完的那句话')
    custom=[str(x or '').strip() for x in data.get('stations') or []]
    stations=[dict(n=s['n'],name=s['name']) for s in module.get('stations',[])]
    if stations:require(not custom,f"{module['name']}的站点由方法目录定（{len(stations)}站），不能自定")
    else:
        require(all(custom) and len(custom)<=STATION_MAX and all(len(x)<=STATION_NAME_LIMIT for x in custom),f'自定站名不能为空，每个最长{STATION_NAME_LIMIT}字，最多{STATION_MAX}站')
        stations=[dict(n=i,name=x) for i,x in enumerate(custom,1)] or [dict(n=1,name=module['name'])]
    fid=data.get('id') or uid('FLOW');check(fid,FLOW['properties']['id'],'流程ID')
    task_id=data.get('task_id');platform=str(data.get('platform') or '').strip();purpose=str(data.get('purpose') or '').strip()
    # R-038: a main-line flow ends in a draft, so it is tied to a writing task from the start when the host says which one (or which platform and purpose to open one for).
    mainline=module.get('group')=='route'
    require(not (platform or purpose) or (mainline and task_id is None and platform and purpose),'--platform 和 --purpose 只给两条主线用，而且要一起写：开流程时同时开一个写稿任务；已有任务用 --task-id')
    reject_secrets(dict(title=title,quote=quote,stations=custom))
    def op(root,s):
        require(all(f['id']!=fid for f in s['flows']),'流程ID已存在')
        require(task_id is None or any(t['id']==task_id for t in s['tasks']),f'要关联的任务 {task_id} 不存在')
        turn=None
        if rhythm=='once':
            from profile_service import confirmation_turn
            turn=confirmation_turn(root,s,quote,FLOW_ONCE_CONFIRMATION,fid,via=via)
        stamp=now();tid=task_id
        if mainline and tid is None and platform:
            from workflow_service import new_task
            tid=new_task(s,dict(task_type='writing',mode=None,platform=platform,purpose=purpose))['id']
        s['flows'].append(dict(id=fid,module=module['id'],title=title,rhythm=rhythm,rhythm_ref=turn['id'] if turn else None,state='active',current=1,waiting=False,stations=stations,results=[],
                               task_id=tid,version_ids=[],created_at=stamp,updated_at=stamp,ended_at=None,extensions={}))
        event(s,'flow',fid,'transition',confirmation_ref=turn['id'] if turn else None,details=dict(state='active',station=1,rhythm=rhythm,module=module['id']))
        out=dict(flow_id=fid,module=module['id'],rhythm=rhythm,total=len(stations),task_id=tid)
        if tid and tid!=task_id:out['task_created']=True
        if turn:out.update(confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',confirmed_via=via)
        return out
    outcome=mutate(path,expected,op);result=outcome['result']
    # Readback: what the committed snapshot holds now.
    root,_,saved=workspace(path);flow=get(saved,fid)
    result['flow']=view(saved,flow);result['readback']=dict(saved=True,revision=saved['revision'])
    if flow['rhythm_ref']:
        turn=find(saved['raw_turns'],flow['rhythm_ref'])
        result['readback'].update(confirmation_saved=turn['confirmation']==dict(action=FLOW_ONCE_CONFIRMATION,target_id=fid),confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),raw_file_matches=read_json(child(root,result['raw_file']))==turn)
    link_note='' if not mainline or flow['task_id'] else '这条主线还没关联写稿任务：本人选定选题和开头后，用 candidates promote --task <任务ID> 带进任务（会顺带关联），或先 flow link --task-id。'
    result['next_action']=link_note+(f"按第1站「{flow['stations'][0]['name']}」做；做完用 flow save-station --id {fid} --station 1 --input <blocks.json> 存成果，"
                           +('再 flow advance 到下一站，路上不停。' if rhythm=='once' else '给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。'))
    return outcome

def save_station(path,expected,flow_id,station,data):
    """Save what one station produced as a new version of that station's result. Earlier versions stay; nothing is rewritten."""
    blocks=data.get('blocks') if isinstance(data,dict) else data
    check_blocks(blocks);reject_secrets(blocks)
    def op(root,s):
        flow=active_flow(s,flow_id);n=station_number(flow,station)
        require(n<=flow['current'],f"还没到第{n}站（现在在第{flow['current']}站）：先 flow advance，再存这一站的成果")
        result=dict(id=uid('RES'),station=n,version=1+sum(r['station']==n for r in flow['results']),blocks=copy.deepcopy(blocks),drafted_by='host',created_at=now())
        flow['results'].append(result);touch(flow)
        return dict(flow_id=flow_id,station=n,station_name=flow['stations'][n-1]['name'],result_id=result['id'],version=result['version'],blocks=len(blocks),drafted_by='host')
    return mutate(path,expected,op)

def advance(path,expected,flow_id,to=None):
    """Move the flow to the next station (or to a named one); the waiting mark is cleared."""
    def op(root,s):
        flow=active_flow(s,flow_id);total=len(flow['stations']);previous=flow['current']
        target=previous+1 if to is None else to
        require(type(target) is int and 1<=target<=total,f'没有第{target}站；这条流程共{total}站，最后一站做完用 flow end')
        require(target!=previous,f'已经在第{previous}站')
        hold(s,flow,'往下走')
        flow['current']=target;flow['waiting']=False;touch(flow)
        event(s,'flow',flow_id,'transition',details=dict(station=target,previous=previous))
        return dict(flow_id=flow_id,current=target,previous=previous,total=total,station_name=flow['stations'][target-1]['name'],waiting=False)
    return mutate(path,expected,op)

def wait(path,expected,flow_id,clear=False):
    """Mark the current station as waiting for the person to decide something (or take the mark off)."""
    def op(root,s):
        flow=active_flow(s,flow_id);flow['waiting']=not clear;touch(flow)
        return dict(flow_id=flow_id,current=flow['current'],waiting=flow['waiting'])
    return mutate(path,expected,op)

def link(path,expected,flow_id,task_id=None,version_id=None):
    """Tie the flow to an existing task and to draft versions of that task, so the drafts page and the creation page can point at each other. Optional; links are only ever added."""
    require(task_id or version_id,'要关联什么：--task-id <任务ID> 和／或 --version-id <稿件版本ID>')
    def op(root,s):
        flow=active_flow(s,flow_id)
        if task_id:
            require(any(t['id']==task_id for t in s['tasks']),f'要关联的任务 {task_id} 不存在')
            require(flow['task_id'] in (None,task_id),f"这条流程已经关联任务 {flow['task_id']}，不能改成别的")
            flow['task_id']=task_id
        if version_id:
            require(flow['task_id'],'先关联任务（--task-id），再关联它的稿件版本')
            task=next(t for t in s['tasks'] if t['id']==flow['task_id'])
            require(any(v['id']==version_id for v in task['versions']),f"稿件版本 {version_id} 不在任务 {flow['task_id']} 里")
            if version_id not in flow['version_ids']:flow['version_ids'].append(version_id)
        touch(flow)
        return dict(flow_id=flow_id,task_id=flow['task_id'],version_ids=list(flow['version_ids']))
    return mutate(path,expected,op)

def end(path,expected,flow_id,abandon=False):
    """Close the flow: done when the work was finished, abandoned when the person dropped it. A closed flow is kept and cannot be changed."""
    def op(root,s):
        flow=active_flow(s,flow_id)
        if not abandon:hold(s,flow,'按做完结束（本人不做了用 --abandon）')
        flow['state']='abandoned' if abandon else 'done';flow['waiting']=False;flow['ended_at']=now();touch(flow)
        event(s,'flow',flow_id,'transition',details=dict(state=flow['state'],station=flow['current']))
        out=dict(flow_id=flow_id,state=flow['state'],current=flow['current'],total=len(flow['stations']),ended_at=flow['ended_at'])
        # R-038: a reminder, not a block. A main line that ends without its topic and opening in the task leaves the opening gate with nothing to check.
        missing=[] if abandon or modules_service.find_module(flow['module']).get('group')!='route' else missing_promotions(s,flow)
        if missing:out['reminders']=missing
        return out
    return mutate(path,expected,op)

def missing_promotions(state,flow):
    from candidates_service import promoted
    task=next((t for t in state['tasks'] if t['id']==flow['task_id']),None) if flow['task_id'] else None
    if task is None:return ['这条主线没有关联写稿任务：选题和开头都没有带进任务，导出门禁查不到开头；用 candidates promote --task <任务ID> 补上']
    stages={stage for stage,o in promoted(task,flow_id=flow['id'])}
    names=dict(topic='选题',hook='开头')
    return [f"本人在流程里选的{names[x]}没有带进任务 {task['id']}：用 candidates promote --stage {x} 补上，门禁才会核对" for x in ('topic','hook') if x not in stages]

def listing(path,include_ended=False):
    """Flows in progress, most recently touched first; --all also lists the closed ones."""
    _,_,s=workspace(path)
    rows=[row(f) for f in s['flows'] if include_ended or f['state']=='active']
    rows.sort(key=lambda x:x['updated_at'],reverse=True)
    return dict(flows=rows,active_count=sum(f['state']=='active' for f in s['flows']),total=len(s['flows']))

def show(path,identifier,all_versions=False):
    _,_,s=workspace(path)
    return dict(flow=view(s,get(s,identifier),all_versions))

CONTEXT_LIMIT=3

def context_view(state):
    """For context: the flows in progress, most recently touched first, each with where it stands and what the host does next."""
    from candidates_service import choice
    active=sorted((f for f in state['flows'] if f['state']=='active'),key=lambda f:f['updated_at'],reverse=True);replaced=replaced_groups(state);items=[]
    private=private_facts(state) if active else []
    for flow in active[:CONTEXT_LIMIT]:
        n=flow['current'];name=flow['stations'][n-1]['name'];fid=flow['id'];once=flow['rhythm']=='once'
        onward='flow end 结束这条流程' if n==len(flow['stations']) else 'flow advance 到下一站'
        groups=[g for g in state['candidate_groups'] if g['flow_id']==fid and g['id'] not in replaced]
        unchosen=[g['id'] for g in groups if g['station']==n and group_status(g)=='open']
        chosen=[dict(group_id=g['id'],station=g['station'],**choice(g)) for g in groups if group_status(g)=='selected']
        if chosen:
            c=chosen[0];said='交给天机挑' if c['delegated'] else '选定了“'+c['label']+'”'
            hint=f"本人已经在候选组 {c['group_id']} 里{said}：candidates show --id {c['group_id']} 读出来，照它合稿（稿件用 workflow add-version 存），再 candidates merge --group {c['group_id']}，然后 {onward}"
        elif unchosen and once:hint=f"一口气的流程不停下来问本人：第{n}站“{name}”的候选组 {'、'.join(unchosen)} 用 candidates select --group <CAND-ID> --delegate 记下由天机挑（这一组要允许交给天机挑，否则仍然要本人自己选），合稿后 candidates merge --item <实际用的候选ID>，再 {onward}"
        elif unchosen:hint=f"停在第{n}站“{name}”等本人选：候选组 {'、'.join(unchosen)} 还没选。本人在网页上点选，或在对话里说了选哪个后用 candidates select 记下原话；不要替本人选"
        elif flow['waiting']:hint=f'停在第{n}站“{name}”等本人拿主意；本人回话后接着做，再 {onward}'
        else:hint=f'接着做第{n}站“{name}”：做完 flow save-station 存成果，'+('直接 ' if once else '给本人看过再 ')+onward
        item=dict(id=fid,module=flow['module'],title=flow['title'],rhythm=flow['rhythm'],current=n,total=len(flow['stations']),station=name,waiting=flow['waiting'],open_groups=unchosen,to_merge=chosen,updated_at=flow['updated_at'],next_action=hint)
        # A fact the person has not cleared for public use must not reach a public draft through a flow's title or an option's name either.
        if private_hits(json.dumps(item,ensure_ascii=False),private):item=dict(id=fid,current=n,total=len(flow['stations']),waiting=flow['waiting'],withheld='标题或候选的称呼里含未获准公开的事实原文，没有带进上下文；用 flow show 读')
        items.append(item)
    out=dict(active_count=len(active),items=items)
    if active:out['next_action']='有进行中的流程：同一件事接着做，不重复开；flow show --id <FLOW-ID> 读各站已经存下的成果'+('；其余的用 flow list 查看' if len(active)>len(items) else '')
    return out

def shrink(view,over):
    """When context is over budget: first each flow down to its ID and position, then fewer flows. The count stays; flow list has the rest."""
    if over() and view['items']:
        view['items']=[{k:i[k] for k in ('id','current','total','waiting')} for i in view['items']];view['truncated']=True
        view['next_action']='flow list 查看进行中的流程'
    while over() and view['items']:view['items'].pop()

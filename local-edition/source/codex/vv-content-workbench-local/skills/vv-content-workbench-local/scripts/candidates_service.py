"""Candidate groups: options the host drafted for one station of a creation flow. The person chooses once, on the workbench page or in the conversation, and that choice is recorded as their confirmation; the host then merges the chosen one into the draft and marks the group merged. Candidates are host drafts: never the person's words, never a source for a personal fact."""
from __future__ import annotations
import copy
import re
from common import *
from state_service import workspace,mutate,event
from schemas import (CANDIDATE_GROUP,CANDIDATE_CONFIRMATION,REOPEN_CONFIRMATION,KEEP_MARKS,check,check_via,confirmed_via,check_group_content,group_status,replaced_groups,open_groups,option_ids,item_ids,picked,method_sets)
import flow_service

FOLDER='marks'
DRAFT_NOTE='候选是宿主生成的草稿，不是本人原话，也不能当本人事实的来源；选定的那个合进稿件后，稿件照常过质量门禁和本人审阅。'
INPUT_KEYS=('id','kind','title','columns','row_columns','sections','extras','allow_delegate','expect','multiple','max_select')
OWNED_KEYS=('selected','delegated','declined','status','history','merged','kept','drafted_by','flow_id','station','replaces')
ONCE_NOTE='一口气流程：本人开流程时已经要求一口气做完，这一组由天机挑'

def get(state,identifier):
    row=next((g for g in state['candidate_groups'] if g['id']==identifier),None)
    require(row is not None,f'候选组 {identifier} 不存在；用 flow show --id <FLOW-ID> 查看这条流程各站的候选组')
    return row

def label(group,option):
    """One option said as a short phrase: an extra by its label, an item by its name, else by where it sits."""
    for e in group['extras']:
        if e['id']==option:return e['label']
    for s in group['sections']:
        for k,item in enumerate(s['items'],1):
            if item['id']==option:
                name=(item.get('name') or '').strip()
                if name:return name
                return f"「{s['name']}」第{k}个" if s['name'].strip() else f'第{k}个'
    return option

def labels(group,options):
    return '、'.join(label(group,o) for o in options)

def choice(group):
    """The choice in force, or None: what the person selected, or that they handed it to the host, or that they want none. A group that allows several picks also says which ones (selected_items)."""
    if group_status(group) not in ('selected','declined','merged'):return None
    last=group['history'][-1];chosen=picked(last)
    out=dict(selected=last['item_id'],delegated=last['delegated'],declined=last['declined'],label=labels(group,chosen) if chosen else ('交给天机挑' if last['delegated'] else '都不要'))
    if group.get('multiple'):out['selected_items']=chosen
    return out

# ---- "kept for comparison" marks: one small file per group, outside the records chain ----
def marks_path(root,group_id):
    return child(root,FOLDER+'/'+group_id+'.json')

def kept_items(root,group):
    """IDs the person ticked to compare, limited to items this group really has; a damaged marks file reads as none and is reported."""
    path=marks_path(root,group['id'])
    if not path.exists():return [],None
    try:
        data=read_json(path);check(data,KEEP_MARKS,'标记');require(data['group_id']==group['id'],'组ID与文件名不一致')
    except WorkbenchError as error:
        return [],f'“留下来比”的标记文件 {FOLDER}/{path.name} 不符合格式（{error}）；标记只能用 candidates keep 写入'
    have={i['id'] for s in group['sections'] for i in s['items']}
    return [i for i in data['kept'] if i in have],None

def remove_marks(root,ids):
    folder=child(root,FOLDER)
    for path in sorted(folder.glob('*.json')) if folder.exists() else []:
        if path.stem in ids:path.unlink()

def view(root,state,group):
    """A group as candidates show returns it: the agreed fields first, then where the choice came from."""
    kept,kept_error=kept_items(root,group);status=group_status(group);chosen=choice(group);replaced=replaced_groups(state).get(group['id'])
    sections=[dict(n=s['n'],name=s['name'],category=s.get('category') or None,lead=copy.deepcopy(s.get('lead',[])),
                   items=[dict(id=i['id'],fields=dict(i['fields']),kept=i['id'] in kept,rows=copy.deepcopy(i.get('rows',[])),name=i.get('name',''),lead=copy.deepcopy(i.get('lead',[])),method_set=i.get('method_set')) for i in s['items']]) for s in group['sections']]
    used_sets=list(dict.fromkeys(i.get('method_set') for s in group['sections'] for i in s['items'] if i.get('method_set')));names=method_sets() if used_sets else {}
    out=dict(id=group['id'],flow_id=group['flow_id'],station=group['station'],kind=group['kind'],title=group['title'],columns=copy.deepcopy(group['columns']),sections=sections,extras=copy.deepcopy(group['extras']),
             allow_delegate=group['allow_delegate'],selected=chosen['selected'] if chosen else None,delegated=bool(chosen and chosen['delegated']),status=status,
             declined=bool(chosen and chosen['declined']),row_columns=list(group['row_columns']),count=sum(len(s['items']) for s in group['sections']),kept_count=len(kept),expect=group['expect'],
             replaces=group['replaces'],replaced_by=replaced,selection=None,merged_item=None,merged_version_id=None,created_at=group['created_at'],drafted_by='host',note=DRAFT_NOTE,
             multiple=bool(group.get('multiple')),max_select=group.get('max_select'),selected_items=chosen.get('selected_items',[chosen['selected']] if chosen['selected'] else []) if chosen else [],merged_items=[],
             method_sets=[dict(id=x,name=names.get(x,x)) for x in used_sets])
    if chosen:
        last=group['history'][-1];turn=find(state['raw_turns'],last['confirmation_ref']);by_rhythm=turn['confirmation']['action']!=CANDIDATE_CONFIRMATION
        out['selection']=dict(label=chosen['label'],confirmation_ref=turn['id'],confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),selected_at=last['created_at'],by_rhythm=by_rhythm)
        if by_rhythm:out['selection']['note']=ONCE_NOTE
    if group['merged']:out.update(merged_item=group['merged']['item_id'],merged_version_id=group['merged']['version_id'],merged_at=group['merged']['merged_at'],merged_items=list(group['merged'].get('item_ids',[group['merged']['item_id']])))
    if kept_error:out['kept_error']=kept_error
    return out

BRIEF_KEYS=('id','flow_id','station','kind','title','allow_delegate','selected','delegated','status','declined','count','expect','replaces','replaced_by','selection','merged_item','merged_version_id','drafted_by','multiple','max_select','selected_items','merged_items')

def brief(shown):
    """A group as write receipts carry it: where it stands, without the candidates' text the host has just sent. candidates show has the whole group."""
    return {k:shown[k] for k in BRIEF_KEYS}

def save(path,expected,flow_id,station,data,replaces=None):
    """Store one group of candidates for a station that has been reached. In a step flow that station is then marked as waiting for the person."""
    require(isinstance(data,dict),'候选组输入必须是JSON对象：kind、title、columns、sections、extras、allow_delegate、expect')
    owned=[k for k in OWNED_KEYS if k in data]
    require(not owned,'候选组输入里不能有 '+'、'.join(owned)+'：选择、委托、合稿和“留下来比”的标记不由宿主写进候选组；关联哪条流程哪一站用 --flow、--station，替代旧的一组用 --replaces')
    unknown=sorted(set(data)-set(INPUT_KEYS))
    require(not unknown,'候选组输入含未知字段：'+'、'.join(unknown))
    data=copy.deepcopy(data);sections=data.get('sections')
    require(isinstance(sections,list) and all(isinstance(s,dict) and isinstance(s.get('items'),list) and all(isinstance(i,dict) for i in s['items']) for s in sections),'sections 要写成列表，每个 section 带 items 列表')
    for index,s in enumerate(sections,1):
        s.setdefault('n',index);s.setdefault('name','')
        for item in s['items']:
            item.setdefault('id',uid('OPT'));item.setdefault('fields',{})
    extras=data.get('extras') or []
    require(isinstance(extras,list) and all(isinstance(e,dict) for e in extras),'extras 要写成列表')
    for e in extras:e.setdefault('id',uid('OPT'))
    require(type(data.get('allow_delegate',False)) is bool,'allow_delegate 取值为 true 或 false：这一组能不能交给天机挑')
    gid=data.get('id') or uid('CAND')
    row=dict(id=gid,flow_id=flow_id,station=station,kind=data.get('kind'),title=str(data.get('title') or '').strip(),columns=data.get('columns') or [],row_columns=data.get('row_columns') or [],sections=sections,extras=extras,
             allow_delegate=data.get('allow_delegate',False),expect=data.get('expect') or None,replaces=replaces,history=[],merged=None,drafted_by='host',created_at=now(),extensions={})
    # Several picks at once only when the group says so (for example uplift: which additions to adopt); otherwise one choice, as before.
    if 'multiple' in data:
        require(type(data['multiple']) is bool,'multiple 取值为 true 或 false：这一组能不能一次选几个')
        if data['multiple']:row['multiple']=True
    if 'max_select' in data:
        require(type(data['max_select']) is int and data['max_select']>=2,'max_select 是最多能选几个，写2以上的整数；不限就不写')
        row['max_select']=data['max_select']
    require(isinstance(row['kind'],str) and re.fullmatch(r'[a-z][a-z0-9_]{0,39}',row['kind']) is not None,'需要 kind（这组候选是什么）：openings、topics、choice、vlog_sets、props、situations、uplift，或别的小写英文短名')
    require(row['title'],'需要 title：一句话说明这组候选，例如“十六法各 3 案，共 48 个开头”')
    # The station is settled inside the transaction (it defaults to the flow's current one); everything else is checked before anything is written.
    check(dict(row,station=station if station is not None else 1),CANDIDATE_GROUP,'候选组');check_group_content(row);reject_secrets(row)
    def op(root,s):
        require(all(g['id']!=gid for g in s['candidate_groups']),'候选组ID已存在')
        flow=flow_service.active_flow(s,flow_id);n=flow_service.station_number(flow,station);row['station']=n
        require(n<=flow['current'],f"还没到第{n}站（现在在第{flow['current']}站）：先 flow advance，再存这一站的候选")
        if replaces:
            old=get(s,replaces)
            require((old['flow_id'],old['station'])==(flow_id,n),f'{replaces} 不是这条流程这一站的候选组，不能被这一组替代')
            require(group_status(old)!='merged' and replaces not in replaced_groups(s),f'{replaces} 已经合稿或已经被替代过，不能再被替代')
        s['candidate_groups'].append(row)
        # One step at a time: candidates on the current station mean the person has something to choose.
        if flow['rhythm']=='step' and n==flow['current']:flow['waiting']=True
        flow_service.touch(flow)
        return dict(group_id=gid,flow_id=flow_id,station=n,kind=row['kind'],sections=len(sections),items=sum(len(x['items']) for x in sections),extras=len(extras),replaces=replaces,flow_waiting=flow['waiting'],drafted_by='host')
    outcome=mutate(path,expected,op);result=outcome['result']
    root,_,saved=workspace(path)
    shown=view(root,saved,get(saved,gid))
    result['group']=brief(shown)
    # The IDs the engine gave the options, in the order they were sent; select and merge take these.
    result['options']=[dict(n=s['n'],name=s['name'],ids=[i['id'] for i in s['items']]) for s in shown['sections']];result['extra_ids']=[e['id'] for e in shown['extras']]
    by_person='本人在网页上点选，或在对话里说了选哪个后用 candidates select --group '+gid+(' --item <候选ID> [--item <候选ID> ...]（这一组可以一次选几个）' if row.get('multiple') else ' --item <候选ID>')+' --quote "<本人原话>" 记下。不要替本人选。'
    once=find(saved['flows'],flow_id)['rhythm']=='once'
    result['next_action']=('一口气的流程不停下来问本人：candidates select --group '+gid+' --delegate 记下由天机挑（引用本人开流程时的原话），合稿后 candidates merge --group '+gid+' --item <实际用的候选ID>。' if once and shown['allow_delegate']
                           else '这一组不允许交给天机挑，一口气的流程里也要本人自己选：'+by_person if once
                           else '这一组已经显示在网页的这一站上，等本人选：'+by_person if result['flow_waiting']
                           else '这一组存在已经走过的第'+str(result['station'])+'站，流程没有因此停下；需要本人选时，'+by_person)
    return outcome

def show(path,identifier):
    root,_,s=workspace(path)
    return dict(group=view(root,s,get(s,identifier)))

def button_words(group,items,delegate):
    """What a click on the workbench page says when the page passes no words of its own. The group ID keeps two clicks on look-alike options from reading as the same sentence."""
    said=labels(group,items) if items else ('交给天机挑' if delegate else '这一组都不要')
    return f"在天机工作台点选：{said}（{group['id']}）"

def as_items(item):
    """--item may be given once or several times; the API takes one ID or a list."""
    if item is None:return []
    items=[item] if isinstance(item,str) else list(item)
    require(all(isinstance(i,str) and i.strip() for i in items),'--item 要写候选的ID')
    require(len(set(items))==len(items),'同一个候选不能选两次')
    return items

def select(path,expected,group_id,item=None,delegate=False,none=False,quote=None,via=None):
    """Record the person's choice in one group: one option (several in a group that allows multiple), "you pick", or "none of these". Only the first choice counts; changing it takes candidates reopen or a new group."""
    items=as_items(item)
    require(bool(items)+bool(delegate)+bool(none)==1,'三选一：--item <候选ID>（本人选定这个；可以多选的组可写几次 --item）、--delegate（本人交给天机挑）、--none（本人说这一组都不要）')
    quote=str(quote or '').strip();via=check_via(via or 'chat')
    reject_secrets(quote)
    def op(root,s):
        from profile_service import confirmation_turn
        group=get(s,group_id);flow=flow_service.get(s,group['flow_id'])
        require(flow['state']=='active',f"这组候选所在的流程已经结束（{flow['state']}），不能再选")
        newer=replaced_groups(s).get(group_id)
        require(newer is None,f'这一组已经被新的一组（{newer}）替代，请在新的一组里选')
        status=group_status(group)
        require(status=='open',f"这一组已经选过了（{(choice(group) or {}).get('label')}）。选择只能做一次；想换，回到对话里跟天机说：本人明确说重开（candidates reopen），或由天机另存一组",6)
        missing=[i for i in items if i not in option_ids(group)]
        require(not missing,f"候选 {'、'.join(missing)} 不在这一组里；用 candidates show --id {group_id} 查看候选的ID")
        multiple=group.get('multiple') is True
        if len(items)>1:
            require(multiple,'这一组只能选一个；要让本人一次选几个，候选组存的时候写 multiple: true')
            extra=[i for i in items if i not in item_ids(group)]
            require(not extra,f"额外选项 {'、'.join(extra)} 只能单独选，不能和候选一起多选")
            require(len(items)<=group.get('max_select',len(items)),f"这一组最多选{group.get('max_select')}个，本人选了{len(items)}个")
        item_id=items[0] if items else None
        require(not delegate or group['allow_delegate'],'这一组不能交给天机挑，要本人自己选一个',6)
        if delegate and not quote and via=='chat' and flow['rhythm']=='once':
            # The person asked for the whole flow in one go; that sentence is the authority, no new words are made up.
            ref=flow['rhythm_ref'];by_rhythm=True
        else:
            words=quote
            if not words:
                require(via=='workbench','需要本人做出这个选择的原话（quote）：本人在对话里怎么说的就原样传进来；助手不能替本人选，也不能替本人说“你决定”',6)
                words=button_words(group,items,delegate)
            ref=confirmation_turn(root,s,words,CANDIDATE_CONFIRMATION,group_id,via=via)['id'];by_rhythm=False
        entry=dict(action='select',item_id=item_id,delegated=bool(delegate),declined=bool(none),confirmation_ref=ref,created_at=now())
        if multiple and items:entry['item_ids']=list(items)
        group['history'].append(entry)
        details=dict(flow_id=flow['id'],station=group['station'],delegated=bool(delegate),declined=bool(none))
        if multiple and items:details['item_ids']=list(items)
        event(s,'candidate_group',group_id,'select',related_id=item_id,confirmation_ref=ref,details=details)
        # Once nothing on the current station is still waiting to be chosen, the next move is the host's.
        if flow['waiting'] and group['station']==flow['current'] and not open_groups(s,flow['id'],flow['current']):flow['waiting']=False
        flow_service.touch(flow)
        out=dict(group_id=group_id,flow_id=flow['id'],station=group['station'],selected=item_id,delegated=bool(delegate),declined=bool(none),label=choice(group)['label'],confirmation_turn_id=ref,by_rhythm=by_rhythm,flow_waiting=flow['waiting'])
        if multiple:out['selected_items']=list(items)
        if not by_rhythm:out['raw_file']='raw/'+ref+'.json'
        return out
    outcome=mutate(path,expected,op);result=outcome['result']
    # Readback: what the committed snapshot and the raw file hold now.
    root,_,saved=workspace(path);group=view(root,saved,get(saved,group_id));turn=find(saved['raw_turns'],result['confirmation_turn_id'])
    result['group']=brief(group);result['confirmed_via']=confirmed_via(turn)
    result['readback']=dict(saved=(group['selected'],group['selected_items'],group['delegated'],group['declined'])==(items[0] if items else None,list(items),bool(delegate),bool(none)),status=group['status'],confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),
                            raw_file_matches=read_json(child(root,'raw/'+turn['id']+'.json'))==turn,revision=saved['revision'])
    result['next_action']=('本人说这一组都不要：按本人的意思接着做（另出一组用 candidates save --replaces '+group_id+'，或直接 flow advance）。' if none
                           else '照这个选择合稿：稿件用 workflow add-version 存，然后 candidates merge --group '+group_id+(' --item <实际用的候选ID>' if delegate else '')+('（本人选了几个：默认全部合进去；只合其中一部分时用 --item 逐个写明，只能是本人选的）' if len(items)>1 else '')+'，再 flow advance 或 flow end。')
    return outcome

def keep(path,group_id,item,remove=False):
    """Tick or untick one candidate as "kept to compare". A page convenience: stored beside the records, not in them, so it never moves the revision."""
    root,_,s=workspace(path);group=get(s,group_id)
    require(any(i['id']==item for x in group['sections'] for i in x['items']),f'候选 {item} 不在这一组里（额外选项不用留下来比）；用 candidates show --id {group_id} 查看候选的ID')
    require(group_status(group)=='open' and group_id not in replaced_groups(s),'这一组已经选定、合稿或被新的一组替代，不用再留下来比')
    kept,_=kept_items(root,group)
    kept=[i for i in kept if i!=item]+([] if remove else [item])
    data=dict(group_id=group_id,kept=kept,updated_at=now());check(data,KEEP_MARKS,'标记')
    write_json(marks_path(root,group_id),data)
    saved,error=kept_items(root,group)
    require(error is None and saved==kept,'标记读回不一致',5)
    return dict(group_id=group_id,item=item,kept=not remove,kept_items=saved)

def reopen(path,expected,group_id,quote,via=None):
    """Open a chosen group again because the person said so in their own words; the earlier choice stays in the history."""
    quote=str(quote or '').strip();via=check_via(via or 'chat')
    require(quote,'重开需要本人明确要换的原话（quote）；助手不能自己把本人选过的推翻',6)
    reject_secrets(quote)
    def op(root,s):
        from profile_service import confirmation_turn
        group=get(s,group_id);flow=flow_service.active_flow(s,group['flow_id']);status=group_status(group)
        require(status in ('selected','declined'),'这一组还没选过，不用重开' if status=='open' else '这一组已经合稿，不能重开；想换就另存一组候选（candidates save），重新选、重新合稿')
        require(group_id not in replaced_groups(s),'这一组已经被新的一组替代，不能重开')
        turn=confirmation_turn(root,s,quote,REOPEN_CONFIRMATION,group_id,via=via)
        group['history'].append(dict(action='reopen',item_id=None,delegated=False,declined=False,confirmation_ref=turn['id'],created_at=now()))
        event(s,'candidate_group',group_id,'transition',confirmation_ref=turn['id'],details=dict(state='open',flow_id=flow['id'],station=group['station']))
        if flow['rhythm']=='step' and group['station']==flow['current']:flow['waiting']=True
        flow_service.touch(flow)
        return dict(group_id=group_id,status='open',confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',confirmed_via=via,flow_waiting=flow['waiting'])
    return mutate(path,expected,op)

def merge(path,expected,group_id,item=None,version_id=None):
    """Mark a group merged once the chosen candidate is in the draft. Only what the person chose can be merged; when they handed the choice over, the host states which one it used. In a group that allows several picks, all the chosen ones are merged unless --item names the part actually used (only from what the person chose)."""
    items=as_items(item)
    def op(root,s):
        group=get(s,group_id);flow=flow_service.active_flow(s,group['flow_id']);status=group_status(group)
        require(status=='selected',dict(open='这一组本人还没选，也没有交给天机挑，不能标成已合稿：等本人在网页上选，或把本人在对话里的选择用 candidates select 记下',
                                        declined='本人说这一组都不要，不能标成已合稿',merged='这一组已经标过合稿').get(status,''),6)
        last=group['history'][-1];multiple=group.get('multiple') is True;chosen=picked(last)
        require(multiple or len(items)<=1,'这一组只能合一个候选')
        if last['delegated']:
            require(items,'本人把这一组交给天机挑：合稿时用 --item 写明实际用的是哪个候选')
            missing=[i for i in items if i not in option_ids(group)]
            require(not missing,f"候选 {'、'.join(missing)} 不在这一组里")
            require(len(items)==1 or set(items)<=set(item_ids(group)),'额外选项只能单独合')
            require(len(items)<=group.get('max_select',len(items)),f"这一组最多选{group.get('max_select')}个")
            used=items
        else:
            stray=[i for i in items if i not in chosen]
            require(not stray,f"本人选定的是 {'、'.join(chosen)}（{labels(group,chosen)}），合稿只能用本人选的；要换先让本人明确说重开",6)
            used=items or chosen
        require(version_id is None or any(v['id']==version_id for t in s['tasks'] for v in t['versions']),f'稿件版本 {version_id} 不存在；合稿后的稿件先用 workflow add-version 存')
        group['merged']=dict(item_id=used[0],version_id=version_id,merged_at=now())
        if multiple:group['merged']['item_ids']=list(used)
        details=dict(state='merged',flow_id=flow['id'],station=group['station'],version_id=version_id)
        if multiple:details['item_ids']=list(used)
        event(s,'candidate_group',group_id,'transition',related_id=used[0],details=details)
        flow_service.touch(flow)
        out=dict(group_id=group_id,status='merged',merged_item=used[0],label=labels(group,used),delegated=last['delegated'],version_id=version_id)
        if multiple:out['merged_items']=list(used)
        return out
    return mutate(path,expected,op)

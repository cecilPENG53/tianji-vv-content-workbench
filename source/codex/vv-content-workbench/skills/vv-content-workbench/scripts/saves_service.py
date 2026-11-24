"""Save box (R-013): things the person saw and nodded to keep. Light to put in, findable later, brought into writing as guidance only; an entry that was actually used is proposed for the learning library."""
from __future__ import annotations
from common import *
from state_service import workspace,mutate,active,scope_matches,scope_values
from schemas import SAVE,SAVE_TAG_TYPES,SAVE_CONFIRMATION,SAVE_GIST_LIMIT,check,check_via,confirmed_via,platform_name,has_content
from retrieval_service import materialize,tokens

RULE='收藏是别人的内容，只作写作指导：借鉴角度、结构和手法，不逐字进稿（连续24字及以上会被门禁拦截），不列入evidence_refs，不写成本人经历。'
USED_ACTION='实际用了哪条收藏，就在 workflow add-version 的输入里写 "save_refs":["<SAVE-ID>"]，并告诉本人这篇参考了哪几条。'
PROMOTE_ACTION='suggest_promote 为 true 的收藏已经用进过稿件：向本人提议升格为学习条目，saves show --id <SAVE-ID> 读原文，按学习库流程拆解并经本人确认后 learning save（输入里写 "from_save":"<SAVE-ID>"）；本人不要就不做。'
# Personal use only: stored and used to help this person write, never public. Not asked about; someone else's content needs the learning library and its own consent to go further.
PERSONAL_ONLY=dict(store_allowed=True,use_for_personalization=True,use_in_public_content=False)
USES=['analysis','personalization']
BRING_LIMIT=3
EXCERPT_CHARS=160
LIST_LIMIT=50
LABELS={**{label:kind for kind,label in SAVE_TAG_TYPES.items()},**{kind:kind for kind in SAVE_TAG_TYPES}}
# Words that tie a module to tags and gists, so "hooks" finds a save tagged 开头钩子 without a query.
TASK_HINTS=dict(hooks=['钩子','开头'],topics=['选题'],title=['标题'],cover=['封面'],writing=['文案','口播','正文','结构'],script=['脚本','口播'],rewrite=['润色','改写'],storyboard=['分镜','镜头'],shoot=['拍摄'],
                benchmark=['拆解','对标'],imitation=['仿写'],secondary_creation=['二创'],hotspot=['热点'],hotspots=['热点'],launch=['起号'],review=['复盘'],positioning=['定位','人设'],content_brief=['简报'])

def parse_tag(raw):
    """{"type":"topic","value":"开头钩子"} or "题材:开头钩子" -> a stored tag; a platform tag takes the platform's canonical name."""
    if isinstance(raw,dict):kind,value=raw.get('type'),raw.get('value')
    else:
        kind,separator,value=str(raw).replace('：',':').partition(':')
        require(separator,'标签写成“类型:内容”，类型是题材、手法、平台、情绪之一，例如 题材:开头钩子')
    kind=LABELS.get(str(kind).strip());value=str(value or '').strip()
    require(kind is not None and value,'标签类型只能是题材、手法、平台、情绪（topic、technique、platform、emotion），内容不能为空')
    return dict(type=kind,value=platform_name(value) if kind=='platform' else value)

def labels(tags):return [SAVE_TAG_TYPES[t['type']]+':'+t['value'] for t in tags]
def strong(terms):
    """Two-character and longer terms decide a match; single characters only when the query has nothing longer."""
    return {t for t in terms if len(t)>1} or terms
def original(state,row):return next((e['excerpt'] for e in state['evidence'] if e['evidence_id']==row['evidence_id']),'')
def near_text(row):return ' '.join([row['gist'],*(t['value'] for t in row['tags']),row['origin'] or '',row['author_or_owner'] or ''])

def usage(state):
    """save ID -> saved versions that recorded using it."""
    used={}
    for t in state['tasks']:
        for v in t['versions']:
            for sid in v.get('save_refs',[]):used.setdefault(sid,[]).append(dict(task_id=t['id'],version_id=v['id']))
    return used

def promoted(state):
    """save ID -> learning entry made from it."""
    return {tag:r['id'] for r in state['references'] if 'VV-LEARNING' in r['topic_tags'] for tag in r['topic_tags'] if tag.startswith('SAVE-')}

def promote_action(sid):
    return (f'这条收藏已经用进过稿件，可以向本人提议升格为学习条目：先 saves show --id {sid} 读原文，按学习库流程拆解给本人看；本人说“收藏”并给出三维授权后，'
            f'用 interview append-turn 追加确认原话（confirmation={{action:save_learning,target_id:<LRN-ID>}}），再 learning save --input <learning.json>，输入里写 "from_save":"{sid}"（原文、出处、来源方式沿用这条收藏）。升格不会自动完成，本人不要就不做')

def view(state,row,used,up):
    uses=used.get(row['id'],[]);learning=up.get(row['id']);on=active(state,'saves',row)
    out=dict(id=row['id'],gist=row['gist'],tags=labels(row['tags']),platform=row['platform'],origin=row['origin'],author_or_owner=row['author_or_owner'],access_mode=row['access_mode'],viewed_scope=row['viewed_scope'],
             created_at=row['created_at'],active=on,permitted_uses=list(USES),use_count=len(uses),used_in=uses,promoted_to=learning,suggest_promote=on and bool(uses) and learning is None)
    if out['suggest_promote']:out['promote_next_action']=promote_action(row['id'])
    return out

def add(path,expected,data):
    """Keep one thing the person nodded to: their confirming words (snapshot row and raw file), the original text as a reference_content evidence file, and the save row with its gist and tags."""
    text=str(data.get('text') or '').strip();gist=str(data.get('gist') or '').strip();quote=str(data.get('quote') or '').strip()
    require(has_content(text),'只有链接没有内容不能存：请贴出原文或摘录，或由宿主如实转述实际看到的内容（text）',4)
    require(gist,'需要一句话要点（gist）：存之前先把你理解的要点说给本人听')
    require(len(gist)<=SAVE_GIST_LIMIT,f'一句话要点最长{SAVE_GIST_LIMIT}字；更长的理解写不进要点，原文已经完整保存')
    tags=[]
    for raw in data.get('tags') or []:
        tag=parse_tag(raw)
        if not any(t['type']==tag['type'] and t['value'].casefold()==tag['value'].casefold() for t in tags):tags.append(tag)
    require(3<=len(tags)<=5,f'需要3到5个标签（题材、手法、平台、情绪），现在是{len(tags)}个')
    mode=data.get('access_mode') or 'user_supplied'
    require(mode in ('user_supplied','host_reported'),'来源方式只能是 user_supplied（本人给的文字）或 host_reported（宿主对截图、网页的转述）',4)
    scope=str(data.get('viewed_scope') or '').strip() or None
    require(mode!='host_reported' or scope,'宿主转述的内容要写明实际看到的范围（viewed_scope），例如“截图一张，只有正文前半段”；没看全不能当成看全',4)
    platforms=[platform_name(p) for p in scope_values(data.get('platform') or '')] or [t['value'] for t in tags if t['type']=='platform']
    platform='*' if not platforms or '*' in platforms else '/'.join(dict.fromkeys(platforms))
    origin=str(data.get('origin') or '').strip() or None;author=str(data.get('author_or_owner') or '').strip() or None
    require(quote,'需要本人点头的那句原话（quote），短到“好”“存”也可以；没有本人点头不能入库',6)
    via=check_via(data.get('via') or 'chat')
    sid=data.get('id') or uid('SAVE');check(sid,SAVE['properties']['id'],'收藏ID')
    reject_secrets(dict(text=text,gist=gist,tags=tags,origin=origin,author=author,quote=quote,scope=scope))
    def op(root,s):
        from profile_service import confirmation_turn
        require(all(x['id']!=sid for x in s['saves']),'收藏ID已存在')
        same=next((x['id'] for x in s['saves'] if x['content_hash']==digest(text) and active(s,'saves',x)),None)
        require(same is None,f'这段内容已经收藏过（{same}）；要改要点或标签，先 privacy disable 停用旧的再存')
        turn=confirmation_turn(root,s,quote,SAVE_CONFIRMATION,sid,scope={**PERSONAL_ONLY,'consent_event_id':None},via=via)
        source=materialize(root,s,sid,text,'reference_content','全文' if mode=='user_supplied' else '宿主转述：'+scope,'收藏箱原文',mode,list(USES),digest(text),origin)
        s['saves'].append(dict(id=sid,gist=gist,tags=tags,platform=platform,origin=origin,author_or_owner=author,access_mode=mode,viewed_scope=scope,evidence_id=source['evidence_id'],content_hash=source['content_hash'],
                               confirmation_ref=turn['id'],permissions={**PERSONAL_ONLY,'consent_event_id':turn['id']},created_at=now(),extensions={}))
        return dict(save_id=sid,confirmation_turn_id=turn['id'],raw_file='raw/'+turn['id']+'.json',confirmed_via=via,evidence_id=source['evidence_id'],original_file=source['snapshot_ref'])
    outcome=mutate(path,expected,op);result=outcome['result']
    # Readback receipt: what the committed snapshot and the files actually hold now.
    root,_,saved=workspace(path)
    row=find(saved['saves'],sid);turn=find(saved['raw_turns'],result['confirmation_turn_id'])
    result['save']=view(saved,row,usage(saved),promoted(saved))
    result['readback']=dict(saved=True,confirmation_saved=turn['confirmation']==dict(action=SAVE_CONFIRMATION,target_id=sid),confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn),raw_file_matches=read_json(child(root,result['raw_file']))==turn,
                            original_saved=child(root,result['original_file']).read_text(encoding='utf-8')==text,original_characters=len(text),
                            permissions={k:row['permissions'][k] for k in PERSONAL_ONLY},revision=saved['revision'])
    result['note']='按仅个人使用保存：可用于帮本人写作，不进公开稿。'+RULE
    return outcome

def tags_match(row,wanted):
    """Every wanted tag must be on the save: "题材:开头钩子" matches that exact tag, a bare word matches any tag value containing it."""
    have={(t['type'],t['value'].casefold()) for t in row['tags']}
    for raw in wanted:
        kind,separator,value=str(raw).replace('：',':').partition(':')
        kind=LABELS.get(kind.strip()) if separator else None
        if kind:
            value=value.strip()
            if (kind,(platform_name(value) if kind=='platform' else value).casefold()) not in have:return False
        elif not any(str(raw).strip().casefold() in value for _,value in have):return False
    return True

def listing(path,query='',tags=None,platform=None,include_inactive=False,limit=LIST_LIMIT):
    """What is in the save box, newest first; with a query, best match first. Filters: words (gist, tags, origin, original text), tags, platform."""
    require(type(limit) is int and 1<=limit<=200,'limit范围1—200')
    _,_,s=workspace(path);used=usage(s);up=promoted(s);terms=strong(tokens(query or ''));rows=[]
    for row in s['saves']:
        item=view(s,row,used,up)
        if not include_inactive and not item['active']:continue
        if platform and not scope_matches(row['platform'],platform,True):continue
        if tags and not tags_match(row,tags):continue
        if terms:
            near=terms&tokens(near_text(row));far=terms&tokens(original(s,row))
            if not near and not far:continue
            item['match']=dict(score=2*len(near)+len(far-near),matched=sorted(near|far))
        rows.append(item)
    rows.sort(key=lambda x:x['created_at'],reverse=True)
    if terms:rows.sort(key=lambda x:-x['match']['score'])
    views=[view(s,row,used,up) for row in s['saves']]
    out=dict(items=rows[:limit],count=len(rows),total=len(views),active_count=sum(v['active'] for v in views),filters=dict(query=query or '',tags=list(tags or []),platform=platform_name(platform) if platform else None,include_inactive=include_inactive),
             suggest_promote=[v['id'] for v in views if v['suggest_promote']],matching='词项和中文双字片段匹配要点、标签、出处和原文，不是语义检索；没搜到可以换个说法或只按标签、平台筛')
    if len(rows)>limit:out['truncated']=True
    return out

def show(path,identifier):
    _,_,s=workspace(path)
    row=next((x for x in s['saves'] if x['id']==identifier),None)
    require(row is not None,f'收藏 {identifier} 不存在；用 saves list 查看现有收藏的ID')
    turn=find(s['raw_turns'],row['confirmation_ref'])
    return dict(**view(s,row,usage(s),promoted(s)),tag_details=row['tags'],text=original(s,row),evidence_id=row['evidence_id'],content_hash=row['content_hash'],
                confirmation=dict(turn_id=turn['id'],confirmed_by=turn['raw_text'],confirmed_via=confirmed_via(turn)),permissions=row['permissions'],rule=RULE)

def relevant(state,task_type,platform,query,budget,limit=BRING_LIMIT):
    """The two or three saves worth bringing into this piece, by platform, tags and word overlap; returns rows and characters used. Every row is guidance only."""
    terms=strong(tokens(query or ''));hints=TASK_HINTS.get(task_type,[]);used=usage(state);up=promoted(state);ranked=[]
    for row in state['saves']:
        if not active(state,'saves',row) or (platform and not scope_matches(row['platform'],platform,True)):continue
        text=near_text(row);body=original(state,row)
        near=terms&tokens(text);far=terms&tokens(body);hint=[h for h in hints if h in text]
        named=bool(platform) and '*' not in scope_values(row['platform'])
        score=2*len(near)+len(far-near)+3*bool(hint)
        if not score and not named:continue
        ranked.append((score+named,row,body,sorted(near|far)+['模块:'+h for h in hint]+(['平台:'+platform_name(platform)] if named else [])))
    ranked.sort(key=lambda x:x[1]['created_at'],reverse=True);ranked.sort(key=lambda x:-x[0])
    rows=[];bodies=[]
    for _,row,body,reason in ranked[:limit]:
        uses=used.get(row['id'],[])
        rows.append(dict(source_id=row['id'],gist=row['gist'],tags=labels(row['tags']),platform=row['platform'],origin=row['origin'],usage='guidance_only',excerpt='',match_reason=reason,use_count=len(uses),suggest_promote=bool(uses) and row['id'] not in up))
        bodies.append(body)
    size=lambda:len(json.dumps(rows,ensure_ascii=False)) if rows else 0
    # The gist is the payload; rows that do not fit even without an excerpt are left out, least relevant first.
    while rows and size()>budget:rows.pop();bodies.pop()
    if rows:
        share=min(EXCERPT_CHARS,(budget-size())//len(rows))
        for item,body in zip(rows,bodies):
            item['excerpt']=body[:share] if share>=40 else ''
            while item['excerpt'] and size()>budget:item['excerpt']=item['excerpt'][:-20]
    return rows,size()

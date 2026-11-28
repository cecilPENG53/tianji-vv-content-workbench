"""Permission-first lexical retrieval and materialized read receipts."""
from __future__ import annotations
import copy
import re
from common import *
from state_service import workspace,mutate,active,effective_scope,effective_permissions,effective_uses,scope_matches,platform_profile,private_facts,private_hits
from schemas import PLATFORMS,canonical_platform,platform_name

import knowledge_source

def packaged_methods():
    """Methods from knowledge/index.json; they follow module and platform routes."""
    return read_json(SKILL/'knowledge/index.json')['methods']

def methods():
    """Packaged methods, plus in the local edition the bundled export segments (LKB-, see knowledge_source), plus the sections of the original method packages (A-, R-040)."""
    return packaged_methods()+knowledge_source.sections()+knowledge_source.family_sections()

SLICED=('bundled_local_export','original_package','example')

def retired():
    """R-040: IDs of the rewritten first batch (M07-M11) and the original package sections they now point to."""
    return read_json(SKILL/'knowledge/index.json').get('retired',{}).get('methods',{})

def method_uses(row):
    """What reading a method may be used for. Examples and cases from an original package are someone else's teaching material: guidance only, never public text (R-040)."""
    return ['analysis','personalization'] if row.get('source_type')=='example' else ['analysis','public_content','personalization']

def read_method(mid,_row=None,_files=None):
    """One method body, checked against the index hash. _row skips the lookup and _files caches file bytes, for callers that read many methods (doctor, search).
    A retired ID (M07-M11) reads the original section it points to, marked retired_from."""
    import family
    row=_row or next((x for x in methods() if x['id']==mid),None)
    if row is None and mid in retired():
        return {**read_method(retired()[mid]),'retired_from':mid}
    require(row is not None,'方法ID不存在')
    cache=_files if _files is not None else {}
    if row['file'] not in cache:cache[row['file']]=(family.family_file(row['file']) if row['file'].startswith(family.PREFIX) else child(SKILL,row['file'])).read_bytes()
    data=cache[row['file']]
    require(digest(data)==row['sha256'],'方法正文与索引哈希不符；请重新构建版本',5)
    if row.get('source_type') in SLICED:
        text=data.decode('utf-8-sig')
        require(0<=row['start']<row['end']<=len(text),'本地分段索引越界',5)
        where=row['file'][len(family.PREFIX):] if row['file'].startswith(family.PREFIX) else row['file']
        return {**row,'body':text[row['start']:row['end']].strip(),'locator':where+f"：第{row['line_start']}—{row['line_end']}行"}
    parts=re.split(r'(?=^## )',data.decode('utf-8-sig'),flags=re.MULTILINE)
    body=next((s for s in parts if s.splitlines() and s.splitlines()[0]=='## '+row['heading']),None)
    require(body is not None,'方法章节不存在',5)
    return {**row,'body':body.strip()}

def tokens(text):
    terms=re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]',text.lower())
    for part in re.findall(r'[\u4e00-\u9fff]+',text): terms += [part[i:i+2] for i in range(len(part)-1)]
    return set(terms)

def weights(preset='general'):
    config=read_json(SKILL/'assets/source-weights.json')
    for row in config['presets'].values():
        require(abs(sum(row.values())-1)<1e-9,'权重之和须为1')
        for k,v in row.items(): require(config['ranges'][k][0]<=v<=config['ranges'][k][1],'权重越界')
    require(preset in config['presets'],'未知权重preset')
    return config['presets'][preset]

# family: an original method package (R-040). It ranks after the platform and general methods of the same score, so VV's own method cards are not pushed out by a long package.
ROUTE_RANK=dict(platform=0,borrowed=0,any=0,general=1,bundled=1,family=1.5,module_fallback=2)

def phrase_bonus(query,body):
    """Local edition: a body that contains the whole query gets 8 extra points, so an exact phrase in a long export segment ranks above scattered single characters."""
    return 8 if knowledge_source.LOCAL and query.strip() and query.strip().lower() in body.lower() else 0

def featured(task_type):
    """Rank of a method on its route's featured list (routes.json, optional): method ID -> position. Featured methods come first among equal scores, so a route that spans several documents (hooks: the opening formulas and the sixteen methods) shows its key cards within the card limit. Routes without the list keep the plain order."""
    if not task_type:return {}
    row=read_json(SKILL/'knowledge/routes.json').get(task_type) or {}
    return {mid:i for i,mid in enumerate(row.get('featured',[]))}

def platform_route(state,platform):
    """Which method documents a registered platform reads from: the knowledge route of its confirmed profile, else the built-in default. None for a platform outside the registry."""
    name=canonical_platform(platform)
    if not name: return None
    profile=platform_profile(state,name) if state else None
    route=profile['fields']['knowledge_route'] if profile else PLATFORMS[name]
    return dict(platform=name,documents=list(route['documents']),borrowed_from=route['borrowed_from'],note=route['note'],source='platform_profile' if profile else 'default')

def routed_methods(task_type,platform,state=None):
    """Packaged methods for a module and platform as [(method,route label)], plus the platform route used.
    A registered platform gets the documents on its route (platform, or borrowed when the route is another platform's) and the documents no platform owns (general).
    When that leaves a module with nothing, its platform-neutral methods are given as module_fallback. Other platforms keep the plain rule: methods for that platform or for all."""
    routes=read_json(SKILL/'knowledge/routes.json')
    require(task_type is None or task_type in routes,'任务未注册')
    wanted=set(routes[task_type]['documents']) if task_type else None
    route=platform_route(state,platform) if platform else None
    owned={d for row in PLATFORMS.values() for d in row['documents']}
    chosen=[];fallback=[]
    # R-040: a module's original package joins its route by task type (the core sections: the entry and what it links to), not by document.
    family=[m for m in knowledge_source.family_sections() if m['core'] and task_type in m['tasks']] if task_type else []
    for m in packaged_methods()+family:
        if wanted is not None and m['document_id'] not in wanted and not m['id'].startswith('A-'): continue
        if m['id'].startswith('A-'): chosen.append((m,'family'))
        elif not platform: chosen.append((m,'any'))
        elif route is None:
            if m['platform'] in ('*',platform): chosen.append((m,'general' if m['platform']=='*' else 'platform'))
        elif m['document_id'] in route['documents']: chosen.append((m,'borrowed' if route['borrowed_from'] else 'platform'))
        elif m['platform']=='*' and m['document_id'] in owned: fallback.append((m,'module_fallback'))
        elif m['platform']=='*': chosen.append((m,'general'))
    return chosen or fallback,route

def register(path,expected,data):
    def op(root,s):
        row=copy.deepcopy(data)
        require(row['path'] is not None and Path(row['path']).parts[0]=='knowledge-local','知识源必须在knowledge-local内',4)
        body=child(root,row['path']).read_text(encoding='utf-8-sig')
        reject_secrets(body)
        require(row['source_version']==digest(body),'知识版本必须等于正文哈希')
        s['references'].append(row)
        return dict(source_id=row['id'],chars=len(body))
    return mutate(path,expected,op)

def permitted(state,row,public=True):
    perm=effective_permissions(state,row)
    return active(state,'references' if 'path' in row else 'facts',row) and perm['store_allowed'] and perm['use_for_personalization'] and (not public or perm['use_in_public_content'])

def local_sources(root,state,public=True):
    out=[]
    for r in state['references']:
        if not r['enabled'] or not permitted(state,r,public) or not r['path']: continue
        body=child(root,r['path']).read_text(encoding='utf-8-sig')
        require(digest(body)==r['source_version'],'本地知识已修改；请以新ID重新登记版本',5)
        out.append((r,body))
    return out

def source_uses(row,state=None):
    perm=effective_permissions(state,row) if state else row['permissions'];uses=['analysis']
    if perm['use_in_public_content']: uses.append('public_content')
    if perm['use_for_personalization']: uses.append('personalization')
    return uses

def index(path):
    root,_,s=workspace(path)
    rows=[dict(source_id=r['id'],source_version=r['source_version'],terms=sorted(tokens(body))) for r,body in local_sources(root,s,public=False)]
    value=dict(state_revision=s['revision'],documents=rows)
    write_json(child(root,'indexes/knowledge.json'),value)
    return dict(indexed=len(rows),state_changed=False)

def share(ranked,limit):
    """The first `limit` candidates in rank order, with the teacher's packages (A-) holding at most half of them, so a package of a thousand sections cannot crowd VV's own methods and the person's synced library out of a search. Places left over go back to the packages (R-040)."""
    cap=max(1,limit//2);out=[];held=[]
    for row in ranked:
        if len(out)>=limit:break
        if row['source_id'].startswith('A-') and sum(r['source_id'].startswith('A-') for r in out)>=cap:held.append(row);continue
        out.append(row)
    out+=held[:limit-len(out)]
    return sorted(out,key=ranked.index)

def search(task,platform='',query='',limit=5,path=None,_all=False):
    """Ranked candidates, at most limit of them. _all is for bundle only: already-read evidence is matched against every candidate, so a method read earlier is not dropped for ranking below the first 30 (the synced library adds over a hundred documents)."""
    require(type(limit) is int and 1<=limit<=30,'limit范围1—30')
    routes=read_json(SKILL/'knowledge/routes.json')
    require(task in routes,'任务未注册')
    terms=tokens(query); ranked=[]; files={}
    root,s=workspace(path)[::2] if path else (None,None)
    routed,route=routed_methods(task,platform,s)
    # The whole original package of a module (not only its entry) is a candidate for that module's tasks, so a section the host read is found again by bundle.
    rows=routed+[(m,'family') for m in knowledge_source.family_sections() if not m['core'] and task in m['tasks']]+[(m,'family' if m['id'].startswith('A-') else 'bundled') for m in knowledge_source.query_sections(terms)]
    seen=set()
    for m,label in rows:
        if m['id'] in seen:continue
        seen.add(m['id'])
        data=read_method(m['id'],m,files); body=data['body']; matched=terms & tokens(m['heading']+' '+ ' '.join(m['keywords'])+' '+body)
        score=len(matched)+2*len(terms & tokens(m['heading']))+phrase_bonus(query,body)
        if score or not terms:
            ranked.append(dict(source_id=m['id'],source_version=m['version'],heading=m['heading'],document_id=m['document_id'],score=score,locator=data.get('locator',m['heading']),source_file=m['file'],match_reason=sorted(matched),applicability='matched' if score else 'generic_fallback',permitted_uses=method_uses(m),read=False,route=label))
    if path:
        # Candidates only need analysis/personalization consent; public reuse is decided per use via permitted_uses.
        for r,body in local_sources(root,s,public=False):
            if platform and not scope_matches(r['platform'],platform,True): continue
            matched=terms & tokens(body)
            if matched: ranked.append(dict(source_id=r['id'],source_version=r['source_version'],heading=r['title'],document_id=r['id'],score=len(matched),locator='全文',match_reason=sorted(matched),applicability='matched',permitted_uses=source_uses(r,s),read=False,route='local'))
    first=featured(task);last=len(first)
    ranked.sort(key=lambda x:(-x['score'],first.get(x['source_id'],last),ROUTE_RANK.get(x['route'],1),x['source_id']))
    status='matched' if any(x['score'] for x in ranked) else ('generic_fallback' if ranked else 'no_match')
    shown=ranked if _all else share(ranked,limit)
    corpus,fields=knowledge_source.search_fields(terms,tokens)
    receipt=dict(id=uid('RETRIEVAL'),query=query,filters=dict(task_type=task,platform=platform,public_only=False),corpus_version=corpus,returned_ids=[r['source_id'] for r in shown],read_ids=[],excluded_reasons=['未启用、已停用、未获准个性化使用或不匹配平台的源不入候选','无公开授权的源可入候选但permitted_uses不含public_content，不能逐字进入公开稿'],degraded=not ranked,created_at=now())
    return dict(status=status,candidates=shown,platform_route=route,retrieval_receipt=receipt,read_ids=[],degraded=not ranked,**fields)

def materialize(root,state,source_id,body,source_type,locator,used_for,mode,permitted_uses,version,origin=None,published_at=None):
    require(body.strip() and locator.strip() and used_for.strip(),'正文、定位与用途不能为空')
    reject_secrets(body)
    eid=uid('E'); content_hash=digest(body)
    e=dict(evidence_id=eid,source_type=source_type,source_id=source_id,snapshot_ref='evidence/'+eid+'.txt',locator=locator,excerpt=body,content_hash=content_hash,accessed_at=now(),access_mode=mode,verification_state={'local':'verified_local','user_supplied':'user_supplied','host_reported':'host_reported','legacy':'legacy_unverified'}[mode],permitted_uses=permitted_uses,used_for=used_for,receipt_ref='receipts/read-'+eid+'.json',origin=origin,published_at=published_at,source_version=version,low_trust=True,extensions={})
    write_bytes(child(root,e['snapshot_ref']),body.encode('utf-8'),True)
    receipt={k:e[k] for k in ('evidence_id','source_id','content_hash','accessed_at','access_mode','verification_state')}
    write_json(child(root,e['receipt_ref']),receipt,True)
    require(child(root,e['snapshot_ref']).read_text(encoding='utf-8')==body,'来源读回失败',5)
    state['evidence'].append(e)
    return e

READ_MANY_LIMIT=10

def read(path,expected,source_id,locator,used_for):
    return mutate(path,expected,lambda root,s:read_one(root,s,source_id,locator,used_for))

def read_many(path,expected,reads):
    """R-037: several sources read in one commit, so a host reading a few method sections at once does not race itself on the revision. All or nothing."""
    require(isinstance(reads,list) and 0<len(reads)<=READ_MANY_LIMIT and all(isinstance(r,dict) for r in reads),f'reads 写成列表，1到{READ_MANY_LIMIT}条，每条 {{"source_id":…,"locator":…,"used_for":…}}')
    for r in reads:
        unknown=sorted(set(r)-{'source_id','locator','used_for'})
        require(not unknown and all(isinstance(r.get(k),str) and r[k].strip() for k in ('source_id','locator','used_for')),'每条要有 source_id、locator、used_for 三个文字字段'+('，不认识：'+'、'.join(unknown) if unknown else ''))
    keys=[(r['source_id'],r['locator']) for r in reads]
    require(len(set(keys))==len(keys),'同一个来源的同一处不要读两次')
    return mutate(path,expected,lambda root,s:dict(read=[read_one(root,s,r['source_id'],r['locator'],r['used_for']) for r in reads],count=len(reads)))

def read_one(root,s,source_id,locator,used_for):
    m=next((m for m in methods() if m['id']==source_id),None)
    if m:
        data=read_method(source_id)
        require(locator in ('全文',data['heading'],data.get('locator')),'方法定位不匹配')
        # The local edition records which packaged file the excerpt came from; the original keeps origin empty as before.
        return materialize(root,s,source_id,data['body'],'method',data.get('locator',data['heading']),used_for,'local',method_uses(m),data['version'],data['file'] if knowledge_source.LOCAL or data['file'].startswith('family:') else None)
    raw=next((r for r in s['raw_turns'] if r['id']==source_id),None)
    if raw:
        require(raw['kind']!='assistant_question','问题不属于本人证据')
        perm=effective_scope(s,raw); uses=['analysis']
        if perm['use_for_personalization']: uses.append('personalization')
        if perm['use_in_public_content']: uses.append('public_content')
        return materialize(root,s,source_id,raw['raw_text'],'personal',locator,used_for,'local',uses,'raw-v1')
    r=find(s['references'],source_id)
    require(r['enabled'] and active(s,'references',r),'知识源已停用',4)
    require(r['path'],'远程链接需要实际正文读取回执',4)
    body=child(root,r['path']).read_text(encoding='utf-8-sig')
    require(digest(body)==r['source_version'],'知识源已变化，请登记新版本',5)
    require(locator=='全文','本地源目前支持全文定位；引用时注明具体段落')
    uses=source_uses(r,s)
    remote_method=r['extensions'].get('remote_library_id')=='VV-FEISHU'
    return materialize(root,s,source_id,body,'method' if remote_method else 'reference_content',locator,used_for,'host_reported' if remote_method else 'local',uses,r['source_version'],r['origin'])

def ingest(path,expected,data):
    def op(root,s):
        require(data['access_mode'] in ('user_supplied','host_reported'),'外部适配器不能自行声称独立核验',4)
        require(data['source_type'] in ('external_fact','reference_content','method'),'个人事实只能来自本人原始资料')
        require(data.get('read_scope')=='body','搜索摘要不能成为正文证据',4)
        require(data.get('store_allowed') is True,'未获准存储外部摘录',4)
        return materialize(root,s,data['source_id'],data['body'],data['source_type'],data['locator'],data['used_for'],data['access_mode'],data['permitted_uses'],data.get('source_version','host-snapshot'),data.get('origin'),data.get('published_at'))
    return mutate(path,expected,op)

def personal_context(state,platform,purpose,task_id=None,query='',budget=None,public=True):
    from schemas import validate
    validate(state)
    budget=budget or state['settings']['context_budget']; require(budget>=1024,'上下文预算至少1024字符')
    terms=tokens(query)
    facts=[f for f in state['facts'] if permitted(state,f,public)]
    facts.sort(key=lambda f:(-(10 if f['kind'] in ('product','audience') else 0)-len(tokens(f['text']) & terms),f['id']))
    prefs=[p for p in state['preferences'] if p['status']=='active' and active(state,'preferences',p) and scope_matches(p['platform'],platform,True) and scope_matches(p['purpose'],purpose) and effective_permissions(state,p)['use_for_personalization'] and (not public or effective_permissions(state,p)['use_in_public_content'])]
    position=next((p for p in state['positionings'] if p['id']==state['active_positioning_id']),None)
    permitted_sources={r['id'] for r in state['raw_turns'] if effective_scope(state,r)['use_for_personalization'] and (not public or effective_scope(state,r)['use_in_public_content'])} | {e['evidence_id'] for e in state['evidence'] if 'personalization' in effective_uses(state,e) and (not public or 'public_content' in effective_uses(state,e))}
    withheld=[]
    if position and (not set(position['evidence_refs'])<=permitted_sources or not set(position['fields']['credibility'])<={f['id'] for f in facts}):
        position=None;withheld.append(dict(part='active_positioning',reason='定位引用的原话或事实这次不能用（没有授权个性化'+('或公开' if public else '')+'，或已停用）'))
    task=find(state['tasks'],task_id) if task_id else None
    if task: require(platform_name(task['platform'])==platform_name(platform) and task['purpose']==purpose,'跨平台或使命须建立关联新任务')
    output=dict(learner_id=state['learner_id'],revision=state['revision'],profile_revision=state['profile_revision'],synthetic=state['synthetic'],active_positioning=None,task=None,facts=[],active_preferences=[],source_weights=weights(state['settings']['weight_preset']),degraded=False,omitted_count=0,trimmed=[])
    size=lambda:len(json.dumps(output,ensure_ascii=False))
    full_task=None
    if task:
        brief=find(task['briefs'],task['brief_ref']) if task['brief_ref'] else None
        full_task=dict(id=task['id'],state=task['state'],selected_refs=task['selected_refs'],brief=brief,requires_revalidation=task['requires_revalidation'])
    # A private literal must not leak via a derived positioning or task brief either.
    # R-039: the same test as the draft gate; what is left out is said, never silently dropped.
    private=private_facts(state) if public else []
    leaks=lambda value:private_hits(json.dumps(value,ensure_ascii=False),private)
    if position and leaks(position):position=None;withheld.append(dict(part='active_positioning',reason='定位正文含未获准公开的事实原文，没有带进上下文；status 或 profile 里能看到全文'))
    if full_task and leaks(full_task):full_task=None;withheld.append(dict(part='task',reason='任务简报或选项含未获准公开的事实原文，没有带进上下文；workflow 命令里能看到全文'))
    rows=[('active_preferences',slim_preference(p)) for p in prefs]+[('facts',slim_fact(f)) for f in facts]
    def fill(limit):
        # Preferences first, then facts by relevance. One that does not fit is left for a later pass; a shorter one after it may still fit.
        for item in list(rows):
            key,row=item;output[key].append(row)
            if size()>limit:output[key].pop()
            else:rows.remove(item)
    # The person's own preferences and facts go in first, leaving room only for the short views of the task and positioning, so a long brief cannot squeeze them out.
    reserve=sum(len(json.dumps(short(full),ensure_ascii=False)) for full,short in ((full_task,compact_task),(position,compact_position)) if full)
    fill(budget-reserve)
    # Short views first; each is then shown whole if that still fits.
    parts=[(key,full,short) for key,full,short in (('task',full_task,compact_task),('active_positioning',position,compact_position)) if full]
    for key,full,short in parts:output[key]=short(full)
    for key in ('active_positioning','task'):
        if size()>budget and output[key] is not None:output[key]=None;output['trimmed'].append(key)
    for key,full,short in parts:
        if output[key] is None:continue
        output[key]=full
        if size()>budget:output[key]=short(full);output['trimmed'].append(key)
    fill(budget)
    output['omitted_count']=len(rows)
    if withheld:output['withheld']=withheld
    output['degraded']=not output['facts'] or output['omitted_count']>0
    while size()>budget and (output['facts'] or output['active_preferences']):
        (output['facts'] or output['active_preferences']).pop(); output['omitted_count']+=1
    return output

FACT_KEEP=('id','kind','section','text','status','source_refs')

def slim_fact(fact):
    """What writing needs from a fact. Consent and provenance are already applied by the filter above; the whole row is in status."""
    row={k:fact[k] for k in FACT_KEEP}
    row.update({k:fact[k] for k in ('valid_from','valid_to','previous_id') if fact.get(k)})
    return row

def slim_preference(pref):
    return {k:pref[k] for k in ('id','rule','platform','purpose')}

BRIEF_KEEP=('audience','mission','selected_topic_id','selected_hook_id','stance','takeaway','tone','forbidden_patterns','cta','platform','format','target_duration_seconds')
POSITION_KEEP=('industry','audience','need','service','role','difference','boundaries','credibility','content_pillars')

def compact_task(task):
    """The task with its brief cut to the fields writing leans on; the whole brief stays readable with a larger context budget or status."""
    brief=task['brief']
    short=dict(id=brief['id'],parent_id=brief.get('parent_id'),fields={k:brief['fields'][k] for k in BRIEF_KEEP if k in brief['fields']},view='compact') if brief else None
    return dict(task,brief=short)

def compact_position(position):
    return dict(id=position['id'],profile_revision=position.get('profile_revision'),fields={k:position['fields'][k] for k in POSITION_KEEP if k in position['fields']},view='compact')

CARD_LIMIT=5

def method_cards(root,state,task_type,platform,query='',limit=CARD_LIMIT):
    """Title-and-id cards of methods that apply to the task type and platform, following the platform's knowledge route (see routed_methods). Bodies are not returned: a card is a pointer to knowledge read, never evidence. Bundled export segments (local edition) join only for real query words, and carry the locator knowledge read needs."""
    terms=tokens(query);cards=[];files={}
    seen=set()
    for m,label in routed_methods(task_type,platform,state)[0]+[(m,'family' if m['id'].startswith('A-') else 'bundled') for m in knowledge_source.query_sections(terms)]:
        if m['id'] in seen:continue
        seen.add(m['id'])
        if label not in ('bundled','family') and not task_type and not m['tasks']: continue
        data=read_method(m['id'],m,files);body=data['body'];matched=terms & tokens(m['heading']+' '+' '.join(m['keywords'])+' '+body)
        score=len(matched)+2*len(terms & tokens(m['heading']))+phrase_bonus(query,body)
        if score or (not terms and label not in ('bundled','family')) or (not terms and label=='family' and m['core']):
            card=dict(source_id=m['id'],heading=m['heading'],document_id=m['document_id'],score=score,applicability='matched' if score else 'generic_fallback',read=False,route=label)
            # Bundled export segments (local edition) need a file and line range for knowledge read --locator; a packaged method's locator is its heading.
            # An original package section (A-) is read by its heading, so its card stays short.
            if 'locator' in data and not m['id'].startswith('A-'):card['locator']=data['locator']
            cards.append(card)
    for r,body in local_sources(root,state,public=False):
        if platform and not scope_matches(r['platform'],platform,True): continue
        matched=terms & tokens(body)
        if matched: cards.append(dict(source_id=r['id'],heading=r['title'],document_id=r['id'],score=len(matched),applicability='matched',read=False,route='local'))
    first=featured(task_type);last=len(first)
    # Original package cards (R-040) fill the places VV's own methods leave, so a long package never pushes a module's existing cards out; featured ones count as VV's.
    cards.sort(key=lambda x:(x['route']=='family' and x['source_id'] not in first,-x['score'],first.get(x['source_id'],last),ROUTE_RANK.get(x['route'],1),x['source_id']))
    return cards[:limit]

def context(path,platform,purpose,task_id=None,query='',budget=None,task_type=None):
    """Authorized personal material, the platform profile this piece inherits (or the notice that the platform has none yet), what belongs to that platform, the method cards the host must read before writing (pointers, not evidence), the inbox notes still waiting, and the creation flows in progress."""
    from inbox_service import summary
    import platform_service
    import flow_service
    root,_,s=workspace(path);inbox=summary(root)
    budget=budget or s['settings']['context_budget']
    task=find(s['tasks'],task_id) if task_id else None
    task_type=task_type or (task['task_type'] if task else None)
    cards=method_cards(root,s,task_type,platform,query)
    status='matched' if any(c['score'] for c in cards) else ('generic_fallback' if cards else 'no_match')
    bundle_cmd=f"knowledge bundle --task-type {task_type or '<任务类型>'} --platform {platform} --purpose {purpose}"+(f' --query "{query}"' if query else '')
    knowledge=dict(task_type=task_type,status=status,cards_are_evidence=False,platform_route=platform_route(s,platform),next_action=('方法卡只有标题和ID，正文未读。写稿前先运行 '+bundle_cmd+'，需要的卡用 knowledge read 实际读取'+('（LKB-开头的卡用其locator）' if knowledge_source.LOCAL else '')+'；确实没有适用方法时向用户说明原因，不能跳过知识库直接写' if task_type else '未指定任务类型，方法卡按全部模块给出。请带 --task-type <writing/rewrite/hooks/...> 重跑 context，或直接运行 '+bundle_cmd))
    profile=platform_service.context_view(s,platform,task);materials=platform_service.materials(root,s,platform);flows=flow_service.context_view(s)
    extra=len(json.dumps(dict(method_cards=cards,knowledge=knowledge,inbox=inbox,platform_profile=profile,platform_materials=materials,flows=flows),ensure_ascii=False))+2
    output=personal_context(s,platform,purpose,task_id,query,budget-min(extra,max(0,budget-1024)))
    output['platform_profile']=profile;output['platform_materials']=materials
    output['method_cards']=cards;output['knowledge']=knowledge;output['inbox']=inbox;output['flows']=flows
    over=lambda:len(json.dumps(output,ensure_ascii=False))>budget
    # Over budget: shorten the note previews first (the count stays), then the flows in progress (down to ID and position, then fewer; the count stays), then the platform pointers, then the profile body (its ID and version stay), then the cards.
    while over() and inbox['items']: inbox['items'].pop()
    flow_service.shrink(flows,over)
    if materials:
        for key in ('saves','learnings','preferences'):
            while over() and materials[key]: materials[key].pop();materials['truncated']=True
    if over() and profile.get('fields'):
        for key in ('confirmed_at','inherit_rule'): profile.pop(key,None)
        profile.update(fields=None,truncated=True,next_action='档案正文没带上，运行 platform show --platform '+profile['platform'])
    if over() and materials is not None and not any(materials[k] for k in ('saves','learnings','preferences')): output['platform_materials']=None
    # Still over: keep the notices themselves but in their shortest form, so the method cards are the last thing to go.
    if over() and profile['status']=='missing': profile['next_action']='先 platform init --platform '+profile['platform']
    route=knowledge['platform_route']
    if over() and route: knowledge['platform_route']=dict(platform=route['platform'],note=route['note']) if route['note'] else None
    if over():
        for card in output['method_cards']: card.pop('route',None)
    # Still over: a card keeps only what knowledge read needs (its ID, heading and locator), before whole cards go.
    if over():
        for card in output['method_cards']:
            for key in ('applicability','document_id'):card.pop(key,None)
    while len(json.dumps(output,ensure_ascii=False))>budget and output['method_cards']: output['method_cards'].pop()
    # Last resort so the budget holds: give up personal rows, counted as omitted.
    while over() and (output['facts'] or output['active_preferences']):
        (output['facts'] or output['active_preferences']).pop();output['omitted_count']+=1;output['degraded']=True
    return output

def bundle(path,task_type,platform,purpose,query='',task_id=None,budget=8000):
    """Budget authorized personal data, saves, confirmed learnings and already-read method evidence separately."""
    from learning_service import relevant,GUIDANCE_ONLY
    import saves_service
    require(budget>=4000,'联合检索包预算至少4000字符')
    root,_,s=workspace(path)
    registry=read_json(SKILL/'assets/workflow-registry.json')['modules']
    module=next((r for r in registry if r['task_type']==task_type),None)
    require(module is not None,'模块未注册')
    w=weights(module['weight_preset']);available=budget-1200
    personal_budget=max(1024,int(available*w['personal']/(w['personal']+w['knowledge'])))
    knowledge_budget=max(0,available-personal_budget)
    personal=personal_context(s,platform,purpose,task_id,query,personal_budget)
    # The knowledge share is split three ways: saves take at most a quarter, confirmed learnings at most half, read methods get the rest.
    saves,save_chars=saves_service.relevant(s,task_type,platform,query,knowledge_budget//4)
    learnings,learning_chars=relevant(root,s,task_type,platform,query,knowledge_budget//2)
    # The usage notes that go with saves are paid for out of the method share, so the fixed structure reserve stays what it was.
    save_notes=dict(saves_rule=saves_service.RULE,saves_next_action=saves_service.USED_ACTION+(saves_service.PROMOTE_ACTION if any(x['suggest_promote'] for x in saves) else '')) if saves else {}
    method_budget=knowledge_budget-learning_chars-save_chars-(len(json.dumps(save_notes,ensure_ascii=False)) if saves else 0)
    candidates=search(task_type,platform,query,30,path,_all=True)['candidates']
    # A reading of a retired first-batch ID (M07-M11) counts for the original section it now points to (R-040).
    moved=retired();sid=lambda e:moved.get(e['source_id'],e['source_id'])
    candidate_ids={c['source_id'] for c in candidates}
    candidate_rank={c['source_id']:i for i,c in enumerate(candidates)}
    current_versions={m['id']:m['version'] for m in methods()}
    result=dict(source_weights=w,semantics='decision_preference_not_measured_internal_contribution',personal=personal,learnings=learnings,saves=saves,method_evidence=[],guidance_only_rule=GUIDANCE_ONLY,target_budgets=dict(personal=personal_budget,knowledge=knowledge_budget,learnings=knowledge_budget//2,saves=knowledge_budget//4),actual_characters=dict(personal=len(json.dumps(personal,ensure_ascii=False)),learnings=learning_chars,saves=save_chars,knowledge=0),degraded=False,missing=[],read_ids=[])
    result.update(save_notes)
    # Best-ranked source first, its latest reading only, and never a reading of an older version of a packaged method.
    seen=set()
    for e in sorted(reversed(s['evidence']),key=lambda e:candidate_rank.get(sid(e),999)):
        if e['source_type']!='method' or sid(e) not in candidate_ids or not {'public_content','personalization'}&set(effective_uses(s,e)):continue
        if sid(e) in seen:continue
        if e['source_id'] in current_versions and e['source_version']!=current_versions[e['source_id']]:continue
        seen.add(sid(e))
        row={k:e[k] for k in ('evidence_id','source_id','locator','excerpt','content_hash','verification_state','used_for')}
        row['usage']='citable' if 'public_content' in effective_uses(s,e) else 'guidance_only'
        if e['source_id'].startswith(knowledge_source.LIBRARY_PREFIXES):
            # Keep an actually-read contiguous excerpt that fits the retrieval budget.
            text=e['excerpt'];term=next((q for q in sorted(tokens(query),key=len,reverse=True) if q in text),'')
            start=max(0,text.find(term)-150) if term else 0
            row['excerpt']=text[start:start+min(1200,max(200,method_budget-650))]
            row['locator']=e['locator']+'；摘录字符'+str(start)+'—'+str(start+len(row['excerpt']))
        size=len(json.dumps(row,ensure_ascii=False))
        if result['actual_characters']['knowledge']+size<=method_budget:
            result['method_evidence'].append(row);result['actual_characters']['knowledge']+=size;result['read_ids'].append(e['evidence_id'])
    if not personal['facts']:result['missing'].append('personal_material')
    if not result['method_evidence']:result['missing'].append('relevant_read_method_within_budget')
    result['degraded']=bool(result['missing'])
    require(len(json.dumps(result,ensure_ascii=False))<=budget,'联合检索包超过总预算')
    return result

"""Strict stdlib validation; SCHEMA also emits the normative JSON Schema."""
from datetime import datetime
import math
import re
from common import require, digest, find

def obj(fields, optional=()):
    return dict(type='object', properties=fields, required=[k for k in fields if k not in optional], additionalProperties=False)
def arr(items): return dict(type='array', items=items)
def enum(*values): return dict(enum=list(values))
S = dict(type='string', minLength=1)
TXT = dict(type='string')
ID = dict(type='string', pattern=r'^[A-Za-z][A-Za-z0-9_.-]{0,99}$')
B = dict(type='boolean')
N = dict(type='number', minimum=0)
I = dict(type='integer', minimum=0)
TIME = dict(type='string', format='date-time')
ANY = dict(type='object')
def nullable(schema): return dict(anyOf=[schema, dict(type='null')])
IDS = arr(ID)
PERM = obj(dict(store_allowed=B, use_for_personalization=B, use_in_public_content=B, consent_event_id=nullable(ID)))
DIMENSIONS = ['当前情况与目标','经历与能力','产品或服务','目标用户','故事与案例','观点与判断','表达习惯','发布条件']
COVERAGE = obj({k:enum('unknown','partial','sufficient','skipped_by_user','not_applicable') for k in DIMENSIONS})
# via: where the person's confirming words were given. chat = typed in the conversation; workbench = a confirm button on the Tianji workbench page whose label is exactly these words.
# Only confirmation turns carry it; a confirmation without it predates the field and reads as chat.
VIA_VALUES = ('chat','workbench')
TURN = obj(dict(id=ID,session_id=nullable(ID),kind=enum('assistant_question','user_answer','user_volunteered','review_confirmation'),sequence=I,created_at=TIME,raw_text=S,input_channel=enum('text','transcript','file'),question_ids=IDS,consent_scope=PERM,sha256=S,is_review=B,transcript_reviewed=B,confirmation=nullable(obj(dict(action=S,target_id=ID))),extensions=ANY,via=enum(*VIA_VALUES)),optional=('via',))
SESSION = obj(dict(id=ID,session_type=enum('initial','supplement','story'),state=enum('not_started','interviewing','paused','review_pending','completed','partial_completed'),turn_refs=IDS,dimension_coverage=COVERAGE,confirmed_report_id=nullable(ID),extensions=ANY))
FACT = obj(dict(id=ID,kind=enum('experience','capability','product','audience','opinion','goal','constraint'),section=enum(*DIMENSIONS),text=S,status=enum('self_reported','confirmed','inferred','disputed','superseded','retracted'),source_refs=IDS,valid_from=nullable(TIME),valid_to=nullable(TIME),permissions=PERM,previous_id=nullable(ID),extensions=ANY))
PREF = obj(dict(id=ID,platform=S,purpose=S,rule=S,kind=enum('explicit','inferred'),status=enum('active','pending','superseded','disabled'),source_refs=IDS,confirmation_ref=nullable(ID),reference_id=nullable(ID),replaces=nullable(ID),created_at=TIME,permissions=PERM,extensions=ANY))
EVIDENCE = obj(dict(evidence_id=ID,source_type=enum('personal','method','external_fact','reference_content'),source_id=S,snapshot_ref=S,locator=S,excerpt=S,content_hash=S,accessed_at=TIME,access_mode=enum('local','user_supplied','host_reported','legacy'),verification_state=enum('verified_local','user_supplied','host_reported','legacy_unverified'),permitted_uses=arr(enum('personalization','public_content','analysis')),used_for=S,receipt_ref=S,origin=nullable(S),published_at=nullable(TIME),source_version=S,low_trust=B,extensions=ANY))
REFERENCE = obj(dict(id=ID,title=S,path=nullable(S),origin=nullable(S),author_or_owner=S,permission_basis=S,platform=S,topic_tags=arr(S),source_version=S,created_at=TIME,enabled=B,permissions=PERM,extensions=ANY))
POSITION_FIELDS = obj({k:S for k in ['industry','audience','need','service','goal','role','difference','boundaries','feasibility']} | dict(credibility=IDS,content_pillars=arr(S)))
POSITION = obj(dict(id=ID,created_at=TIME,profile_revision=I,fields=POSITION_FIELDS,evidence_refs=IDS,assumptions=arr(S),previous_id=nullable(ID),extensions=ANY))
REPORT = obj(dict(id=ID,created_at=TIME,text=S,source_refs=IDS,positioning_ids=IDS,extensions=ANY))
EVENT = obj(dict(event_id=ID,entity_type=enum('fact','preference','reference','positioning','task','session','system','platform_profile','save','flow'),entity_id=ID,action=enum('disable','supersede','confirm','select','transition','approve','revalidate','purge','migrate'),related_id=nullable(ID),confirmation_ref=nullable(ID),created_at=TIME,details=ANY))
OPTION = obj(dict(id=ID,text=S,mechanism=S,evidence_refs=IDS,personal_refs=IDS,scores=obj(dict(personal=N,knowledge=N,ai_suggestion=N)),reasons=obj(dict(personal=S,knowledge=S,ai_suggestion=S)),assumptions=arr(S),tradeoff=S,extensions=ANY))
BRIEF_FIELDS = obj(dict(audience=S,mission=enum('acquisition','trust','conversion','service','community'),mission_original=nullable(S),selected_topic_id=nullable(ID),selected_hook_id=nullable(ID),stance=S,takeaway=S,arguments=arr(obj(dict(text=S,kind=enum('fact','interpretation','advice','hypothesis'),evidence_refs=IDS))),personal_material_refs=IDS,evidence_refs=IDS,tone=S,forbidden_patterns=arr(S),cta=TXT,platform=S,format=S,target_duration_seconds=nullable(N),production_constraints=ANY,assumptions=arr(S),platform_exceptions=arr(S)),optional=('platform_exceptions',))
# platform_profile_id: the platform profile version this brief inherited; fields.platform_exceptions lists only what this piece does differently from it.
BRIEF = obj(dict(id=ID,created_at=TIME,parent_id=nullable(ID),fields=BRIEF_FIELDS,platform_profile_id=nullable(ID)),optional=('platform_profile_id',))
SEGMENT = obj(dict(id=ID,text=S))
SHOT = obj(dict(segment_id=ID,start=N,end=N,visual=S,camera=S,subtitle_segment_id=ID,material_source=S,alternative=S))
CLAIM = obj(dict(id=ID,version_id=ID,text_span=S,claim_type=enum('personal_fact','external_fact','interpretation','advice','creative'),evidence_refs=IDS,support_status=enum('unreviewed','supported','unsupported','uncertain'),review_note=TXT))
VALIDATION_RECEIPT = obj(dict(status=enum('blocked','needs_semantic_review'),blockers=arr(S),checked_at=TIME,text_hash=S,semantic_checked=enum(False)))
VERSION = obj(dict(id=ID,created_at=TIME,parent_version_id=nullable(ID),text=S,text_ref=S,artifact_refs=IDS,claim_refs=IDS,claims=arr(CLAIM),evidence_refs=IDS,preference_ids=IDS,task_override=ANY,validation_receipt=nullable(VALIDATION_RECEIPT),segments=arr(SEGMENT),shots=arr(SHOT),brief_id=nullable(ID),selected_refs=ANY,extensions=ANY,save_refs=IDS),optional=('save_refs',))
CURRENT_VERSION = '0.3'
# One consent change: null keeps that dimension as it was. Storage consent is not changed here; withdrawing it means privacy purge.
CONSENT_CHANGE = obj(dict(use_for_personalization=nullable(B),use_in_public_content=nullable(B)))
CONSENT = obj(dict(id=ID,targets=IDS,change=CONSENT_CHANGE,confirmation_ref=ID,created_at=TIME,extensions=ANY))
# Inbox notes live one per file under inbox/, outside the records chain; see inbox_service.
INBOX_ITEM = obj(dict(id=dict(type='string',pattern=r'^INBOX-[0-9a-f]{16}$'),text=S,target=nullable(ID),created_at=TIME,status=enum('pending','done'),done_at=nullable(TIME)))
# Platforms that can carry a profile (R-016). The Chinese name is the canonical spelling; key and aliases are other accepted spellings.
# documents is the default knowledge route (method documents written for that platform); borrowed_from marks a route taken from another platform.
PLATFORMS = {
    '小红书':dict(key='xhs',aliases=('xiaohongshu','小红薯','rednote','red'),documents=['M02'],borrowed_from=None,note=''),
    '抖音':dict(key='douyin',aliases=('dy','抖音短视频'),documents=['M04','M05'],borrowed_from=None,note=''),
    '视频号':dict(key='channels',aliases=('微信视频号','shipinhao','sph','wechat_channels','wechat-channels'),documents=['M04','M05'],borrowed_from='抖音',note='借用抖音方法，受众不同'),
    'X':dict(key='x',aliases=('twitter','推特','x.com'),documents=[],borrowed_from=None,note='X没有方法文档，靠本人确认和收藏箱积累'),
    '朋友圈':dict(key='moments',aliases=('微信朋友圈','pyq','wechat_moments','wechat-moments'),documents=['M06'],borrowed_from=None,note=''),
}
PLATFORM_ALIASES = {str(a).casefold():name for name,row in PLATFORMS.items() for a in (name,row['key'],*row['aliases'])}

def canonical_platform(value):
    """'xhs' -> '小红书', '推特' -> 'X'; None when the value is not one of the registered platforms."""
    return PLATFORM_ALIASES.get(re.sub(r'\s+','',value).casefold()) if isinstance(value,str) else None

def platform_name(value):
    """Canonical name when registered; any other platform stays the free text it was given as."""
    return canonical_platform(value) or (value.strip() if isinstance(value,str) else value)

# Save box (R-013): something the person saw and nodded to keep. The original text is the reference_content evidence row evidence_id points at; this row holds what makes it findable.
# Tags are typed (topic 题材, technique 手法, platform 平台, emotion 情绪); permissions are always personal use only.
SAVE_TAG_TYPES = dict(topic='题材',technique='手法',platform='平台',emotion='情绪')
SAVE_TAG = obj(dict(type=enum(*SAVE_TAG_TYPES),value=S))
SAVE_CONFIRMATION = 'save_item'
SAVE_GIST_LIMIT = 200
SAVE = obj(dict(id=dict(type='string',pattern=r'^SAVE-[A-Za-z0-9_.-]{1,94}$'),gist=S,tags=arr(SAVE_TAG),platform=S,origin=nullable(S),author_or_owner=nullable(S),access_mode=enum('user_supplied','host_reported'),viewed_scope=nullable(S),evidence_id=ID,content_hash=S,confirmation_ref=ID,permissions=PERM,created_at=TIME,extensions=ANY))

def has_content(text):
    """A save needs words that were actually read; links alone are not content."""
    return isinstance(text,str) and bool(re.sub(r'(?:https?://|www\.)\S+','',text).strip())

# Platform profile: positioning (one) -> platform profile (one per platform, versioned) -> task and brief (inherit, record only this piece's exceptions).
PLATFORM_CONFIRMATION = 'platform_profile'
PLATFORM_FORMAT = obj(dict(content_form=S,length=S,title_style=S,cover=S,script_structure=S))
PLATFORM_ROUTE = obj(dict(documents=arr(S),borrowed_from=nullable(enum(*PLATFORMS)),note=TXT))
PLATFORM_FIELDS = obj(dict(audience_slice=S,tone_shift=S,format=PLATFORM_FORMAT,cta_habits=S,forbidden=arr(S),cadence=S,knowledge_route=PLATFORM_ROUTE))
PLATFORM_PROFILE = obj(dict(id=dict(type='string',pattern=r'^PLAT-[A-Za-z0-9_.-]{1,94}$'),platform=enum(*PLATFORMS),version=dict(type='integer',minimum=1),previous_id=nullable(ID),positioning_id=nullable(ID),fields=PLATFORM_FIELDS,confirmation_ref=ID,created_at=TIME,extensions=ANY))
# Creation flow: one piece of work walked through the stations of a method from the catalog. The host writes; the workbench page only reads.
# A station's result is a list of display blocks, saved as append-only versions. Everything in a flow is a host draft: not the person's words, never a source for a personal fact.
SLUG = dict(type='string', pattern=r'^[a-z][a-z0-9_]{0,39}$')
POS = dict(type='integer', minimum=1)
FLOW_ID = dict(type='string', pattern=r'^FLOW-[A-Za-z0-9_.-]{1,94}$')
GROUP_ID = dict(type='string', pattern=r'^CAND-[A-Za-z0-9_.-]{1,94}$')
RHYTHMS = ('step','once')
STATION_MAX = 12
# The person's own words asking for the whole flow in one go; a once flow cannot exist without them.
FLOW_ONCE_CONFIRMATION = 'flow_once'
BLOCKS = dict(
    items=obj(dict(type=enum('items'),items=arr(obj(dict(label=TXT,text=S,warn=TXT),optional=('label','warn'))))),
    table=obj(dict(type=enum('table'),title=TXT,columns=arr(S),rows=arr(arr(TXT)),note=TXT),optional=('title','note')),
    links=obj(dict(type=enum('links'),title=TXT,items=arr(obj(dict(title=S,by=TXT,note=TXT,url=nullable(TXT)),optional=('by','note','url'))),note=TXT),optional=('title','note')),
    group=obj(dict(type=enum('group'),group_id=GROUP_ID)))
# What the workbench page shows without cutting; more than this is refused instead of silently dropped.
BLOCK_LIMITS = dict(blocks=40,items=60,text=4000,label=60,warn=300,title=80,note=300,columns=6,column=20,rows=200,cell=600,links=40,link_title=120,by=80,link_note=200,url=500)
FLOW_STATION = obj(dict(n=POS,name=S))
FLOW_RESULT = obj(dict(id=ID,station=POS,version=POS,blocks=arr(dict(anyOf=list(BLOCKS.values()))),drafted_by=enum('host'),created_at=TIME))
FLOW = obj(dict(id=FLOW_ID,module=SLUG,title=S,rhythm=enum(*RHYTHMS),rhythm_ref=nullable(ID),state=enum('active','done','abandoned'),current=POS,waiting=B,stations=arr(FLOW_STATION),results=arr(FLOW_RESULT),task_id=nullable(ID),version_ids=IDS,created_at=TIME,updated_at=TIME,ended_at=nullable(TIME),extensions=ANY))
# Confirmations that say what to do with other people's content or with drafts. None of them is a statement about the person, so none can prove a personal fact.
NOT_FACT_CONFIRMATIONS = {SAVE_CONFIRMATION:'收藏的是别人的内容，点头收藏的那句话不能证明个人事实',FLOW_ONCE_CONFIRMATION:'要求一口气做完的那句话是对流程的安排，不能证明个人事实'}
TASK_STATES = ['collecting','options_ready','selection_pending','drafting','review_pending','approved','exported','archived','blocked']
TASK = obj(dict(id=ID,content_id=ID,task_type=S,mode=nullable(S),platform=S,purpose=S,state=enum(*TASK_STATES),source_profile_revision=I,positioning_id=nullable(ID),selected_refs=obj(dict(topic_id=nullable(ID),hook_id=nullable(ID),positioning_id=nullable(ID),brief_version_id=nullable(ID))),brief_ref=nullable(ID),versions=arr(VERSION),topics=arr(OPTION),hooks=arr(OPTION),briefs=arr(BRIEF),requires_revalidation=B,quality_state=enum('not_checked','deterministic_pass','needs_semantic_review','blocked','review_complete'),selected_version=nullable(ID),published_version=nullable(ID),extensions=ANY,platform_profile_id=nullable(ID)),optional=('platform_profile_id',))
LISTS = dict(raw_turns=TURN,interview_sessions=SESSION,facts=FACT,preferences=PREF,references=REFERENCE,evidence=EVIDENCE,positionings=POSITION,profile_reports=REPORT,tasks=TASK,change_log=EVENT,consent_events=CONSENT,platform_profiles=PLATFORM_PROFILE,saves=SAVE,flows=FLOW)
SCHEMA = obj(dict(schema_version=enum(CURRENT_VERSION),learner_id=S,revision=I,parent_hash=nullable(S),synthetic=B,updated_at=TIME,profile_revision=I,active_positioning_id=nullable(ID),profile_sections=obj({k:nullable(S) for k in DIMENSIONS}),interview=obj(dict(mode=S,asked_count=I,confirmation_reserved=B)),conflicts=arr(obj(dict(id=ID,source_refs=IDS,status=enum('open','resolved'),resolution_ref=nullable(ID)))),settings=obj(dict(timezone=S,context_budget=I,weight_preset=S,speaking_rate=N,pause_seconds=N)),capabilities=ANY,extensions=ANY,**{k:arr(v) for k,v in LISTS.items()}))

def check(value, schema, path='state'):
    if 'anyOf' in schema:
        for branch in schema['anyOf']:
            try: check(value,branch,path); return
            except ValueError: pass
        require(False, path + ' 类型不正确')
    if 'enum' in schema: require(any(type(value) is type(v) and value==v for v in schema['enum']),path+' 枚举值非法')
    types = {'object':dict,'array':list,'string':str,'integer':int,'boolean':bool,'null':type(None)}
    kind = schema.get('type')
    if kind == 'number': require(type(value) in (int,float) and math.isfinite(value),path+' 必须是有限数值')
    elif kind: require(type(value) is types[kind],path+' 类型不正确')
    if kind == 'object':
        require(all(k in value for k in schema.get('required',[])),path+' 缺少必需字段')
        if schema.get('additionalProperties') is False: require(not set(value)-set(schema['properties']),path+' 含未知字段；扩展只能使用 extensions')
        for k,s in schema.get('properties',{}).items():
            if k in value: check(value[k],s,path+'.'+k)
    elif kind == 'array':
        for i,x in enumerate(value): check(x,schema['items'],path+f'[{i}]')
    elif kind == 'string':
        require(len(value.strip()) >= schema.get('minLength',0),path+' 不可为空')
        if 'pattern' in schema: require(re.fullmatch(schema['pattern'],value) is not None,path+' ID格式不正确')
        if schema.get('format') == 'date-time':
            try: d=datetime.fromisoformat(value.replace('Z','+00:00')); valid=d.tzinfo is not None
            except ValueError: valid=False
            require(valid,path+' 必须是带时区的ISO日期')
    if 'minimum' in schema: require(value >= schema['minimum'],path+' 小于最小值')

def validate(state):
    check(state,SCHEMA)
    all_ids=[]
    for k in LISTS:
        all_ids += [x.get('id',x.get('evidence_id',x.get('event_id'))) for x in state[k]]
    for t in state['tasks']:
        all_ids += [x['id'] for k in ('topics','hooks','briefs','versions') for x in t[k]]
    all_ids += [r['id'] for f in state['flows'] for r in f['results']]
    require(len(all_ids)==len(set(all_ids)), '工作区内ID必须唯一')
    source_ids={x['id'] for x in state['raw_turns']} | {x['evidence_id'] for x in state['evidence']}
    evidence_ids={x['evidence_id'] for x in state['evidence']}
    def refs(values, allowed=source_ids): require(set(values)<=allowed,'存在无法解析的引用')
    for turn in state['raw_turns']:
        require(digest(turn['raw_text'])==turn['sha256'],'原话哈希不一致',5)
        require(turn['consent_scope']['store_allowed'],'未获准存储原话',4)
        require(len(turn['question_ids'])==len(set(turn['question_ids'])),'问题ID重复')
        require('via' not in turn or (turn['kind']=='review_confirmation' and turn['confirmation'] is not None),'确认来源（via）只能记在确认原话上')
        if turn['session_id']: find(state['interview_sessions'],turn['session_id'])
    for e in state['evidence']:
        require(e['verification_state']=={'local':'verified_local','user_supplied':'user_supplied','host_reported':'host_reported','legacy':'legacy_unverified'}[e['access_mode']],'读取模式与核验级别不匹配')
    for f in state['facts']:
        require(f['source_refs'],'事实必须有可定位来源'); refs(f['source_refs'])
        require(f['permissions']['store_allowed'],'未获准存储事实',4)
        for rid in f['source_refs']:
            e=next((e for e in state['evidence'] if e['evidence_id']==rid),None)
            require(e is None or e['source_type']=='personal','生成稿、方法或参考原作不能作为本人事实')
            r=next((r for r in state['raw_turns'] if r['id']==rid),None)
            require(r is None or r['kind']!='assistant_question','助手问题不能证明个人事实')
            action=r['confirmation']['action'] if r and r['confirmation'] else None
            require(action not in NOT_FACT_CONFIRMATIONS,NOT_FACT_CONFIRMATIONS.get(action,''))
        if f['previous_id']: find(state['facts'],f['previous_id']); require(f['previous_id']!=f['id'],'事实不能替代自身')
        if f['valid_from'] and f['valid_to']: require(datetime.fromisoformat(f['valid_from'].replace('Z','+00:00'))<=datetime.fromisoformat(f['valid_to'].replace('Z','+00:00')),'有效期倒置')
    for p in state['preferences']:
        refs(p['source_refs']); require(p['source_refs'],'偏好缺来源')
        if p['status']=='active':
            require(p['kind']=='explicit' and p['confirmation_ref'],'长期偏好需要明确确认')
            confirmation(state,p['confirmation_ref'],'preference',p['id'])
        if p['replaces']: find(state['preferences'],p['replaces']); require(p['replaces']!=p['id'],'不能替代自身')
        if p['reference_id']: find(state['references'],p['reference_id'])
    for r in state['references']:
        require(r['permissions']['store_allowed'],'资料未获准存储',4)
        if 'VV-LEARNING' in r['topic_tags']:
            require(r['permissions']['consent_event_id'],'学习条目缺少本人收藏确认',6)
            confirmation(state,r['permissions']['consent_event_id'],'save_learning',r['id'])
    for x in state['saves']:
        require(3<=len(x['tags'])<=5 and len({(t['type'],t['value'].strip().casefold()) for t in x['tags']})==len(x['tags']),'收藏需要3到5个不重复的标签（题材、手法、平台、情绪）')
        require(len(x['gist'].strip())<=SAVE_GIST_LIMIT,'收藏的一句话要点过长')
        require(x['access_mode']!='host_reported' or (x['viewed_scope'] or '').strip(),'宿主转述的收藏必须写明实际看到的范围',4)
        perm=x['permissions']
        require(perm['store_allowed'] and not perm['use_in_public_content'] and perm['consent_event_id']==x['confirmation_ref'],'收藏只按仅个人使用保存：允许存储和个性化，不允许公开；要公开引用请升格为学习条目并单独授权',4)
        source=next((e for e in state['evidence'] if e['evidence_id']==x['evidence_id']),None)
        require(source is not None and source['source_id']==x['id'] and source['source_type']=='reference_content' and source['access_mode']==x['access_mode'] and source['content_hash']==x['content_hash'] and 'public_content' not in source['permitted_uses'],'收藏的原文证据不对应',5)
        require(has_content(source['excerpt']),'只有链接没有内容不能收藏',4)
        require(any(t['id']==x['confirmation_ref'] for t in state['raw_turns']),'收藏缺少本人点头的确认原话；没有本人点头不能入库',6)
        confirmation(state,x['confirmation_ref'],SAVE_CONFIRMATION,x['id'])
    for row in state['facts']+state['preferences']+state['references']+state['saves']:
        perm=row['permissions']
        if perm['use_for_personalization'] or perm['use_in_public_content']:
            require(perm['consent_event_id'] in source_ids,'授权缺少来源')
            if perm['consent_event_id'] in {x['id'] for x in state['raw_turns']}:
                consent=find(state['raw_turns'],perm['consent_event_id'])
                # Granted by the words themselves or by a later consent change on them. What is in force today is decided at read time.
                require(all(not perm[k] or consent['consent_scope'][k] or any(consent['id'] in e['targets'] and e['change'].get(k) is True for e in state['consent_events']) for k in ('store_allowed','use_for_personalization','use_in_public_content')),'不得扩大原始授权',4)
    statements={t['id'] for t in state['raw_turns'] if t['kind'] in ('user_answer','user_volunteered')};fact_ids={f['id'] for f in state['facts']}
    for e in state['consent_events']:
        require(e['targets'] and len(set(e['targets']))==len(e['targets']),'授权变更缺少对象或对象重复')
        require(set(e['targets'])<=statements|fact_ids,'授权变更只支持本人陈述的原话或事实；提问和确认回复不适用',4)
        require(any(v is not None for v in e['change'].values()),'授权变更至少要指明个性化或公开中的一项')
        confirmation(state,e['confirmation_ref'],'consent_update',e['id'])
    for p in state['positionings']: refs(p['evidence_refs']); refs(p['fields']['credibility'],{f['id'] for f in state['facts']})
    chains={};documents=None
    for p in state['platform_profiles']:
        chain=chains.setdefault(p['platform'],[])
        require(p['version']==len(chain)+1 and p['previous_id']==(chain[-1]['id'] if chain else None),'平台档案只能逐版追加：version从1起连续，previous_id指向同一平台的上一版；旧版本不改写')
        chain.append(p)
        if p['positioning_id']: find(state['positionings'],p['positioning_id'])
        route=p['fields']['knowledge_route']
        if documents is None:
            from common import read_json,SKILL
            documents={m['document_id'] for m in read_json(SKILL/'knowledge/index.json')['methods']}
        require(len(set(route['documents']))==len(route['documents']) and set(route['documents'])<=documents,'平台档案的知识路由含重复或不存在的方法文档')
        require(route['borrowed_from']!=p['platform'],'知识路由不能标成借用自己')
        require(len(set(p['fields']['forbidden']))==len(p['fields']['forbidden']),'平台档案的禁区重复')
        require(any(t['id']==p['confirmation_ref'] for t in state['raw_turns']),'平台档案缺少本人确认原话',6)
        confirmation(state,p['confirmation_ref'],PLATFORM_CONFIRMATION,p['id'])
    def inherited(pid,task):
        if pid: require(find(state['platform_profiles'],pid)['platform']==canonical_platform(task['platform']),'引用的平台档案不属于这个任务的平台')
    if state['active_positioning_id']:
        find(state['positionings'],state['active_positioning_id'])
        selections=[e for e in state['change_log'] if e['entity_type']=='positioning' and e['entity_id']==state['active_positioning_id'] and e['action']=='confirm']
        require(selections,'生效定位缺少确认事件',6)
        confirmation(state,selections[-1]['confirmation_ref'],'positioning',state['active_positioning_id'])
    for r in state['profile_reports']: refs(r['source_refs']); refs(r['positioning_ids'],{p['id'] for p in state['positionings']})
    for t in state['tasks']:
        from common import read_json,SKILL
        registry=read_json(SKILL/'assets/workflow-registry.json')['modules']
        require(any(r['task_type']==t['task_type'] and r['mode']==t['mode'] for r in registry),'任务类型或模式未注册')
        if t['positioning_id']: find(state['positionings'],t['positioning_id'])
        inherited(t.get('platform_profile_id'),t)
        for key,pool in [('topic_id','topics'),('hook_id','hooks'),('brief_version_id','briefs')]:
            if t['selected_refs'][key]: find(t[pool],t['selected_refs'][key])
        if t['brief_ref']: find(t['briefs'],t['brief_ref'])
        for key in ('selected_version','published_version'):
            if t[key]: find(t['versions'],t[key])
        for b in t['briefs']:
            if b['parent_id']: find(t['briefs'],b['parent_id'])
            f=b['fields']; require(platform_name(f['platform'])==platform_name(t['platform']),'简报平台与任务不符')
            inherited(b.get('platform_profile_id'),t)
            refs(f['evidence_refs'],evidence_ids); refs(f['personal_material_refs'],{x['id'] for x in state['facts']})
            if f['selected_topic_id']: find(t['topics'],f['selected_topic_id'])
            if f['selected_hook_id']: find(t['hooks'],f['selected_hook_id'])
        for v in t['versions']:
            if v['parent_version_id']: find(t['versions'],v['parent_version_id']); require(v['parent_version_id']!=v['id'],'版本不能指向自身')
            if v['brief_id']: find(t['briefs'],v['brief_id'])
            refs(v['evidence_refs'],evidence_ids); refs(v['preference_ids'],{p['id'] for p in state['preferences']})
            used=v.get('save_refs',[]); refs(used,{x['id'] for x in state['saves']}); require(len(set(used))==len(used),'版本引用的收藏重复')
            require(v['claim_refs']==[c['id'] for c in v['claims']],'声明引用不一致')
            for c in v['claims']:
                require(c['version_id']==v['id'],'声明版本不一致'); refs(c['evidence_refs'],evidence_ids)
                require(set(c['evidence_refs'])<=set(v['evidence_refs']),'声明证据必须出现在版本来源中')
            require(len({s['id'] for s in v['segments']})==len(v['segments']),'段落ID重复')
    for e in state['change_log']:
        if e['confirmation_ref']:find(state['raw_turns'],e['confirmation_ref'])
        if e['action']=='approve':
            require(e['entity_type']=='task','只能审阅任务')
            t=find(state['tasks'],e['entity_id']);v=find(t['versions'],e['related_id'])
            confirmation(state,e['confirmation_ref'],'approve_version',v['id'])
            require(e['details'].get('text_hash')==digest(v['text']) and e['details'].get('claims_complete') is True and bool(e['details'].get('semantic_review_note')),'审阅事件缺少当前正文与逐句覆盖检查',6)
    validate_flows(state)
    from interview_service import validate_sessions
    validate_sessions(state)
    return state

def confirmation(state, ref, action, target):
    turn=find(state['raw_turns'],ref)
    require(turn['kind']=='review_confirmation' and turn['confirmation']==dict(action=action,target_id=target),'确认事件与本次操作不对应',6)
    return turn

def confirmed_via(turn):
    """Where a confirmation was given; one recorded before the field existed was typed in the conversation."""
    return turn.get('via','chat')

def check_via(value):
    require(value in VIA_VALUES,'确认来源（via）只能是 chat（本人在对话里打的字）或 workbench（本人在天机工作台网页上点了显示这句话的确认按钮）')
    return value

# Method catalog (assets/module-catalog.json): what Tianji can do, as names and one-line structure only; method bodies are never in it.
# The text limits are what the workbench page shows without cutting.
MODULE_CREDIT = 'VVAI 调整整理'
MODULE_GROUPS = ('base','topic','route','shared','addon','other')
STOP_KINDS = ('none','pick','maybe')
MODULE_STATION = obj(dict(n=dict(type='integer',minimum=1),name=S,gives=S,you=S,stop=enum(*STOP_KINDS)))
MODULE = obj(dict(id=SLUG,name=S,group=enum(*MODULE_GROUPS),use=S,shape=S,gives=S,gets=S,stops=S,reads=S,prompt=S,prompt_once=S,stops_once=S,placeholder=S,uses_modules=arr(S),uses_note=TXT,stations=arr(MODULE_STATION)),optional=('prompt_once','stops_once','stations'))
MODULE_CATALOG = obj(dict(catalog_version=S,credit=enum(MODULE_CREDIT),groups=arr(obj(dict(id=enum(*MODULE_GROUPS),title=S))),modules=arr(MODULE)))
MODULE_LIMITS = dict(name=40,use=120,shape=60,gives=300,gets=400,stops=300,reads=200,prompt=200,prompt_once=200,stops_once=300,placeholder=80)
STATION_LIMITS = dict(name=40,gives=300,you=300)

def validate_catalog(catalog, task_types):
    """The packaged method catalog: credited to VVAI, unique ids, texts within what the page shows, stations numbered from 1, and every existing module it names is in the workflow registry."""
    check(catalog,MODULE_CATALOG,'方法目录')
    require([g['id'] for g in catalog['groups']]==list(MODULE_GROUPS),'方法目录的分组必须是 '+'、'.join(MODULE_GROUPS)+'，各出现一次')
    ids=[m['id'] for m in catalog['modules']]
    require(ids and len(set(ids))==len(ids),'方法目录为空或id重复')
    for m in catalog['modules']:
        where='方法目录 '+m['id']
        for key,limit in MODULE_LIMITS.items(): require(len(m.get(key,''))<=limit,f'{where} 的 {key} 超过{limit}字')
        stations=m.get('stations',[])
        require(len(stations)<=STATION_MAX and [s['n'] for s in stations]==list(range(1,len(stations)+1)),f'{where} 的 stations 要从1起连续编号，最多{STATION_MAX}站')
        for s in stations:
            for key,limit in STATION_LIMITS.items(): require(len(s[key])<=limit,f"{where} 第{s['n']}站的 {key} 超过{limit}字")
        # Only the two main lines have a one-go version, and a main line is a route of stations.
        require((m['group']=='route')==('prompt_once' in m)==('stops_once' in m),f'{where}：两条主线（route）才有 prompt_once 和 stops_once，而且必须有')
        require(m['group']!='route' or stations,f'{where}：主线必须列出 stations')
        require(len(set(m['uses_modules']))==len(m['uses_modules']) and set(m['uses_modules'])<=set(task_types),f'{where} 的 uses_modules 只能写 workflow-registry 里现有的 task_type，不能重复')
    return catalog

def check_blocks(blocks, where='这一站的成果'):
    """Display blocks of one station result: items, table, links or a pointer to a candidate group. Shape and size are checked here; whether a group pointer resolves is checked against the state."""
    L=BLOCK_LIMITS
    require(isinstance(blocks,list) and 1<=len(blocks)<=L['blocks'],f"{where}要写成 blocks 列表（或 {{\"blocks\":[...]}}），1到{L['blocks']}块")
    short=lambda value,key:len(value or '')<=L[key]
    for i,b in enumerate(blocks):
        at=f'{where}第{i+1}块'
        require(isinstance(b,dict) and b.get('type') in BLOCKS,at+' 的 type 只能是 items（条目）、table（表格）、links（链接清单）、group（一组候选）')
        check(b,BLOCKS[b['type']],at)
        require(short(b.get('title'),'title') and short(b.get('note'),'note'),f"{at} 的 title 最长{L['title']}字、note 最长{L['note']}字")
        if b['type']=='items':
            require(1<=len(b['items'])<=L['items'],f"{at} 要有1到{L['items']}条")
            require(all(short(x['text'],'text') and short(x.get('label'),'label') and short(x.get('warn'),'warn') for x in b['items']),f"{at} 每条的 text 最长{L['text']}字、label 最长{L['label']}字、warn 最长{L['warn']}字；整篇稿件存成稿件版本，不放在成果块里")
        elif b['type']=='table':
            width=len(b['columns'])
            require(1<=width<=L['columns'] and all(short(c,'column') for c in b['columns']),f"{at} 要有1到{L['columns']}列，列名最长{L['column']}字")
            require(1<=len(b['rows'])<=L['rows'] and all(len(r)==width and all(short(c,'cell') for c in r) for r in b['rows']),f"{at} 要有1到{L['rows']}行，每行的格数等于列数（{width}），每格最长{L['cell']}字")
        elif b['type']=='links':
            require(1<=len(b['items'])<=L['links'],f"{at} 要有1到{L['links']}条")
            for x in b['items']:
                require(short(x['title'],'link_title') and short(x.get('by'),'by') and short(x.get('note'),'link_note'),f"{at} 每条的 title 最长{L['link_title']}字、by 最长{L['by']}字、note 最长{L['link_note']}字")
                url=x.get('url')
                require(not url or (re.fullmatch(r'https?://\S+',url) is not None and short(url,'url')),at+' 的 url 只能留空或写核验过的 http(s) 链接；没核验过就留空，不能编')
    return blocks

def validate_flows(state):
    """Flows: stations numbered from 1, the current station inside them, results as append-only versions per station, a once flow backed by the person's own words, links that resolve."""
    versions={t['id']:{v['id'] for v in t['versions']} for t in state['tasks']}
    groups={g['id']:g for g in state.get('candidate_groups',[])}
    for f in state['flows']:
        where='流程 '+f['id'];total=len(f['stations'])
        require(1<=total<=STATION_MAX and [s['n'] for s in f['stations']]==list(range(1,total+1)),f'{where} 的站点要从1起连续编号，最多{STATION_MAX}站')
        require(f['current']<=total,where+' 的当前站超出了站点范围')
        if f['rhythm']=='once':
            require(f['rhythm_ref'] is not None,where+'：一口气（once）的流程必须有本人要求一口气做完的原话；没有这句话只能按 step 一步步做',6)
            confirmation(state,f['rhythm_ref'],FLOW_ONCE_CONFIRMATION,f['id'])
        else: require(f['rhythm_ref'] is None,where+'：只有一口气（once）的流程才记节奏确认')
        require((f['state']=='active')==(f['ended_at'] is None),where+' 的结束时间与状态不一致')
        require(f['state']=='active' or not f['waiting'],where+'：已结束的流程不能标成在等本人')
        counts={}
        for r in f['results']:
            require(r['station']<=total,where+' 的成果指向不存在的站')
            counts[r['station']]=counts.get(r['station'],0)+1
            require(r['version']==counts[r['station']],where+' 的成果只能逐版追加：每一站的 version 从1起连续，旧版本不改写')
            check_blocks(r['blocks'],f"{where} 第{r['station']}站的成果")
            for b in r['blocks']:
                if b['type']=='group':
                    g=groups.get(b['group_id'])
                    require(g is not None and g['flow_id']==f['id'] and g['station']==r['station'],f"{where} 第{r['station']}站引用的候选组 {b['group_id']} 不存在，或不属于这条流程的这一站；先 candidates save 存候选，再引用它")
        require(f['task_id'] is None or f['task_id'] in versions,where+' 关联的任务不存在')
        require(len(set(f['version_ids']))==len(f['version_ids']) and (not f['version_ids'] or (f['task_id'] is not None and set(f['version_ids'])<=versions[f['task_id']])),where+' 关联的稿件版本必须是它所关联任务里的版本，不能重复')

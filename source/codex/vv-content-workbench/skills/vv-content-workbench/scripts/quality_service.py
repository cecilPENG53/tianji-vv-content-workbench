"""Deterministic gates plus explicit host/user semantic review contract."""
import re
from common import *
from state_service import workspace,active,event,mutate,effective_scope,effective_permissions,effective_uses
from duration import estimate,check_shots

PRIVATE_MIN_SPAN=6

def private_literals(state):
    """Private facts block verbatim. Private raw turns block only when they are the person's own statements (not confirmation replies such as a topic number) of at least PRIVATE_MIN_SPAN non-space characters, so a one-character answer cannot match every digit in a draft. "Private" is the consent in force now, after any consent update."""
    compact=lambda x:re.sub(r'\s+','',x)
    facts=[f['text'] for f in state['facts'] if not effective_permissions(state,f)['use_in_public_content'] and compact(f['text'])]
    turns=[t['raw_text'] for t in state['raw_turns'] if t['kind'] in ('user_answer','user_volunteered') and not effective_scope(state,t)['use_in_public_content'] and len(compact(t['raw_text']))>=PRIVATE_MIN_SPAN]
    return facts+turns

COPY_SPAN=24

def copied(text,sources):
    """True when the text repeats COPY_SPAN consecutive non-space characters of any source."""
    compact=lambda x:re.sub(r'\s+','',x)
    body=compact(text)
    grams={body[i:i+COPY_SPAN] for i in range(len(body)-COPY_SPAN+1)}
    return bool(grams) and any(src[i:i+COPY_SPAN] in grams for src in map(compact,sources) for i in range(len(src)-COPY_SPAN+1))

TITLE_LIMIT=20

def title_length(titles):
    """Count title characters: CJK, letters and digits count one each; punctuation, emoji and spaces do not."""
    require(type(titles) is list and titles and all(type(t) is str and t.strip() for t in titles),'titles必须是非空字符串列表')
    results=[]
    for t in titles:
        n=sum(c.isalnum() for c in t)
        results.append(dict(title=t,counted_characters=n,ok=n<=TITLE_LIMIT,over_by=max(0,n-TITLE_LIMIT)))
    return dict(limit=TITLE_LIMIT,all_ok=all(r['ok'] for r in results),results=results,counting_rule='汉字、英文字母、数字各计1；标点、emoji、空格不计。所有平台标题同一上限。',next_action='全部在上限内，可以交给用户' if all(r['ok'] for r in results) else '压缩超限标题后重新核对；超限标题不能交给用户')

# R-027: modules that may design stories, people and situations for the sake of expression (registry experience_check=remind).
# There a personal-experience claim the profile has no evidence for is listed as a reminder instead of blocking; anything used as real proof
# (results, promises, client feedback, numbers, credentials) still needs evidence and still blocks, as everywhere else. Heuristic: it errs towards proof.
PROOF_PATTERN=re.compile(r'\d|[%％]|倍|[百千万亿](?:个|位|名|家|人|元|块|单|粉|赞|次|份|件|倍)|(?:客户|学员|顾客|粉丝|用户|网友|家长|患者|老客人|回头客)[^。！？\n]{0,8}(?:说|反馈|评价|夸|好评|感谢|留言|私信|推荐)|好评|五星|口碑|保证|包过|包会|包退|一定能|必定|见效|效果|提升|翻倍|涨粉|成交|转化|营收|营业额|收入|销量|业绩|录取|年经验|带过|成功案例|团队|证书|认证|获奖|冠军|排名')
REMINDER_NOTE='这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。'

def experience_check(task):
    """block (default) or remind, from the registry entry of the task's type and mode."""
    registry=read_json(SKILL/'assets/workflow-registry.json')['modules']
    row=next((r for r in registry if r['task_type']==task['task_type'] and r['mode']==task['mode']),{})
    return row.get('experience_check','block')

def is_proof(span):
    return PROOF_PATTERN.search(span) is not None

def validate_version(state,task,version):
    blockers=[];warnings=[];text=version['text'];evidence={e['evidence_id']:e for e in state['evidence']}
    remind=experience_check(task)=='remind';reminders=[]
    segments=version['segments']
    if '\n'.join(s['text'] for s in segments)!=text: blockers.append('正文与口播段落不一致')
    try: timing=check_shots(segments,version['shots'])
    except ValueError: timing=None;blockers.append('分镜段落引用或时间码不正确')
    if any(t and t in text for t in private_literals(state)): blockers.append('正文含禁止公开的原文')
    guidance=[e['excerpt'] for e in state['evidence'] if e['source_type'] in ('method','reference_content') and 'public_content' not in effective_uses(state,e)]
    if copied(text,guidance): blockers.append(f'正文逐字搬用了未获公开授权的参考或方法原文（连续{COPY_SPAN}字及以上）')
    selected=task['selected_refs']['hook_id']
    if selected and not text.startswith(find(task['hooks'],selected)['text']): blockers.append('正文未保留已选钩子；需要新版本或明确选择变体')
    if version['selected_refs']!=task['selected_refs']: blockers.append('稿件与当前选项不一致')
    brief=find(task['briefs'],version['brief_id'])['fields'] if version['brief_id'] else None
    duration=estimate(text,brief['target_duration_seconds'] if brief else None,state['settings']['speaking_rate'],state['settings']['pause_seconds'],version['extensions'].get('measured_seconds'))
    if version['shots'] and version['extensions'].get('measured_seconds') is None:
        by_segment={s['id']:s['text'] for s in segments}
        for shot in version['shots']:
            if shot['segment_id'] not in by_segment:continue
            units=estimate(by_segment[shot['segment_id']],pause_seconds=0)['spoken_units']
            if shot['end']-shot['start'] < units/(state['settings']['speaking_rate']*1.125):blockers.append('镜头分配时长不足以按配置语速朗读；请调整或提供实际试读时长')
    if duration['exceeds_target']: blockers.append('口播超出简报时长；压缩或显式建立长版简报')
    if timing and version['shots'] and brief and brief['target_duration_seconds'] and timing['total_seconds']>brief['target_duration_seconds']: blockers.append('分镜时间超过简报时长')
    if brief:
        if task['brief_ref']!=version['brief_id']:blockers.append('稿件简报不是当前选定版本')
        for pattern in brief['forbidden_patterns']:
            if pattern in text: blockers.append('正文出现禁用表达')
        for fid in brief['personal_material_refs']:
            f=find(state['facts'],fid)
            if not effective_permissions(state,f)['use_in_public_content'] or not active(state,'facts',f): blockers.append('简报引用未获准公开或失效的事实')
    claim_ids=set()
    for c in version['claims']:
        if c['id'] in claim_ids: blockers.append('声明ID重复')
        claim_ids.add(c['id'])
        if c['text_span'] not in text: blockers.append('声明定位不在正文中')
        if c['claim_type'] not in ('personal_fact','external_fact'): continue
        if remind and c['claim_type']=='personal_fact' and not c['evidence_refs']:
            if not is_proof(c['text_span']):
                reminders.append(dict(claim_id=c['id'],text_span=c['text_span']));continue
            blockers.append('这句当真实证明用（效果、客户反馈、数据或资历），设计稿里也要有依据')
        expected='personal' if c['claim_type']=='personal_fact' else 'external_fact'
        refs=[evidence.get(i) for i in c['evidence_refs']]
        if not refs or any(e is None or e['source_type']!=expected or 'public_content' not in effective_uses(state,e) or e['verification_state']=='legacy_unverified' for e in refs): blockers.append('事实声明缺少类型与授权匹配的已读证据')
        if c['support_status']!='supported' or not c['review_note'].strip(): blockers.append('事实声明仍待逐句语义核对')
        for e in refs:
            if e is None: continue
            if e['verification_state'] in ('host_reported','user_supplied'): warnings.append('来源为宿主报告或用户提供；不等于独立核验网页现状')
            source=next((r for r in state['references'] if r['id']==e['source_id']),None)
            if source and (not source['enabled'] or not active(state,'references',source)): blockers.append('引用的知识源已停用')
            if e['source_type']=='personal':
                raw=next((r for r in state['raw_turns'] if r['id']==e['source_id']),None)
                if raw is None or not effective_scope(state,raw)['use_in_public_content']: blockers.append('本人证据原始授权不可用')
                facts=[f for f in state['facts'] if e['source_id'] in f['source_refs'] or e['evidence_id'] in f['source_refs']]
                if facts and not any(active(state,'facts',f) for f in facts): blockers.append('个人事实已被更正或停用')
    # Heuristic only; semantic coverage remains mandatory even when no pattern fires.
    for sentence in re.split(r'[。！？\n]',text):
        if re.search(r'(?:我|本人|我们).*(?:\d|百|千|万|带过|成功案例|团队|录取率|年经验)',sentence):
            if not any(c['claim_type']=='personal_fact' and c['text_span'] in sentence for c in version['claims']): blockers.append('疑似本人资历或数量未经声明核对')
    for eid in version['evidence_refs']:
        e=evidence.get(eid)
        if not e or not e['used_for'] or 'public_content' not in effective_uses(state,e): blockers.append('作品证据缺少用途或公开授权')
    if not version['claims']: warnings.append('尚无逐句声明清单；需要宿主检查事实覆盖，不能由空清单推定无事实')
    if remind and not version['claims']: warnings.append('没有声明清单，天机列不出稿子里哪几处经历档案里没有；为表达设计的经历请按 personal_fact、不带证据写进 claims')
    if task['requires_revalidation']: warnings.append('档案或上游选择变化，需在审阅时核对当前版本')
    out=dict(status='blocked' if blockers else 'needs_semantic_review',blockers=sorted(set(blockers)),warnings=sorted(set(warnings)),duration=duration,shot_timing=timing,semantic_review_required=True,limitations='哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅',experience_check='remind' if remind else 'block')
    if remind:out.update(experience_reminders=reminders,reminder_note=REMINDER_NOTE)
    return out

def validate_artifact(path,task_id,version_id):
    _,_,s=workspace(path);t=find(s['tasks'],task_id);v=find(t['versions'],version_id)
    return validate_version(s,t,v)

def export(path,expected,task_id,version_id,kind='draft'):
    require(kind in ('draft','approved'),'导出类型不正确')
    def op(root,s):
        t=find(s['tasks'],task_id);v=find(t['versions'],version_id);result=validate_version(s,t,v)
        require(not any(x in v['text'] for x in private_literals(s) if x),'禁止将私人原文导出公开稿，即使是草稿',4)
        if kind=='approved':
            require(not result['blockers'] and not t['requires_revalidation'],'导出门禁未通过',6)
            approvals=[e for e in s['change_log'] if e['entity_id']==task_id and e['action']=='approve' and e['related_id']==version_id]
            require(approvals,'作品尚未被本人审阅确认',6)
            last=approvals[-1]
            require(last['details'].get('text_hash')==digest(v['text']) and last['details'].get('profile_revision')==s['profile_revision'] and last['details'].get('selected_refs')==t['selected_refs'],'审阅已过期，需要重新核对',6)
            from schemas import confirmation
            confirmation(s,last['confirmation_ref'],'approve_version',version_id)
        stem=version_id+'-'+kind
        destination=child(root,'outputs/'+stem+'.md')
        body=v['text'] if kind=='approved' else '> 草稿：未完成全部核验，请查看非公开 sidecar。\n\n'+v['text']
        write_bytes(destination,body.encode('utf-8'),True)
        # IDs/locators only; never attach private raw source text to public output.
        sidecar=dict(task_id=task_id,version_id=version_id,kind=kind,validation=result,evidence=[{k:e[k] for k in ('evidence_id','source_id','locator','verification_state','used_for')} for e in s['evidence'] if e['evidence_id'] in v['evidence_refs']],user_reviewed=kind=='approved',not_for_publication=True)
        side=child(root,'artifacts/'+stem+'.sidecar.json');write_json(side,sidecar)
        if kind=='approved': t['state']='exported'
        event(s,'task',task_id,'transition',version_id,details=dict(export_kind=kind))
        return dict(path=str(destination),private_sidecar=str(side),status=kind)
    return mutate(path,expected,op)

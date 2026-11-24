"""把引擎返回的 JSON 整理成“你的档案”页要显示的样子。纯函数，不读写任何文件。"""
from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath

DIMENSIONS = ['当前情况与目标', '经历与能力', '产品或服务', '目标用户', '故事与案例', '观点与判断', '表达习惯', '发布条件']
SESSION_TYPES = {'initial': '首次采访', 'supplement': '补充采访', 'story': '故事采访'}
SESSION_STATES = {'not_started': '还没开始', 'interviewing': '进行中', 'paused': '暂停中', 'review_pending': '等你核对',
                  'completed': '已完成', 'partial_completed': '提前结束'}
FACT_KINDS = {'experience': '经历', 'capability': '能力', 'product': '产品', 'audience': '受众', 'opinion': '观点',
              'goal': '目标', 'constraint': '限制'}
FACT_STATUS = {'self_reported': '你自己说的', 'confirmed': '你确认过', 'inferred': '天机推断的', 'disputed': '有争议',
               'superseded': '已被新说法替代', 'retracted': '已撤回', 'disabled': '已停用'}
PREF_STATUS = {'active': '在用', 'pending': '等你确认', 'superseded': '已被新规则替代', 'disabled': '已停用'}
PLATFORMS = {'*': '所有平台', 'douyin': '抖音', 'xiaohongshu': '小红书', 'moments': '朋友圈', 'wechat_moments': '朋友圈',
             'shipinhao': '视频号', 'channels': '视频号', 'x': 'X', 'wechat': '微信'}
MISSIONS = {'acquisition': '让新的人认识你', 'trust': '建立信任', 'conversion': '促成成交', 'service': '服务老客户',
            'community': '经营社群'}
TURN_KINDS = {'assistant_question': '天机问', 'user_answer': '你答', 'user_volunteered': '你主动说的',
              'review_confirmation': '你的确认'}
CONFIRM_ACTIONS = {'preference': '确认一条长期偏好', 'positioning': '确认定位', 'interview_report': '核对人物报告',
                   'approve_version': '审阅稿件', 'save_learning': '确认收藏', 'select_topic': '更换选题',
                   'select_hook': '更换钩子', 'select_brief': '更换简报'}
POSITION_FIELDS = [('industry', '行业'), ('audience', '写给谁看'), ('need', '他们要什么'), ('service', '你提供什么'),
                   ('goal', '想达到什么'), ('role', '你的角色'), ('difference', '和别人的不同'), ('boundaries', '不做什么'),
                   ('feasibility', '做得动的方式')]
TRAIT_DIMENSIONS = ['决策风格', '表达习惯', '价值观关键词', '情绪触发点', '对读者的态度', '其他观察']
CONFIDENCE = {'high': '把握大', 'medium': '有些把握', 'low': '只是猜测'}
TRAIT_STATUS = {'proposed': '等你看', 'confirmed': '你说对', 'rejected': '你说不对'}
EVIDENCE_KINDS = {'interview': '采访', 'chat': '对话', 'writing': '你写过的文字'}
STATEMENT_KINDS = ('user_answer', 'user_volunteered')


def consent_view(scope: dict) -> dict:
    return dict(store=bool(scope.get('store_allowed')), personalization=bool(scope.get('use_for_personalization')),
                public=bool(scope.get('use_in_public_content')))


def effective_status(state: dict, collection: str, row: dict) -> str:
    """和引擎 state_service.effective_status 同一套规则：停用、被替代都从追加事件里算。"""
    status = row.get('status', 'active')
    for event in state.get('change_log', []):
        if event.get('entity_id') == row.get('id') and event.get('action') in ('disable', 'supersede'):
            status = 'disabled' if event['action'] == 'disable' else 'superseded'
    predecessor = 'previous_id' if collection == 'facts' else 'replaces'
    if any(x.get(predecessor) == row['id'] for x in state.get(collection, [])):
        status = 'superseded'
    return status


def file_name(value: str) -> str:
    name = PureWindowsPath(value).name if '\\' in value else PurePosixPath(value).name
    return name or value


def turn_catalog(state: dict) -> dict:
    """每段原话属于哪次采访、是第几问的回答。"""
    turns = {t['id']: t for t in state.get('raw_turns', [])}
    catalog = {}
    for number, session in enumerate(state.get('interview_sessions', []), 1):
        asked = {}
        for tid in session['turn_refs']:
            turn = turns.get(tid)
            if turn is None:
                continue
            if turn['kind'] == 'assistant_question':
                for qid in turn['question_ids']:
                    asked[qid] = len(asked) + 1
            catalog[tid] = dict(session=session, session_no=number,
                                numbers=[asked[q] for q in turn['question_ids'] if q in asked])
    return catalog


def turn_source(turn: dict, where: dict | None) -> dict:
    kind = turn['kind']
    if where:
        label = SESSION_TYPES.get(where['session']['session_type'], '采访')
        if where['numbers'] and kind in ('user_answer', 'assistant_question'):
            label += ' · 第 ' + '、'.join(str(n) for n in where['numbers']) + ' 问'
        elif kind == 'user_volunteered':
            label += ' · 你主动补充的'
        elif kind == 'review_confirmation':
            label += ' · 你的核对'
        origin = 'interview'
    elif turn.get('input_channel') == 'file':
        source_file = (turn.get('extensions') or {}).get('source_file')
        label = '你给的资料' + (' · ' + file_name(source_file) if isinstance(source_file, str) and source_file else '')
        origin = 'file'
    else:
        label = '对话里你说的话' if kind != 'review_confirmation' else (
            '网页上你点的确认' if turn.get('via') == 'workbench' else '对话里你的确认')
        origin = 'chat'
    return dict(kind=origin, label=label, turn_id=turn['id'], when=turn['created_at'])


def sources(state: dict, refs: list, catalog: dict) -> list:
    turns = {t['id']: t for t in state.get('raw_turns', [])}
    evidence = {e['evidence_id']: e for e in state.get('evidence', [])}
    references = {r['id']: r for r in state.get('references', [])}
    rows = []
    for ref in refs:
        if ref in turns:
            rows.append(turn_source(turns[ref], catalog.get(ref)))
            continue
        item = evidence.get(ref)
        if item is None:
            continue
        if item['source_id'] in turns:
            rows.append(turn_source(turns[item['source_id']], catalog.get(item['source_id'])))
        elif item['source_id'] in references:
            rows.append(dict(kind='reference', label='资料：' + references[item['source_id']]['title'], turn_id=None,
                             when=item['accessed_at']))
        else:
            rows.append(dict(kind='method' if item['source_type'] == 'method' else 'reference',
                             label=('方法库：' if item['source_type'] == 'method' else '资料：') + item['locator'],
                             turn_id=None, when=item['accessed_at']))
    return rows


def quote(state: dict, turn_id: str | None) -> dict | None:
    turn = next((t for t in state.get('raw_turns', []) if t['id'] == turn_id), None)
    return dict(turn_id=turn['id'], text=turn['raw_text'], when=turn['created_at']) if turn else None


def facts_view(state: dict, catalog: dict, effective: dict | None = None) -> dict:
    rows = []
    for fact in state.get('facts', []):
        status = effective_status(state, 'facts', fact)
        rows.append(dict(
            id=fact['id'], text=fact['text'], section=fact['section'], kind_label=FACT_KINDS.get(fact['kind'], fact['kind']),
            status=status, status_label=FACT_STATUS.get(status, status),
            in_use=status not in ('disabled', 'superseded', 'retracted', 'disputed'),
            sources=sources(state, fact['source_refs'], catalog),
            consent=consent_view((effective or {}).get(fact['id']) or fact['permissions'])))
    groups = [dict(section=name, items=[r for r in rows if r['section'] == name and r['in_use']]) for name in DIMENSIONS]
    return dict(groups=[g for g in groups if g['items']], empty_sections=[g['section'] for g in groups if not g['items']],
                retired=[r for r in rows if not r['in_use']], in_use_count=sum(r['in_use'] for r in rows))


def scope_label(platform: str, purpose: str) -> str:
    """引擎里平台和用途可以写多个，用 / 隔开。"""
    if platform == '*' and purpose == '*':
        return '所有平台、所有内容'
    where = '、'.join(PLATFORMS.get(x, x) for x in platform.split('/'))
    what = '所有内容' if purpose == '*' else '、'.join(MISSIONS.get(x, x) for x in purpose.split('/'))
    return where + ' · ' + what


def preferences_view(state: dict, catalog: dict) -> dict:
    rows = []
    for pref in state.get('preferences', []):
        status = effective_status(state, 'preferences', pref)
        rows.append(dict(
            id=pref['id'], rule=pref['rule'], scope_label=scope_label(pref['platform'], pref['purpose']),
            status=status, status_label=PREF_STATUS.get(status, status), in_use=status == 'active',
            can_disable=status in ('active', 'pending'), sources=sources(state, pref['source_refs'], catalog),
            confirmed=quote(state, pref.get('confirmation_ref')), created_at=pref['created_at']))
    order = {'active': 0, 'pending': 1}
    rows.sort(key=lambda r: order.get(r['status'], 2))
    return dict(items=rows, in_use_count=sum(r['in_use'] for r in rows))


def positioning_view(state: dict) -> dict:
    active_id = state.get('active_positioning_id')
    position = next((p for p in state.get('positionings', []) if p['id'] == active_id), None)
    active = None
    if position:
        confirm = [e for e in state['change_log'] if e['entity_type'] == 'positioning' and e['entity_id'] == active_id
                   and e['action'] == 'confirm']
        facts = {f['id']: f['text'] for f in state['facts']}
        active = dict(
            id=position['id'],
            fields=[dict(label=label, value=position['fields'][key]) for key, label in POSITION_FIELDS],
            pillars=position['fields']['content_pillars'],
            credibility=[facts[i] for i in position['fields']['credibility'] if i in facts],
            assumptions=position['assumptions'],
            confirmed=quote(state, confirm[-1]['confirmation_ref']) if confirm else None)
    return dict(active=active, candidate_count=sum(p['id'] != active_id for p in state.get('positionings', [])),
                axes=axes_view(state))


def axes_view(state: dict) -> dict | None:
    """使命、题型、钩子、语气、形式：引擎把它们存在创作任务的简报里，这里取最近一份。"""
    latest = None
    for task in state.get('tasks', []):
        brief = next((b for b in task['briefs'] if b['id'] == task['brief_ref']), None)
        if brief and (latest is None or brief['created_at'] > latest[1]['created_at']):
            latest = (task, brief)
    if latest is None:
        return None
    task, brief = latest
    fields = brief['fields']
    topic = next((o for o in task['topics'] if o['id'] == fields['selected_topic_id']), None)
    hook = next((o for o in task['hooks'] if o['id'] == fields['selected_hook_id']), None)
    picks = [e for e in state['change_log'] if e['entity_type'] == 'task' and e['entity_id'] == task['id']
             and e['action'] == 'select' and e.get('confirmation_ref')]
    mission = MISSIONS.get(fields['mission'], fields['mission'])
    if fields.get('mission_original'):
        mission += '（你的原话：' + fields['mission_original'] + '）'
    return dict(
        platform_label=PLATFORMS.get(task['platform'], task['platform']), when=brief['created_at'],
        confirmed=quote(state, picks[-1]['confirmation_ref']) if picks else None,
        items=[dict(label='使命', value=mission),
               dict(label='题型', value=(topic['mechanism'] + '：' + topic['text']) if topic else '还没选'),
               dict(label='钩子', value=(hook['mechanism'] + '：' + hook['text']) if hook else '还没选'),
               dict(label='语气', value=fields['tone']),
               dict(label='形式', value=fields['format'])])


def turn_view(turn: dict, effective: dict | None = None) -> dict:
    extensions = turn.get('extensions') or {}
    source_file = extensions.get('source_file')
    confirmation = turn.get('confirmation')
    return dict(
        id=turn['id'], kind=turn['kind'], kind_label=TURN_KINDS.get(turn['kind'], turn['kind']), text=turn['raw_text'],
        when=turn['created_at'], from_file=file_name(source_file) if isinstance(source_file, str) and source_file else None,
        channel_label='在工作台网页上点的确认' if turn.get('via') == 'workbench' else
        {'transcript': '语音转写', 'file': '来自资料'}.get(turn.get('input_channel')),
        confirms=CONFIRM_ACTIONS.get(confirmation['action'], '确认一次操作') if confirmation else None,
        is_yours=turn['kind'] != 'assistant_question', is_statement=turn['kind'] in STATEMENT_KINDS,
        consent=consent_view((effective or {}).get(turn['id']) or turn['consent_scope']))


def interviews_view(state: dict, effective: dict | None = None) -> dict:
    turns = {t['id']: t for t in state.get('raw_turns', [])}
    sessions = []
    for number, session in enumerate(state.get('interview_sessions', []), 1):
        rounds, current, asked = [], None, 0
        for tid in session['turn_refs']:
            turn = turns.get(tid)
            if turn is None:
                continue
            if turn['kind'] == 'assistant_question':
                first = asked + 1
                asked += len(turn['question_ids'])
                label = '第 %d 问' % first if asked == first else '第 %d 至 %d 问' % (first, asked)
                current = dict(label=label, question=turn_view(turn), answers=[])
                rounds.append(current)
            else:
                if current is None:
                    current = dict(label='开场', question=None, answers=[])
                    rounds.append(current)
                current['answers'].append(turn_view(turn, effective))
        sessions.append(dict(id=session['id'], number=number,
                             type_label=SESSION_TYPES.get(session['session_type'], '采访'),
                             state_label=SESSION_STATES.get(session['state'], session['state']),
                             asked_count=asked, rounds=rounds))
    loose = [turn_view(t, effective) for t in state.get('raw_turns', []) if not t.get('session_id')]
    yours = sum(t['kind'] != 'assistant_question' for t in state.get('raw_turns', []))
    return dict(sessions=sessions, loose=loose, yours_count=yours)


def portrait_view(payload: dict, known_turns: set) -> dict:
    payload = payload.get('result', payload) if isinstance(payload, dict) else {}
    traits = []
    for trait in payload.get('traits') or []:
        evidence = [dict(kind_label=EVIDENCE_KINDS.get(e.get('kind'), '依据'), note=e.get('note') or '',
                         turn_id=e.get('ref') if e.get('ref') in known_turns else None)
                    for e in trait.get('evidence') or []]
        dimension = trait.get('dimension') if trait.get('dimension') in TRAIT_DIMENSIONS else '其他观察'
        traits.append(dict(id=trait['id'], dimension=dimension, statement=trait.get('statement', ''), evidence=evidence,
                           confidence=trait.get('confidence', 'low'),
                           confidence_label=CONFIDENCE.get(trait.get('confidence'), '只是猜测'),
                           status=trait.get('status', 'proposed'),
                           status_label=TRAIT_STATUS.get(trait.get('status'), '等你看'),
                           updated_at=trait.get('updated_at')))
    groups = [dict(dimension=d, items=[t for t in traits if t['dimension'] == d]) for d in TRAIT_DIMENSIONS]
    report = payload.get('report') if isinstance(payload.get('report'), dict) else None
    if report and not report.get('summary'):
        report = None
    return dict(groups=[g for g in groups if g['items']], count=len(traits),
                waiting_count=sum(t['status'] == 'proposed' for t in traits), report=report)


def inbox_view(payload: dict) -> dict:
    payload = payload.get('result', payload) if isinstance(payload, dict) else {}
    items = [dict(id=i['id'], text=i.get('text', ''), target=i.get('target'), created_at=i.get('created_at'),
                  status=i.get('status', 'pending')) for i in payload.get('items') or []]
    items.sort(key=lambda i: i['created_at'] or '', reverse=True)
    return dict(items=items, pending_count=sum(i['status'] == 'pending' for i in items))


def consent_targets(state: dict) -> list:
    """引擎允许改授权的对象：每条事实，和本人陈述的原话（提问、确认回复不算）。"""
    return [f['id'] for f in state.get('facts', [])] + [t['id'] for t in state.get('raw_turns', []) if t['kind'] in STATEMENT_KINDS]


def profile_view(status: dict, effective: dict | None = None) -> dict:
    """status 命令的整份输出 → 档案页的前四个板块。

    effective 是引擎 consent show 给出的“现在生效的授权”（编号 → 三维授权）。没有授权变更时不用传，登记时的授权就是现在的。
    """
    state = status['state']
    catalog = turn_catalog(state)
    return dict(
        workspace=dict(name=file_name(status['workspace']), synthetic=bool(state.get('synthetic')),
                       revision=state['revision'], updated_at=state['updated_at']),
        facts=facts_view(state, catalog, effective), preferences=preferences_view(state, catalog),
        positioning=positioning_view(state), interviews=interviews_view(state, effective))

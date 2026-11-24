"""首页“今天”和稿件页要显示的东西：从引擎的 JSON 整理出来。纯函数，不读写任何文件。"""
from __future__ import annotations

import views

TASK_TYPES = {'writing': '写稿', 'rewrite': '改写', 'topics': '选题', 'hooks': '开头', 'content_brief': '创作简报',
              'storyboard': '分镜', 'imitation': '仿写', 'secondary_creation': '二次创作', 'title': '标题', 'cover': '封面',
              'hotspot': '热点', 'hotspots': '热点', 'launch': '起号计划', 'review': '复盘', 'benchmark': '对标拆解',
              'positioning': '定位', 'profile_report': '人物报告', 'interview': '采访', 'supplement': '补充资料',
              'script': '脚本', 'shoot': '拍摄'}
TASK_STATES = {'collecting': '刚开始', 'options_ready': '等你选', 'selection_pending': '等你选', 'drafting': '写到一半',
               'review_pending': '等你看', 'approved': '已定稿', 'exported': '已导出', 'archived': '已归档', 'blocked': '卡住了'}
CLAIM_TYPES = {'personal_fact': '你的经历', 'external_fact': '外部事实', 'interpretation': '解读', 'advice': '建议',
               'creative': '创作发挥'}
SUPPORT = {'supported': '核对过', 'unreviewed': '还没核对', 'unsupported': '依据不够', 'uncertain': '拿不准'}
SESSION_NEWS = {'completed': '做完了', 'partial_completed': '提前结束了', 'paused': '先暂停了', 'review_pending': '做完了，人物报告等你核对',
                'interviewing': '继续进行'}
# 引擎检查稿子时给的原因 → 大白话。认不出的原样显示。
REASONS = {
    '正文未保留已选钩子；需要新版本或明确选择变体': '开头不是你选定的那句了。想换开头，要回到对话里重新选。',
    '正文含禁止公开的原文': '正文里有你没授权公开的原话或事实。',
    '口播超出简报时长；压缩或显式建立长版简报': '念出来会超过简报定的时长，要压短一些。',
    '疑似本人资历或数量未经声明核对': '有一句像是在讲你自己的资历或数字，还没有逐句核对过依据。',
    '正文出现禁用表达': '正文里出现了简报里说不要用的说法。',
    '事实声明仍待逐句语义核对': '有讲事实的句子还没逐句核对。',
    '事实声明缺少类型与授权匹配的已读证据': '有讲事实的句子缺少可以公开引用的依据。',
    '声明定位不在正文中': '有一条核对记录对应的那句话，正文里已经找不到了。',
    '稿件与当前选项不一致': '这一版用的选题或开头，和现在选定的不一样。',
    '稿件简报不是当前选定版本': '这一版是照旧简报写的，简报后来改过。',
    '简报引用未获准公开或失效的事实': '简报里用到的一条事实，现在没有公开授权，或者已经停用。',
    '作品证据缺少用途或公开授权': '这一版引用的依据里，有的没有公开授权。',
    '引用的知识源已停用': '引用的一份资料已经停用。',
    '本人证据原始授权不可用': '引用的一段你的原话，现在没有公开授权。',
    '个人事实已被更正或停用': '引用的一条关于你的事实，已经被更正或停用。',
    '正文与口播段落不一致': '正文和分段对不上。',
    '分镜段落引用或时间码不正确': '分镜里的段落或时间对不上。',
    '分镜时间超过简报时长': '分镜加起来超过了简报定的时长。',
    '镜头分配时长不足以按配置语速朗读；请调整或提供实际试读时长': '有的镜头时间太短，按正常语速念不完。',
    '声明ID重复': '核对记录有重复。',
    '尚无逐句声明清单；需要宿主检查事实覆盖，不能由空清单推定无事实': '这一版还没有逐句核对的清单，讲事实的地方要让天机再查一遍。',
    '档案或上游选择变化，需在审阅时核对当前版本': '你的档案或选题后来变过，这一版要重新核对。',
    '来源为宿主报告或用户提供；不等于独立核验网页现状': '有的依据是天机转述或你提供的，没有独立查证过。',
}


def plain(reason: str) -> str:
    if reason in REASONS:
        return REASONS[reason]
    if reason.startswith('正文逐字搬用了'):
        return '正文里有一长串和参考资料一模一样的话，这份资料没有授权照搬。'
    return reason


def short(text: str, limit: int = 28) -> str:
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[:limit] + '…'


def option(task: dict, pool: str, identifier) -> dict | None:
    return next((o for o in task[pool] if o['id'] == identifier), None)


def task_title(task: dict) -> str:
    topic = option(task, 'topics', task['selected_refs']['topic_id'])
    if topic:
        return topic['text']
    kind = TASK_TYPES.get(task['task_type'], task['task_type'])
    return views.PLATFORMS.get(task['platform'], task['platform']) + ' · ' + kind + ('（还没选题）' if task['topics'] else '')


def task_events(state: dict, task: dict) -> list:
    return [e for e in state['change_log'] if e['entity_type'] == 'task' and e['entity_id'] == task['id']]


def touched(state: dict, task: dict) -> str | None:
    times = [v['created_at'] for v in task['versions']] + [b['created_at'] for b in task['briefs']]
    times += [e['created_at'] for e in task_events(state, task)]
    return max(times) if times else None


def missing(task: dict) -> list:
    """这篇还差什么。按引擎的任务状态说，不猜。"""
    out = []
    refs = task['selected_refs']
    latest = task['versions'][-1] if task['versions'] else None
    if task['topics'] and not refs['topic_id']:
        out.append('天机给了 %d 个选题，等你选一个。' % len(task['topics']))
    elif task['hooks'] and not refs['hook_id']:
        out.append('天机给了 %d 个开头，等你选一个。' % len(task['hooks']))
    elif refs['topic_id'] and not task['brief_ref'] and not latest:
        out.append('选题定了，简报还没定。')
    elif task['brief_ref'] and not latest:
        out.append('简报定了，正文还没写。')
    if latest:
        receipt = latest.get('validation_receipt') or {}
        if receipt.get('blockers'):
            out.append('最新一版被检查拦下了，要改过再存一版。')
        elif task['state'] == 'review_pending':
            out.append('最新一版等你看。看完回到对话里说“定稿”，天机会逐句核对再定。')
        elif task['state'] == 'approved':
            out.append('已经定稿，还没导出。')
    if task['requires_revalidation']:
        out.append('你的档案或选择后来变过，这篇要重新核对。')
    return out


def check_label(version: dict) -> str:
    receipt = version.get('validation_receipt') or {}
    if receipt.get('blockers'):
        return '被拦下'
    return '硬性检查通过' if receipt else '还没检查'


def draft_row(state: dict, task: dict) -> dict:
    latest = task['versions'][-1] if task['versions'] else None
    return dict(id=task['id'], title=task_title(task), platform_label=views.PLATFORMS.get(task['platform'], task['platform']),
                type_label=TASK_TYPES.get(task['task_type'], task['task_type']), state=task['state'],
                state_label=TASK_STATES.get(task['state'], task['state']), version_count=len(task['versions']),
                saved_at=latest['created_at'] if latest else None, check_label=check_label(latest) if latest else None,
                touched_at=touched(state, task), missing=missing(task))


def drafts_view(state: dict) -> dict:
    rows = [draft_row(state, t) for t in state.get('tasks', [])]
    rows.sort(key=lambda r: r['touched_at'] or '', reverse=True)
    return dict(items=rows, with_text_count=sum(r['version_count'] > 0 for r in rows))


# ---------- 单篇 ----------
def paragraphs(task: dict, version: dict, state: dict, catalog: dict) -> list:
    parent = next((v for v in task['versions'] if v['id'] == version['parent_version_id']), None)
    old_by_id = {s['id']: s['text'] for s in parent['segments']} if parent else {}
    same_shape = parent is not None and len(parent['segments']) == len(version['segments'])
    hook = option(task, 'hooks', version['selected_refs'].get('hook_id'))
    rows = []
    for index, segment in enumerate(version['segments']):
        if parent is None:
            old = None
        elif segment['id'] in old_by_id:
            old = old_by_id[segment['id']]
        else:
            old = parent['segments'][index]['text'] if same_shape else ''
        basis = []
        if index == 0 and hook and segment['text'].startswith(hook['text']):
            basis.append(dict(label='你选定的开头（' + hook['mechanism'] + '）', turn_id=None, note=None))
        for claim in version['claims']:
            if claim['text_span'] not in segment['text']:
                continue
            found = views.sources(state, claim['evidence_refs'], catalog)
            note = CLAIM_TYPES.get(claim['claim_type'], '') + ' · ' + SUPPORT.get(claim['support_status'], '')
            for source in found or [dict(label='还没有依据', turn_id=None)]:
                basis.append(dict(label=source['label'], turn_id=source.get('turn_id'), note=note, span=claim['text_span']))
        rows.append(dict(id=segment['id'], number=index + 1, text=segment['text'], basis=basis,
                         old=old if parent is not None and old != segment['text'] else None,
                         is_new=parent is not None and old == ''))
    return rows


def used_view(state: dict, task: dict, version: dict, catalog: dict) -> dict:
    """这一版用了什么：引擎记在版本和简报上的依据、事实、偏好、收藏。"""
    evidence = {e['evidence_id']: e for e in state['evidence']}
    words, methods, others = [], [], []
    for ref in version['evidence_refs']:
        item = evidence.get(ref)
        if item is None:
            continue
        label = (views.sources(state, [ref], catalog) or [dict(label=item['locator'])])[0]
        row = dict(label=label['label'], turn_id=label.get('turn_id'))
        (words if item['source_type'] == 'personal' else methods if item['source_type'] == 'method' else others).append(row)
    brief = next((b for b in task['briefs'] if b['id'] == version['brief_id']), None)
    facts = {f['id']: f['text'] for f in state['facts']}
    prefs = {p['id']: p['rule'] for p in state['preferences']}
    saves = {s['id']: s['gist'] for s in state.get('saves', [])}
    return dict(words=words, methods=methods, others=others,
                facts=[facts[i] for i in (brief['fields']['personal_material_refs'] if brief else []) if i in facts],
                preferences=[prefs[i] for i in version['preference_ids'] if i in prefs],
                saves=[short(saves[i], 40) for i in version.get('save_refs', []) if i in saves])


def title_candidates(task: dict, version: dict | None) -> dict:
    """引擎没有单独存标题。版本上记了标题就用它，否则用选题方向（引擎要求它同样不超过 20 字）。"""
    extra = (version or {}).get('extensions') or {}
    noted = [t for t in ([extra.get('title')] + list(extra.get('titles') or [])) if isinstance(t, str) and t.strip()]
    if noted:
        return dict(source='version', items=[dict(text=t, chosen=i == 0) for i, t in enumerate(dict.fromkeys(noted))])
    chosen = task['selected_refs']['topic_id']
    rows = [dict(text=o['text'], chosen=o['id'] == chosen) for o in task['topics']]
    rows.sort(key=lambda r: not r['chosen'])
    return dict(source='topic', items=rows)


def draft_view(state: dict, task_id: str, version_id: str | None = None) -> dict | None:
    task = next((t for t in state.get('tasks', []) if t['id'] == task_id), None)
    if task is None:
        return None
    catalog = views.turn_catalog(state)
    versions = [dict(id=v['id'], number=i + 1, saved_at=v['created_at'], check_label=check_label(v))
                for i, v in enumerate(task['versions'])]
    version = next((v for v in task['versions'] if v['id'] == version_id), None) or (task['versions'][-1] if task['versions'] else None)
    page = dict(task=draft_row(state, task), versions=versions, version=None, titles=title_candidates(task, version),
                target_ids=[task['id']] + [v['id'] for v in task['versions']])
    if version:
        number = next(v['number'] for v in versions if v['id'] == version['id'])
        rows = paragraphs(task, version, state, catalog)
        page['version'] = dict(id=version['id'], number=number, saved_at=version['created_at'], is_latest=number == len(versions),
                               has_previous=version['parent_version_id'] is not None,
                               changed_count=sum(r['old'] is not None for r in rows),
                               paragraphs=rows, used=used_view(state, task, version, catalog))
    return page


def validation_view(outcome: dict) -> dict:
    blockers = [plain(b) for b in outcome.get('blockers') or []]
    duration = outcome.get('duration') or {}
    seconds = duration.get('estimated_seconds')
    return dict(passed=not blockers,
                label='被拦下了' if blockers else '硬性检查通过',
                summary='这一版有 %d 处要改，改过再存一版。' % len(blockers) if blockers
                else '字面上的硬性检查过了。讲事实的句子对不对，还要天机逐句核对、你再看一遍。',
                blockers=blockers, warnings=[plain(w) for w in outcome.get('warnings') or []],
                seconds=round(seconds) if isinstance(seconds, (int, float)) else None)


# ---------- 首页 ----------
def last_view(state: dict) -> dict | None:
    """上次停在哪：最近动过的那篇。"""
    rows = [draft_row(state, t) for t in state.get('tasks', [])]
    written = [r for r in rows if r['saved_at']]
    if written:   # 有正文的稿子优先：按最新一版的保存时间
        return max(written, key=lambda r: r['saved_at'])
    rows = [r for r in rows if r['touched_at']]
    return max(rows, key=lambda r: r['touched_at']) if rows else None


def waiting_view(state: dict, can_confirm_preference: bool) -> dict:
    """等你点头：只列引擎里确实处于待确认状态的东西。"""
    catalog = views.turn_catalog(state)
    items = []
    for pref in state.get('preferences', []):
        if views.effective_status(state, 'preferences', pref) != 'pending':
            continue
        said = views.sources(state, pref['source_refs'], catalog)
        items.append(dict(kind='preference', id=pref['id'], text=pref['rule'], when=pref['created_at'],
                          scope_label=views.scope_label(pref['platform'], pref['purpose']),
                          said=views.quote(state, said[0]['turn_id']) if said and said[0].get('turn_id') else None,
                          can_confirm=can_confirm_preference))
    for task in state.get('tasks', []):
        refs = task['selected_refs']
        stage = 'topic' if task['topics'] and not refs['topic_id'] else 'hook' if task['hooks'] and not refs['hook_id'] else None
        if stage and task['state'] not in ('archived',):
            pool = task['topics'] if stage == 'topic' else task['hooks']
            items.append(dict(kind=stage, id=task['id'], when=touched(state, task), title=task_title(task),
                              platform_label=views.PLATFORMS.get(task['platform'], task['platform']),
                              options=[dict(id=o['id'], text=o['text'], mechanism=o['mechanism'], why=o['reasons']['personal'],
                                            tradeoff=o['tradeoff']) for o in pool]))
        elif task['state'] == 'review_pending' and task['versions']:
            latest = task['versions'][-1]
            items.append(dict(kind='review', id=task['id'], when=latest['created_at'], title=task_title(task),
                              version_number=len(task['versions']), check_label=check_label(latest)))
    for number, session in enumerate(state.get('interview_sessions', []), 1):
        if session['state'] == 'review_pending':
            items.append(dict(kind='report', id=session['id'], when=None,
                              text=views.SESSION_TYPES.get(session['session_type'], '采访') + '做完了，人物报告等你核对。'))
    candidates = [p for p in state.get('positionings', []) if p['id'] != state.get('active_positioning_id')]
    if candidates and not state.get('active_positioning_id'):
        items.append(dict(kind='positioning', id=candidates[-1]['id'], when=candidates[-1]['created_at'],
                          text='天机做了 %d 版定位，还没有你确认过的。' % len(candidates)))
    return dict(items=items, count=len(items))


def timeline_view(state: dict, notes: list, limit: int = 40) -> list:
    """最近动态：把引擎记下的改动翻成大白话，新的在前。"""
    rows = []

    def add(when, text, who='tianji', link=None):
        if when:
            rows.append(dict(when=when, text=text, who=who, link=link))

    turns = {t['id']: t for t in state.get('raw_turns', [])}
    tasks = {t['id']: t for t in state.get('tasks', [])}
    prefs = {p['id']: p for p in state.get('preferences', [])}
    versions = {v['id']: (t, i + 1, v) for t in state.get('tasks', []) for i, v in enumerate(t['versions'])}

    for session in state.get('interview_sessions', []):
        answers = [turns[i] for i in session['turn_refs'] if i in turns and turns[i]['kind'] in views.STATEMENT_KINDS]
        days = {}
        for turn in answers:
            days.setdefault(turn['created_at'][:10], []).append(turn)
        name = views.SESSION_TYPES.get(session['session_type'], '采访')
        for group in days.values():
            add(max(t['created_at'] for t in group), '你在%s里说了 %d 段话。' % (name, len(group)), 'you', '/profile#sec-turns')
    for turn in state.get('raw_turns', []):
        if turn.get('input_channel') == 'file' and not turn.get('session_id'):
            name = (turn.get('extensions') or {}).get('source_file')
            add(turn['created_at'], '你交了一份资料' + ('：' + views.file_name(name) if isinstance(name, str) and name else '') + '。',
                'you', '/profile#sec-turns')
    by_day = {}
    for fact in state.get('facts', []):
        source = next((turns[r] for r in fact['source_refs'] if r in turns), None)
        if source:
            by_day.setdefault(source['created_at'][:10], []).append(source['created_at'])
    for times in by_day.values():
        add(max(times), '天机根据你说的话，记下了 %d 条关于你的事。' % len(times), 'tianji', '/profile#sec-facts')
    for pref in state.get('preferences', []):
        if pref['status'] == 'pending':
            waiting = views.effective_status(state, 'preferences', pref) == 'pending'
            add(pref['created_at'], ('天机猜你有一条偏好，等你确认：' if waiting else '天机猜过你有一条偏好：') + short(pref['rule']),
                'tianji', '/#sec-waiting' if waiting else '/profile#sec-prefs')
        else:
            add(pref['created_at'], '记了一条长期偏好：' + short(pref['rule']), 'you', '/profile#sec-prefs')
    for position in state.get('positionings', []):
        add(position['created_at'], '天机做了一版定位。', 'tianji', '/profile#sec-position')
    for report in state.get('profile_reports', []):
        add(report['created_at'], '天机写了一份人物报告。')
    for task, number, version in versions.values():
        add(version['created_at'], '《%s》存了第 %d 版。' % (short(task_title(task), 22), number), 'tianji', '/drafts#task=' + task['id'])
    for reference in state.get('references', []):
        learned = 'VV-LEARNING' in reference.get('topic_tags', [])
        add(reference['created_at'], ('收进学习库：' if learned else '登记了一份资料：') + short(reference['title']), 'you')
    for save in state.get('saves', []):
        add(save['created_at'], '收藏箱里存了一条：' + short(save['gist']), 'you')
    for profile in state.get('platform_profiles', []):
        add(profile['created_at'], '定了%s的平台档案（第 %d 版）。' % (profile['platform'], profile['version']), 'you')
    for change in state.get('consent_events', []):
        said = []
        for key, label in (('use_for_personalization', '用来更懂你'), ('use_in_public_content', '写进公开内容')):
            if change['change'].get(key) is not None:
                said.append(('可以' if change['change'][key] else '不再') + label)
        add(change['created_at'], '你改了 %d 条内容的授权：%s。' % (len(change['targets']), '、'.join(said)), 'you', '/profile#sec-facts')

    for event in state.get('change_log', []):
        kind, action, details = event['entity_type'], event['action'], event.get('details') or {}
        when = event['created_at']
        if action == 'disable':
            rule = prefs.get(event['entity_id'], {}).get('rule')
            what = {'fact': '一条关于你的事', 'preference': '一条偏好' + ('：' + short(rule) if rule else ''),
                    'reference': '一份资料', 'save': '一条收藏'}.get(kind, '一条内容')
            add(when, '你停用了' + what + '。', 'you', '/profile')
        elif action == 'supersede' and kind == 'preference':
            guessed = prefs.get(event['entity_id'], {}).get('status') == 'pending'
            add(when, '你点头确认了天机猜的那条偏好。' if guessed else '一条偏好被新的规矩替代了。', 'you', '/profile#sec-prefs')
        elif action == 'confirm' and kind == 'positioning':
            add(when, '你确认了定位。', 'you', '/profile#sec-position')
        elif kind == 'task' and event['entity_id'] in tasks:
            task = tasks[event['entity_id']]
            link = '/drafts#task=' + task['id']
            name = '《%s》' % short(task_title(task), 22)
            if action == 'select' and details.get('stage') in ('topic', 'hook'):
                picked = option(task, 'topics' if details['stage'] == 'topic' else 'hooks', event.get('related_id'))
                add(when, ('选定了选题：' if details['stage'] == 'topic' else '选定了开头：') + short(picked['text'] if picked else ''),
                    'you', link)
            elif action == 'select' and details.get('stage') == 'brief':
                add(when, name + '定了创作简报。', 'tianji', link)
            elif action == 'transition' and details.get('stage') in ('topics', 'hooks'):
                add(when, '天机给了一批%s，等你选。' % ('选题' if details['stage'] == 'topics' else '开头'), 'tianji', '/#sec-waiting')
            elif action == 'transition' and details.get('export_kind'):
                add(when, name + '导出了' + ('定稿' if details['export_kind'] == 'approved' else '草稿') + '。', 'tianji', link)
            elif action == 'approve':
                number = versions.get(event.get('related_id'), (None, None, None))[1]
                add(when, '你看过并定稿了%s%s。' % (name, '第 %d 版' % number if number else ''), 'you', link)
        elif kind == 'session' and action == 'transition' and details.get('state') in SESSION_NEWS:
            session = next((s for s in state['interview_sessions'] if s['id'] == event['entity_id']), None)
            name = views.SESSION_TYPES.get(session['session_type'], '采访') if session else '采访'
            add(when, name + SESSION_NEWS[details['state']] + '。', 'tianji', '/profile#sec-turns')
        elif action == 'purge':
            add(when, '你彻底清除了一些资料。', 'you')
        elif action == 'migrate':
            add(when, '资料格式升级了。', 'system')

    for note in notes or []:
        add(note.get('created_at'), '你给天机留了一句话：' + short(note.get('text', '')), 'you', '/#sec-inbox')
        add(note.get('done_at'), '天机处理了你的留言：' + short(note.get('text', '')), 'tianji', '/#sec-inbox')

    rows.sort(key=lambda r: r['when'], reverse=True)
    return rows[:limit]


def home_view(status: dict, notes: list | None, can_confirm_preference: bool) -> dict:
    state = status['state']
    timeline = timeline_view(state, notes or [])
    return dict(
        workspace=dict(name=views.file_name(status['workspace']), synthetic=bool(state.get('synthetic')),
                       revision=state['revision'], updated_at=state['updated_at']),
        last=last_view(state), timeline=timeline, waiting=waiting_view(state, can_confirm_preference),
        draft_count=len(state.get('tasks', [])))

"""创作页：内置的本事目录，和把引擎 JSON 整理成页面要显示的样子（纯函数）。

目录里只有结构信息：名字、一句话用途、交付形态、每一站叫什么。方法正文不在这里，也不在仓库里。
"""
from __future__ import annotations

CREDIT = 'VVAI 调整整理'
UNITS = dict(ip='站', marketing='环节', vlog='步')
RHYTHMS = dict(
    step=dict(label='一步步带我做',
              note='一步步带我做：每一站都把成果给你看。橙色的站要你拿主意，你选了才往下走；别的站看完说“继续”就行。'),
    once=dict(label='一口气给成品',
              note='一口气给成品：路上一站都不停。每一站该做的方法天机照样做完，包括 48 个开头，只是不摆出来问你，最后直接给完整终稿。'))
GROUPS = [
    dict(id='base', title='底座', hint='先有它，后面的都更准'),
    dict(id='topic', title='找题', hint='不知道拍什么的时候'),
    dict(id='route', title='两条主线', hint='一条视频从头做到终稿，就是上面那两条路'),
    dict(id='shared', title='主线自带，也能单独用', hint='两条主线的最后一站都会用它'),
    dict(id='addon', title='给已有的稿子加料', hint='主线不会自动做，要你单独点'),
    dict(id='other', title='另外两件事', hint='和写口播稿不是一路'),
]
INTENTS = [
    dict(id='i1', text='不知道今天拍什么', to=['topics'], why='它直接给你 8 条能拍的题。'),
    dict(id='i2', text='有经历有想法，想做成一条视频', to=['ip'], why='七站带你从材料走到终稿。'),
    dict(id='i3', text='想卖东西、想引流', to=['marketing'], why='八环节，结尾带引导动作。'),
    dict(id='i4', text='稿子有了，开头不抓人', to=['opening'], why='一次给你 48 个开头挑。'),
    dict(id='i5', text='稿子太干，想有画面', to=['prop', 'situation'], why='一个给东西，一个给场合。'),
    dict(id='i6', text='稿子太平，想有金句', to=['uplift'], why='告诉你哪句后面可以补什么。'),
    dict(id='i7', text='想拍日常 Vlog', to=['vlog'], why='三套方案比着选。'),
    dict(id='i8', text='看到一条好视频，想学', to=['analysis'], why='先拆明白，再说怎么借。'),
    dict(id='i9', text='还没想清做给谁看', to=['positioning'], why='先把底座打好。'),
    dict(id='i10', text='写出来不像我说的话', to=['style'], why='让它学你的用词和句子。'),
]


def _st(name, gives, you, stop='none'):
    return dict(name=name, gives=gives, you=you, stop=stop)


IP_STATIONS = [
    _st('材料与证据保真', '把你给的材料原样理清：哪些是你的观点和原话，哪些会被当成真实证明来用', '看一眼有没有漏的、理解错的'),
    _st('需求与兴趣', '这条视频给谁看，他们为什么会想看', '哪条不符合你的实际，直接纠正'),
    _st('内容供给与原选题', '这条准备给观众什么内容，并定出原题', '碰上合适的热点时，天机给几个结合方案外加“保留原题”，等你选一个；没有就直接往下走', 'maybe'),
    _st('选题强化', '十九法把原题逐个换切法，不打分、不排名', '浏览一遍，想展开哪些可以说'),
    _st('最终选题', '把强化出来的新题和原题摆在一起，等你拍板', '定一个；也可以保留原题，或者说“你决定”', 'pick'),
    _st('原子生成、全量增补、信息分层与完整初稿', '在你的材料之外补进新的信息点，你原来的材料一条不丢，然后写出完整初稿', '读初稿，想改哪里就说'),
    _st('开头处理与最终整合', '十六法各 3 案，共 48 个开头；你选定后把完整终稿给你', '从 48 个里选一个；也可以让天机替你挑', 'pick'),
]
MARKETING_STATIONS = [
    _st('产品与用户理解', '四项判断：谁需要、产品好在哪、它怎么起作用、凭什么信', '校准一下，哪条说得不对就改', 'pick'),
    _st('获客方向', '十二法比较几种获客方向，给出主推荐和最接近的备选', '选一个方向；碰上合适的热点时，也在这之后问你要不要用', 'pick'),
    _st('选题探索', '原题加十九法出的题，不打分、不排名', '浏览一遍'),
    _st('确定本条选题', '把候选题摆出来等你拍板', '定一个，也可以组合或修改', 'pick'),
    _st('正文信息', '这条必须讲的信息、证据和限定条件', '看有没有不能讲或讲错的'),
    _st('讲述大纲', '先讲什么后讲什么，结尾落在哪个动作上', '看顺序顺不顺'),
    _st('完整初稿', '一篇完整初稿，照你的语言风格写', '读初稿，想改哪里就说'),
    _st('开头处理与最终整合', '十六法各 3 案，共 48 个开头；你选定后给完整终稿，保留结尾的引导动作', '从 48 个里选一个；也可以让天机替你挑', 'pick'),
]
VLOG_STATIONS = [
    _st('说想法', '只问一次：有没有想拍的小事，或者想让观众看到的特点', '有就说，没有就让它照你的定位来', 'maybe'),
    _st('三套里选一套', '三套方案，每套有人物暗线、整体感觉和 15 个场景', '选一整套', 'pick'),
    _st('分镜和 10 首参考音乐', '这一套 15 个场景的“行动、景别、视角、语言”四列分镜，另配 10 首参考音乐', '想改哪一场就说；都不改就往下走', 'pick'),
    _st('定画幅，出故事板', '照分镜一个镜头一张图，拼成一页故事板；这一步要做图能力，现在天机先记下画幅，故事板以后再出', '选 16:9 横屏还是 9:16 竖屏', 'pick'),
]


def _mod(identifier, name, group, use, shape, gives, gets, stops, reads, prompt, placeholder, **extra):
    return dict(id=identifier, name=name, group=group, use=use, shape=shape, gives=gives, gets=gets, stops=stops,
                reads=reads, prompt=prompt, placeholder=placeholder, prompt_once=extra.get('prompt_once'),
                stops_once=extra.get('stops_once'), stations=extra.get('stations') or [],
                uses=extra.get('uses') or [], uses_note=extra.get('uses_note') or '')


# 和引擎 modules list 一字不差（只有名称和结构信息）；平时网页读引擎的目录，这份只在旧引擎上兜底。
CATALOG = [
    _mod('positioning',
         '深度定位',
         'base',
         '搞清账号做给谁看、给什么、你凭什么',
         '一份 13 项定位报告',
         '什么都没有也行；有旧想法、旧报告更好',
         '一份用“我”写的 13 项定位报告，里面有三层观众和当前主攻哪一层',
         '十个主题边聊边定，每个主题聊完等你说采不采用；随时可以说“先给我一版”',
         '只看你给的材料和已有的定位',
         '用深度定位，帮我梳理账号方向',
         '比如：我开了三年咖啡店，不知道该拍给谁看',
         uses=['采访', '人物与内容资产报告', 'IP定位'],
         uses_note='访谈、人物报告和定位都走天机现有的模块，档案以天机的记录为准'),
    _mod('style',
         '语言风格',
         'base',
         '让稿子像你自己说的话',
         '一份语言风格档案',
         '你自己写的、说的，或者你改过的稿',
         '一份语言风格档案：你会用的词、明确不用的说法、句子习惯',
         '每条长期偏好都先问你，同意了才记',
         '定位里和说话有关的部分',
         '用语言风格，学一下我说话的方式',
         '比如：以后口播少用反问',
         uses=['表达润色或明确格式适配'],
         uses_note='长期用词偏好用 preference add 记下；按风格改稿走现有的润色'),
    _mod('topics',
         '选题日报',
         'topic',
         '回答“今天拍什么”',
         '三池 8 条，带口播草稿',
         '定位，或者一句想法；可以指定只要哪一池、要几条',
         '三池共 8 条：时事热点 2 条、时效性需求 3 条、长青系列 3 条，每条有梗概、观众为什么想看、怎么切得不一样和口播草稿',
         '中间不停，直接给。看中哪条，再交给主线做成终稿',
         '定位整份；标题和口播草稿照你的语言风格写',
         '用选题日报，给我今天的三池选题',
         '比如：只要长青系列，五条',
         uses=['选题', '时事检索与创作'],
         uses_note='和天机现有的选题、热点各出一半，每条标明用的是哪套方法'),
    _mod('ip',
         'IP人设视频全流程',
         'route',
         '把你的经历和想法，做成一条立人设的视频',
         '七站 → 完整终稿',
         '材料、经历、一个想法都行',
         '七站走完，拿到带开头的完整终稿。中间经过十九法选题强化、信息点增补和十六法 48 个开头',
         '第 3 站后有合适的热点时让你选要不要用；第 5 站定最终选题；第 7 站从 48 个开头里选一个',
         '定位整份；正文照语言风格写，开头那一站不看语言风格',
         '一步步带我做一条 IP 人设视频',
         '比如：就讲第一次涨价那件事',
         prompt_once='一口气给我一条 IP 人设视频的完整终稿',
         stops_once='路上不停。每一站该做的照样做完，包括 48 个开头，由天机挑好、合稿，只把完整终稿给你',
         stations=IP_STATIONS,
         uses=['选题', '创作简报', '文案与口播', '钩子'],
         uses_note='选题那两站用选题，初稿那一站用简报和文案，最后一站调开头处理（钩子）'),
    _mod('marketing',
         '引流获客视频全流程',
         'route',
         '做一条卖产品或引流的视频文案',
         '八环节 → 完整终稿',
         '产品是什么、想吸引谁',
         '八环节走完，拿到完整终稿，结尾落在一个引导动作上。中间经过十二法定方向、十九法选题和 48 个开头',
         '第 1 环节校准四项判断；第 2 环节选方向；第 4 环节定选题；第 8 环节从 48 个开头里选一个',
         '定位整份；正文照语言风格写，开头那一环不看语言风格',
         '一步步带我做一条引流获客视频',
         '比如：推周末的手冲体验课',
         prompt_once='一口气给我一条引流获客视频的完整终稿',
         stops_once='路上不停。每个环节该做的照样做完，包括 48 个开头，由天机挑好、合稿，只把完整终稿给你',
         stations=MARKETING_STATIONS,
         uses=['选题', '创作简报', '文案与口播', '钩子'],
         uses_note='选题环节用选题，大纲和初稿用简报和文案，最后一环调开头处理（钩子）'),
    _mod('opening',
         '开头处理',
         'shared',
         '设计、改写或诊断一条视频的开头',
         '十六法各 3 案，共 48 个开头',
         '主题、正文或素材',
         '十六法每法 3 个，共 48 个开头，每个有文案和画面',
         '单独用时给完就停，不打分、不排名，你自己挑；挑好后可以让它合进全文',
         '只看定位里“观众是谁”那几项，不看语言风格',
         '用开头处理，给我这篇稿设计开头',
         '比如：用在涨价那篇；别用太夸张的词',
         uses=['钩子'],
         uses_note='单独用和两条主线的开头那一站都出十六法 48 个；在天机写稿链里要几个钩子时，和天机现有的开头公式各出一半，每个候选标明用的是哪套'),
    _mod('prop',
         '道具设计',
         'addon',
         '把观点变成观众看得见的东西',
         '三类各 3 个，带优缺点',
         '一句观点、一段文案、一个知识点或卖点',
         '比喻型、载体型、准备型各 3 个，共 9 个道具构思，每个写清用什么、怎么呈现、为什么适合、优点、缺点',
         '9 个给完就请你选；选定后把道具写进稿子，交完整稿',
         '只看定位里“观众是谁”那几项，不看语言风格',
         '用道具设计，给我这篇稿想道具',
         '比如：我一个人在店里拍，尽量用现成的东西',
         uses=['道具设计'],
         uses_note='道具设计模块：方法在方法 skill tianji-prop 里，选定后的融合稿存成稿件版本'),
    _mod('situation',
         '情境设计',
         'addon',
         '定下谁在哪、对谁说、谁在拍',
         '两类各 2 个情境，各配开头',
         '一个观点、一段稿子或一个生活片段',
         '4 个完整情境：2 个直接对镜头说，2 个现场互动由别人记录；每个配一句开头，最后比较各自吸引谁、优缺点',
         '4 个比完就请你选；选定后全文跟着改，交完整稿',
         '定位整份；台词照语言风格写',
         '用情境设计，给我这篇稿设计情境',
         '比如：只有我一个人、一部手机',
         uses=['情境设计'],
         uses_note='情境设计模块：方法在方法 skill tianji-situation 里，选定后的融合稿存成稿件版本'),
    _mod('uplift',
         '内容升华',
         'addon',
         '给稿子补金句和理论拔高',
         '按原文位置列出可补的话',
         '一篇写好的文案',
         '按原文顺序列出哪句后面可以补什么：金句或理论拔高',
         '列完问你采用哪些、改哪些；确认后融进原文，交完整稿',
         '只看定位里“观众是谁”那几项，不看语言风格',
         '用内容升华，看看我这篇稿哪里可以补',
         '比如：只补最后两段，少用排比',
         uses=['内容升华'],
         uses_note='内容升华模块：方法在方法 skill tianji-uplift 里，可以一次选多条，确认后的整合稿存成稿件版本'),
    _mod('vlog',
         'Vlog设计',
         'other',
         '策划一条日常 Vlog，一直做到故事板',
         '三套各 15 场 → 分镜 → 故事板',
         '想拍的小事，或想让人看到的一个特点；没有也行',
         '先给 3 套方案，每套有人物暗线、整体感觉和 15 个场景；选一套后出四列分镜和 10 首参考音乐；故事板要等以后的做图能力',
         '开头问一次有没有想拍的事；三套里选一套；分镜改不改；横屏还是竖屏',
         '定位整份，不看语言风格',
         '用 Vlog 设计，给我三套方案',
         '比如：想拍周一闭店那天，体现我爱较真',
         stations=VLOG_STATIONS,
         uses=['Vlog设计'],
         uses_note='Vlog设计模块：方法在方法 skill tianji-vlog 里，现在做到分镜和参考音乐，故事板等以后的做图能力'),
    _mod('analysis',
         '视频分析',
         'other',
         '拆一条现成的视频，看它好在哪',
         '十一个观察面的分析',
         '视频文件、文字稿或截图',
         '按实际看到的内容，从十一个观察面里挑有发现的讲，最后说对你有什么可借鉴',
         '只分析，不自动改稿；看得到多少就说多少',
         '先不看你的定位，分析完才对照',
         '用视频分析，拆一下我发给你的这条视频',
         '比如：重点看它的开头和情境',
         uses=['单篇拆解'],
         uses_note='拆解走天机现有的单篇拆解，拆完可以收进学习库'),
]
BASE = [
    dict(title='定位报告', tone='cyan',
         text='你是谁、做给谁看、凭什么。选题日报、两条主线、情境设计、Vlog 设计会看整份；开头处理、道具设计、内容升华只看“观众是谁”那几项。'),
    dict(title='语言风格档案', tone='lav',
         text='你平时怎么说话。写正文、标题、口播时会照着来。开头处理、道具设计、内容升华、Vlog 设计故意不看它，免得把候选都写成一个味道。'),
    dict(title='材料保真', tone='orange',
         text='不换掉你的观点，不替你降温，不硬加和解的结尾。故事和情境可以创作；拿来当真实证明的效果和案例要有依据，没有就提醒你，不拦你。'),
]
GROUP_IDS = {g['id'] for g in GROUPS}
KINDS = ('openings', 'topics', 'choice', 'vlog_sets', 'props', 'situations', 'uplift')


# ---------- 小工具：引擎给的东西一律当成不可信的形状来读 ----------
def unwrap(raw, key: str):
    if isinstance(raw, dict) and isinstance(raw.get('result'), dict):
        raw = raw['result']
    return raw.get(key) if isinstance(raw, dict) else None


def text(value, limit: int = 4000) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ''


def number(value, default: int = 0) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 10000 else default


def rows_of(value, width: int) -> list:
    out = []
    for row in value if isinstance(value, list) else []:
        if isinstance(row, list):
            cells = [text(c, 600) for c in row[:width]]
            out.append(cells + [''] * (width - len(cells)))
    return out[:200]


def lead_of(value) -> list:
    out = [dict(label=text(i.get('label'), 40), text=text(i.get('text'), 600)) for i in (value if isinstance(value, list) else [])
           if isinstance(i, dict)]
    return [i for i in out if i['text']][:6]


# ---------- 目录 ----------
def catalog(engine_modules=None) -> tuple:
    """(目录, 来源)。引擎给了能用的目录就用它的，否则用内置的。"""
    found = []
    for raw in engine_modules if isinstance(engine_modules, list) else []:
        if not isinstance(raw, dict):
            continue
        module = dict(id=text(raw.get('id'), 40), name=text(raw.get('name'), 40), group=text(raw.get('group'), 20),
                      use=text(raw.get('use'), 120), shape=text(raw.get('shape'), 60), gives=text(raw.get('gives'), 300),
                      gets=text(raw.get('gets'), 400), stops=text(raw.get('stops'), 300), reads=text(raw.get('reads'), 200),
                      prompt=text(raw.get('prompt'), 200), prompt_once=text(raw.get('prompt_once'), 200) or None,
                      stops_once=text(raw.get('stops_once'), 300) or None, placeholder=text(raw.get('placeholder'), 80),
                      stations=[_st(text(s.get('name'), 40), text(s.get('gives'), 300), text(s.get('you'), 300),
                                    s.get('stop') if s.get('stop') in ('pick', 'maybe') else 'none')
                                for s in (raw.get('stations') if isinstance(raw.get('stations'), list) else [])
                                if isinstance(s, dict) and text(s.get('name'))][:12],
                      uses=[text(u.get('name'), 40) for u in (raw.get('uses_modules') if isinstance(raw.get('uses_modules'), list) else [])
                            if isinstance(u, dict) and text(u.get('name'), 40)][:8],
                      uses_note=text(raw.get('uses_note'), 300))
        if module['id'] and module['name'] and module['prompt'] and module['group'] in GROUP_IDS:
            found.append(module)
    return (found, 'engine') if found else ([dict(m) for m in CATALOG], 'builtin')


def station_chip(stop: str) -> dict:
    return dict(step=dict(pick=dict(text='等你拿主意', tone='pick'), maybe=dict(text='有热点时等你选', tone='maybe'),
                          none=dict(text='给你看成果', tone='view'))[stop])


def home_view(modules: list, source: str, flows: list | None) -> dict:
    by_id = {m['id']: m for m in modules}
    out = []
    for m in modules:
        stations = []
        for n, s in enumerate(m['stations'], 1):
            last = n == len(m['stations'])
            stations.append(dict(s, n=n, chip=station_chip(s['stop'])['step'],
                                 chip_once=dict(text='只交完整终稿' if last else '不停', tone='end' if last else 'skip')))
        out.append(dict(m, stations=stations, unit=UNITS.get(m['id'], '步'), has_rhythm=bool(m['prompt_once'])))
    groups = [dict(g, modules=[m['id'] for m in out if m['group'] == g['id']]) for g in GROUPS]
    return dict(credit=CREDIT, catalog_source=source, modules=out, groups=[g for g in groups if g['modules']],
                routes=[m['id'] for m in out if m['has_rhythm']],
                intents=[dict(i, to=[t for t in i['to'] if t in by_id]) for i in INTENTS if any(t in by_id for t in i['to'])],
                rhythms=RHYTHMS, base=BASE, flows=flows)


# ---------- 流程 ----------
def flow_row(raw, by_id: dict) -> dict | None:
    if not isinstance(raw, dict) or not text(raw.get('id'), 100):
        return None
    module = text(raw.get('module'), 40)
    known = by_id.get(module)
    stations = raw.get('stations') if isinstance(raw.get('stations'), list) else []
    total = number(raw.get('total')) or len(stations) or (len(known['stations']) if known else 0)
    rhythm = raw.get('rhythm') if raw.get('rhythm') in RHYTHMS else 'step'
    state = raw.get('state') if raw.get('state') in ('done', 'abandoned') else 'active'
    return dict(id=text(raw['id'], 100), module=module, state=state, demo=False, task_id=text(raw.get('task_id'), 100),
                module_name=known['name'] if known else (text(raw.get('module_name'), 40) or module or '创作流程'),
                title=text(raw.get('title'), 120) or '还没起名的一条', rhythm=rhythm, rhythm_label=RHYTHMS[rhythm]['label'],
                has_rhythm=bool(known and known.get('prompt_once')), current=number(raw.get('current')), total=total,
                unit=UNITS.get(module, '步'), waiting=raw.get('waiting') is True and state == 'active', updated_at=text(raw.get('updated_at'), 40))


def flows_view(raw, modules: list) -> list:
    by_id = {m['id']: m for m in modules}
    rows = [flow_row(r, by_id) for r in (unwrap(raw, 'flows') or [])]
    return sorted([r for r in rows if r], key=lambda r: r['updated_at'], reverse=True)[:50]


def block_view(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    kind = raw.get('type')
    if kind == 'items':
        items = [dict(label=text(i.get('label'), 60), text=text(i.get('text')), warn=text(i.get('warn'), 300))
                 for i in (raw.get('items') if isinstance(raw.get('items'), list) else []) if isinstance(i, dict)]
        items = [i for i in items if i['text']][:60]
        return dict(type='items', items=items) if items else None
    if kind == 'table':
        columns = [text(c, 20) for c in (raw.get('columns') if isinstance(raw.get('columns'), list) else [])][:6]
        rows = rows_of(raw.get('rows'), len(columns))
        return dict(type='table', title=text(raw.get('title'), 80), columns=columns, rows=rows,
                    note=text(raw.get('note'), 300)) if columns and rows else None
    if kind == 'links':
        items = []
        for i in raw.get('items') if isinstance(raw.get('items'), list) else []:
            if isinstance(i, dict) and text(i.get('title'), 120):
                url = text(i.get('url'), 500)
                items.append(dict(title=text(i['title'], 120), by=text(i.get('by'), 80), note=text(i.get('note'), 200),
                                  url=url if url.startswith(('https://', 'http://')) else ''))
        return dict(type='links', title=text(raw.get('title'), 80), items=items[:40], note=text(raw.get('note'), 300)) if items else None
    if kind == 'group' and text(raw.get('group_id'), 100):
        return dict(type='group', group_id=text(raw['group_id'], 100), group=None)
    return None


def flow_view(raw, modules: list) -> dict | None:
    flow = unwrap(raw, 'flow')
    by_id = {m['id']: m for m in modules}
    page = flow_row(flow, by_id)
    if page is None:
        return None
    known = by_id.get(page['module'])
    defs = known['stations'] if known else []
    stations = []
    for i, s in enumerate(flow.get('stations') if isinstance(flow.get('stations'), list) else []):
        if not isinstance(s, dict):
            continue
        n = number(s.get('n')) or i + 1
        hint = defs[n - 1] if 0 < n <= len(defs) else None
        state = s.get('state') if s.get('state') in ('done', 'current', 'pending') else ('done' if n < page['current'] else 'current' if n == page['current'] else 'pending')
        stations.append(dict(n=n, saved_at=text(s.get('saved_at'), 40), version=number(s.get('version')), name=text(s.get('name'), 60) or (hint['name'] if hint else '第 %d %s' % (n, page['unit'])),
                             state=state, waiting=s.get('waiting') is True and state == 'current' and page['state'] == 'active',
                             gives=hint['gives'] if hint else '', you=hint['you'] if hint else '',
                             stop=hint['stop'] if hint else 'none',
                             blocks=[b for b in (block_view(b) for b in (s.get('blocks') if isinstance(s.get('blocks'), list) else [])) if b][:40]))
    page.update(stations=stations[:20], total=len(stations) or page['total'], rhythm_note=RHYTHMS[page['rhythm']]['note'], credit=CREDIT,
                draft_note=text(flow.get('note'), 300))
    return page


# ---------- 候选组 ----------
def item_view(raw, keys: list) -> dict | None:
    if not isinstance(raw, dict) or not text(raw.get('id'), 100):
        return None
    fields = raw.get('fields') if isinstance(raw.get('fields'), dict) else {}
    return dict(id=text(raw['id'], 100), fields={k: text(fields.get(k)) for k in keys}, kept=raw.get('kept') is True,
                name=text(raw.get('name'), 80), lead=lead_of(raw.get('lead')), rows=rows_of(raw.get('rows'), 6),
                method_set=text(raw.get('method_set'), 40))


def id_list(value, known: set) -> list:
    """引擎给的一串候选 ID：只留这一组里有的，去掉重复。"""
    out = []
    for v in value if isinstance(value, list) else []:
        if isinstance(v, str) and v in known and v not in out:
            out.append(v)
    return out


def group_view(raw) -> dict | None:
    group = unwrap(raw, 'group')
    if not isinstance(group, dict) or not text(group.get('id'), 100):
        return None
    columns = [dict(key=text(c.get('key'), 30), label=text(c.get('label'), 20))
               for c in (group.get('columns') if isinstance(group.get('columns'), list) else []) if isinstance(c, dict)]
    columns = [c for c in columns if c['key'] and c['label']][:6]
    keys = [c['key'] for c in columns]
    sections, ids = [], set()
    for i, s in enumerate(group.get('sections') if isinstance(group.get('sections'), list) else []):
        if not isinstance(s, dict):
            continue
        items = [v for v in (item_view(x, keys) for x in (s.get('items') if isinstance(s.get('items'), list) else [])) if v][:30]
        if items:
            ids.update(x['id'] for x in items)
            sections.append(dict(n=number(s.get('n')) or i + 1, name=text(s.get('name'), 60), category=text(s.get('category'), 40),
                                 lead=lead_of(s.get('lead')), items=items))
    extras = [dict(id=text(e.get('id'), 100), label=text(e.get('label'), 40), note=text(e.get('note'), 200))
              for e in (group.get('extras') if isinstance(group.get('extras'), list) else []) if isinstance(e, dict)]
    extras = [e for e in extras if e['id'] and e['label']][:6]
    ids.update(e['id'] for e in extras)
    selected = text(group.get('selected'), 100)
    selected = selected if selected in ids else ''
    kind = group.get('kind') if group.get('kind') in KINDS else 'choice'
    multiple = group.get('multiple') is True
    sets = [dict(id=text(m.get('id'), 40), name=text(m.get('name'), 40) or text(m.get('id'), 40))
            for m in (group.get('method_sets') if isinstance(group.get('method_sets'), list) else []) if isinstance(m, dict) and text(m.get('id'), 40)][:4]
    expect = group.get('expect') if isinstance(group.get('expect'), dict) else {}
    split = [text(x, 40) for x in (expect.get('split_evenly') if isinstance(expect.get('split_evenly'), list) else []) if text(x, 40)][:4]
    items_only = {i['id'] for s in sections for i in s['items']}
    picked = id_list(group.get('selected_items'), ids) if multiple else []
    if not picked and selected:
        picked = [selected]
    if len(picked) > 1:
        picked = [i for i in picked if i in items_only]   # 额外选项只能单独选
    merged = id_list(group.get('merged_items'), ids) or ([text(group.get('merged_item'), 100)] if text(group.get('merged_item'), 100) in ids else [])
    out = dict(id=text(group['id'], 100), flow_id=text(group.get('flow_id'), 100), station=number(group.get('station')), kind=kind,
               title=text(group.get('title'), 120), columns=columns, row_columns=[text(c, 20) for c in (group.get('row_columns') if isinstance(group.get('row_columns'), list) else [])][:6],
               sections=sections[:40], extras=extras, count=sum(len(s['items']) for s in sections),
               allow_delegate=group.get('allow_delegate') is True, selected=picked[0] if picked else '', selected_items=picked,
               multiple=multiple, max_select=number(group.get('max_select')) if multiple and number(group.get('max_select')) >= 2 else None,
               merged_items=merged, method_sets=sets, split_evenly=[x for x in split if any(m['id'] == x for m in sets)] if split else [],
               delegated=group.get('delegated') is True, declined=group.get('declined') is True,
               status=group.get('status') if group.get('status') in ('open', 'selected', 'declined', 'merged') else 'open',
               replaced_by=text(group.get('replaced_by'), 100), note=text(group.get('note'), 300), kept_error=text(group.get('kept_error'), 300),
               label=text((group.get('selection') or {}).get('label') if isinstance(group.get('selection'), dict) else '', 120))
    if split and not out['split_evenly']:
        out['split_evenly'] = split
    for s in out['sections']:
        for item in s['items']:
            item['set_name'] = set_name(out, item['method_set'])
            item['label'] = item_label(out, item['id'])
    return out


def set_name(group: dict, set_id: str) -> str:
    if not set_id:
        return ''
    return next((m['name'] for m in group['method_sets'] if m['id'] == set_id), set_id)


def item_label(group: dict, item_id: str) -> str:
    """一个候选说成一句人话：按钮点下去记成本人原话时用，页面上也照这个显示。"""
    for e in group['extras']:
        if e['id'] == item_id:
            return e['label']
    two_sets = len(group['method_sets']) >= 2
    for s in group['sections']:
        for k, item in enumerate(s['items'], 1):
            if item['id'] != item_id:
                continue
            first = next((v for v in item['fields'].values() if v), '')
            if two_sets and item['method_set']:
                name = set_name(group, item['method_set'])
                return '%s「%s」（第 %d 个）' % (name, item['name'], k) if item['name'] else '%s的第 %d 个' % (name, k)
            if group['kind'] == 'uplift':
                where = s['name'] or '第 %d 处' % s['n']
                return where + '的' + (item['name'] or (first if len(first) <= 20 else first[:19] + '…'))
            if group['kind'] in ('openings', 'props', 'situations'):
                return '第 %d 法「%s」的第 %d 案' % (s['n'], s['name'], k) if group['kind'] == 'openings' else '%s的第 %d 个' % (s['name'], k)
            if group['kind'] == 'topics':
                return '第 %d 法「%s」的%s' % (s['n'], s['name'], item['fields'].get('title') or '')
            if item['name'] and first and group['kind'] == 'choice' and first.strip() != item['name'].strip():
                return item['name'] + '——' + (first if len(first) <= 40 else first[:39] + '…')
            return item['name'] or first or '选定的那个'
    return ''


def selected_label(group: dict) -> str:
    """把选中的那个（多选的组是那几个）说成一句人话，给“复制给天机”和读回核对用。"""
    if group['declined']:
        return '这一组都不要'
    if group['delegated']:
        return '交给天机挑'
    chosen = group.get('selected_items') or ([group['selected']] if group['selected'] else [])
    return '、'.join(x for x in (item_label(group, i) for i in chosen) if x)

"""创作页的虚构示例。只在 --demo 且引擎还没有流程命令时出现，页面上会标“示例数据”。

形状和向引擎要的 flow show / candidates show 一模一样，所以示例走的是和真数据同一条整理路径。
人物“林夏 · 社区咖啡店”和所有内容都是编的；大段的候选放在 create_demo.json 里。
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'create_demo.json'


def _items(*pairs) -> dict:
    return dict(type='items', items=[dict(label=p[0], text=p[1], warn=p[2] if len(p) > 2 else '') for p in pairs])


def _station(n, name, state, blocks=(), waiting=False) -> dict:
    return dict(n=n, name=name, state=state, waiting=waiting, blocks=list(blocks))


def seed() -> dict:
    bulk = json.loads(DATA.read_text(encoding='utf-8'))
    base = datetime.now(timezone.utc)

    def ago(**kw):
        return (base - timedelta(**kw)).isoformat()

    groups = {}

    def group(identifier, flow, station, kind, title, **extra):
        groups[identifier] = dict(dict(id=identifier, flow_id=flow, station=station, kind=kind, title=title, columns=[],
                                       sections=[], extras=[], allow_delegate=True, selected=None, delegated=False,
                                       status='open'), **extra)
        return dict(type='group', group_id=identifier)

    # ---- 一条 IP 人设视频，走到第 7 站，等着挑开头 ----
    ip = 'FLOW-demo-ip'
    topics = group('CAND-demo-topics', ip, 5, 'topics', '十九个新题加原题，定一个',
                   columns=[dict(key='title', label='新题'), dict(key='gist', label='准备讲什么')],
                   sections=[dict(n=t['n'], name=t['name'], category=t['category'],
                                  items=[dict(id='OPT-demo-topic-%d' % t['n'], fields=dict(title=t['title'], gist=t['gist']))])
                             for t in bulk['topics']],
                   extras=[dict(id='OPT-demo-topic-keep', label='保留原题', note='《第一次涨价，我是怎么跟老客人说的》')],
                   selected='OPT-demo-topic-12', status='merged')
    openings = group('CAND-demo-openings', ip, 7, 'openings', '十六法各 3 案，共 48 个开头',
                     columns=[dict(key='text', label='文案'), dict(key='scene', label='画面')],
                     sections=[dict(n=m['n'], name=m['name'],
                                    items=[dict(id='OPT-demo-open-%d-%d' % (m['n'], k), fields=dict(text=i['text'], scene=i['scene']),
                                                kept=(m['n'], k) in ((8, 2), (1, 3)))
                                           for k, i in enumerate(m['items'], 1)]) for m in bulk['openings']])
    ip_flow = dict(id=ip, module='ip', title='第一次涨价，我是怎么跟老客人说的', rhythm='step', current=7, waiting=True,
                   updated_at=ago(hours=2), stations=[
        _station(1, '材料与证据保真', 'done', [_items(
            ('你的原话 · 4 段', '涨价前一晚没睡好，怕老客人觉得我变了；第二天没贴通知，站在吧台后面一个一个当面说；有位阿姨说“三块钱我出得起，你别把味道改了就行”；后来明白客人在意的不是那三块钱。'),
            ('你的观点 · 原样保留', '客人在意的不是那三块钱，是你有没有把他当回事。'),
            ('会被当成真实证明的 1 处', '“涨价以后老客人一个没少。”', '提醒：这句是效果，要有依据。你说先不写进稿子。'))]),
        _station(2, '需求与兴趣', 'done', [_items(
            ('主要给谁看', '自己开小店、快要涨价、又怕得罪老客人的店主。这是你定位报告里当前主攻的那一层。'),
            ('他们为什么想看', '自己也要开这个口了，想知道别人是怎么说的、说完客人什么反应。'),
            ('顺带会看的人', '爱逛小店的客人，好奇老板涨价前在想什么。'))]),
        _station(3, '内容供给与原选题', 'done', [_items(
            ('给观众的内容', '一段亲身经过，加一个可以照着做的做法：当面说，先讲原因。'),
            ('原题', '《第一次涨价，我是怎么跟老客人说的》'),
            ('热点要不要用', '当时有“咖啡豆又涨了”的新闻，天机给过两个结合方案和“保留原题”。你选了保留原题。'))]),
        _station(4, '选题强化', 'done', [_items(
            ('十九法各出了一个新题', '把原题换十九种切法，每法一个，不打分、不排名。十九个新题都摆在下一站里。'))]),
        _station(5, '最终选题', 'done', [topics]),
        _station(6, '原子生成、全量增补与完整初稿', 'done', [_items(
            ('补进来的信息点 · 34 个', '比如：涨价前一周豆子进价的变化；你练开场白时改掉的三个说法；阿姨那句话之后你做的第一件事。你原来的 4 段话一句没丢。'),
            ('完整初稿', '初稿已经存成稿件，到“稿件”里可以看全文、自己改段落。'))]),
        _station(7, '开头处理与最终整合', 'current', [openings], waiting=True)])

    # ---- 一条引流获客视频，走到第 2 环节，等着选方向 ----
    mk = 'FLOW-demo-mk'
    direction = group('CAND-demo-direction', mk, 2, 'choice', '十二法比下来，最合适的三个获客方向',
                      columns=[dict(key='text', label='方向'), dict(key='why', label='为什么')],
                      sections=[dict(n=1, name='获客方向', items=[
                          dict(id='OPT-demo-dir-1', name='主推荐', fields=dict(text='从“周末不知道带孩子去哪”切入，体验课是答案之一', why='这层人还没决定做什么，离你的主攻层最近，内容也好拍')),
                          dict(id='OPT-demo-dir-2', name='最接近的备选', fields=dict(text='从“在家冲不出店里的味道”切入，体验课教会一个动作', why='对已经在喝手冲的人最有吸引力，但人少一些')),
                          dict(id='OPT-demo-dir-3', name='另一个方向', fields=dict(text='从“一个人也能来的周末活动”切入', why='能吸引新面孔，和产品的关系要多讲两句'))])])
    mk_flow = dict(id=mk, module='marketing', title='周末手冲体验课', rhythm='step', current=2, waiting=True, updated_at=ago(days=1), stations=[
        _station(1, '产品与用户理解', 'done', [_items(
            ('谁需要', '周末想找点事做的街坊，和喝了一阵手冲、想自己动手的人。'),
            ('产品好在哪', '两小时，四个人一桌，每人亲手冲三杯，豆子可以带走。'),
            ('它怎么起作用', '现场有人看着你冲，一次就能找到自己哪一步不对。'),
            ('凭什么信', '你说课后有人发来在家冲的照片。', '提醒：这要当真实证明用的话，得是真有的照片。你说有，到时候给。'))]),
        _station(2, '获客方向', 'current', [direction], waiting=True)]
        + [_station(n, name, 'pending') for n, name in ((3, '选题探索'), (4, '确定本条选题'), (5, '正文信息'), (6, '讲述大纲'), (7, '完整初稿'), (8, '开头处理与最终整合'))])

    # ---- 一条 Vlog，走到第 2 步，等着选一套 ----
    vl = 'FLOW-demo-vlog'
    sets = group('CAND-demo-vlogsets', vl, 2, 'vlog_sets', '三套方案，选一整套', row_columns=['场景', '具体内容与行动', '内心 OS'],
                 sections=[dict(n=1, name='三套方案', items=[
                     dict(id='OPT-demo-set-%d' % k, name=s['name'], lead=[dict(label='人物暗线', text=s['line']), dict(label='整体感觉', text=s['feel'])],
                          rows=s['rows']) for k, s in enumerate(bulk['vlog_sets'], 1)])], allow_delegate=False)
    ratio = group('CAND-demo-ratio', vl, 4, 'choice', '故事板用横屏还是竖屏', columns=[dict(key='text', label='画幅'), dict(key='why', label='适合')],
                  sections=[dict(n=1, name='画幅', items=[
                      dict(id='OPT-demo-ratio-h', name='16:9 横屏', fields=dict(text='16:9 横屏', why='适合 B 站、视频号横版')),
                      dict(id='OPT-demo-ratio-v', name='9:16 竖屏', fields=dict(text='9:16 竖屏', why='适合抖音、小红书'))])], allow_delegate=False)
    boards = [dict(type='table', title=b['title'], columns=['行动', '景别', '视角', '语言'], rows=b['rows']) for b in bulk['storyboard']]
    boards[-1]['note'] = '示例只写了前 3 场。真数据里 15 场的分镜都在这里，一场一张表。'
    music = dict(type='links', title='10 首参考音乐', note='这 10 个是编出来占位的曲名。真数据里每首都有歌名、艺人和核验过的试听链接。',
                 items=[dict(title=m['title'], by='占位曲名', note=m['note'], url='') for m in bulk['music']])
    vl_flow = dict(id=vl, module='vlog', title='周一闭店日的 Vlog', rhythm='step', current=2, waiting=True, updated_at=ago(hours=5), stations=[
        _station(1, '说想法', 'done', [_items(
            ('你说想拍的', '周一闭店那天怎么过。'), ('想让人看到的特点', '爱较真。'),
            ('这次给谁看', '开小店的人，和爱逛小店的街坊。他们会被“老板不开店的那天到底在干嘛”吸引。三套分别跟着一天走、跟着一包豆子走、跟着人走。'))]),
        _station(2, '三套里选一套', 'current', [sets], waiting=True),
        _station(3, '分镜和 10 首参考音乐', 'pending', boards + [music]),
        _station(4, '定画幅，出故事板', 'pending', [ratio])])

    return dict(flows={f['id']: f for f in (ip_flow, mk_flow, vl_flow)}, groups=groups, notes=[])

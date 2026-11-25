"""创作页的测试：整理层、引擎还没有流程命令时、--demo、以及引擎有了这些命令以后（用替身）。

工作区全是临时的合成数据。WithEngine 和 Mismatch 两组用 fake_create_engine.py 模拟引擎尚未加入的命令，
证明的是网页调用层的行为，不代表真引擎已有这些命令。
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import support
from support import engine_json, engine_status
from test_server import WithSite

import create_demo
import create_views as views

FAKE = Path(__file__).resolve().parent / 'fake_create_engine.py'
ROOT = Path(__file__).resolve().parents[1]
IP, VLOG, MK = 'FLOW-demo-ip', 'FLOW-demo-vlog', 'FLOW-demo-mk'
OPENINGS, TOPICS, SETS = 'CAND-demo-openings', 'CAND-demo-topics', 'CAND-demo-vlogsets'


def group_of(page: dict, n: int) -> dict:
    return next(b for b in page['stations'][n - 1]['blocks'] if b['type'] == 'group')


class Shapes(unittest.TestCase):
    def test_builtin_catalog_is_structure_only(self):
        """内置目录是 11 样本事，只有名字和一两句说明，没有方法正文。"""
        modules, source = views.catalog(None)
        self.assertEqual((len(modules), source), (11, 'builtin'))
        self.assertEqual([len(m['stations']) for m in modules if m['stations']], [7, 8, 4])
        longest = max(len(v) for m in modules for v in m.values() if isinstance(v, str))
        self.assertLess(longest, 200)
        self.assertEqual(views.CREDIT, 'VVAI 调整整理')
        for name in ('create_views.py', 'create_bridge.py', 'create_demo.py', 'web/create.js', 'web/create.html'):
            self.assertNotIn('安先生', (ROOT / name).read_text(encoding='utf-8'), name)

    def test_engine_catalog_wins_when_usable(self):
        """引擎给了能用的目录就用引擎的；残缺的条目丢掉，全都不能用就退回内置的。"""
        good = dict(id='x', name='新本事', group='addon', prompt='用新本事', use='u', stations=[dict(name='一'), dict(name='')])
        modules, source = views.catalog([good, dict(id='y', name='', group='addon', prompt='p'), 'junk', dict(id='z', name='n', group='nowhere', prompt='p')])
        self.assertEqual((source, [m['id'] for m in modules], len(modules[0]['stations'])), ('engine', ['x'], 1))
        self.assertEqual(views.catalog([dict(id='y')])[1], 'builtin')

    def test_home_view_marks_stops_for_both_rhythms(self):
        """首页每一站都带两种节奏下的标记：一步步时哪里等你，一口气时只有最后一站交终稿。"""
        page = views.home_view(*views.catalog(None), None)
        ip = next(m for m in page['modules'] if m['id'] == 'ip')
        self.assertEqual([s['chip']['tone'] for s in ip['stations']], ['view', 'view', 'maybe', 'view', 'pick', 'view', 'pick'])
        self.assertEqual([s['chip_once']['tone'] for s in ip['stations']], ['skip'] * 6 + ['end'])
        self.assertEqual((page['routes'], page['flows'], len(page['groups']), len(page['intents'])), (['ip', 'marketing'], None, 6, 10))
        self.assertTrue(all(set(i['to']) <= {m['id'] for m in page['modules']} for i in page['intents']))

    def test_group_view_drops_what_it_cannot_read(self):
        """候选组里读不懂的东西一律丢掉，选中的编号不在组里就当没选。"""
        raw = dict(group=dict(id='CAND-1', kind='weird', columns=[dict(key='text', label='文案'), dict(key='', label='x'), 'junk'],
                              sections=[dict(n=1, name='一法', items=[dict(id='A', fields=dict(text='甲', other='丢'), kept=True), dict(fields={}), 'junk']),
                                        dict(n=2, name='空的', items=[])],
                              extras=[dict(id='K', label='保留'), dict(id='', label='x')], selected='不存在', allow_delegate='yes'))
        g = views.group_view(raw)
        self.assertEqual((g['kind'], g['count'], [c['key'] for c in g['columns']], g['selected'], g['allow_delegate']), ('choice', 1, ['text'], '', False))
        self.assertEqual((g['sections'][0]['items'][0]['fields'], g['sections'][0]['items'][0]['kept'], [e['id'] for e in g['extras']]), ({'text': '甲'}, True, ['K']))
        self.assertIsNone(views.group_view(dict(group=dict(title='没有编号'))))
        self.assertIsNone(views.group_view('junk'))

    def test_flow_view_accepts_wrapped_and_fills_hints(self):
        """flow show 顶层或包在 result 里都认；每一站带上目录里“交什么、你要做什么”。"""
        modules, _ = views.catalog(None)
        raw = create_demo.seed()['flows'][IP]
        for shaped in (dict(flow=raw), dict(result=dict(flow=raw))):
            page = views.flow_view(shaped, modules)
            self.assertEqual((page['module_name'], page['unit'], page['total'], page['current'], page['waiting']), ('IP人设视频全流程', '站', 7, 7, True))
            self.assertEqual([s['state'] for s in page['stations']], ['done'] * 6 + ['current'])
            self.assertTrue(page['stations'][6]['gives'] and page['stations'][6]['stop'] == 'pick')
        self.assertIsNone(views.flow_view(dict(flow=dict(title='没有编号')), modules))
        page = views.flow_view(dict(flow=dict(id='F1', module='新的', stations=[dict(blocks=[dict(type='table', columns=['a'], rows='junk'), dict(type='links', items=[dict(title='歌', url='javascript:alert(1)')])])])), modules)
        self.assertEqual((page['module_name'], page['stations'][0]['blocks'][0]['items'][0]['url']), ('新的', ''))

    def test_selected_label(self):
        """选中的那个能说成一句人话。"""
        seed = create_demo.seed()
        g = views.group_view(dict(group=dict(seed['groups'][OPENINGS], selected='OPT-demo-open-8-2')))
        self.assertEqual(views.selected_label(g), '第 8 法「反常」的第 2 案')
        g = views.group_view(dict(group=seed['groups'][TOPICS]))
        self.assertTrue(views.selected_label(g).startswith('第 12 法「揭秘隐秘」的《'))
        self.assertEqual(views.selected_label(dict(g, delegated=True)), '交给天机挑')

    def test_demo_seed_counts(self):
        """示例数据：十六法各 3 案共 48 个开头，十九法 19 个新题，三套各 15 场。"""
        seed = create_demo.seed()
        openings = views.group_view(dict(group=seed['groups'][OPENINGS]))
        self.assertEqual((len(openings['sections']), openings['count'], {len(s['items']) for s in openings['sections']}), (16, 48, {3}))
        self.assertEqual(views.group_view(dict(group=seed['groups'][TOPICS]))['count'], 19)
        sets = views.group_view(dict(group=seed['groups'][SETS]))
        self.assertEqual([len(i['rows']) for i in sets['sections'][0]['items']], [15, 15, 15])


class Pages(WithSite):
    def test_page_and_static_files(self):
        """/create 能打开，带令牌和安全头；别的页的导航里都有“创作”。"""
        status, headers, body = self.site.get('/create')
        html = body.decode('utf-8')
        self.assertEqual(status, 200)
        self.assertIn(self.site.token, html)
        self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
        self.assertNotRegex(html, r'https?://(?!www\.w3\.org)')
        self.assertNotRegex(html, r'style="|<style|onclick=')
        for name, kind in (('create.js', 'text/javascript'), ('create.css', 'text/css')):
            status, headers, _ = self.site.get('/static/' + name)
            self.assertEqual((status, headers['Content-Type'].split(';')[0]), (200, kind))
        self.assertEqual(self.site.get('/static/create_demo.json')[0], 404)
        for path in ('/', '/drafts', '/saves', '/profile', '/platforms'):
            self.assertIn('<a href="/create" class="nav-link">', self.site.get(path)[2].decode('utf-8'), path)

    def test_writes_need_token(self):
        status, data = self.site.post('/api/create/select', dict(group=OPENINGS, item='X'), headers={'X-Tianji-Token': 'wrong'})
        self.assertEqual(status, 403)


class OldEngine(WithSite):
    """引擎还没有 modules、flow、candidates 这三组命令时（替身模拟旧引擎）。"""
    engine = FAKE
    env = {'TIANJI_FAKE_CREATE': 'none'}

    def test_home_works_without_new_commands(self):
        """首页不等引擎：11 样本事来自内置目录；流程这一块如实说在等引擎更新。"""
        page = self.site.page('/api/create')
        self.assertEqual((len(page['modules']), page['catalog_source'], page['flows']), (11, 'builtin', None))
        self.assertEqual({k: v['state'] for k, v in page['create'].items()},
                         dict(modules='missing', flows='missing', candidates='missing', select='missing', keep='missing'))
        self.assertIn('等引擎更新后出现', page['create']['flows']['note'])
        self.assertEqual((page['credit'], page['workspace']['synthetic']), ('VVAI 调整整理', True))

    def test_flow_and_writes_are_refused_not_faked(self):
        """没有命令时：流程读不了、选择写不了，都明说，什么都不写。"""
        before = self.revision()
        status, _, body = self.site.get('/api/create/flow?id=' + IP)
        self.assertEqual((status, json.loads(body)['ok']), (501, False))
        for path, body in (('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-1-1')),
                           ('/api/create/keep', dict(group=OPENINGS, item='OPT-demo-open-1-1', keep=True))):
            status, data = self.site.post(path, body)
            self.assertEqual((status, data['ok']), (501, False), path)
            self.assertIn('等引擎更新后出现' if 'select' in path else '只记在这个页面里', data['error'])
        self.assertEqual(self.site.get('/api/create/nothing')[0], 404)
        self.assertEqual(self.revision(), before)


class RealEngine(WithSite):
    """真引擎：方法目录、流程、候选都有了。"""

    def start_flow(self, module='ip', title='第一次涨价，我是怎么跟老客人说的') -> str:
        return support.engine_write(self.workspace, 'flow', 'start', '--module', module, '--title', title)['result']['flow_id']

    def save(self, flow_id: str, blocks: list) -> None:
        support.engine_write(self.workspace, 'flow', 'save-station', '--id', flow_id, payload=dict(blocks=blocks))

    def test_catalog_comes_from_engine(self):
        """方法目录从引擎读：11 样本事、六组、两条主线的站点，和内置的一致。"""
        page = self.site.page('/api/create')
        self.assertEqual({k: v['state'] for k, v in page['create'].items()},
                         dict(modules='ready', flows='ready', candidates='ready', select='ready', keep='ready'))
        self.assertEqual((page['catalog_source'], len(page['modules']), page['routes'], page['flows']), ('engine', 11, ['ip', 'marketing'], []))
        self.assertEqual([g['id'] for g in page['groups']], ['base', 'topic', 'route', 'shared', 'addon', 'other'])
        stations = {m['id']: len(m['stations']) for m in page['modules'] if m['stations']}
        self.assertEqual(stations, dict(ip=7, marketing=8, vlog=4))
        self.assertTrue(all(i['to'] for i in page['intents']))

    def test_flow_progress_is_real(self):
        """引擎里开一条流程、存第 1 站的成果、标成等本人：首页列出来，流程页照引擎读回的样子画。"""
        fid = self.start_flow()
        self.save(fid, [dict(type='items', items=[dict(label='你的原话', text='涨价前一晚没睡好。', warn='提醒：这句是效果，要有依据。')]),
                        dict(type='table', title='对照', columns=['原话', '用在哪'], rows=[['没睡好', '开头']])])
        support.engine_write(self.workspace, 'flow', 'wait', '--id', fid)
        row = next(f for f in self.site.page('/api/create')['flows'] if f['id'] == fid)
        self.assertEqual((row['module_name'], row['current'], row['total'], row['unit'], row['waiting'], row['state']), ('IP人设视频全流程', 1, 7, '站', True, 'active'))
        page = self.site.page('/api/create/flow?id=' + fid)
        first = page['stations'][0]
        self.assertEqual((page['view'], first['state'], first['waiting'], first['version']), (1, 'current', True, 1))
        self.assertEqual([b['type'] for b in first['blocks']], ['items', 'table'])
        self.assertEqual(first['blocks'][0]['items'][0]['warn'], '提醒：这句是效果，要有依据。')
        self.assertTrue(first['gives'] and page['draft_note'])
        self.assertEqual([s['state'] for s in page['stations'][1:]], ['pending'] * 6)
        self.assertEqual(self.site.get('/api/create/flow?id=FLOW-none')[0], 404)

    def test_ended_flow(self):
        """结束的流程不在“做到一半的”里，打开它不再显示在等你。"""
        fid = self.start_flow('vlog', '周一闭店日')
        support.engine_write(self.workspace, 'flow', 'wait', '--id', fid)
        support.engine_write(self.workspace, 'flow', 'end', '--id', fid)
        self.assertEqual(self.site.page('/api/create')['flows'], [])
        page = self.site.page('/api/create/flow?id=' + fid)
        self.assertEqual((page['state'], page['waiting'], page['stations'][0]['waiting'], page['unit']), ('done', False, False, '步'))

    def test_ask_is_tied_to_the_flow(self):
        """针对一条流程的留言带着流程编号进留言箱，流程页读得回来。"""
        fid = self.start_flow()
        status, data = self.site.post('/api/create/ask', dict(text='第 1 站再细一点', target=fid, view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        listed = engine_json(self.workspace, 'inbox', 'list', '--status', 'pending')
        item = next(i for i in listed.get('result', listed)['items'] if '第 1 站再细一点' in i['text'])
        self.assertEqual((item['target'], item['text']), (fid, '第 1 站再细一点'))
        self.assertEqual([n['text'] for n in self.site.page('/api/create/flow?id=' + fid)['notes']['items']], [item['text']])

    def test_start_goes_to_the_real_inbox(self):
        """发起一件事就是把那句话存进留言箱：真写进引擎，再读得回来。"""
        prompt = next(m for m in self.site.page('/api/create')['modules'] if m['id'] == 'topics')['prompt']
        status, data = self.site.post('/api/inbox/add', dict(text=prompt + '。补充：只要长青系列', view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        listed = engine_json(self.workspace, 'inbox', 'list', '--status', 'pending')
        self.assertIn(prompt + '。补充：只要长青系列', [i['text'] for i in listed.get('result', listed)['items']])
        self.assertIn(prompt + '。补充：只要长青系列', [i['text'] for i in self.site.page('/api/create')['inbox']['items']])

    def save_group(self, flow_id: str, allow_delegate=True) -> dict:
        group = dict(kind='openings', title='两法各 2 案，共 4 个开头', allow_delegate=allow_delegate,
                     columns=[dict(key='text', label='文案'), dict(key='scene', label='画面')],
                     sections=[dict(n=1, name='不稳定状态登场', items=[dict(fields=dict(text='新价目表压在收银台下面。', scene='清晨的吧台')),
                                                                  dict(fields=dict(text='我刚把“拿铁 25”写上黑板又擦掉。', scene='傍晚门口')) ]),
                               dict(n=2, name='反常', items=[dict(fields=dict(text='别人涨价怕人知道，我追着告诉。', scene='早高峰')),
                                                           dict(fields=dict(text='涨价通知一张都没贴。', scene='玻璃门前'))])])
        return support.engine_write(self.workspace, 'candidates', 'save', '--flow', flow_id, payload=group)['result']

    def test_candidates_are_real(self):
        """候选组：引擎存一组，流程页画出来；网页上留下、选定都经引擎写入并读回；选过就锁住。"""
        fid = self.start_flow()
        saved = self.save_group(fid)
        gid, ids = saved['group_id'], [i for s in saved['options'] for i in s['ids']]
        page = self.site.page('/api/create/flow?id=' + fid)
        self.assertTrue(page['waiting'])
        group = next(b for b in page['stations'][0]['blocks'] if b['type'] == 'group')['group']
        self.assertEqual((group['id'], group['kind'], group['count'], [len(s['items']) for s in group['sections']], group['status']), (gid, 'openings', 4, [2, 2], 'open'))
        self.assertTrue(group['note'])
        status, data = self.site.post('/api/create/keep', dict(group=gid, item=ids[2], keep=True))
        self.assertEqual((status, data['verified']), (200, True))
        shown = engine_json(self.workspace, 'candidates', 'show', '--id', gid)['group']
        self.assertEqual([i['id'] for s in shown['sections'] for i in s['items'] if i['kept']], [ids[2]])
        status, data = self.site.post('/api/create/select', dict(group=gid, item=ids[2], view='none'))
        self.assertEqual((status, data['verified'], data['label']), (200, True, '第 2 法「反常」的第 1 案'))
        shown = engine_json(self.workspace, 'candidates', 'show', '--id', gid)['group']
        self.assertEqual((shown['selected'], shown['status'], shown['selection']['confirmed_via'], shown['selection']['confirmed_by']),
                         (ids[2], 'selected', 'workbench', '就它了：第 2 法「反常」的第 1 案'))
        self.assertEqual(data['said'], '就它了：第 2 法「反常」的第 1 案')
        self.assertFalse(self.site.page('/api/create/flow?id=' + fid)['waiting'])
        self.assertEqual(self.site.post('/api/create/select', dict(group=gid, item=ids[0]))[0], 409)
        self.assertEqual(self.site.post('/api/create/keep', dict(group=gid, item=ids[0], keep=True))[0], 409)

    def test_candidates_delegate_rules(self):
        """不让交给天机挑的一组，网页也不让；让的一组，交给天机挑经引擎写入。"""
        fid = self.start_flow()
        strict = self.save_group(fid, allow_delegate=False)['group_id']
        self.assertEqual(self.site.post('/api/create/select', dict(group=strict, delegate=True))[0], 400)
        loose = self.save_group(fid)['group_id']
        status, data = self.site.post('/api/create/select', dict(group=loose, delegate=True))
        self.assertEqual((status, data['verified'], data['label']), (200, True, '交给天机挑'))
        shown = engine_json(self.workspace, 'candidates', 'show', '--id', loose)['group']
        self.assertEqual((shown['delegated'], shown['selection']['confirmed_by']), (True, '这一组交给天机挑'))


class Demo(WithSite):
    """--demo，引擎还没有流程和候选命令（替身模拟旧引擎）：虚构示例，点什么都不写进资料。"""
    demo = True
    engine = FAKE
    env = {'TIANJI_FAKE_CREATE': 'none'}

    def test_home_lists_demo_flows(self):
        page = self.site.page('/api/create')
        self.assertEqual({f['id']: (f['current'], f['total'], f['unit'], f['waiting']) for f in page['flows']},
                         {IP: (7, 7, '站', True), MK: (2, 8, '环节', True), VLOG: (2, 4, '步', True)})
        self.assertEqual({k: v['state'] for k, v in page['create'].items() if k != 'modules'}, dict(flows='demo', candidates='demo', select='demo', keep='demo'))
        self.assertEqual(page['catalog_source'], 'builtin')

    def test_flow_resolves_only_the_viewed_station(self):
        """打开一条流程默认看当前这一站；只有正在看的这一站才去取候选组。"""
        page = self.site.page('/api/create/flow?id=' + IP)
        self.assertEqual((page['view'], page['title'], page['notes']['items']), (7, '第一次涨价，我是怎么跟老客人说的', []))
        self.assertEqual((group_of(page, 7)['group']['count'], group_of(page, 5)['group']), (48, None))
        page = self.site.page('/api/create/flow?id=%s&station=5' % IP)
        topics = group_of(page, 5)['group']
        self.assertEqual((page['view'], topics['kind'], topics['count'], topics['selected'], group_of(page, 7)['group']), (5, 'topics', 19, 'OPT-demo-topic-12', None))
        self.assertEqual(self.site.page('/api/create/flow?id=%s&station=99' % IP)['view'], 7)
        self.assertEqual(self.site.get('/api/create/flow?id=FLOW-none')[0], 404)
        self.assertEqual(self.site.get('/api/create/flow?id=../etc')[0], 400)

    def test_pick_once_then_locked(self):
        """选一个开头：记下来、这一站不再等你；想换另一个被拒绝；同一个再点一次不报错。"""
        before = self.revision()
        status, data = self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-8-2', view='none'))
        self.assertEqual((status, data['demo'], data['verified'], data['label']), (200, True, False, '第 8 法「反常」的第 2 案'))
        self.assertIn('没有写进你的资料', data['message'])
        page = self.site.page('/api/create/flow?id=' + IP)
        self.assertEqual((page['waiting'], page['stations'][6]['waiting'], group_of(page, 7)['group']['selected']), (False, False, 'OPT-demo-open-8-2'))
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-8-1'))[0], 409)
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS, delegate=True))[0], 409)
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-8-2'))[0], 200)
        self.assertEqual(self.revision(), before)

    def test_delegate_and_extras(self):
        """可以交给天机挑；不让代挑的组（三套 Vlog）会拒绝；“保留原题”这类额外选项也能选。"""
        status, data = self.site.post('/api/create/select', dict(group='CAND-demo-direction', delegate=True))
        self.assertEqual((status, data['label']), (200, '交给天机挑'))
        self.assertEqual(self.site.post('/api/create/select', dict(group=SETS, delegate=True))[0], 400)
        status, data = self.site.post('/api/create/select', dict(group=SETS, item='OPT-demo-set-2'))
        self.assertEqual((status, data['label']), (200, '跟一包豆子较真'))
        self.assertEqual(self.site.post('/api/create/select', dict(group=SETS, item='OPT-demo-set-1'))[0], 409)
        self.assertEqual(self.site.post('/api/create/select', dict(group='CAND-demo-ratio', item='OPT-none'))[0], 404)
        self.assertEqual(self.site.post('/api/create/select', dict(group='CAND-none', item='OPT-x'))[0], 404)
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS))[0], 400)

    def test_keep_toggles(self):
        """留下、拿掉：示例里记在内存，读回来跟着变。"""
        kept = lambda: [i['id'] for s in group_of(self.site.page('/api/create/flow?id=' + IP), 7)['group']['sections'] for i in s['items'] if i['kept']]
        self.assertEqual(kept(), ['OPT-demo-open-1-3', 'OPT-demo-open-8-2'])
        self.assertEqual(self.site.post('/api/create/keep', dict(group=OPENINGS, item='OPT-demo-open-3-1', keep=True))[0], 200)
        self.assertEqual(self.site.post('/api/create/keep', dict(group=OPENINGS, item='OPT-demo-open-1-3', keep=False))[0], 200)
        self.assertEqual(kept(), ['OPT-demo-open-3-1', 'OPT-demo-open-8-2'])
        self.assertEqual(self.site.post('/api/create/keep', dict(group=OPENINGS, item='OPT-none', keep=True))[0], 404)

    def test_ask_stays_out_of_real_inbox(self):
        """针对示例流程的留言只放在示例里，不进真的留言箱。"""
        real_before = engine_json(self.workspace, 'inbox', 'list', '--status', 'all')
        status, data = self.site.post('/api/create/ask', dict(text='第 3 法再出三个', target=OPENINGS))
        self.assertEqual((status, data['demo']), (200, True))
        self.assertEqual([n['text'] for n in self.site.page('/api/create/flow?id=' + IP)['notes']['items']], ['第 3 法再出三个'])
        self.assertEqual(self.site.page('/api/create/flow?id=' + VLOG)['notes']['items'], [])
        self.assertEqual(engine_json(self.workspace, 'inbox', 'list', '--status', 'all'), real_before)
        self.assertEqual(self.site.post('/api/create/ask', dict(text='x', target='FLOW-none'))[0], 404)
        self.assertEqual(self.site.post('/api/create/ask', dict(text='  ', target=IP))[0], 400)

    def test_vlog_blocks(self):
        """Vlog 第 3 步：分镜一场一张四列表，另有 10 首参考音乐。"""
        page = self.site.page('/api/create/flow?id=%s&station=3' % VLOG)
        blocks = page['stations'][2]['blocks']
        self.assertEqual([b['type'] for b in blocks], ['table', 'table', 'table', 'links'])
        self.assertEqual((blocks[0]['columns'], len(blocks[3]['items']), page['has_rhythm']), (['行动', '景别', '视角', '语言'], 10, False))


class WithEngine(WithSite):
    """引擎有了这些命令以后（替身模拟）：读的是引擎的数据，选择真的经引擎写入并读回核对。带了 --demo 也不再用示例。"""
    engine = FAKE
    demo = True

    def side(self) -> dict:
        return json.loads((self.workspace / '.tianji-fake-create.json').read_text(encoding='utf-8'))

    def test_reads_from_engine(self):
        page = self.site.page('/api/create')
        self.assertEqual({k: v['state'] for k, v in page['create'].items()}, dict(modules='ready', flows='ready', candidates='ready', select='ready', keep='ready'))
        self.assertEqual(sorted(f['id'] for f in page['flows']), sorted([IP, MK, VLOG]))
        flow = self.site.page('/api/create/flow?id=' + IP)
        self.assertEqual((flow['view'], group_of(flow, 7)['group']['count']), (7, 48))
        self.assertEqual(self.site.get('/api/create/flow?id=FLOW-none')[0], 404)

    def test_select_is_written_and_read_back(self):
        status, data = self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-8-2', view='none'))
        self.assertEqual((status, data['verified'], data.get('demo'), data['label']), (200, True, None, '第 8 法「反常」的第 2 案'))
        self.assertNotIn('示例', data['message'])
        self.assertEqual(self.side()['groups'][OPENINGS]['selected'], 'OPT-demo-open-8-2')
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-1-1'))[0], 409)
        self.assertFalse(self.site.page('/api/create/flow?id=' + IP)['waiting'])
        status, data = self.site.post('/api/create/select', dict(group='CAND-demo-direction', delegate=True))
        self.assertEqual((status, data['verified'], self.side()['groups']['CAND-demo-direction']['delegated']), (200, True, True))

    def test_keep_is_written_and_read_back(self):
        status, data = self.site.post('/api/create/keep', dict(group=OPENINGS, item='OPT-demo-open-3-1', keep=True))
        self.assertEqual((status, data['verified']), (200, True))
        status, data = self.site.post('/api/create/keep', dict(group=OPENINGS, item='OPT-demo-open-8-2', keep=False))
        self.assertEqual((status, data['verified']), (200, True))
        kept = [i['id'] for s in self.side()['groups'][OPENINGS]['sections'] for i in s['items'] if i.get('kept')]
        self.assertEqual(kept, ['OPT-demo-open-1-3', 'OPT-demo-open-3-1'])

    def test_ask_goes_to_inbox_with_target(self):
        """针对一条流程的留言带着它的编号进留言箱，流程页读得回来。"""
        status, data = self.site.post('/api/create/ask', dict(text='第 2 场改成主观视角', target=VLOG, view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertEqual([(n['text'], n['target']) for n in self.site.page('/api/create/flow?id=' + VLOG)['notes']['items']], [('第 2 场改成主观视角', VLOG)])
        self.assertEqual(self.site.page('/api/create/flow?id=' + IP)['notes']['items'], [])


class EngineCatalog(WithSite):
    engine = FAKE
    env = {'TIANJI_FAKE_MODULES': '1'}

    def test_engine_modules_replace_builtin(self):
        page = self.site.page('/api/create')
        self.assertEqual((page['catalog_source'], [m['id'] for m in page['modules']], page['routes']), ('engine', ['ip', 'opening'], ['ip']))


class Mismatch(WithSite):
    engine = FAKE
    env = {'TIANJI_FAKE_CREATE': 'other'}

    def test_shape_mismatch_hides_select(self):
        """命令在、但参数和网页认得的不一样：候选能看，点选这一项不出现，也不会去写。"""
        page = self.site.page('/api/create/flow?id=' + IP)
        self.assertEqual((page['create']['flows']['state'], page['create']['select']['state']), ('ready', 'mismatch'))
        self.assertIn('填法和网页准备的不一样', page['create']['select']['note'])
        self.assertEqual(self.site.post('/api/create/select', dict(group=OPENINGS, item='OPT-demo-open-8-2'))[0], 501)
        self.assertFalse((self.workspace / '.tianji-fake-create.json').exists())


if __name__ == '__main__':
    unittest.main()

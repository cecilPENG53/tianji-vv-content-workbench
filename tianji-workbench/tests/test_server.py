"""天机工作台每个接口的测试。工作区全是临时的合成数据，绝不碰真实资料。"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

import support
from support import Site, fresh_workspace, engine_status, engine_json

import bridge
import serve


class WithSite(unittest.TestCase):
    engine = support.REAL_ENGINE
    demo = False
    env = {}

    def setUp(self):
        self.old_env = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.workspace, self.ids = fresh_workspace('林夏 合成工作区')
        self.site = Site(self.workspace, self.engine, self.demo)

    def tearDown(self):
        self.site.close()
        for key, value in self.old_env.items():
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)

    def revision(self) -> int:
        return engine_status(self.workspace)['revision']


class Pages(WithSite):
    def test_only_listens_on_loopback(self):
        """服务只绑在 127.0.0.1，端口是自动选的空闲端口。"""
        self.assertEqual(self.site.host, '127.0.0.1')
        self.assertGreater(self.site.port, 0)

    def test_pages_are_served_with_token_and_strict_headers(self):
        """六个页面都能打开，带本次启动的口令，不让浏览器留缓存，不许加载站外资源。"""
        titles = {'/': '今天 · 天机工作台', '/create': '创作 · 天机工作台', '/drafts': '稿件 · 天机工作台', '/saves': '收藏箱 · 天机工作台',
                  '/profile': '你的档案 · 天机工作台', '/platforms': '平台 · 天机工作台'}
        self.assertEqual(set(titles), set(serve.PAGES))
        for path, title in titles.items():
            status, headers, body = self.site.get(path)
            page = body.decode('utf-8')
            self.assertEqual(status, 200, path)
            self.assertIn('<title>' + title + '</title>', page)
            self.assertIn(self.site.token, page)
            self.assertNotIn('__TIANJI_TOKEN__', page)
            self.assertEqual(headers['Cache-Control'], 'no-store')
            self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
            self.assertNotRegex(page, r'<[a-z]+[^>]*\sstyle=|<script(?![^>]*\ssrc=)')  # 没有内联样式和内联脚本

    def test_static_files_are_offline_only(self):
        """页面、样式、脚本里没有任何站外地址（CDN、在线字体），也不用浏览器本地存储。"""
        paths = list(serve.PAGES) + ['/static/' + name for name in serve.STATIC]
        self.assertEqual(len(paths), 16)
        for path in paths:
            status, _, body = self.site.get(path)
            self.assertEqual(status, 200, path)
            text = body.decode('utf-8')
            outside = [u for u in re.findall(r'https?://[^\s"\')]+', text) if not u.startswith('http://www.w3.org/')]
            self.assertEqual(outside, [], path)
            self.assertNotRegex(text, r'@import|localStorage|sessionStorage|indexedDB|document\.cookie', path)

    def test_static_whitelist(self):
        """静态文件只给白名单里的，不能顺着路径读到别的文件。"""
        for path in ('/static/serve.py', '/static/../serve.py', '/static/%2e%2e/bridge.py', '/static/', '/bridge.py', '/nope'):
            self.assertEqual(self.site.get(path)[0], 404, path)

    def test_nav_has_no_dead_entries(self):
        """导航里只放做好的页面：六页互相都能点到，每页只有自己那一项亮着，页内链接都指向存在的板块。"""
        for path in serve.PAGES:
            page = self.site.get(path)[2].decode('utf-8')
            nav = re.findall(r'<a href="([^"]+)" class="(nav-link[^"]*)"', page)
            self.assertEqual([href for href, _ in nav], ['/', '/create', '/drafts', '/saves', '/profile', '/platforms'], path)
            self.assertEqual([href for href, cls in nav if 'is-current' in cls], [path])
            for href, _ in nav:
                self.assertEqual(self.site.get(href)[0], 200, href)
            ids = set(re.findall(r'id="([^"]+)"', page))
            anchors = set(re.findall(r'href="#([^"]+)"', page))
            self.assertTrue(anchors <= ids, anchors - ids)
        self.assertEqual(self.site.get('/index.html')[0], 404)

    def test_foreign_host_is_refused(self):
        """别的域名解析到本机（DNS 重绑定）时拒绝。"""
        status, _, _ = self.site.get('/api/profile', headers={'Host': 'evil.example:%d' % self.site.port})
        self.assertEqual(status, 403)

    def test_health(self):
        """健康检查接口。"""
        self.assertEqual(self.site.get_json('/api/health'), dict(ok=True, demo=False))


class ProfileRead(WithSite):
    def test_profile_matches_engine(self):
        """档案页的数据就是引擎里的数据：事实、偏好、定位、原话的条数和内容都对得上。"""
        page = self.site.profile()
        state = engine_status(self.workspace)
        shown = [f for g in page['facts']['groups'] for f in g['items']] + page['facts']['retired']
        self.assertEqual({f['id']: f['text'] for f in shown}, {f['id']: f['text'] for f in state['facts']})
        self.assertEqual(page['facts']['in_use_count'], 8)
        self.assertEqual({p['id']: p['rule'] for p in page['preferences']['items']}, {p['id']: p['rule'] for p in state['preferences']})
        self.assertEqual(page['preferences']['in_use_count'], 2)
        self.assertEqual(page['positioning']['active']['id'], state['active_positioning_id'])
        turns = [t for s in page['interviews']['sessions'] for r in s['rounds'] for t in ([r['question']] if r['question'] else []) + r['answers']]
        turns += page['interviews']['loose']
        self.assertEqual({t['id']: t['text'] for t in turns}, {t['id']: t['raw_text'] for t in state['raw_turns']})
        self.assertEqual(page['workspace']['revision'], state['revision'])
        self.assertTrue(page['workspace']['synthetic'])

    def test_fact_shows_source_and_three_permissions(self):
        """每条事实带来源（哪次采访第几问，或哪份资料）和三维授权。"""
        page = self.site.profile()
        facts = {f['id']: f for g in page['facts']['groups'] for f in g['items']}
        price = facts[self.ids['facts']['price']]
        self.assertEqual(price['sources'][0]['label'], '首次采访 · 第 3 问')
        self.assertEqual(price['consent'], dict(store=True, personalization=True, public=False))
        self.assertEqual(price['status_label'], '你自己说的')
        manager = facts[self.ids['facts']['manager']]
        self.assertEqual(manager['sources'][0]['label'], '你给的资料 · 林夏-开店笔记.md')
        self.assertEqual(facts[self.ids['facts']['roast']]['sources'][0]['label'], '首次采访 · 你主动补充的')
        self.assertEqual(page['facts']['empty_sections'], ['产品或服务', '观点与判断', '表达习惯'])

    def test_preferences_show_scope_and_state(self):
        """每条偏好带适用范围、是否在用；已停用和待确认的分得清。"""
        prefs = {p['id']: p for p in self.site.profile()['preferences']['items']}
        spoken = prefs[self.ids['preferences']['spoken']]
        self.assertEqual((spoken['scope_label'], spoken['status_label'], spoken['in_use'], spoken['can_disable']), ('抖音 · 口播稿', '在用', True, True))
        self.assertEqual(spoken['confirmed']['text'], '对，以后都这样。')
        self.assertEqual(prefs[self.ids['preferences']['address']]['scope_label'], '所有平台、所有内容')
        pending = prefs[self.ids['preferences']['number']]
        self.assertEqual((pending['status_label'], pending['in_use'], pending['confirmed']), ('等你确认', False, None))
        off = prefs[self.ids['preferences']['tags']]
        self.assertEqual((off['status_label'], off['in_use'], off['can_disable']), ('已停用', False, False))

    def test_positioning_is_read_only_with_confirmation(self):
        """定位只读展示，注明哪次确认；使命、题型、钩子、语气、形式取自最近的创作简报。"""
        pos = self.site.profile()['positioning']
        self.assertEqual(pos['active']['confirmed']['text'], '对，就按这个定位来。')
        self.assertEqual([f['label'] for f in pos['active']['fields']][:3], ['行业', '写给谁看', '他们要什么'])
        self.assertEqual(pos['active']['pillars'], ['开店的取舍', '老客人的故事', '咖啡豆和烘焙'])
        self.assertEqual([i['label'] for i in pos['axes']['items']], ['使命', '题型', '钩子', '语气', '形式'])
        self.assertEqual(pos['axes']['items'][0]['value'], '建立信任')
        self.assertIn('第一次涨价', pos['axes']['items'][1]['value'])
        self.assertFalse(any(path.startswith('/api/position') for path in self.site.server.routes))

    def test_interview_rounds_with_consent(self):
        """采访原话按轮次排，每段原话带它自己的授权。"""
        iv = self.site.profile()['interviews']
        session = iv['sessions'][0]
        self.assertEqual((session['type_label'], session['state_label'], session['asked_count']), ('首次采访', '进行中', 6))
        self.assertEqual([r['label'] for r in session['rounds']], ['第 %d 问' % n for n in range(1, 7)])
        third = session['rounds'][2]
        self.assertEqual(third['question']['kind_label'], '天机问')
        self.assertEqual(third['answers'][0]['consent'], dict(store=True, personalization=True, public=False))
        self.assertEqual(session['rounds'][0]['answers'][0]['consent']['public'], True)
        self.assertEqual(session['rounds'][5]['answers'][1]['kind_label'], '你主动说的')
        self.assertEqual(iv['yours_count'], 23 if self.ids['saves'] else 16)   # 平台档案和收藏各带一句你的确认
        self.assertTrue(any(t['from_file'] == '林夏-开店笔记.md' for t in iv['loose']))


class Writes(WithSite):
    def test_disable_preference_writes_and_reads_back(self):
        """停用一条偏好：真的写进引擎，绕开网页直接问引擎也是已停用。"""
        pid = self.ids['preferences']['spoken']
        before = self.revision()
        status, data = self.site.post('/api/preferences/disable', dict(id=pid))
        self.assertEqual((status, data['ok'], data['verified']), (200, True, True))
        row = next(p for p in data['profile']['preferences']['items'] if p['id'] == pid)
        self.assertEqual((row['status'], row['in_use'], row['can_disable']), ('disabled', False, False))
        self.assertEqual(data['profile']['preferences']['in_use_count'], 1)
        state = engine_status(self.workspace)
        self.assertEqual(state['revision'], before + 1)
        self.assertTrue(any(e['entity_id'] == pid and e['action'] == 'disable' for e in state['change_log']))
        self.assertEqual(self.site.profile()['preferences']['in_use_count'], 1)

    def test_disable_twice_is_harmless(self):
        """同一条点两次停用：第二次不再写入，也不报错。"""
        pid = self.ids['preferences']['address']
        self.site.post('/api/preferences/disable', dict(id=pid))
        revision = self.revision()
        status, data = self.site.post('/api/preferences/disable', dict(id=pid))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertEqual(self.revision(), revision)

    def test_disable_fact(self):
        """停用一条事实：写进引擎，事实挪到“已停用”里。"""
        fid = self.ids['facts']['roast']
        status, data = self.site.post('/api/facts/disable', dict(id=fid))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertEqual(data['profile']['facts']['in_use_count'], 7)
        self.assertEqual([f['id'] for f in data['profile']['facts']['retired']], [fid])
        state = engine_status(self.workspace)
        self.assertTrue(any(e['entity_id'] == fid and e['action'] == 'disable' for e in state['change_log']))

    def test_disable_rejects_unknown_and_malformed_ids(self):
        """编号不存在或格式不对：拒绝，什么都不写。"""
        before = self.revision()
        self.assertEqual(self.site.post('/api/preferences/disable', dict(id='P-doesnotexist'))[0], 404)
        self.assertEqual(self.site.post('/api/facts/disable', dict(id=self.ids['preferences']['spoken']))[0], 404)
        for bad in ('', None, '--workspace', '../x', 'a b', 5, 'x' * 200):
            self.assertEqual(self.site.post('/api/preferences/disable', dict(id=bad))[0], 400, bad)
        self.assertEqual(self.revision(), before)

    def test_write_needs_token_origin_and_json(self):
        """修改类请求必须来自这个页面：没口令、别的来源、不是 JSON 都拒绝，且不写入。"""
        pid = self.ids['preferences']['spoken']
        before = self.revision()
        body = dict(id=pid)
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers={'X-Tianji-Token': 'wrong'})[0], 403)
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers={'X-Tianji-Token': ''})[0], 403)
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers={'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers={'Host': 'evil.example'})[0], 403)
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers={'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.site.post('/api/preferences/disable', raw=b'{not json')[0], 400)
        self.assertEqual(self.site.post('/api/preferences/disable', raw=b'[1]')[0], 400)
        self.assertEqual(self.site.post('/api/unknown', body)[0], 404)
        # 超长的请求：服务端读完再回 413；万一连接先被断开（Windows 上偶发），也算被拒绝，下面照样核对没写入
        try:
            self.assertEqual(self.site.post('/api/preferences/disable', raw=b'x' * (serve.MAX_BODY + 1))[0], 413)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass
        self.assertEqual(self.revision(), before)
        good_origin = {'Origin': 'http://127.0.0.1:%d' % self.site.port}
        self.assertEqual(self.site.post('/api/preferences/disable', body, headers=good_origin)[0], 200)

    def test_busy_workspace_gives_plain_message(self):
        """对话里的天机正在保存时（工作区被锁），网页给一句大白话，不写入。"""
        lock = self.workspace / '.write.lock'
        lock.write_text('{"token": "someone-else"}', encoding='utf-8')
        try:
            status, data = self.site.post('/api/preferences/disable', dict(id=self.ids['preferences']['spoken']))
        finally:
            lock.unlink()
        self.assertEqual(status, 423)
        self.assertIn('等几秒再点一次', data['error'])
        self.assertFalse(data['ok'])


class Degraded(WithSite):
    """引擎里还没有的命令：不显示操作，硬要调用也明确拒绝，不假装成功。

    用测试替身的 old 模式固定模拟“一个新命令都没有的旧引擎”，这样不管仓库里的引擎升到哪一版，这组测试都测的是降级。
    """
    engine = support.FAKE_ENGINE
    env = {'TIANJI_FAKE_SHAPE': 'old'}

    def test_without_demo_no_fake_data(self):
        """不带 --demo：引擎没有画像和留言箱时，页面拿到的是空，外加一句大白话说明，绝不给假数据。"""
        page = self.site.profile()
        self.assertFalse(page['demo'])
        self.assertIsNone(page['portrait'])
        self.assertIsNone(page['inbox'])
        for name in ('preference_add', 'consent_update', 'inbox', 'portrait', 'portrait_actions'):
            self.assertEqual(page['features'][name]['state'], 'missing', name)
            self.assertIn('等引擎更新后出现', page['features'][name]['note'], name)
        self.assertNotIn('TRAIT-demo', json.dumps(page, ensure_ascii=False))

    def test_future_actions_are_refused_and_nothing_is_written(self):
        """新增偏好、改授权、留言、画像操作在当前引擎上一律返回“还没有”，工作区一个字不变。"""
        before = self.revision()
        files = sorted(p.name for p in self.workspace.iterdir())
        calls = [('/api/preferences/prepare', dict(rule='标题不用感叹号', platform='*', purpose='*')),
                 ('/api/consent/prepare', dict(id=self.ids['facts']['price'], public=True)),
                 ('/api/inbox/add', dict(text='把结尾改短一点')),
                 ('/api/portrait/confirm', dict(id='TRAIT-x')), ('/api/portrait/reject', dict(id='TRAIT-x')),
                 ('/api/portrait/edit', dict(id='TRAIT-x', statement='改一下')), ('/api/portrait/delete', dict(id='TRAIT-x'))]
        for path, body in calls:
            status, data = self.site.post(path, body)
            self.assertEqual(status, 501, path)
            self.assertFalse(data['ok'], path)
            self.assertIn('没有写入任何东西', data['error'], path)
        self.assertEqual(self.revision(), before)
        self.assertEqual(sorted(p.name for p in self.workspace.iterdir()), files)

    def test_probe_reports_missing_commands(self):
        """启动时逐条探测：旧引擎上十条新命令都不存在。"""
        self.assertEqual({c['state'] for c in self.site.server.workbench.commands.values()}, {'missing'})
        self.assertEqual(set(self.site.server.workbench.commands), set(bridge.FUTURE))


class Demo(WithSite):
    demo = True
    engine = support.FAKE_ENGINE
    env = {'TIANJI_FAKE_SHAPE': 'old'}

    def test_demo_is_labelled_and_never_touches_workspace(self):
        """--demo：画像和留言箱显示内置的虚构示例并明确标注；点任何按钮都不写进工作区。"""
        before = self.revision()
        page = self.site.profile()
        self.assertTrue(page['demo'])
        for name in ('inbox', 'portrait', 'portrait_actions'):
            self.assertEqual(page['features'][name]['state'], 'demo')
            self.assertIn('示例数据', page['features'][name]['note'])
        for name in ('preference_add', 'consent_update'):
            self.assertEqual(page['features'][name]['state'], 'missing')
        self.assertEqual(page['portrait']['count'], 8)
        self.assertTrue(page['portrait']['report']['summary'])
        self.assertEqual(page['inbox']['pending_count'], 2)
        self.assertEqual(page['facts']['in_use_count'], 8)  # 其余板块仍是引擎的真数据

        traits = [t for g in page['portrait']['groups'] for t in g['items']]
        waiting = [t for t in traits if t['status'] == 'proposed']
        status, data = self.site.post('/api/portrait/confirm', dict(id=waiting[0]['id']))
        self.assertEqual((status, data['demo'], data['verified']), (200, True, False))
        self.site.post('/api/portrait/reject', dict(id=waiting[1]['id']))
        self.site.post('/api/portrait/edit', dict(id=waiting[2]['id'], statement='我自己的说法'))
        status, data = self.site.post('/api/portrait/delete', dict(id=waiting[3]['id']))
        after = {t['id']: t for g in data['profile']['portrait']['groups'] for t in g['items']}
        self.assertEqual(after[waiting[0]['id']]['status'], 'confirmed')
        self.assertEqual(after[waiting[1]['id']]['status'], 'rejected')
        self.assertEqual(after[waiting[2]['id']]['statement'], '我自己的说法')
        self.assertNotIn(waiting[3]['id'], after)
        self.assertEqual(data['profile']['portrait']['count'], 7)

        status, data = self.site.post('/api/inbox/add', dict(text='把涨价那篇的结尾改短一点'))
        self.assertEqual((status, data['demo']), (200, True))
        self.assertEqual(data['profile']['inbox']['items'][0]['text'], '把涨价那篇的结尾改短一点')
        self.assertEqual(data['profile']['inbox']['pending_count'], 3)
        self.assertEqual(self.revision(), before)
        self.assertNotIn('demo', ''.join(p.name for p in self.workspace.rglob('*')).lower())

    def test_demo_validates_input(self):
        """示例模式下同样校验：空留言、过长、编号不存在都拒绝。"""
        self.assertEqual(self.site.post('/api/inbox/add', dict(text='   '))[0], 400)
        self.assertEqual(self.site.post('/api/inbox/add', dict(text='字' * 2001))[0], 400)
        self.assertEqual(self.site.post('/api/portrait/edit', dict(id='TRAIT-demo00000000', statement=''))[0], 400)
        self.assertEqual(self.site.post('/api/portrait/confirm', dict(id='TRAIT-none'))[0], 404)

    def test_demo_does_not_unlock_real_writes(self):
        """示例模式不会让“新增偏好”“改授权”变得能用。"""
        self.assertEqual(self.site.post('/api/preferences/prepare', dict(rule='x', platform='*', purpose='*'))[0], 501)
        self.assertEqual(self.site.post('/api/consent/prepare', dict(id=self.ids['facts']['price'], public=True))[0], 501)


class FutureEngine(WithSite):
    """替身包着真引擎：真引擎有的命令（留言箱等）走真的，还没有的（画像）由替身按约定形状补上。"""
    engine = support.FAKE_ENGINE
    demo = True  # 引擎有真命令时，即使带 --demo 也用真的

    def test_features_become_ready(self):
        """探测到命令存在且参数对得上，功能就亮起来；有真命令时不再用示例数据。"""
        page = self.site.profile()
        self.assertEqual({f['state'] for f in page['features'].values()}, {'ready'})
        self.assertEqual(page['portrait']['count'], 3)
        self.assertEqual(page['inbox']['pending_count'], 0)
        self.assertNotIn('demo', json.dumps([page['portrait'], page['inbox']], ensure_ascii=False))
        self.assertEqual([g['dimension'] for g in page['portrait']['groups']], ['决策风格', '表达习惯', '其他观察'])

    def test_portrait_four_actions_read_back(self):
        """画像的说得对、不太对、改一下、删掉：每一步都调命令并读回一致（画像命令目前由替身提供）。"""
        for action, body, check in [
                ('confirm', dict(id='TRAIT-fake0001'), lambda t: t['TRAIT-fake0001']['status'] == 'confirmed'),
                ('reject', dict(id='TRAIT-fake0002'), lambda t: t['TRAIT-fake0002']['status'] == 'rejected'),
                ('edit', dict(id='TRAIT-fake0002', statement='想清楚了就动手。'), lambda t: t['TRAIT-fake0002']['statement'] == '想清楚了就动手。'),
                ('delete', dict(id='TRAIT-fake0003'), lambda t: 'TRAIT-fake0003' not in t)]:
            status, data = self.site.post('/api/portrait/' + action, body)
            self.assertEqual((status, data['verified']), (200, True), action)
            traits = {t['id']: t for g in data['profile']['portrait']['groups'] for t in g['items']}
            self.assertTrue(check(traits), action)
        self.assertEqual(self.site.post('/api/portrait/confirm', dict(id='TRAIT-gone'))[0], 400)
        self.assertEqual(self.site.post('/api/portrait/edit', dict(id='TRAIT-fake0001'))[0], 400)


class ShapeMismatch(WithSite):
    engine = support.FAKE_ENGINE
    env = {'TIANJI_FAKE_SHAPE': 'other'}

    def test_unexpected_arguments_degrade_honestly(self):
        """引擎有这条命令但参数和网页预期的不一样：这块不显示操作，并说明原因，不硬调。"""
        page = self.site.profile()
        self.assertEqual(page['features']['inbox']['state'], 'mismatch')
        self.assertIn('不一样', page['features']['inbox']['note'])
        self.assertIsNone(page['inbox'])
        self.assertEqual(self.site.post('/api/inbox/add', dict(text='留言'))[0], 501)
        self.assertEqual(page['features']['portrait']['state'], 'ready')


class NewEngineCommands(WithSite):
    """对真引擎测留言箱、改授权、记偏好（引擎 v0.3 起有）。引擎没有这些命令时整组跳过，记为 NOT_TESTED。"""

    def setUp(self):
        if not all(support.engine_has(*c) for c in (('consent', 'update'), ('preference', 'add'), ('inbox', 'add'))):
            self.skipTest('这份引擎还没有 inbox、consent update、preference add，没法对真引擎验证')
        super().setUp()

    def consent_events(self) -> list:
        return engine_status(self.workspace)['consent_events']

    def said(self, turn_id: str) -> str:
        turn = next(t for t in engine_status(self.workspace)['raw_turns'] if t['id'] == turn_id)
        if '--via' in self.site.server.workbench.commands['consent.update']['flags']:
            self.assertEqual(turn.get('via'), 'workbench')  # 引擎认得来源标记时，这句确认标成“工作台网页”
        return turn['raw_text']

    def test_real_inbox_add(self):
        """真引擎：留言存进留言箱，直接问引擎也列得出来；以 -- 开头的文字原样保存；留言不改档案的快照编号。"""
        before = self.revision()
        self.assertEqual(self.site.profile()['inbox'], dict(items=[], pending_count=0))
        status, data = self.site.post('/api/inbox/add', dict(text='--workspace 把结尾改短一点'))
        self.assertEqual((status, data['verified']), (200, True), data)
        self.assertTrue(data['id'].startswith('INBOX-'))
        self.assertEqual([i['text'] for i in data['profile']['inbox']['items']], ['--workspace 把结尾改短一点'])
        listed = engine_json(self.workspace, 'inbox', 'list', '--status', 'all')['items']
        self.assertEqual([(i['id'], i['text'], i['status']) for i in listed], [(data['id'], '--workspace 把结尾改短一点', 'pending')])
        self.assertEqual(self.revision(), before)
        self.assertEqual(self.site.post('/api/inbox/add', dict(text=''))[0], 400)
        self.assertEqual(self.site.post('/api/inbox/add', dict(text='字' * 2001))[0], 400)

    def test_real_consent_needs_confirmation_of_the_shown_sentence(self):
        """真引擎：改授权分两步。第一步只给出要确认的那句话，不写入；点确认后，引擎记下的本人原话就是显示过的那一句。"""
        fid = self.ids['facts']['price']
        before = self.revision()
        status, data = self.site.post('/api/consent/prepare', dict(id=fid, public=True))
        self.assertEqual((status, data['sentence']), (200, '我确认：这条事实可以写进公开内容。'))
        self.assertEqual(self.revision(), before)  # 没点确认，什么都没写
        self.assertEqual(self.consent_events(), [])
        status, done = self.site.post('/api/confirm', dict(ticket=data['ticket']))
        self.assertEqual((status, done['verified']), (200, True), done)
        fact = next(f for g in done['profile']['facts']['groups'] for f in g['items'] if f['id'] == fid)
        self.assertEqual(fact['consent'], dict(store=True, personalization=True, public=True))
        event = self.consent_events()[0]
        self.assertEqual((event['targets'], event['change']), ([fid], dict(use_for_personalization=None, use_in_public_content=True)))
        self.assertEqual(self.said(event['confirmation_ref']), '我确认：这条事实可以写进公开内容。')
        self.assertEqual(self.site.post('/api/confirm', dict(ticket=data['ticket']))[0], 409)  # 一张凭条只能用一次
        self.assertEqual(len(self.consent_events()), 1)

        sentence, status, done = self.site.confirmed('/api/consent/prepare', dict(id=fid, public=False, personalization=False))
        self.assertEqual((sentence, status, done['verified']), ('我确认：这条事实不要用来更懂我，不要写进公开内容。', 200, True))
        fact = next(f for g in done['profile']['facts']['groups'] for f in g['items'] if f['id'] == fid)
        self.assertEqual(fact['consent'], dict(store=True, personalization=False, public=False))
        self.assertEqual(self.said(self.consent_events()[1]['confirmation_ref']), sentence)

    def test_real_consent_on_statement_flows_to_page(self):
        """真引擎：收回一段原话的公开授权后，原话和由它得来的事实在页面上都变成不公开；提问不能改。"""
        page = self.site.profile()
        answer = page['interviews']['sessions'][0]['rounds'][3]['answers'][0]
        self.assertTrue(answer['consent']['public'])
        sentence, status, done = self.site.confirmed('/api/consent/prepare', dict(id=answer['id'], public=False))
        self.assertEqual((sentence, status, done['verified']), ('我确认：这段话不要写进公开内容。', 200, True))
        self.assertFalse(done['profile']['interviews']['sessions'][0]['rounds'][3]['answers'][0]['consent']['public'])
        fact = next(f for g in done['profile']['facts']['groups'] for f in g['items'] if f['id'] == self.ids['facts']['told'])
        self.assertFalse(fact['consent']['public'])
        question = page['interviews']['sessions'][0]['rounds'][3]['question']
        self.assertFalse(question['is_statement'])
        status, data = self.site.post('/api/consent/prepare', dict(id=question['id'], public=True))
        self.assertEqual(status, 400)
        self.assertIn('不能改授权', data['error'])

    def test_consent_prepare_rejects_bad_requests(self):
        """改授权的请求不完整、编号不对、凭条是编的：一律拒绝，不写入。"""
        fid = self.ids['facts']['told']
        before = self.revision()
        self.assertEqual(self.site.post('/api/consent/prepare', dict(id=fid))[0], 400)
        self.assertEqual(self.site.post('/api/consent/prepare', dict(id=fid, public='yes'))[0], 400)
        self.assertEqual(self.site.post('/api/consent/prepare', dict(id='F-none', public=True))[0], 404)
        self.assertEqual(self.site.post('/api/consent/prepare', dict(id='--target', public=True))[0], 400)
        for ticket in ('made-up', '', None, 5):
            self.assertEqual(self.site.post('/api/confirm', dict(ticket=ticket))[0], 409, ticket)
        self.assertEqual(self.revision(), before)

    def test_real_preference_add(self):
        """真引擎：网页新增一条偏好也要先确认一句话；引擎里多出这条在用的偏好，确认原话就是显示过的那一句。"""
        before = len(engine_status(self.workspace)['preferences'])
        status, data = self.site.post('/api/preferences/prepare', dict(rule='标题不用感叹号', platform='xiaohongshu', purpose=''))
        self.assertEqual((status, data['sentence']), (200, '我确认把这条记成长期偏好：标题不用感叹号（用在：小红书 · 所有内容）'))
        self.assertEqual(len(engine_status(self.workspace)['preferences']), before)
        status, done = self.site.post('/api/confirm', dict(ticket=data['ticket']))
        self.assertEqual((status, done['verified']), (200, True), done)
        state = engine_status(self.workspace)
        self.assertEqual(len(state['preferences']), before + 1)
        added = state['preferences'][-1]
        self.assertEqual((added['rule'], added['platform'], added['purpose'], added['status']), ('标题不用感叹号', 'xiaohongshu', '*', 'active'))
        confirm = next(t for t in state['raw_turns'] if t['id'] == added['confirmation_ref'])
        self.assertEqual(confirm['confirmation'], dict(action='preference', target_id=added['id']))
        self.assertEqual(confirm['raw_text'], data['sentence'])
        row = next(p for p in done['profile']['preferences']['items'] if p['id'] == added['id'])
        self.assertEqual((row['scope_label'], row['in_use'], row['confirmed']['text']), ('小红书 · 所有内容', True, data['sentence']))
        if '--via' in self.site.server.workbench.commands['preference.add']['flags']:
            self.assertEqual(confirm.get('via'), 'workbench')
            self.assertEqual(row['sources'][0]['label'], '网页上你点的确认')
        self.assertEqual(done['profile']['preferences']['in_use_count'], 3)
        self.assertEqual(self.site.post('/api/preferences/prepare', dict(rule=' ', platform='*', purpose='*'))[0], 400)
        sentence = self.site.post('/api/preferences/prepare', dict(rule='句子要短', platform='*', purpose='口播稿'))[1]['sentence']
        self.assertEqual(sentence, '我确认把这条记成长期偏好：句子要短（用在：所有平台 · 口播稿）')


class Retry(unittest.TestCase):
    def test_revision_conflict_retries_once(self):
        """写入时撞上别处刚保存（快照编号变了）：重读编号再试一次；连撞两次才报错。"""
        class Stub:
            script = Path('nowhere')

            def __init__(self, failures):
                self.failures, self.calls, self.revision = failures, [], 7

            def probe(self, group, action):
                return None

            def run(self, *args):
                self.calls.append(args)
                if args[0] == 'status':
                    self.revision += 1
                    return dict(state=dict(revision=self.revision))
                if self.failures:
                    self.failures -= 1
                    raise bridge.EngineError('资料刚被别处改过', 3, 409)
                return dict(result='ok')

        once = Stub(1)
        self.assertEqual(bridge.Workbench(once)._write(['privacy', 'disable']), dict(result='ok'))
        self.assertEqual([c[-1] for c in once.calls if c[0] == 'privacy'], ['--expected-revision=8', '--expected-revision=9'])
        with self.assertRaises(bridge.EngineError) as caught:
            bridge.Workbench(Stub(2))._write(['privacy', 'disable'])
        self.assertEqual(caught.exception.status, 409)


class Startup(unittest.TestCase):
    def test_refuses_folder_that_is_not_a_workspace(self):
        """指到一个不是天机资料文件夹的目录：不启动，说明原因。"""
        empty = support.base() / 'not-a-workspace'
        empty.mkdir(exist_ok=True)
        with self.assertRaises(bridge.EngineError):
            serve.create_server(str(empty), str(support.REAL_ENGINE))
        with self.assertRaises(bridge.EngineError):
            serve.create_server(str(empty / 'missing'), str(support.REAL_ENGINE))
        self.assertEqual(serve.main(['--workspace', str(empty), '--engine', str(support.REAL_ENGINE), '--no-open']), 2)

    def test_engine_lookup(self):
        """--engine 指定的文件不存在时报错；不指定时按顺序找已安装的（Claude Code、Codex 的原版，再是本地知识库版），都没有才用仓库里的。"""
        with self.assertRaises(bridge.EngineError):
            bridge.find_engine(str(support.base() / 'no-engine.py'))
        self.assertEqual(bridge.find_engine(str(support.REAL_ENGINE)), support.REAL_ENGINE.resolve())
        found = bridge.find_engine()
        order = [p for p in (*bridge.INSTALLED_ENGINES, bridge.REPO_ENGINE) if p.is_file()]
        self.assertEqual(found, order[0].resolve())
        self.assertIn(Path.home() / '.agents/skills/vv-content-workbench/scripts/workbench.py', bridge.INSTALLED_ENGINES)
        self.assertIn(Path.home() / '.claude/skills/vv-content-workbench-local/scripts/workbench.py', bridge.INSTALLED_ENGINES)

    def test_batch_reads_in_one_process(self):
        """引擎有 batch 时，档案页的几条只读命令在一个引擎进程里跑完，结果和一条条跑一样。"""
        workspace, _ = fresh_workspace('一次读完')
        engine = bridge.Engine(support.REAL_ENGINE, workspace)
        self.assertTrue(engine.batch_ready())
        together = engine.runs([('status',), ('inbox', 'list', '--status=pending'), ('platform', 'list')])
        apart = [engine.run('status'), engine.run('inbox', 'list', '--status=pending'), engine.run('platform', 'list')]
        self.assertEqual(together[0]['state']['revision'], apart[0]['state']['revision'])
        self.assertEqual(together[1:], apart[1:])
        with self.assertRaises(bridge.EngineError):
            engine.runs([('status',), ('inbox', 'add', '--text=不能在 batch 里写')])

    def test_one_command_starts_the_site(self):
        """一条命令启动：打印本机地址，页面和档案接口都能访问。"""
        workspace, _ = fresh_workspace('命令行启动')
        proc = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(support.ROOT / 'serve.py'), '--workspace', str(workspace),
                                 '--engine', str(support.REAL_ENGINE), '--no-open'], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                encoding='utf-8')
        try:
            line = proc.stdout.readline()
            match = re.search(r'http://127\.0\.0\.1:(\d+)/', line)
            self.assertIsNotNone(match, line)
            import http.client
            conn = http.client.HTTPConnection('127.0.0.1', int(match.group(1)), timeout=60)
            conn.request('GET', '/api/profile')
            data = json.loads(conn.getresponse().read())
            conn.close()
            self.assertEqual(data['profile']['facts']['in_use_count'], 8)
        finally:
            proc.terminate()
            proc.communicate(timeout=10)


if __name__ == '__main__':
    unittest.main()

"""收藏箱页和平台页的接口测试。全部对真引擎，工作区是临时的合成数据。"""
from __future__ import annotations

import unittest

import support
from support import engine_json, engine_status
from test_server import WithSite

import pages


def needs_library(test):
    """收藏箱和平台档案是引擎 v0.3 后半才有的命令；对更旧的引擎跑这套测试时跳过，记为 NOT_TESTED。"""
    def wrapped(self):
        if not self.ids['saves']:
            self.skipTest('这份引擎还没有 saves 和 platform 命令')
        return test(self)
    wrapped.__doc__ = test.__doc__
    wrapped.__name__ = test.__name__
    return wrapped


class Saves(WithSite):
    def search(self, **body) -> dict:
        status, data = self.site.post('/api/saves/search', body)
        self.assertEqual(status, 200, data)
        return data['page']['saves']

    def gists(self, **body) -> list:
        return [i['gist'] for i in self.search(**body)['items']]

    @needs_library
    def test_browse(self):
        """浏览：在用的收藏，最近存的在前；每条有要点、标签、平台、出处、怎么来的、用过几次。"""
        page = self.site.page('/api/saves')
        self.assertEqual(page['features']['saves']['state'], 'ready')
        saves = page['saves']
        self.assertEqual((saves['total'], saves['in_use_count'], saves['found'], saves['promote_count'], saves['filtered']), (4, 3, 3, 1, False))
        self.assertEqual([i['id'] for i in saves['items']], [self.ids['saves'][k] for k in ('moments', 'ending', 'number')])
        number = saves['items'][2]
        self.assertEqual((number['gist'], number['platform_label'], number['origin'], number['author'], number['how']),
                         ('用一个具体数字开头，再讲数字背后的那一天', '小红书', '小红书帖子（虚构示例）', '示例账号·店主阿青', '你贴给天机的原文'))
        self.assertEqual([t['label'] for t in number['tags']], ['题材:开头钩子', '手法:具体数字', '平台:小红书', '情绪:好奇'])
        self.assertEqual((number['in_use'], number['use_count'], number['can_promote'], number['promoted']), (True, 0, False, False))
        self.assertEqual([f['kind'] for f in saves['facets']], ['题材', '手法', '平台', '情绪'])
        self.assertNotIn('标题', [t['value'] for f in saves['facets'] for t in f['tags']])  # 已停用那条的标签不拿来筛
        self.assertEqual(page['platform_names'], ['小红书', '抖音', '视频号', 'X', '朋友圈'])

    @needs_library
    def test_used_save_can_be_promoted(self):
        """用进过稿子的收藏标出“可以升格为学习条目”，并写明用在哪篇的第几版。"""
        ending = next(i for i in self.search()['items'] if i['id'] == self.ids['saves']['ending'])
        self.assertEqual((ending['can_promote'], ending['use_count']), (True, 1))
        self.assertEqual(ending['used_in'], [dict(task_id=self.ids['task'], label='《第一次涨价，我是怎么跟老客人说的》第 2 版')])
        self.assertEqual(ending['how'], '天机转述的，它实际看到的是：截图一张，只有正文后半段')
        listed = engine_json(self.workspace, 'saves', 'list')
        self.assertEqual(listed['suggest_promote'], [ending['id']])

    @needs_library
    def test_find_by_word_tag_and_platform(self):
        """按词、按标签、按平台找，条件可以叠加；查找是引擎做的，网页只把条件递过去。"""
        self.assertEqual(self.gists(query='结尾'), ['结尾停在一个画面上，不总结道理'])
        self.assertEqual(self.gists(tags=['平台:朋友圈']), ['朋友圈一条只写一件小事，不用每条带产品'])
        self.assertEqual(self.gists(tags=['题材:开头钩子', '手法:具体数字']), ['用一个具体数字开头，再讲数字背后的那一天'])
        self.assertEqual(self.gists(tags=['题材:开头钩子', '平台:抖音']), [])
        self.assertEqual(self.gists(platform='抖音'), ['结尾停在一个画面上，不总结道理'])
        self.assertEqual(self.gists(query='客人推门'), ['结尾停在一个画面上，不总结道理'])  # 词在原文里，不在要点里
        nothing = self.search(query='完全不相干的词语')
        self.assertEqual((nothing['items'], nothing['found'], nothing['filtered'], nothing['total']), ([], 0, True, 4))
        self.assertEqual(nothing['filters'], dict(query='完全不相干的词语', tags=[], platform=None, include_stopped=False))
        for query in ('结尾', '客人推门'):
            direct = [i['gist'] for i in engine_json(self.workspace, 'saves', 'list', '--query', query)['items']]
            self.assertEqual(self.gists(query=query), direct)

    @needs_library
    def test_stopped_saves_only_when_asked(self):
        """已停用的平时不列，勾了“连已停用的一起看”才出现，并标明已停用。"""
        self.assertNotIn(self.ids['saves']['clickbait'], [i['id'] for i in self.search()['items']])
        everything = self.search(include_stopped=True)
        self.assertEqual(len(everything['items']), 4)
        stopped = next(i for i in everything['items'] if i['id'] == self.ids['saves']['clickbait'])
        self.assertEqual((stopped['in_use'], stopped['can_promote']), (False, False))
        self.assertEqual([i['in_use'] for i in self.search(include_stopped=True, query='震惊体')['items']], [False])

    @needs_library
    def test_read_the_original(self):
        """看原文：当时存下的全文一字不差，带上你点头的那句话。"""
        sid = self.ids['saves']['ending']
        status, data = self.site.post('/api/saves/show', dict(id=sid))
        self.assertEqual(status, 200, data)
        save = data['save']
        self.assertEqual(save['text'], '结尾不要总结道理。停在一个画面上，比如客人推门出去的那一下，比讲三句感悟更让人记住。')
        self.assertEqual(save['text'], engine_json(self.workspace, 'saves', 'show', '--id', sid)['text'])
        self.assertEqual((save['said'], save['said_where']), ('存一下', '在对话里说的'))
        self.assertEqual(save['used_in'][0]['label'], '《第一次涨价，我是怎么跟老客人说的》第 2 版')
        status, data = self.site.post('/api/saves/show', dict(id='SAVE-none'))
        self.assertEqual(status, 400)
        self.assertIn('不存在', data['error'])
        self.assertEqual(self.site.post('/api/saves/show', dict(id='--help'))[0], 400)
        self.assertEqual(self.site.post('/api/saves/show', dict())[0], 400)

    @needs_library
    def test_stop_a_save(self):
        """停用一条收藏：写进引擎并读回；之后不再列出，也不再建议升格。"""
        sid = self.ids['saves']['ending']
        status, data = self.site.post('/api/saves/disable', dict(id=sid, view='none'))
        self.assertEqual((status, data['verified']), (200, True), data)
        self.assertTrue(any(e['entity_id'] == sid and e['action'] == 'disable' for e in engine_status(self.workspace)['change_log']))
        after = self.site.page('/api/saves')['saves']
        self.assertEqual((after['in_use_count'], after['promote_count']), (2, 0))
        self.assertNotIn(sid, [i['id'] for i in after['items']])
        before = self.revision()
        self.assertEqual(self.site.post('/api/saves/disable', dict(id=sid))[0], 200)   # 再点一次不重复写
        self.assertEqual(self.site.post('/api/saves/disable', dict(id='SAVE-none'))[0], 404)
        self.assertEqual(self.revision(), before)

    @needs_library
    def test_search_rejects_bad_conditions(self):
        """查找条件格式不对：拒绝。"""
        for body in (dict(tags='题材:结尾'), dict(tags=[1]), dict(tags=['x'] * 11), dict(query='词' * 101), dict(platform='台' * 41)):
            self.assertEqual(self.site.post('/api/saves/search', body)[0], 400, body)
        self.assertEqual(self.site.post('/api/saves/search', dict(platform='微博'))[1]['page']['saves']['items'], [])


class Platforms(WithSite):
    def show(self, name: str) -> dict:
        status, data = self.site.post('/api/platforms/show', dict(name=name))
        self.assertEqual(status, 200, data)
        return data['platform']

    @needs_library
    def test_five_platforms(self):
        """五个平台都列出来，建了档的写第几版，没建的写还没建。"""
        page = self.site.page('/api/platforms')
        self.assertEqual(page['features']['platforms']['state'], 'ready')
        rows = page['platforms']['items']
        self.assertEqual([(r['name'], r['has_profile'], r['version']) for r in rows],
                         [('小红书', True, 2), ('抖音', True, 1), ('视频号', False, None), ('X', False, None), ('朋友圈', False, None)])
        self.assertEqual(page['platforms']['confirmed_count'], 2)
        self.assertEqual([(r['draft_count'], r['writing_count']) for r in rows[:3]], [(1, 1), (1, 1), (0, 0)])
        self.assertTrue(page['inbox_ready'])

    @needs_library
    def test_profile_with_history(self):
        """建了档的平台：现在用的版本和历史版本都能看，每版带你确认时说的话。"""
        detail = self.show('小红书')
        self.assertEqual((detail['has_profile'], detail['questions']), (True, None))
        self.assertEqual([(v['number'], v['is_current'], v['said']) for v in detail['versions']],
                         [(2, True, '小红书改成更短的，就这版。'), (1, False, '小红书先这样。')])
        self.assertEqual([v['id'] for v in detail['versions']], list(reversed(self.ids['platforms']['小红书'])))
        current, old = detail['versions']
        labels = [i['label'] for i in current['items']]
        self.assertEqual(labels, [label for _, label in pages.PLATFORM_FIELDS])
        values = dict((i['label'], i['value']) for i in current['items'])
        self.assertEqual((values['语气怎么变'], values['多久发一次'], values['发什么形式']), ('和口播一样短，不写大段感受', '一周两条', '图文笔记'))
        self.assertEqual(dict((i['label'], i['value']) for i in old['items'])['语气怎么变'], '比平时更细一点，可以多写两句感受')
        self.assertEqual(current['forbidden'], ['不讲房租和营业额', '不贬低同行'])
        self.assertEqual((current['said_where'], detail['draft_count'], detail['behind_count']), ('在对话里说的', 1, 0))
        self.assertEqual((detail['ask'], detail['change']), ('帮我建小红书的平台档案', '改一下小红书的平台档案'))
        engine = engine_json(self.workspace, 'platform', 'show', '--platform', '小红书')
        self.assertEqual(engine['profile']['fields']['tone_shift'], values['语气怎么变'])
        self.assertEqual(self.show('xhs')['name'], '小红书')   # 别的叫法由引擎认

    @needs_library
    def test_platform_without_profile_lists_the_questions(self):
        """没建档的平台：列出建档要问的 6 个问题和天机准备的起点，每个起点写明来自哪里；不替你答。"""
        detail = self.show('视频号')
        self.assertEqual((detail['has_profile'], detail['versions'], len(detail['questions'])), (False, [], 6))
        self.assertIn('借用抖音的', detail['route'])
        first, tone, shape = detail['questions'][0], detail['questions'][1], detail['questions'][2]
        self.assertIn('在视频号上，你面对的是', first['question'])
        self.assertEqual(first['hints'], [dict(label=None, value='住在附近的老街坊和上班族', basis='来自你确认过的定位')])
        self.assertEqual(tone['hints'], [])
        self.assertEqual([h['label'] for h in shape['hints']], ['发什么形式', '一条多长', '标题怎么起', '正文怎么排'])
        self.assertTrue(all(h['basis'] == '借用别的平台的方法，只能当起点' for h in shape['hints']))
        self.assertEqual(detail['questions'][4]['hints'][0]['value'], '不讲房租和营业额，不贬低同行')
        x = self.show('X')
        self.assertIn('没有这个平台的方法', x['route'])
        self.assertEqual([len(q['hints']) for q in x['questions']], [1, 0, 1, 0, 1, 0])
        self.assertEqual(self.revision(), engine_status(self.workspace)['revision'])
        before = self.revision()
        self.show('朋友圈')
        self.assertEqual(self.revision(), before)   # 取问题不写任何东西

    @needs_library
    def test_ask_tianji_to_build_a_profile(self):
        """“帮我建某平台的档案”这句话可以存进留言箱，由对话里的天机来问。"""
        ask = self.show('朋友圈')['ask']
        status, data = self.site.post('/api/inbox/add', dict(text=ask, view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertEqual([i['text'] for i in engine_json(self.workspace, 'inbox', 'list')['items']], ['帮我建朋友圈的平台档案'])

    @needs_library
    def test_unknown_platform(self):
        """不认识的平台：把引擎的原话告诉你，不编一份档案。"""
        status, data = self.site.post('/api/platforms/show', dict(name='微博'))
        self.assertEqual(status, 400)
        self.assertIn('不认识的平台', data['error'])
        self.assertEqual(self.site.post('/api/platforms/show', dict(name=''))[0], 400)
        self.assertEqual(self.site.post('/api/platforms/show', dict())[0], 400)


class LibraryOnOldEngine(WithSite):
    engine = support.FAKE_ENGINE
    env = {'TIANJI_FAKE_SHAPE': 'old'}

    def test_pages_degrade_without_the_commands(self):
        """旧引擎没有收藏箱和平台档案：两页只有一句说明，不摆空壳，硬要调用也拒绝。"""
        saves = self.site.page('/api/saves')
        self.assertEqual((saves['saves'], saves['features']['saves']['state']), (None, 'missing'))
        self.assertIn('等引擎更新后出现', saves['features']['saves']['note'])
        self.assertIsNone(self.site.post('/api/saves/search', dict(query='结尾'))[1]['page']['saves'])
        platforms = self.site.page('/api/platforms')
        self.assertEqual((platforms['platforms'], platforms['features']['platforms']['state'], platforms['inbox_ready']), (None, 'missing', False))
        self.assertEqual(self.site.post('/api/saves/show', dict(id='SAVE-x'))[0], 501)
        self.assertEqual(self.site.post('/api/platforms/show', dict(name='抖音'))[0], 501)


class Shapes(unittest.TestCase):
    def test_save_row_reads_engine_fields(self):
        """收藏的一条：标签拆成类型和内容，转述的写明实际看到多少，稿子找不到时不编名字。"""
        row = pages.save_row(dict(id='SAVE-1', gist='要点', tags=['题材:开头', '怪标签'], platform='小红书/抖音', origin=None, author_or_owner=None,
                                  access_mode='host_reported', viewed_scope=None, created_at='2026-11-25T00:00:00+00:00', active=True, use_count=2,
                                  used_in=[dict(task_id='TASK-1', version_id='V-1'), dict(task_id='TASK-9', version_id='V-9')],
                                  suggest_promote=False, promoted_to='LRN-1'), {'V-1': ('一篇稿', 3)})
        self.assertEqual(row['tags'], [dict(kind='题材', value='开头', label='题材:开头'), dict(kind='怪标签', value='', label='怪标签')])
        self.assertEqual((row['platform_label'], row['how']), ('小红书、抖音', '天机转述的，它实际看到的是：没说明'))
        self.assertEqual([u['label'] for u in row['used_in']], ['《一篇稿》第 3 版', '一篇已经不在的稿子'])
        self.assertEqual((row['promoted'], row['can_promote']), (True, False))

    def test_route_words(self):
        """方法从哪来，三种情况各一句大白话。"""
        self.assertIn('借用抖音的', pages.route_words(dict(documents=['M04'], borrowed_from='抖音')))
        self.assertIn('没有这个平台的方法', pages.route_words(dict(documents=[], borrowed_from=None)))
        self.assertIn('有这个平台的方法', pages.route_words(dict(documents=['M02'], borrowed_from=None)))


if __name__ == '__main__':
    unittest.main()

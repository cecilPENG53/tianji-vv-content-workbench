"""首页“今天”和稿件页的接口测试。全部对真引擎，工作区是临时的合成数据。"""
from __future__ import annotations

import json
import re
import unittest

import support
from support import engine_json, engine_status, engine_write
from test_server import WithSite

LEAKS = re.compile(r'[A-Z]{1,8}-[0-9a-f]{8,}|change_log|review_pending|selection_pending|entity|raw_turn|use_in_public|_id\b')


class Home(WithSite):
    def test_last_stop_is_the_draft_with_text(self):
        """上次停在哪：最近存过正文的那篇，带最新版本号、保存时间、还差什么。"""
        last = self.site.page('/api/home')['last']
        self.assertEqual((last['id'], last['title']), (self.ids['task'], '第一次涨价，我是怎么跟老客人说的'))
        self.assertEqual((last['version_count'], last['state_label'], last['check_label']), (2, '等你看', '硬性检查通过'))
        self.assertEqual((last['platform_label'], last['type_label']), ('抖音', '写稿'))
        self.assertTrue(last['saved_at'])
        self.assertEqual(len(last['missing']), 1)
        self.assertIn('等你看', last['missing'][0])

    def test_timeline_is_plain_language_newest_first(self):
        """最近动态：引擎记的改动翻成大白话，新的在前，不出现内部编号和字段名。"""
        rows = self.site.page('/api/home')['timeline']
        self.assertEqual([r['when'] for r in rows], sorted((r['when'] for r in rows), reverse=True))
        texts = [r['text'] for r in rows]
        for expected in ('《第一次涨价，我是怎么跟老客人说的》存了第 2 版。', '天机给了一批选题，等你选。', '你确认了定位。',
                         '选定了开头：有位老客人看着新价目表，愣了三秒。', '记了一条长期偏好：不用“家人们”“宝子们”这类称呼',
                         '你停用了一条偏好：朋友圈不带话题标签。', '天机猜你有一条偏好，等你确认：小红书标题里放一个具体数字',
                         '天机根据你说的话，记下了 8 条关于你的事。', '你在首次采访里说了 7 段话。', '你交了一份资料：林夏-开店笔记.md。'):
            self.assertIn(expected, texts)
        if self.ids['saves']:
            for expected in ('收藏箱里存了一条：结尾停在一个画面上，不总结道理', '定了小红书的平台档案（第 2 版）。', '你停用了一条收藏。'):
                self.assertIn(expected, texts)
        for row in rows:
            self.assertNotRegex(row['text'], LEAKS)
            self.assertIn(row['who'], ('you', 'tianji', 'system'))
            if row['link']:
                self.assertRegex(row['link'], r'^/(drafts#task=|profile|saves$|platforms$|#sec-)')

    def test_timeline_shows_notes_and_consent_changes(self):
        """留言和授权变更也进动态。"""
        self.site.post('/api/inbox/add', dict(text='把结尾改短一点'))
        self.site.confirmed('/api/consent/prepare', dict(id=self.ids['facts']['price'], public=True))
        texts = [r['text'] for r in self.site.page('/api/home')['timeline']]
        self.assertEqual(texts[0], '你改了 1 条内容的授权：可以写进公开内容。')
        self.assertIn('你给天机留了一句话：把结尾改短一点', texts)

    def test_waiting_lists_only_real_pending_things(self):
        """等你点头：只列引擎里确实在等确认的东西（天机猜的偏好、等你看的稿、没选的选题）。"""
        waiting = self.site.page('/api/home')['waiting']
        self.assertEqual([i['kind'] for i in waiting['items']], ['preference', 'review', 'topic'])
        self.assertEqual(waiting['count'], 3)
        pref, review, topic = waiting['items']
        self.assertEqual((pref['id'], pref['text'], pref['scope_label'], pref['can_confirm']),
                         (self.ids['preferences']['number'], '小红书标题里放一个具体数字', '小红书 · 所有内容', True))
        self.assertEqual(pref['said']['text'], '这个带数字的标题我挺喜欢。')
        self.assertEqual((review['id'], review['version_number']), (self.ids['task'], 2))
        self.assertEqual((topic['id'], [o['id'] for o in topic['options']]), (self.ids['waiting_task'], self.ids['waiting_topics']))

    def test_home_inbox_is_the_real_inbox(self):
        """首页的留言箱就是引擎的留言箱；页面说“不用顺带回档案”时，回应里就不带整页档案。"""
        self.assertEqual(self.site.page('/api/home')['inbox'], dict(items=[], pending_count=0))
        status, data = self.site.post('/api/inbox/add', dict(text='写一篇周三烘豆子的', view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertNotIn('profile', data)
        self.assertEqual(self.site.page('/api/home')['inbox']['items'][0]['text'], '写一篇周三烘豆子的')
        self.assertIn('profile', self.site.post('/api/inbox/add', dict(text='再留一句'))[1])

    def test_home_shows_flows_waiting_for_a_choice(self):
        """R-038：流程停在一站等你选候选时，首页的“等你点头”“上次停在哪”“最近动态”都看得到这条流程。"""
        flow = engine_write(self.workspace, 'flow', 'start', '--module', 'opening', '--title', '周三烘豆子的开头')['result']['flow_id']
        engine_write(self.workspace, 'candidates', 'save', '--flow', flow, payload=dict(
            kind='choice', title='两个开头选一个', columns=[dict(key='text', label='开头')],
            sections=[dict(n=1, name='开头', items=[dict(fields=dict(text='合成开头甲')), dict(fields=dict(text='合成开头乙'))])]))
        home = self.site.page('/api/home')
        row = next(i for i in home['waiting']['items'] if i['kind'] == 'flow')
        self.assertEqual((row['id'], row['has_candidates'], row['link']), (flow, True, '/create#flow=' + flow + '&station=1'))
        self.assertIn('有 2 个候选等你选', row['text'])
        self.assertEqual((home['last_flow']['id'], home['last_flow']['waiting']), (flow, True))
        texts = [r['text'] for r in home['timeline']]
        self.assertIn('天机在《周三烘豆子的开头》第 1 站出了一组候选，等你选。', texts)
        self.assertIn('开了一条创作流程：《周三烘豆子的开头》。', texts)

    def test_pick_a_topic(self):
        """在候选里点一个选题：写进引擎，读回一致；已经选过的不能在网页上换。"""
        task, first, second = self.ids['waiting_task'], self.ids['waiting_topics'][0], self.ids['waiting_topics'][1]
        status, data = self.site.post('/api/options/select', dict(task=task, stage='topic', option=first, view='none'))
        self.assertEqual((status, data['verified']), (200, True), data)
        chosen = next(t for t in engine_status(self.workspace)['tasks'] if t['id'] == task)
        self.assertEqual(chosen['selected_refs']['topic_id'], first)
        self.assertNotIn('topic', [i['kind'] for i in self.site.page('/api/home')['waiting']['items']])
        before = self.revision()
        self.assertEqual(self.site.post('/api/options/select', dict(task=task, stage='topic', option=first))[0], 200)  # 再点同一个不重复写
        self.assertEqual(self.site.post('/api/options/select', dict(task=task, stage='topic', option=second))[0], 409)
        self.assertEqual(self.site.post('/api/options/select', dict(task=task, stage='topic', option='TOPIC-none'))[0], 404)
        self.assertEqual(self.site.post('/api/options/select', dict(task=task, stage='brief', option=first))[0], 400)
        self.assertEqual(self.revision(), before)

    def test_confirm_a_guessed_preference(self):
        """天机猜的偏好点“以后都这样”：先给出要确认的那句话，确认后引擎里多一条在用的偏好，顶替原来那条猜测。"""
        pending = self.ids['preferences']['number']
        status, data = self.site.post('/api/preferences/prepare-pending', dict(id=pending))
        self.assertEqual((status, data['sentence']), (200, '我确认：以后都这样——小红书标题里放一个具体数字（用在：小红书 · 所有内容）'))
        before = len(engine_status(self.workspace)['preferences'])
        status, done = self.site.post('/api/confirm', dict(ticket=data['ticket']))
        self.assertEqual((status, done['verified']), (200, True), done)
        state = engine_status(self.workspace)
        self.assertEqual(len(state['preferences']), before + 1)
        new = state['preferences'][-1]
        self.assertEqual((new['rule'], new['platform'], new['replaces'], new['status']), ('小红书标题里放一个具体数字', 'xiaohongshu', pending, 'active'))
        said = next(t for t in state['raw_turns'] if t['id'] == new['confirmation_ref'])
        self.assertEqual((said['raw_text'], said.get('via')), (data['sentence'], 'workbench'))
        self.assertNotIn('preference', [i['kind'] for i in self.site.page('/api/home')['waiting']['items']])
        self.assertEqual(done['profile']['preferences']['in_use_count'], 3)
        self.assertEqual(self.site.post('/api/preferences/prepare-pending', dict(id=pending))[0], 404)
        self.assertEqual(self.site.post('/api/preferences/prepare-pending', dict(id=self.ids['preferences']['spoken']))[0], 404)

    def test_decline_a_guessed_preference(self):
        """天机猜的偏好点“不用记”：停用它，等你点头里就没有了。"""
        status, data = self.site.post('/api/preferences/disable', dict(id=self.ids['preferences']['number'], view='none'))
        self.assertEqual((status, data['verified']), (200, True))
        self.assertNotIn('preference', [i['kind'] for i in self.site.page('/api/home')['waiting']['items']])


class HomeOnOldEngine(WithSite):
    engine = support.FAKE_ENGINE
    env = {'TIANJI_FAKE_SHAPE': 'old'}

    def test_home_degrades_without_new_commands(self):
        """旧引擎上首页照样能看：留言箱只有一句说明，猜的偏好没有“以后都这样”按钮，硬要调用也拒绝。"""
        page = self.site.page('/api/home')
        self.assertIsNone(page['inbox'])
        self.assertEqual(page['features']['inbox']['state'], 'missing')
        self.assertEqual(page['last']['version_count'], 2)
        pref = next(i for i in page['waiting']['items'] if i['kind'] == 'preference')
        self.assertFalse(pref['can_confirm'])
        self.assertEqual(self.site.post('/api/preferences/prepare-pending', dict(id=pref['id']))[0], 501)
        draft = self.site.page('/api/draft?task=' + self.ids['task'])
        self.assertIsNone(draft['notes'])
        self.assertEqual(len(draft['version']['paragraphs']), 4)


class Drafts(WithSite):
    def one(self, version=None) -> dict:
        return self.site.page('/api/draft?task=' + self.ids['task'] + ('&version=' + version if version else ''))

    def test_list(self):
        """稿件列表：平台、状态、版本号、保存时间；最近动过的在前。"""
        page = self.site.page('/api/drafts')
        self.assertEqual([d['id'] for d in page['items']], [self.ids['waiting_task'], self.ids['task']])
        self.assertEqual(page['with_text_count'], 1)
        written = page['items'][1]
        self.assertEqual((written['platform_label'], written['state_label'], written['version_count'], written['check_label']),
                         ('抖音', '等你看', 2, '硬性检查通过'))
        self.assertTrue(written['saved_at'])
        empty = page['items'][0]
        self.assertEqual((empty['title'], empty['version_count'], empty['saved_at']), ('小红书 · 选题（还没选题）', 0, None))
        self.assertEqual(empty['missing'], ['天机给了 3 个选题，等你选一个。'])

    def test_single_draft_paragraphs_and_basis(self):
        """单篇：正文按段；能从引擎拿到依据的段落下面标依据，拿不到的不标。"""
        page = self.one()
        version = page['version']
        self.assertEqual((version['number'], version['is_latest'], version['has_previous'], version['changed_count']), (2, True, True, 2))
        texts = [p['text'] for p in version['paragraphs']]
        self.assertEqual(texts[0], '有位老客人看着新价目表，愣了三秒。')
        self.assertEqual('\n'.join(texts), next(v['text'] for t in engine_status(self.workspace)['tasks'] for v in t['versions'] if v['id'] == version['id']))
        first, second, third, fourth = version['paragraphs']
        self.assertEqual([b['label'] for b in first['basis']], ['你选定的开头（画面开头）'])
        self.assertEqual([(b['label'], b['turn_id'], b['note']) for b in second['basis']],
                         [('首次采访 · 第 4 问', self.ids['answers']['Q04'], '你的经历 · 核对过')])
        self.assertEqual((third['basis'], fourth['basis']), ([], []))
        self.assertEqual((first['old'], third['old']), (None, None))
        self.assertEqual(second['old'], '涨价那天我在门口贴了一张通知，然后站在吧台后面，一位一位当面说。')
        self.assertEqual(fourth['old'], '后来我明白了一个道理。')
        self.assertEqual([v['number'] for v in page['versions']], [1, 2])
        self.assertEqual(page['notes'], dict(items=[], pending_count=0))
        self.assertNotIn('target_ids', page)

    def test_used_materials_come_from_engine_records(self):
        """这一版用了什么：只列引擎记在版本和简报上的原话、事实、方法卡、偏好。"""
        used = self.one()['version']['used']
        self.assertEqual(used['words'], [dict(label='首次采访 · 第 4 问', turn_id=self.ids['answers']['Q04'])])
        self.assertEqual([m['label'] for m in used['methods']], ['方法库：二、五段式内容结构'])
        self.assertEqual(used['facts'], ['涨价没有贴通知，而是在吧台当面一位一位解释：豆子贵了，不想换便宜的'])
        self.assertEqual(used['preferences'], ['口播稿不用书面的过渡词，句子要短'])
        self.assertEqual(used['others'], [])
        self.assertEqual(used['saves'], ['结尾停在一个画面上，不总结道理'] if self.ids['saves'] else [])

    def test_older_version_is_viewable(self):
        """可以回头看旧版本；第 1 版没有上一版可比。"""
        version = self.one(self.ids['versions'][0])['version']
        self.assertEqual((version['number'], version['is_latest'], version['has_previous'], version['changed_count']), (1, False, False, 0))
        self.assertEqual(version['paragraphs'][3]['text'], '后来我明白了一个道理。')

    def test_title_count_comes_from_engine(self):
        """标题字数由引擎的 tools title 数；超过 20 个字的标出来。"""
        titles = self.one()['titles']
        self.assertEqual(titles['source'], 'topic')
        self.assertEqual(titles['items'], [dict(text='第一次涨价，我是怎么跟老客人说的', chosen=True, count=15, limit=20, ok=True, over_by=0)])
        long_title = '开店三年第一次涨价，我是这样一句一句跟每位老客人解释清楚的'
        option = dict(id='TOPIC-toolongtitle0001', text=long_title, mechanism='亲身故事', evidence_refs=[], personal_refs=[],
                      scores=dict(personal=3, knowledge=3, ai_suggestion=3), reasons=dict(personal='a', knowledge='b', ai_suggestion='c'),
                      assumptions=[], tradeoff='长', extensions={})
        engine_write(self.workspace, 'workflow', 'options', '--task-id', self.ids['waiting_task'], '--stage', 'topics', payload=[option])
        items = self.site.page('/api/draft?task=' + self.ids['waiting_task'])['titles']['items']
        over = next(i for i in items if i['text'] == long_title)
        self.assertEqual((over['ok'], over['count'], over['over_by']), (False, 28, 8))
        self.assertTrue(all(i['ok'] for i in items if i['text'] != long_title))
        self.assertEqual(len(items), 4)

    def test_check_result_is_live_and_plain(self):
        """检查结果是引擎现在对这一版的检查，用大白话写。"""
        check = self.one()['version']['check']
        self.assertEqual((check['passed'], check['label'], check['blockers'], check['seconds']), (True, '硬性检查通过', [], 26))
        self.assertIn('逐句核对', check['summary'])
        # 你后来把简报里用到的那条事实收回了公开授权，这一版就会被拦下
        self.site.confirmed('/api/consent/prepare', dict(id=self.ids['facts']['told'], public=False))
        check = self.one()['version']['check']
        self.assertFalse(check['passed'])
        self.assertIn('简报里用到的一条事实，现在没有公开授权，或者已经停用。', check['blockers'])

    def test_draft_without_text(self):
        """还没有正文的稿：不摆空段落，说明还差什么，标题位置列出候选选题。"""
        page = self.site.page('/api/draft?task=' + self.ids['waiting_task'])
        self.assertIsNone(page['version'])
        self.assertEqual(page['versions'], [])
        self.assertEqual(len(page['titles']['items']), 3)
        self.assertFalse(any(i['chosen'] for i in page['titles']['items']))

    def test_unknown_or_malformed_draft(self):
        """稿子不存在或编号不对：明确报错。"""
        self.assertEqual(self.site.get('/api/draft?task=TASK-none')[0], 404)
        self.assertEqual(self.site.get('/api/draft')[0], 400)
        self.assertEqual(self.site.get('/api/draft?task=--help')[0], 400)
        self.assertEqual(self.site.get('/api/draft?task=' + self.ids['task'] + '&version=..%2Fx')[0], 400)


class SaveVersion(WithSite):
    def body(self, **changes) -> dict:
        page = self.site.page('/api/draft?task=' + self.ids['task'])
        rows = [dict(id=p['id'], text=changes.get('p%d' % p['number'], p['text'])) for p in page['version']['paragraphs']]
        return dict(task=self.ids['task'], base=page['version']['id'], paragraphs=rows, view='none')

    def versions(self) -> list:
        return next(t for t in engine_status(self.workspace)['tasks'] if t['id'] == self.ids['task'])['versions']

    def test_edit_one_paragraph_and_save(self):
        """自己改一段，存成新版本：走引擎的保存命令，读回一致；依据和逐句核对记录跟着带过去。"""
        status, data = self.site.post('/api/drafts/save', self.body(p3='豆子贵了，我不想换成便宜的。'))
        self.assertEqual((status, data['verified'], data['version_number']), (200, True, 3), data)
        self.assertEqual((data['check']['passed'], data['check']['label']), (True, '硬性检查通过'))
        self.assertIn('已存成第 3 版。硬性检查通过。', data['message'])
        saved = self.versions()
        self.assertEqual((len(saved), saved[2]['id'], saved[2]['parent_version_id']), (3, data['version_id'], self.ids['versions'][1]))
        self.assertEqual(saved[2]['text'].split('\n')[2], '豆子贵了，我不想换成便宜的。')
        self.assertEqual([s['id'] for s in saved[2]['segments']], [s['id'] for s in saved[1]['segments']])
        self.assertEqual(saved[2]['evidence_refs'], saved[1]['evidence_refs'])
        self.assertEqual(saved[2]['preference_ids'], saved[1]['preference_ids'])
        self.assertEqual(saved[2].get('save_refs'), saved[1].get('save_refs'))
        self.assertEqual([c['text_span'] for c in saved[2]['claims']], ['站在吧台后面，一位一位当面说'])
        self.assertNotEqual(saved[2]['claims'][0]['id'], saved[1]['claims'][0]['id'])
        page = self.site.page('/api/draft?task=' + self.ids['task'])
        self.assertEqual((page['version']['number'], page['version']['changed_count']), (3, 1))
        self.assertEqual(page['version']['paragraphs'][2]['old'], '豆子贵了，我不想换便宜的。')
        self.assertEqual(page['version']['paragraphs'][1]['basis'][0]['label'], '首次采访 · 第 4 问')

    def test_blocked_version_says_why_in_plain_words(self):
        """改掉了选定的开头：版本照样存下，但引擎拦下它，原因用大白话显示。"""
        status, data = self.site.post('/api/drafts/save', self.body(p1='上个月我做了一个决定。'))
        self.assertEqual((status, data['verified'], data['version_number']), (200, True, 3), data)
        self.assertFalse(data['check']['passed'])
        self.assertEqual(data['check']['label'], '被拦下了')
        self.assertIn('开头不是你选定的那句了。想换开头，要回到对话里重新选。', data['check']['blockers'])
        self.assertIn('被拦下', data['message'])
        receipt = self.versions()[2]['validation_receipt']
        self.assertIn('正文未保留已选钩子；需要新版本或明确选择变体', receipt['blockers'])
        page = self.site.page('/api/draft?task=' + self.ids['task'])
        self.assertEqual((page['task']['check_label'], page['version']['check']['passed']), ('被拦下', False))
        self.assertIn('最新一版被检查拦下了，要改过再存一版。', page['task']['missing'])

    def test_changed_sentence_loses_its_check_record(self):
        """把核对过的那句话改掉了：那条逐句核对记录不带到新版本，并明说。"""
        status, data = self.site.post('/api/drafts/save', self.body(p2='涨价那天我没有贴通知，一位一位跟客人讲。'))
        self.assertEqual((status, data['verified']), (200, True), data)
        self.assertIn('有 1 条逐句核对记录对应的原句被你改掉了，没有带到新版本。', data['message'])
        self.assertEqual(self.versions()[2]['claims'], [])
        self.assertIn('这一版还没有逐句核对的清单，讲事实的地方要让天机再查一遍。', data['check']['warnings'])

    def test_save_rejects_stale_or_malformed_requests(self):
        """在旧版本上改、段落对不上、没改动、空段落、稿子不存在：都拒绝，不写入。"""
        before = self.revision()
        good = self.body(p4='客人在意的是你有没有把他当回事。')
        cases = [(dict(good, base=self.ids['versions'][0]), 409), (dict(good, paragraphs=good['paragraphs'][:3]), 409),
                 (dict(good, paragraphs=list(reversed(good['paragraphs']))), 409), (self.body(), 400), (self.body(p2='   '), 400),
                 (dict(good, paragraphs='x'), 400), (dict(good, paragraphs=[]), 400), (dict(good, task='TASK-none'), 404),
                 (dict(good, task=self.ids['waiting_task']), 404), (dict(good, base='--x'), 400)]
        for body, expected in cases:
            status, data = self.site.post('/api/drafts/save', body)
            self.assertEqual(status, expected, data)
            self.assertFalse(data['ok'])
        self.assertEqual(self.revision(), before)
        self.assertEqual(len(self.versions()), 2)

    def test_ask_tianji_to_change_a_paragraph(self):
        """让天机改这段：留言存进留言箱，带上这篇稿的版本编号；稿件页只列针对这篇的留言。"""
        version = self.ids['versions'][1]
        self.site.post('/api/inbox/add', dict(text='和这篇无关的留言', view='none'))
        status, data = self.site.post('/api/inbox/add', dict(text='第 3 段（“豆子贵了，我不想换便宜的。”）：改得更口语一点', target=version, view='none'))
        self.assertEqual((status, data['verified']), (200, True), data)
        listed = {i['id']: i for i in engine_json(self.workspace, 'inbox', 'list', '--status', 'all')['items']}
        self.assertEqual(listed[data['id']]['target'], version)
        notes = self.site.page('/api/draft?task=' + self.ids['task'])['notes']
        self.assertEqual((notes['pending_count'], [n['id'] for n in notes['items']]), (1, [data['id']]))
        self.assertEqual(self.site.page('/api/home')['inbox']['pending_count'], 2)
        status, data = self.site.post('/api/inbox/add', dict(text='指向不存在的稿', target='V-none'))
        self.assertEqual(status, 400)
        self.assertIn('不是现有的任务ID', data['error'])  # 引擎加了流程和候选组以后，这句话后半段变长了


if __name__ == '__main__':
    unittest.main()

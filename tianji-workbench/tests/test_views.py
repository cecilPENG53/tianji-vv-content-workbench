"""数据整理层（views.py）的测试：纯函数，输入是引擎 status 的输出。"""
from __future__ import annotations

import sys
import unittest

import support
from support import fresh_workspace, engine_status

import views


class AgainstEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace, cls.ids = fresh_workspace('整理层')
        cls.state = engine_status(cls.workspace)

    def test_effective_status_matches_engine_rule(self):
        """“在用还是已停用”的算法和引擎自己的 effective_status 逐条一致。"""
        sys.path.insert(0, str(support.REAL_ENGINE.parent))
        try:
            import state_service
        finally:
            sys.path.pop(0)
        checked = 0
        for collection in ('facts', 'preferences'):
            for row in self.state[collection]:
                self.assertEqual(views.effective_status(self.state, collection, row),
                                 state_service.effective_status(self.state, collection, row), row['id'])
                checked += 1
        self.assertEqual(checked, 12)
        tags = next(p for p in self.state['preferences'] if p['id'] == self.ids['preferences']['tags'])
        self.assertEqual(views.effective_status(self.state, 'preferences', tags), 'disabled')

    def test_superseded_rows_leave_the_in_use_list(self):
        """被新说法替代的事实、被新规则替代的偏好不算在用。"""
        state = dict(self.state)
        old = state['facts'][0]
        state['facts'] = state['facts'] + [dict(old, id='F-newer', previous_id=old['id'])]
        self.assertEqual(views.effective_status(state, 'facts', old), 'superseded')
        page = views.facts_view(state, views.turn_catalog(state))
        self.assertIn(old['id'], [f['id'] for f in page['retired']])
        self.assertEqual(page['in_use_count'], 8)

    def test_every_source_points_to_a_real_turn(self):
        """事实和偏好上的每个来源都能落到一段真实存在的原话上。"""
        page = views.profile_view(dict(workspace=str(self.workspace), state=self.state))
        turns = {t['id'] for t in self.state['raw_turns']}
        rows = [f for g in page['facts']['groups'] for f in g['items']] + page['preferences']['items']
        for row in rows:
            self.assertTrue(row['sources'], row['id'])
            for source in row['sources']:
                self.assertIn(source['turn_id'], turns)
                self.assertTrue(source['label'])

    def test_effective_consent_overrides_recorded_scope(self):
        """引擎给了“现在生效的授权”时，页面显示它；没给的条目显示登记时的授权。"""
        fid, other = self.ids['facts']['told'], self.ids['facts']['shop']
        turn = next(t for t in self.state['raw_turns'] if t['kind'] == 'user_answer')
        effective = {fid: dict(store_allowed=True, use_for_personalization=False, use_in_public_content=False),
                     turn['id']: dict(store_allowed=True, use_for_personalization=True, use_in_public_content=False)}
        page = views.profile_view(dict(workspace=str(self.workspace), state=self.state), effective)
        facts = {f['id']: f for g in page['facts']['groups'] for f in g['items']}
        self.assertEqual(facts[fid]['consent'], dict(store=True, personalization=False, public=False))
        self.assertEqual(facts[other]['consent'], dict(store=True, personalization=True, public=True))
        shown = next(t for s in page['interviews']['sessions'] for r in s['rounds'] for t in r['answers'] if t['id'] == turn['id'])
        self.assertFalse(shown['consent']['public'])

    def test_consent_targets_are_facts_and_statements_only(self):
        """能改授权的只有事实和本人陈述的原话，提问和确认回复不在内。"""
        targets = set(views.consent_targets(self.state))
        kinds = {t['id']: t['kind'] for t in self.state['raw_turns']}
        self.assertEqual({kinds[i] for i in targets if i in kinds}, {'user_answer', 'user_volunteered'})
        self.assertTrue({f['id'] for f in self.state['facts']} <= targets)
        self.assertEqual(len(targets), 8 + 12)


class Pure(unittest.TestCase):
    def test_empty_workspace(self):
        """刚建好的空工作区：每个板块都是空的，不报错。"""
        state = dict(revision=0, updated_at='2026-11-24T00:00:00+00:00', synthetic=True, facts=[], preferences=[], positionings=[],
                     active_positioning_id=None, raw_turns=[], interview_sessions=[], change_log=[], evidence=[], references=[], tasks=[])
        page = views.profile_view(dict(workspace=r'C:\somewhere\空的', state=state))
        self.assertEqual(page['workspace']['name'], '空的')
        self.assertEqual((page['facts']['groups'], page['facts']['in_use_count']), ([], 0))
        self.assertEqual(page['facts']['empty_sections'], views.DIMENSIONS)
        self.assertEqual(page['preferences']['items'], [])
        self.assertEqual(page['positioning'], dict(active=None, candidate_count=0, axes=None))
        self.assertEqual(page['interviews'], dict(sessions=[], loose=[], yours_count=0))

    def test_scope_labels(self):
        """适用范围写成人话。"""
        self.assertEqual(views.scope_label('*', '*'), '所有平台、所有内容')
        self.assertEqual(views.scope_label('douyin', '口播稿'), '抖音 · 口播稿')
        self.assertEqual(views.scope_label('xiaohongshu', '*'), '小红书 · 所有内容')
        self.assertEqual(views.scope_label('*', 'trust'), '所有平台 · 建立信任')
        self.assertEqual(views.scope_label('某新平台', '*'), '某新平台 · 所有内容')
        self.assertEqual(views.scope_label('douyin/xiaohongshu', '口播稿/Vlog'), '抖音、小红书 · 口播稿、Vlog')

    def test_file_name(self):
        """来源资料只显示文件名，不显示整条路径。"""
        self.assertEqual(views.file_name('00_待导入资料/简历.md'), '简历.md')
        self.assertEqual(views.file_name(r'C:\Users\x\资料\简历.md'), '简历.md')
        self.assertEqual(views.file_name('简历.md'), '简历.md')

    def test_portrait_view_is_tolerant(self):
        """画像数据缺字段、维度没见过、包在 result 里，都能整理出来。"""
        payload = dict(result=dict(traits=[
            dict(id='TRAIT-1', dimension='决策风格', statement='甲', confidence='high', status='confirmed',
                 evidence=[dict(kind='interview', ref='TURN-1', note='第 12 问'), dict(kind='writing', ref='VERSION-9', note='')],
                 updated_at='2026-11-24T00:00:00+00:00'),
            dict(id='TRAIT-2', dimension='新维度', statement='乙'),
            dict(id='TRAIT-3', dimension='其他观察', statement='丙', confidence='???', status='rejected', evidence=None)],
            report=dict(period='', summary='', generated_at='')))
        page = views.portrait_view(payload, {'TURN-1'})
        self.assertEqual((page['count'], page['waiting_count'], page['report']), (3, 1, None))
        self.assertEqual([g['dimension'] for g in page['groups']], ['决策风格', '其他观察'])
        first = page['groups'][0]['items'][0]
        self.assertEqual((first['confidence_label'], first['status_label']), ('把握大', '你说对'))
        self.assertEqual([(e['kind_label'], e['turn_id']) for e in first['evidence']], [('采访', 'TURN-1'), ('你写过的文字', None)])
        second = page['groups'][1]['items'][0]
        self.assertEqual((second['confidence'], second['status'], second['evidence']), ('low', 'proposed', []))
        self.assertEqual(views.portrait_view({}, set()), dict(groups=[], count=0, waiting_count=0, report=None))
        self.assertEqual(views.portrait_view(dict(traits=[], report=dict(period='本周', summary='小结')), set())['report']['summary'], '小结')

    def test_inbox_view(self):
        """留言按时间倒序，数出等处理的条数。"""
        page = views.inbox_view(dict(items=[
            dict(id='INBOX-1', text='早的', target=None, created_at='2026-11-23T00:00:00+00:00', status='pending'),
            dict(id='INBOX-2', text='晚的', target='TASK-1', created_at='2026-11-24T00:00:00+00:00', status='pending'),
            dict(id='INBOX-3', text='办完的', target=None, created_at='2026-11-22T00:00:00+00:00', status='done')]))
        self.assertEqual([i['id'] for i in page['items']], ['INBOX-2', 'INBOX-1', 'INBOX-3'])
        self.assertEqual(page['pending_count'], 2)
        self.assertEqual(views.inbox_view({}), dict(items=[], pending_count=0))


if __name__ == '__main__':
    unittest.main()

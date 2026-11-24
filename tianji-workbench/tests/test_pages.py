"""首页和稿件页的整理层（pages.py）：纯函数的测试。"""
from __future__ import annotations

import unittest

import support  # noqa: F401  （把上级目录放进导入路径）

import pages


def task(**changes) -> dict:
    base = dict(id='TASK-1', task_type='writing', platform='douyin', state='drafting', requires_revalidation=False,
                selected_refs=dict(topic_id=None, hook_id=None, positioning_id=None, brief_version_id=None), brief_ref=None,
                topics=[], hooks=[], briefs=[], versions=[])
    base.update(changes)
    return base


def version(identifier, segments, parent=None, **changes) -> dict:
    base = dict(id=identifier, created_at='2026-11-24T10:00:00+00:00', parent_version_id=parent,
                segments=[dict(id=i, text=t) for i, t in segments], claims=[], evidence_refs=[], preference_ids=[],
                selected_refs=dict(topic_id=None, hook_id=None), brief_id=None, extensions={}, validation_receipt=None)
    base.update(changes)
    return base


EMPTY = dict(raw_turns=[], interview_sessions=[], evidence=[], references=[], facts=[], preferences=[], change_log=[], tasks=[])


class Plain(unittest.TestCase):
    def test_known_reasons_are_translated_unknown_kept(self):
        """引擎给的拦截原因：认得的翻成大白话，不认得的原样显示，不吞掉。"""
        self.assertEqual(pages.plain('正文含禁止公开的原文'), '正文里有你没授权公开的原话或事实。')
        self.assertIn('一模一样', pages.plain('正文逐字搬用了未获公开授权的参考或方法原文（连续24字及以上）'))
        self.assertEqual(pages.plain('引擎以后新加的一种原因'), '引擎以后新加的一种原因')

    def test_validation_view(self):
        """检查结果：有拦截原因就是被拦下；没有也说明还要逐句核对，不说成“通过审核”。"""
        blocked = pages.validation_view(dict(blockers=['正文出现禁用表达'], warnings=[], duration=dict(estimated_seconds=31.4)))
        self.assertEqual((blocked['passed'], blocked['label'], blocked['seconds']), (False, '被拦下了', 31))
        self.assertEqual(blocked['blockers'], ['正文里出现了简报里说不要用的说法。'])
        clean = pages.validation_view(dict(blockers=[], warnings=[], duration={}))
        self.assertEqual((clean['passed'], clean['seconds']), (True, None))
        self.assertIn('还要天机逐句核对', clean['summary'])


class Shapes(unittest.TestCase):
    def test_missing_follows_task_state(self):
        """“还差什么”按任务实际走到哪一步说。"""
        option = dict(id='TOPIC-1', text='题', mechanism='m', reasons=dict(personal='p'), tradeoff='t')
        self.assertEqual(pages.missing(task(topics=[option, option])), ['天机给了 2 个选题，等你选一个。'])
        chosen = dict(topic_id='TOPIC-1', hook_id=None, positioning_id=None, brief_version_id=None)
        self.assertEqual(pages.missing(task(topics=[option], selected_refs=chosen, hooks=[option])), ['天机给了 1 个开头，等你选一个。'])
        self.assertEqual(pages.missing(task(topics=[option], selected_refs=chosen)), ['选题定了，简报还没定。'])
        self.assertEqual(pages.missing(task(topics=[option], selected_refs=chosen, brief_ref='B-1')), ['简报定了，正文还没写。'])
        stuck = version('V-1', [('S-1', '正文')], validation_receipt=dict(blockers=['x']))
        self.assertEqual(pages.missing(task(versions=[stuck], requires_revalidation=True)),
                         ['最新一版被检查拦下了，要改过再存一版。', '你的档案或选择后来变过，这篇要重新核对。'])
        self.assertEqual(pages.missing(task(state='approved', versions=[version('V-1', [('S-1', '正文')], validation_receipt=dict(blockers=[]))])),
                         ['已经定稿，还没导出。'])

    def test_titles_prefer_what_the_version_recorded(self):
        """版本上记了标题就显示标题；没记才用选题方向。"""
        options = [dict(id='TOPIC-1', text='选题一'), dict(id='TOPIC-2', text='选题二')]
        chosen = dict(topic_id='TOPIC-2', hook_id=None, positioning_id=None, brief_version_id=None)
        fallback = pages.title_candidates(task(topics=options, selected_refs=chosen), None)
        self.assertEqual((fallback['source'], fallback['items']), ('topic', [dict(text='选题二', chosen=True), dict(text='选题一', chosen=False)]))
        noted = version('V-1', [('S-1', '正文')], extensions=dict(title='定下的标题', titles=['定下的标题', '备选标题']))
        recorded = pages.title_candidates(task(topics=options), noted)
        self.assertEqual((recorded['source'], recorded['items']), ('version', [dict(text='定下的标题', chosen=True), dict(text='备选标题', chosen=False)]))

    def test_compare_with_previous_version(self):
        """和上一版比：段落编号相同的逐段比；编号全换了但段数一样就按位置比；新加的段标成新加。"""
        first = version('V-1', [('S-1', '甲'), ('S-2', '乙')])
        same_ids = version('V-2', [('S-1', '甲'), ('S-2', '乙改'), ('S-3', '丙')], parent='V-1')
        rows = pages.paragraphs(task(versions=[first, same_ids]), same_ids, EMPTY, {})
        self.assertEqual([(r['old'], r['is_new']) for r in rows], [(None, False), ('乙', False), ('', True)])
        new_ids = version('V-3', [('X-1', '甲'), ('X-2', '乙再改')], parent='V-1')
        rows = pages.paragraphs(task(versions=[first, new_ids]), new_ids, EMPTY, {})
        self.assertEqual([r['old'] for r in rows], [None, '乙'])
        self.assertEqual([r['old'] for r in pages.paragraphs(task(versions=[first]), first, EMPTY, {})], [None, None])

    def test_timeline_skips_what_it_cannot_explain(self):
        """动态里只写说得清的事：认不出的改动记录不显示，也不报错。"""
        state = dict(EMPTY, change_log=[
            dict(entity_type='system', entity_id='SYSTEM', action='migrate', created_at='2026-11-24T10:00:00+00:00', details={}, related_id=None),
            dict(entity_type='fact', entity_id='F-1', action='revalidate', created_at='2026-11-24T11:00:00+00:00', details={}, related_id=None),
            dict(entity_type='task', entity_id='TASK-gone', action='select', created_at='2026-11-24T12:00:00+00:00', details=dict(stage='topic'), related_id=None)])
        rows = pages.timeline_view(state, [dict(text='留一句', created_at='2026-11-24T13:00:00+00:00')])
        self.assertEqual([r['text'] for r in rows], ['你给天机留了一句话：留一句', '资料格式升级了。'])
        self.assertEqual(pages.timeline_view(EMPTY, []), [])
        self.assertEqual(len(pages.timeline_view(state, [dict(text='x', created_at='2026-11-24T13:00:00+00:00')] * 60, limit=40)), 40)

    def test_home_on_empty_workspace(self):
        """刚建好的空工作区：首页每块都是空的，不报错。"""
        state = dict(EMPTY, revision=0, updated_at='2026-11-24T00:00:00+00:00', synthetic=True, positionings=[], active_positioning_id=None)
        page = pages.home_view(dict(workspace='C:/x/空的', state=state), [], True)
        self.assertEqual((page['last'], page['timeline'], page['waiting'], page['draft_count']), (None, [], dict(items=[], count=0), 0))
        self.assertEqual(pages.drafts_view(state), dict(items=[], with_text_count=0))
        self.assertIsNone(pages.draft_view(state, 'TASK-none'))


if __name__ == '__main__':
    unittest.main()

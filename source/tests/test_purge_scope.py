"""R-031: a purge takes what it must and no more. One turn leaves its interview standing, unrelated extensions survive, short words seed no text cascade."""
import tempfile
import unittest
from pathlib import Path
from test_acceptance import Fixture,covers,permission
from common import *
import state_service as st
import interview_service as iv
import profile_service as pf
import workflow_service as wf
import privacy

class PurgeScope(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(prefix='vv-purge-');self.f=Fixture(Path(self.tmp.name)/'workspace')
    def tearDown(self):self.tmp.cleanup()

    def interview_fact(self,sid,qid,question,answer):
        self.f.turn(question,session_id=sid,kind='assistant_question',question_ids=[qid])
        a=self.f.turn(answer,session_id=sid,kind='user_answer',question_ids=[qid])
        perm=permission();perm['consent_event_id']=a['id']
        f=dict(id=uid('F'),kind='experience',section='经历与能力',text=answer,status='self_reported',source_refs=[a['id']],valid_from=None,valid_to=None,permissions=perm,previous_id=None,extensions={})
        pf.append(self.f.path,self.f.rev,'facts',f);return a,f

    @covers('R31P01','R031')
    def test_one_interview_fact_leaves_the_interview_standing(self):
        """Purging one fact from an interview takes that fact and its own answer only; the session, its other turns and facts stay, and the interview can go on."""
        sid=iv.start(self.f.path,self.f.rev)['result']['id']
        a1,f1=self.interview_fact(sid,'Q01','你现在做什么？','我在社区里开了一家咖啡店，开了三年。')
        a2,f2=self.interview_fact(sid,'Q02','最近在学什么？','我在学做手冲课程，准备给熟客开小班。')
        preview=privacy.purge(self.f.path,f1['id'])
        self.assertEqual(set(preview['object_ids']),{f1['id'],a1['id']})
        self.assertEqual(preview['summary']['facts']['count'],1)
        privacy.purge(self.f.path,f1['id'],True)
        s=self.f.state;session=find(s['interview_sessions'],sid)
        self.assertNotIn(a1['id'],session['turn_refs']);self.assertIn(a2['id'],session['turn_refs'])
        self.assertTrue(any(f['id']==f2['id'] for f in s['facts']))
        # The question whose answer went stays: it is the host's words, and the next question still counts after it.
        self.assertEqual(s['interview']['asked_count'],2)
        nxt=self.f.turn('还有什么想补充？',session_id=sid,kind='assistant_question',question_ids=['Q03'])
        turns=[find(self.f.state['raw_turns'],i) for i in find(self.f.state['interview_sessions'],sid)['turn_refs']]
        self.assertEqual([t['sequence'] for t in turns],sorted({t['sequence'] for t in turns}))
        self.assertEqual(turns[-1]['id'],nxt['id'])

    @covers('R31P02','R031')
    def test_purging_a_question_keeps_the_answer(self):
        """A purged question leaves the person's answer in place; the answer only loses the pointer to that question."""
        sid=iv.start(self.f.path,self.f.rev)['result']['id']
        q=self.f.turn('听说你在社区开了一家咖啡店，开了几年？',session_id=sid,kind='assistant_question',question_ids=['Q01'])
        a=self.f.turn('三年，最开始只有四张桌子。',session_id=sid,kind='user_answer',question_ids=['Q01'])
        privacy.purge(self.f.path,q['id'],True)
        answer=find(self.f.state['raw_turns'],a['id'])
        self.assertEqual(answer['raw_text'],a['raw_text']);self.assertEqual(answer['question_ids'],[])

    @covers('R31P03','R031')
    def test_completed_interview_loses_its_check(self):
        """When the checked report of a completed interview is purged, the interview stays and counts as ended without a check."""
        sid=iv.start(self.f.path,self.f.rev)['result']['id']
        a,f=self.interview_fact(sid,'Q01','你现在做什么？','我在社区里开了一家咖啡店，开了三年。')
        report=dict(id=uid('REP'),created_at=now(),text='人物报告：社区咖啡店店主，开店三年。',source_refs=[a['id']],positioning_ids=[],extensions={})
        pf.append(self.f.path,self.f.rev,'profile_reports',report)
        iv.transition(self.f.path,self.f.rev,sid,'review_pending')
        self.f.turn('报告没问题',session_id=sid,kind='review_confirmation',confirmation_value=dict(action='interview_report',target_id=report['id']))
        iv.transition(self.f.path,self.f.rev,sid,'completed',coverage={k:'partial' for k in iv.DIMENSIONS},report_id=report['id'])
        privacy.purge(self.f.path,report['id'],True)
        session=find(self.f.state['interview_sessions'],sid)
        self.assertEqual(session['state'],'partial_completed');self.assertIsNone(session['confirmed_report_id'])
        self.assertIn(a['id'],session['turn_refs'])

    @covers('R31P04','R031')
    def test_extensions_survive_an_unrelated_purge(self):
        """Titles, method sets and other extension entries stay through a purge of something else (the old purge emptied every extensions field)."""
        secret=self.f.fact('这是一段只给我自己看的私人经历，不想留在档案里。',public=False)
        t=self.f.task();hook=self.f.option('申请材料很多，先从哪里开始？','HOOK');hook['extensions']=dict(method_set='sixteen')
        topic=self.f.option('如何整理申请材料','TOPIC')
        wf.options(self.f.path,self.f.rev,t['id'],'topics',[topic]);wf.select(self.f.path,self.f.rev,t['id'],'topic',topic['id'])
        wf.options(self.f.path,self.f.rev,t['id'],'hooks',[hook]);wf.select(self.f.path,self.f.rev,t['id'],'hook',hook['id'])
        wf.brief(self.f.path,self.f.rev,t['id'],dict(audience='本科生',mission='trust',mission_original=None,selected_topic_id=topic['id'],selected_hook_id=hook['id'],stance='先理清目标再整理材料',takeaway='列出需要确认的材料',arguments=[dict(text='先确认要求再准备',kind='advice',evidence_refs=[])],personal_material_refs=[],evidence_refs=[],tone='温暖务实',forbidden_patterns=['你以为'],cta='可以先列出一个待确认的问题',platform='douyin',format='口播',target_duration_seconds=65,production_constraints=dict(mode='single_camera'),assumptions=['具体项目要求需另行核对']))
        v=self.f.version(t,hook,extensions=dict(title='整理申请材料的第一步',measured_seconds=61,saved_by='TURN-elsewhere'))
        privacy.purge(self.f.path,secret['id'],True)
        task=find(self.f.state['tasks'],t['id']);ext=find(task['versions'],v['version_id'] if 'version_id' in v else v['id'])['extensions']
        self.assertEqual(ext.get('title'),'整理申请材料的第一步');self.assertEqual(ext,dict(title='整理申请材料的第一步',measured_seconds=61,saved_by='TURN-elsewhere'))
        self.assertEqual(task['hooks'][0]['extensions'],dict(method_set='sixteen'))
        for p in self.f.path.rglob('*'):
            if p.is_file():self.assertNotIn(secret['text'].encode(),p.read_bytes(),str(p))

    @covers('R31P05','R031')
    def test_short_words_seed_no_text_cascade(self):
        """Purging “好” or a short reply takes only that object; a long private sentence still takes a draft that quotes it."""
        keep=self.f.fact('我觉得好的申请材料要先写清楚目标。')
        ok=self.f.turn('好')
        self.assertEqual(privacy.purge(self.f.path,ok['id'])['object_ids'],[ok['id']])
        short=self.f.turn('好的就这样')
        self.assertEqual(privacy.purge(self.f.path,short['id'])['object_ids'],[short['id']])
        confirm=self.f.confirm('preference','PREF-x')
        self.assertEqual(privacy.purge(self.f.path,confirm['id'])['object_ids'],[confirm['id']])
        privacy.purge(self.f.path,ok['id'],True)
        self.assertTrue(any(f['id']==keep['id'] for f in self.f.state['facts']))
        long=self.f.turn('我第一次带学生申请时把截止日期记错了整整一周，那次之后我开始用表格逐项核对。',public=False)
        t,topic,hook,b=self.f.chain()
        v=self.f.version(t,hook,text=hook['text']+long['raw_text'])
        self.assertIn(t['id'],privacy.purge(self.f.path,long['id'])['object_ids'])

if __name__=='__main__':unittest.main()

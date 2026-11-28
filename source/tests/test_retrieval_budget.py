"""R-032: the person's own material is not squeezed out of a small personal budget, bundle keeps each method once at its current version, and topic ranking uses the task type's preset."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture,covers
from common import *
import state_service as st
import retrieval_service as rt
import workflow_service as wf

class RetrievalBudget(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(prefix='vv-budget-');self.f=Fixture(Path(self.tmp.name)/'workspace')
    def tearDown(self):self.tmp.cleanup()

    @covers('R32B01','R032')
    def test_facts_survive_a_long_brief(self):
        """With a positioning and a full brief that together nearly fill the personal budget, facts still come through; the long parts fall back to short views and say so."""
        for i in range(6):self.f.fact(f'我做申请服务第{i+1}年，带过的学生里有人从专科一路读到硕士，这是第{i+1}条经历。')
        p=self.f.position();c=self.f.confirm('positioning',p['id'])
        import profile_service as pf;pf.confirm_positioning(self.f.path,self.f.rev,p['id'],c['id'])
        t,topic,hook,b=self.f.chain()
        state=self.f.state
        out=rt.personal_context(state,'douyin','trust',t['id'],'',2125)
        self.assertGreaterEqual(len(out['facts']),1)
        self.assertTrue(set(out['trimmed'])<={'task','active_positioning'})
        self.assertLessEqual(len(json.dumps(out,ensure_ascii=False)),2125)
        self.assertEqual(set(out['facts'][0]),{'id','kind','section','text','status','source_refs'})
        whole=rt.personal_context(state,'douyin','trust',t['id'],'',8000)
        self.assertEqual(whole['trimmed'],[]);self.assertNotIn('view',whole['task']['brief']);self.assertNotIn('view',whole['active_positioning'])
        bundle=rt.bundle(self.f.path,'writing','douyin','trust','',t['id'],8000)
        self.assertTrue(bundle['personal']['facts']);self.assertNotIn('personal_material',bundle['missing'])

    @covers('R32B02','R032')
    def test_bundle_keeps_each_method_once_at_its_current_version(self):
        """A method read twice appears once (the latest reading); a reading of an older version of a packaged method is left out."""
        method=rt.search('writing','douyin','',5,self.f.path)['candidates'][0]['source_id']
        data=rt.read_method(method)
        for _ in range(2):rt.read(self.f.path,self.f.rev,method,data['heading'],'写稿实际用到')
        readings=[e['evidence_id'] for e in self.f.state['evidence'] if e['source_id']==method]
        t=self.f.task()
        got=[e for e in rt.bundle(self.f.path,'writing','douyin','trust','',None,8000)['method_evidence'] if e['source_id']==method]
        self.assertEqual([e['evidence_id'] for e in got],[readings[-1]])
        newer=[dict(m,version=m['version']+'-newer') if m['id']==method else m for m in rt.methods()]
        with patch.object(rt,'methods',return_value=newer):
            got=[e for e in rt.bundle(self.f.path,'writing','douyin','trust','',None,8000)['method_evidence'] if e['source_id']==method]
        self.assertEqual(got,[])

    @covers('R32B03','R032')
    def test_search_all_is_not_cut_at_the_limit(self):
        """bundle matches readings against every candidate, not only the first 30."""
        some=rt.search('writing','douyin','',30,self.f.path)['candidates'];every=rt.search('writing','douyin','',30,self.f.path,_all=True)['candidates']
        self.assertEqual(every[:len(some)],some);self.assertGreaterEqual(len(every),len(some))

    @covers('R32B04','R032')
    def test_topic_ranking_uses_the_task_type_preset(self):
        """Topics rank by the preset the task type registers; hooks always by the hooks preset."""
        story=wf.start(self.f.path,self.f.rev,dict(task_type='storyboard',mode=None,platform='douyin',purpose='trust'))['result']
        ranked=wf.options(self.f.path,self.f.rev,story['id'],'topics',[self.f.option('分镜怎么拍申请季的一天','TOPIC')])['result']['ranking']
        self.assertEqual(ranked[0]['weight_preset'],'personal_story')
        t=self.f.task();topic=self.f.option('如何整理申请材料','TOPIC')
        self.assertEqual(wf.options(self.f.path,self.f.rev,t['id'],'topics',[topic])['result']['ranking'][0]['weight_preset'],'general')
        wf.select(self.f.path,self.f.rev,t['id'],'topic',topic['id'])
        self.assertEqual(wf.options(self.f.path,self.f.rev,t['id'],'hooks',[self.f.option('申请材料很多，先从哪里开始？','HOOK')])['result']['ranking'][0]['weight_preset'],'hooks')

if __name__=='__main__':unittest.main()

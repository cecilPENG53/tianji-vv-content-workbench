import tempfile
import unittest
from pathlib import Path
from test_acceptance import Fixture,covers,rt,st,privacy,WorkbenchError
from common import uid
import learning_service as lr

SOURCE_TEXT='开头先抛出一个反常识结论让观众停下来，然后用三个真实场景逐步拆解原因，最后留一个开放问题引导评论区讨论。'

class Learning(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-learning-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'学习库 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def confirm(self,lid,public=False,text='收藏这条，只给我自己参考，不公开。'):
        return self.f.turn(text,public=public,kind='review_confirmation',confirmation_value=dict(action='save_learning',target_id=lid))
    def data(self,lid,turn=None,**kw):
        d=dict(id=lid,kind='work',title='反常识开头拆解',source_text=SOURCE_TEXT,access_mode='user_supplied',summary='用反常识结论开头，再用场景拆解。',
               mechanisms=['反常识结论开头','三个场景逐步拆解','开放问题收尾'],applies_to=['观点类口播'],not_applies_to=['纯教程演示'],
               task_types=['hooks'],platform='douyin',origin='https://example.invalid/video/1',author_or_owner='合成账号',
               confirmation_ref=turn['id'] if turn else 'TURN-missing')
        d.update(kw);return d
    def save(self,lid=None,public=False,**kw):
        lid=lid or uid('LRN');turn=self.confirm(lid,public)
        return lr.save(self.f.path,self.f.rev,self.data(lid,turn,**kw))['result']

    @covers('LRN01')
    def test_save_requires_matching_confirmation_and_keeps_note_and_source(self):
        """Saving needs the user's own save_learning confirmation for this exact ID; note, transcript and consent are stored."""
        lid=uid('LRN')
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid)))
        other=self.confirm(uid('LRN'))
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,other)),6)
        turn=self.confirm(lid)
        result=lr.save(self.f.path,self.f.rev,self.data(lid,turn))['result']
        note=(self.f.path/result['note_path']).read_text(encoding='utf-8')
        self.assertIn('反常识结论开头',note);self.assertIn(lr.WORK_BOUNDARY,note)
        s=self.f.state;ref=next(r for r in s['references'] if r['id']==lid)
        self.assertEqual(ref['permissions']['consent_event_id'],turn['id']);self.assertFalse(ref['permissions']['use_in_public_content'])
        source=next(e for e in s['evidence'] if e['evidence_id']==result['source_evidence_id'])
        self.assertEqual((source['excerpt'],source['source_type'],source['access_mode']),(SOURCE_TEXT,'reference_content','user_supplied'))
        listed=lr.listing(self.f.path)
        self.assertEqual((listed['count'],listed['active_count'],listed['learnings'][0]['kind']),(1,1,'work'))
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn)))

    @covers('LRN02')
    def test_honest_inputs(self):
        """Host-watched video must state what was actually seen; link-only, unknown kind or task type are refused."""
        lid=uid('LRN');turn=self.confirm(lid)
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn,access_mode='host_reported')),4)
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn,source_text='  ')),4)
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn,kind='other')))
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn,task_types=['unknown'])))
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,self.data(lid,turn,access_mode='local')),4)
        result=lr.save(self.f.path,self.f.rev,self.data(lid,turn,access_mode='host_reported',viewed_scope='0:00—1:30，后半段未加载'))['result']
        self.assertIn('0:00—1:30',(self.f.path/result['note_path']).read_text(encoding='utf-8'))

    @covers('LRN03')
    def test_bundle_brings_relevant_learnings_as_guidance(self):
        """Bundle includes matching confirmed learnings (at most 3, within budget) with usage labels and the work boundary."""
        hooks=self.save()
        tutorial=self.save(kind='tutorial',title='口播剪辑教程',summary='剪掉停顿并加字幕。',mechanisms=['剪掉口播停顿'],steps=['导入素材','删除停顿'],task_types=[],topic_tags=['剪辑'],public=True)
        unrelated=self.save(title='小红书封面配色',summary='封面用高对比配色。',mechanisms=['高对比配色'],task_types=[],platform='xiaohongshu')
        bundle=rt.bundle(self.f.path,'hooks','douyin','trust','')
        self.assertEqual([x['source_id'] for x in bundle['learnings']],[hooks['learning_id']])
        row=bundle['learnings'][0]
        self.assertEqual((row['usage'],row['kind'],row['boundary'],row['rule']),('guidance_only','work',lr.WORK_BOUNDARY,lr.GUIDANCE_ONLY))
        self.assertLessEqual(bundle['actual_characters']['learnings'],bundle['target_budgets']['learnings'])
        edit=rt.bundle(self.f.path,'writing','douyin','trust','剪掉停顿')
        self.assertEqual([x['source_id'] for x in edit['learnings']],[tutorial['learning_id']])
        self.assertEqual((edit['learnings'][0]['usage'],edit['learnings'][0]['boundary']),('citable_after_read',None))
        self.assertNotIn(unrelated['learning_id'],{x['source_id'] for x in rt.bundle(self.f.path,'writing','douyin','trust','高对比配色')['learnings']})
        for i in range(3):self.save(title=f'开头合成{i}')
        crowded=rt.bundle(self.f.path,'hooks','douyin','trust','反常识',budget=4000)
        self.assertLessEqual(len(crowded['learnings']),3);self.assertLessEqual(crowded['actual_characters']['learnings'],crowded['target_budgets']['learnings'])

    @covers('LRN04')
    def test_disable_and_purge(self):
        """Disabled learnings leave the bundle; purge removes the note file, transcript evidence and reference."""
        saved=self.save();lid=saved['learning_id']
        privacy.disable(self.f.path,self.f.rev,'references',lid)
        self.assertFalse(rt.bundle(self.f.path,'hooks','douyin','trust','')['learnings'])
        self.assertFalse(lr.listing(self.f.path)['learnings'][0]['active'])
        self.assertIn(saved['note_path'],privacy.purge(self.f.path,lid)['knowledge_paths'])
        privacy.purge(self.f.path,lid,True)
        s=self.f.state
        self.assertFalse((self.f.path/saved['note_path']).exists())
        self.assertFalse(any(r['id']==lid for r in s['references']))
        self.assertFalse(any(e['evidence_id']==saved['source_evidence_id'] for e in s['evidence']))

    @covers('LRN05')
    def test_quality_gate_blocks_verbatim_copy_of_guidance_sources(self):
        """A draft repeating 24+ consecutive characters of a non-public source is blocked; a paraphrase is not."""
        self.save()
        t,_,hook,_=self.f.chain()
        copied=self.f.version(t,hook,hook['text']+SOURCE_TEXT[:30])['validation']['blockers']
        self.assertTrue(any('逐字搬用' in b for b in copied))
        own=self.f.version(t,hook,hook['text']+'先说一个和直觉相反的判断，再用身边的例子解释。')['validation']['blockers']
        self.assertFalse(any('逐字搬用' in b for b in own))

    @covers('LRN06')
    def test_learning_tag_cannot_bypass_confirmation(self):
        """A reference tagged as a learning without its save_learning confirmation is rejected on any commit path."""
        body='合成资料正文。';(self.f.path/'knowledge-local/sneak.md').write_text(body,encoding='utf-8')
        consent=self.f.turn('允许存储这份资料。',public=False)
        s=self.f.state
        s['references'].append(dict(id=uid('LRN'),title='绕过确认',path='knowledge-local/sneak.md',origin=None,author_or_owner='合成',permission_basis='合成',platform='*',
                                    topic_tags=[lr.TAG,'learning:work'],source_version=lr.digest(body),created_at=lr.now(),enabled=True,
                                    permissions=dict(store_allowed=True,use_for_personalization=True,use_in_public_content=False,consent_event_id=consent['id']),extensions={}))
        self.rejected(lambda:st.commit(self.f.path,s,s['revision']),6)

if __name__=='__main__':unittest.main(verbosity=2)

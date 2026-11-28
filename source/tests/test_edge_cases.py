"""Regression for transaction, evidence, privacy and legacy interoperability edges."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture,covers,permission,SKILL,LOCAL
from common import *
import state_service as st
import profile_service as pf
import retrieval_service as rt
import workflow_service as wf
import quality_service as qa
import privacy
import migration
import schemas

class Edges(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(prefix='vv-edge-');self.f=Fixture(Path(self.tmp.name)/'workspace')
    def tearDown(self):self.tmp.cleanup()

    @covers('A29','A40')
    def test_forged_local_read_and_quality_receipt(self):
        """A fabricated local evidence receipt and claimed quality pass are rejected."""
        state=self.f.state
        rt.materialize(self.f.path,state,'https://example.invalid/not-read','伪造正文','method','段落','冒充方法','local',['public_content'],'fake')
        with self.assertRaises(WorkbenchError):st.commit(self.f.path,state,self.f.rev)
        t,_,h,_=self.f.chain();v=self.f.version(t,h)
        state=self.f.state;version=copy.deepcopy(state['tasks'][0]['versions'][0]);version['id']=uid('V');version['parent_version_id']=v['version_id'];version['validation_receipt']['status']='verified'
        state['tasks'][0]['versions'].append(version)
        with self.assertRaises(WorkbenchError):st.commit(self.f.path,state,self.f.rev)

    @covers('A29','A34')
    def test_commit_cannot_clear_revalidation(self):
        """Full-state commit cannot fake approved state or clear stale profile flag."""
        t,_,h,_=self.f.chain();v=self.f.version(t,h);self.f.fact('现在服务范围变化。')
        state=self.f.state;state['tasks'][0]['requires_revalidation']=False
        st.event(state,'task',t['id'],'transition',details={'state':'drafting'})
        with self.assertRaises(WorkbenchError):st.commit(self.f.path,state,self.f.rev)
        state=self.f.state;state['tasks'][0]['state']='approved';st.event(state,'task',t['id'],'transition')
        with self.assertRaises(WorkbenchError):st.commit(self.f.path,state,self.f.rev)

    @covers('A23','A31')
    def test_purge_evidence_upstream_and_resume(self):
        """Purge traverses an evidence-backed paraphrase to raw source and resumes fault."""
        secret='从证据反向追溯的私人原话UNIQUE7744';raw=self.f.turn(secret,False);e=self.f.evidence(raw['id'])
        perm=permission(False);perm['consent_event_id']=raw['id']
        fact=dict(id=uid('F'),kind='experience',section='经历与能力',text='这段经历只允许个性化理解。',status='self_reported',source_refs=[e['evidence_id']],valid_from=None,valid_to=None,permissions=perm,previous_id=None,extensions={})
        pf.append(self.f.path,self.f.rev,'facts',fact)
        original=privacy.write_json;fired=[False]
        def interrupted(path,value,*args,**kwargs):
            result=original(path,value,*args,**kwargs)
            if Path(path).parent.name=='records' and not fired[0]:fired[0]=True;raise OSError('synthetic purge interruption')
            return result
        with patch.object(privacy,'write_json',side_effect=interrupted):
            with self.assertRaises(OSError):privacy.purge(self.f.path,fact['id'],True)
        with self.assertRaises(WorkbenchError):st.workspace(self.f.path)
        result=privacy.purge(self.f.path,confirm=True,resume=True);self.assertIn(raw['id'],result['object_ids'])
        for path in self.f.path.rglob('*'):
            if path.is_file():self.assertNotIn(secret.encode(),path.read_bytes())

    @covers('A33')
    def test_position_commit_failure_is_atomic(self):
        """Failure before snapshot commit leaves positioning pointer/profile unchanged."""
        p=self.f.position();c=self.f.confirm('positioning',p['id']);before=self.f.state
        original=st.write_json
        def fail(path,*args,**kwargs):
            if Path(path).parent.name=='records':raise OSError('synthetic commit failure')
            return original(path,*args,**kwargs)
        with patch.object(st,'write_json',side_effect=fail):
            with self.assertRaises(OSError):pf.confirm_positioning(self.f.path,self.f.rev,p['id'],c['id'])
        self.assertEqual(self.f.state,before)

    @covers('A42')
    def test_weighted_retrieval_budget(self):
        """Weighted bundle uses only actually read evidence and reports empty buckets."""
        empty=rt.bundle(self.f.path,'topics','douyin','trust',budget=4000)
        self.assertTrue(empty['degraded']);self.assertFalse(empty['method_evidence'])
        self.f.fact();self.f.evidence()
        result=rt.bundle(self.f.path,'positioning','douyin','trust',budget=8000)
        self.assertEqual(result['source_weights']['personal'],.3)
        self.assertLessEqual(len(json.dumps(result,ensure_ascii=False)),8000)
        self.assertTrue(all(row['evidence_id'] in result['read_ids'] for row in result['method_evidence']))

    @covers('A22','A48')
    def test_private_export_and_impossible_shot_timing(self):
        """Draft export still blocks private text; timecodes cannot hide fast narration."""
        secret='不公开的合成经历QX9900';self.f.fact(secret,False)
        t,_,h,_=self.f.chain();v=self.f.version(t,h,text=h['text']+secret)
        with self.assertRaises(WorkbenchError):qa.export(self.f.path,self.f.rev,t['id'],v['version_id'],'draft')
        self.assertFalse(list((self.f.path/'outputs').glob('*')))
        text=h['text']+'请先把需要确认的问题写下来。'
        segment=dict(id='SEG-fast',text=text);shot=dict(segment_id='SEG-fast',subtitle_segment_id='SEG-fast',start=0,end=1,visual='口播',camera='固定',material_source='本人拍摄',alternative='无')
        v=self.f.version(t,h,text=text,segments=[segment],shots=[shot]);self.assertTrue(any('朗读' in x for x in v['validation']['blockers']))

    @covers('A51')
    def test_reference_cannot_support_my_experience(self):
        """Reference-content evidence cannot prove the creator's first-person results."""
        e=rt.ingest(self.f.path,self.f.rev,dict(source_id='synthetic-author',body='原作者自述帮助过一百位客户。',source_type='reference_content',locator='原文1段',used_for='学习结构',access_mode='user_supplied',permitted_uses=['public_content','analysis'],read_scope='body',store_allowed=True))['result']
        t,_,h,_=self.f.chain();text=h['text']+'我帮助过一百位客户。'
        claim=dict(id=uid('CLAIM'),version_id='V-placeholder',text_span='我帮助过一百位客户。',claim_type='personal_fact',evidence_refs=[e['evidence_id']],support_status='supported',review_note='故意错误引用参考作者')
        v=self.f.version(t,h,text=text,claims=[claim],evidence_refs=[e['evidence_id']])
        self.assertTrue(any('事实声明' in msg for msg in v['validation']['blockers']))

    @covers('A59')
    def test_legacy_duplicate_and_nonascii_ids(self):
        """Legacy IDs preserved when valid, incompatible IDs mapped without data loss."""
        old=dict(schema_version='0.1',learner_id='旧学员编号',revision=0,synthetic=True,facts=[dict(id='事实一',text='原话摘要',source='用户自述',status='confirmed')],preferences=[],references=[dict(id='R-old',name='旧参考',url='https://example.invalid/source')],tasks=[])
        for i in range(2):old['tasks'].append(dict(id=f'T{i}',content_id=f'C{i}',platform='douyin',purpose='trust',versions=[dict(id='V001',text=f'原稿{i}',task_override={})],selected_version='V001'))
        new=migration.convert(old);self.assertEqual(new['learner_id'],old['learner_id']);self.assertEqual(new['extensions']['legacy_v01'],old)
        self.assertTrue(new['extensions']['migration_id_map']);self.assertEqual(new['tasks'][0]['versions'][0]['id'],'V001');self.assertNotEqual(new['tasks'][1]['versions'][0]['id'],'V001')
        self.assertFalse(new['references'][0]['enabled']);self.assertEqual(new['references'][0]['id'],'R-old')

    @covers('A32','A38')
    def test_schema_parity_and_module_start(self):
        """Emitted JSON schema equals runtime structure; every declared mode starts."""
        emitted=read_json(SKILL/'schemas/record.schema.json');emitted.pop('$schema');emitted.pop('$id')
        self.assertEqual(emitted,schemas.SCHEMA)
        for row in read_json(SKILL/'assets/workflow-registry.json')['modules']:
            t=wf.start(self.f.path,self.f.rev,dict(task_type=row['task_type'],mode=row['mode'],platform='douyin',purpose='trust'))['result'];self.assertEqual(t['task_type'],row['task_type'])

    @covers('TTL01')
    def test_title_length_counts_only_letters_and_digits(self):
        """Titles: CJK, letters and digits count one; punctuation, emoji and spaces do not; over 20 fails."""
        r=qa.title_length(['学生党必看！AI 工具3个🔥','一二三四五六七八九十一二三四五六七八九十','一二三四五六七八九十一二三四五六七八九十A'])
        self.assertEqual([x['counted_characters'] for x in r['results']],[11,20,21])
        self.assertEqual([x['ok'] for x in r['results']],[True,True,False]);self.assertEqual(r['results'][2]['over_by'],1)
        self.assertEqual(r['limit'],20);self.assertFalse(r['all_ok'])
        for bad in ([],['  '],'单个字符串',[1]):
            with self.assertRaises(WorkbenchError):qa.title_length(bad)
        path=Path(self.tmp.name)/'标题 输入.json';write_json(path,dict(titles=['这是一个标题']))
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py'),'tools','title','--input',str(path)],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertTrue(out['all_ok']);self.assertEqual(out['results'][0]['counted_characters'],6)

    @covers('TTL02')
    def test_title_rule_in_skill_and_methods(self):
        """SKILL.md requires the title check; Xiaohongshu method no longer defers title length to the platform."""
        skill=(SKILL/'SKILL.md').read_text(encoding='utf-8');self.assertIn('不超过20字',skill);self.assertIn('tools title',skill)
        body=rt.read_method(next(m['id'] for m in rt.methods() if m['heading']=='五、标题与封面分工'))['body']
        self.assertIn('标题不超过20字',body);self.assertNotIn('以实际发布界面为准',body)

    @covers('R006')
    def test_short_private_reply_does_not_block_draft(self):
        """A confirmation reply like '6' or a two-character private answer no longer blocks a draft that contains the same characters; a real private statement still does."""
        self.f.turn('6',public=False,kind='review_confirmation',confirmation_value=dict(action='select',target_id='T-demo'))
        self.f.turn('可以',public=False)
        self.assertEqual(qa.private_literals(self.f.state),[])
        t,_,h,_=self.f.chain()
        v=self.f.version(t,h,text=h['text']+'今天16:30开播，一条3毛6，可以先试。')
        self.assertNotIn('正文含禁止公开的原文',v['validation']['blockers'])
        secret='去年亏了八十万没敢告诉家里';self.f.turn(secret,public=False)
        self.assertIn(secret,qa.private_literals(self.f.state))
        v2=self.f.version(t,h,text=h['text']+'我'+secret+'。')
        self.assertIn('正文含禁止公开的原文',v2['validation']['blockers'])
        self.f.fact('私下定价三毛六',public=False)
        v3=self.f.version(t,h,text=h['text']+'私下定价三毛六。')
        self.assertIn('正文含禁止公开的原文',v3['validation']['blockers'])

    @covers('R021')
    def test_context_returns_method_cards_and_bundle_hint(self):
        """context lists title-and-id method cards for the task type and platform (in the local edition, bundled LKB- segments too when the query hits them), marks them unread, and names the knowledge bundle step; without a task type it asks for one."""
        routes=read_json(SKILL/'knowledge/routes.json')
        c=rt.context(self.f.path,'xhs','trust',task_type='writing',query='开头')
        self.assertTrue(c['method_cards']);self.assertLessEqual(len(c['method_cards']),rt.CARD_LIMIT)
        self.assertTrue(all(card['read'] is False and 'body' not in card and (card['document_id'] in routes['writing']['documents'] or card['source_id'].startswith('LKB-')) for card in c['method_cards']))
        if LOCAL:
            self.assertTrue(all('行' in card['locator'] for card in c['method_cards'] if card['source_id'].startswith('LKB-')))
            self.assertTrue(any(card['source_id'].startswith('LKB-') for card in c['method_cards']))
        else:self.assertFalse(any(card['source_id'].startswith('LKB-') for card in c['method_cards']))
        self.assertEqual(c['method_cards'][0]['applicability'],'matched')
        self.assertEqual(c['knowledge']['task_type'],'writing');self.assertEqual(c['knowledge']['status'],'matched')
        self.assertIn('knowledge bundle --task-type writing --platform xhs --purpose trust',c['knowledge']['next_action']);self.assertIn('knowledge read',c['knowledge']['next_action'])
        t,_,_,_=self.f.chain()
        by_task=rt.context(self.f.path,'douyin','trust',t['id'])
        self.assertEqual(by_task['knowledge']['task_type'],t['task_type']);self.assertTrue(by_task['method_cards'])
        # No query: only routed package methods, never bundled segments (same rule as knowledge search).
        self.assertTrue(all(card['document_id'] in routes[t['task_type']]['documents'] for card in by_task['method_cards']))
        bare=rt.context(self.f.path,'douyin','trust')
        self.assertIsNone(bare['knowledge']['task_type']);self.assertIn('--task-type',bare['knowledge']['next_action']);self.assertTrue(bare['method_cards'])
        with self.assertRaises(WorkbenchError):rt.context(self.f.path,'douyin','trust',task_type='not-a-module')
        small=rt.context(self.f.path,'douyin','trust',task_type='writing',budget=1024)
        self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),1024)
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py'),'context','--workspace',str(self.f.path),'--platform','xhs','--purpose','trust','--task-type','rewrite'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertEqual(out['result']['knowledge']['task_type'],'rewrite') if 'result' in out else self.assertEqual(out['knowledge']['task_type'],'rewrite')

    @covers('R039')
    def test_reworded_private_quote_is_still_blocked(self):
        """R-039: a long private statement with a changed comma or a few characters cut off still blocks the draft and the export; a near-copy of a private fact does too."""
        secret='去年亏了八十万，我没敢告诉家里人，一直自己扛着，后来才慢慢把账还清了。'
        self.f.turn(secret,public=False)
        t,_,h,_=self.f.chain()
        for changed in (secret.replace('，','。',1),secret[3:],secret.replace(' ','')[:-4]):
            v=self.f.version(t,h,text=h['text']+changed)
            self.assertIn('正文含禁止公开的原文',v['validation']['blockers'],changed)
        with self.assertRaises(WorkbenchError):qa.export(self.f.path,self.f.rev,t['id'],v['version_id'])
        fact='我在杭州开了三家奶茶店，后来关掉了两家，现在只剩下滨江那一家还在营业。'
        self.f.fact(fact,public=False)
        v=self.f.version(t,h,text=h['text']+fact.replace('，','、'))
        self.assertIn('正文含禁止公开的原文',v['validation']['blockers'])

    @covers('R039')
    def test_short_private_fact_does_not_wipe_context(self):
        """R-039: a private fact as short as a city name no longer removes the positioning from context or blocks a draft that happens to contain it; a claim citing the words it came from is still blocked, and anything context holds back is named with a reason."""
        p=self.f.position();c=self.f.confirm('positioning',p['id']);pf.confirm_positioning(self.f.path,self.f.rev,p['id'],c['id'])
        short=self.f.fact('上海',public=False)
        c=rt.context(self.f.path,'douyin','trust')
        self.assertEqual(c['active_positioning']['id'],p['id']);self.assertNotIn('withheld',c)
        t,_,h,_=self.f.chain()
        v=self.f.version(t,h,text=h['text']+'上海的同学也可以先列材料清单。')
        self.assertNotIn('正文含禁止公开的原文',v['validation']['blockers'])
        e=self.f.evidence(short['source_refs'][0])
        claim=dict(id=uid('C'),text_span='上海',claim_type='personal_fact',evidence_refs=[e['evidence_id']],support_status='supported',review_note='本人说过')
        v=self.f.version(t,h,text=h['text']+'我在上海。',claims=[claim],evidence_refs=[e['evidence_id']])
        self.assertIn('声明引用了未获准公开的事实',v['validation']['blockers'])
        # A longer private fact that the positioning repeats still keeps it out, now with the reason.
        self.f.fact('私下给过两位亲戚免费改文书',public=False)
        q=copy.deepcopy(p);q.update(id=uid('POS'),profile_revision=self.f.state['profile_revision'],previous_id=p['id']);q['fields']['difference']='明确材料与判断过程，私下给过两位亲戚免费改文书'
        pf.append(self.f.path,self.f.rev,'positionings',q);c=self.f.confirm('positioning',q['id']);pf.confirm_positioning(self.f.path,self.f.rev,q['id'],c['id'])
        c=rt.context(self.f.path,'douyin','trust')
        self.assertIsNone(c['active_positioning']);self.assertEqual([w['part'] for w in c['withheld']],['active_positioning'])

    @covers('R037')
    def test_read_several_sources_in_one_commit(self):
        """R-037: knowledge read --input reads several method sections in one commit (one revision step, one receipt each); a bad entry writes nothing; the CLI takes either the single-source flags or --input, not both."""
        ms=rt.methods()[:3];before=self.f.rev
        out=rt.read_many(self.f.path,before,[dict(source_id=m['id'],locator=m['heading'],used_for='一次读三节') for m in ms])['result']
        self.assertEqual((out['count'],[e['source_id'] for e in out['read']],self.f.rev),(3,[m['id'] for m in ms],before+1))
        self.assertTrue(all((self.f.path/e['snapshot_ref']).exists() for e in out['read']))
        rev=self.f.rev
        with self.assertRaises(WorkbenchError):rt.read_many(self.f.path,rev,[dict(source_id=ms[0]['id'],locator=ms[0]['heading'],used_for='好的'),dict(source_id='M-none',locator='全文',used_for='不存在')])
        with self.assertRaises(WorkbenchError):rt.read_many(self.f.path,rev,[dict(source_id=ms[0]['id'],locator=ms[0]['heading'],used_for='重复')]*2)
        with self.assertRaises(WorkbenchError):rt.read_many(self.f.path,rev,[])
        self.assertEqual(self.f.rev,rev)
        payload=Path(self.tmp.name)/'reads.json';write_json(payload,dict(reads=[dict(source_id=ms[1]['id'],locator=ms[1]['heading'],used_for='命令行读')]))
        engine=SKILL/'scripts/workbench.py'
        run=lambda *a:subprocess.run([sys.executable,'-B','-X','utf8',str(engine),'knowledge','read','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),*a],capture_output=True,encoding='utf-8')
        done=run('--input',str(payload));self.assertEqual(done.returncode,0,done.stderr);self.assertEqual(json.loads(done.stdout)['result']['count'],1)
        self.assertNotEqual(run('--input',str(payload),'--source-id',ms[1]['id']).returncode,0)

if __name__=='__main__':unittest.main(verbosity=2)

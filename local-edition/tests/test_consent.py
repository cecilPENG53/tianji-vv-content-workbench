"""R-024: consent on raw turns and facts can be widened or withdrawn later by an appended event; every reader uses the consent in force now."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,permission,st,iv,pf,rt,qa,privacy,WorkbenchError
from common import uid,now,read_json,find

STATEMENT='我主要帮准备读研的本科生整理申请材料，这件事我已经做了三年。'
BLOCK='正文含禁止公开的原文'

def store_only():return dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None)

class Consent(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-consent-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'授权变更 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def update(self,**data):return pf.update_consent(self.f.path,self.f.rev,data)['result']
    def interview(self):
        """An interview where only storage was agreed at the start."""
        sid=iv.start(self.f.path,self.f.rev)['result']['id']
        q=iv.make_turn('你现在主要帮什么人解决什么问题？',store_only(),sid,'assistant_question',['Q01']);iv.append_turn(self.f.path,self.f.rev,q)
        a=iv.make_turn(STATEMENT,store_only(),sid,'user_answer',['Q01']);iv.append_turn(self.f.path,self.f.rev,a)
        return sid,q,a

    @covers('CNS01','R024')
    def test_later_all_fine_unblocks_the_statement_without_rewriting_it(self):
        """Storage-only at the start, "都可以" a few turns later: after consent update the final draft may reuse that statement, the raw turn is untouched and the trail is readable."""
        sid,q,a=self.interview();raw_file=self.f.path/'raw'/(a['id']+'.json');raw_bytes=raw_file.read_bytes();stored=find(self.f.state['raw_turns'],a['id'])
        t,_,h,_=self.f.chain();text=h['text']+STATEMENT
        self.assertIn(BLOCK,self.f.version(t,h,text=text)['validation']['blockers'])
        self.assertNotIn(a['id'],json.dumps(rt.context(self.f.path,'douyin','trust'),ensure_ascii=False))
        result=self.update(session_id=sid,quote='都可以，前面说的可以拿去用，也可以公开。',use_for_personalization=True,use_in_public_content=True)
        self.assertEqual([x['id'] for x in result['targets']],[a['id']])
        self.assertEqual((result['targets'][0]['before']['use_in_public_content'],result['targets'][0]['after']['use_in_public_content']),(False,True))
        state=self.f.state;turn=find(state['raw_turns'],a['id'])
        self.assertEqual(turn,stored);self.assertEqual(raw_file.read_bytes(),raw_bytes);self.assertFalse(turn['consent_scope']['use_in_public_content'])
        self.assertTrue(st.effective_scope(state,turn)['use_in_public_content'])
        self.assertNotIn(STATEMENT,qa.private_literals(state))
        self.assertNotIn(BLOCK,self.f.version(t,h,text=text)['validation']['blockers'])
        confirming=find(state['raw_turns'],result['confirmation_turn_id'])
        self.assertEqual((confirming['kind'],confirming['confirmation']),('review_confirmation',dict(action='consent_update',target_id=result['consent_event_id'])))
        self.assertEqual(read_json(self.f.path/result['raw_file']),confirming)
        shown=pf.show_consent(self.f.path,[a['id']])['items'][0]
        self.assertEqual((shown['recorded']['use_in_public_content'],shown['effective']['use_in_public_content']),(False,True))
        self.assertEqual(shown['history'][0]['confirmed_by'],'都可以，前面说的可以拿去用，也可以公开。')

    @covers('CNS02','R024')
    def test_withdrawal_takes_effect_everywhere(self):
        """Withdrawing public consent blocks new drafts and draft export, drops derived facts from public context, and outlives an earlier direct grant."""
        fact=self.f.fact(STATEMENT);turn_id=fact['source_refs'][0]
        t,_,h,_=self.f.chain();text=h['text']+STATEMENT
        ok=self.f.version(t,h,text=text);self.assertNotIn(BLOCK,ok['validation']['blockers'])
        self.assertIn(fact['id'],[x['id'] for x in rt.context(self.f.path,'douyin','trust')['facts']])
        profile_revision=self.f.state['profile_revision']
        self.update(targets=[turn_id],quote='那段话先不要公开了。',use_in_public_content=False)
        state=self.f.state
        self.assertIn(STATEMENT,qa.private_literals(state))
        self.assertFalse(st.effective_permissions(state,find(state['facts'],fact['id']))['use_in_public_content'])
        self.assertTrue(find(state['facts'],fact['id'])['permissions']['use_in_public_content'])
        self.assertNotIn(fact['id'],[x['id'] for x in rt.context(self.f.path,'douyin','trust')['facts']])
        self.assertEqual(state['profile_revision'],profile_revision+1);self.assertTrue(state['tasks'][0]['requires_revalidation'])
        self.assertIn(BLOCK,self.f.version(t,h,text=text)['validation']['blockers'])
        self.rejected(lambda:qa.export(self.f.path,self.f.rev,t['id'],ok['version_id'],'draft'),4)
        self.assertIn('未授权',(Path(pf.build(self.f.path,self.f.rev)['path'])).read_text(encoding='utf-8'))
        self.update(targets=[fact['id']],quote='这条事实本身可以公开。',use_in_public_content=True)
        self.assertTrue(st.effective_permissions(self.f.state,fact)['use_in_public_content'])
        self.update(targets=[turn_id],quote='还是都别公开。',use_in_public_content=False)
        self.assertFalse(st.effective_permissions(self.f.state,fact)['use_in_public_content'])
        self.assertEqual(len(pf.show_consent(self.f.path)['items']),2)

    @covers('CNS03','R024')
    def test_schema_enforces_confirmation_targets_and_history(self):
        """A consent change needs the person's words, may only name their statements or facts, cannot touch storage, and cannot be forged or edited through commit."""
        sid,q,a=self.interview();pref_turn=self.f.confirm('preference','P-x')
        self.rejected(lambda:self.update(targets=[a['id']],use_in_public_content=True),6)
        self.rejected(lambda:self.update(targets=[a['id']],quote='可以'))
        self.rejected(lambda:self.update(targets=[a['id']],quote='可以',use_in_public_content='yes'))
        self.rejected(lambda:self.update(targets=[a['id']],quote='别存了',store_allowed=False),4)
        self.rejected(lambda:self.update(quote='可以',use_in_public_content=True))
        self.rejected(lambda:self.update(targets=['TURN-missing'],quote='可以',use_in_public_content=True))
        for other in (q['id'],pref_turn['id']):self.rejected(lambda:self.update(targets=[other],quote='可以',use_in_public_content=True),4)
        before=self.f.state
        forged=copy.deepcopy(before);forged['consent_events'].append(dict(id=uid('CONSENT'),targets=[a['id']],change=dict(use_for_personalization=True,use_in_public_content=True),confirmation_ref=pref_turn['id'],created_at=now(),extensions={}))
        self.rejected(lambda:st.commit(self.f.path,forged,self.f.rev),6)
        self.assertEqual(self.f.state,before)
        public=permission();public['consent_event_id']=a['id']
        fact=dict(id=uid('F'),kind='experience',section='经历与能力',text='帮本科生整理申请材料三年。',status='confirmed',source_refs=[a['id']],valid_from=None,valid_to=None,permissions=public,previous_id=None,extensions={})
        self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact),4)
        done=self.update(targets=[a['id']],quote='都可以。',use_for_personalization=True,use_in_public_content=True)
        pf.append(self.f.path,self.f.rev,'facts',fact)
        self.assertIn(fact['id'],[x['id'] for x in rt.context(self.f.path,'douyin','trust')['facts']])
        for mutation in (lambda s:s['consent_events'][0]['change'].update(use_in_public_content=False),lambda s:s['consent_events'].clear()):
            state=self.f.state;mutation(state);self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        self.assertEqual(self.f.state['consent_events'][0]['id'],done['consent_event_id'])

    @covers('CNS04','R024')
    def test_evidence_reads_follow_current_consent(self):
        """A raw turn read as evidence carries public use only while consent stands; with-facts widens facts drawn from the named turns."""
        sid,q,a=self.interview()
        narrow=permission(False);narrow['use_for_personalization']=False;narrow['consent_event_id']=a['id']
        fact=dict(id=uid('F'),kind='experience',section='经历与能力',text='帮本科生整理申请材料三年。',status='confirmed',source_refs=[a['id']],valid_from=None,valid_to=None,permissions=narrow,previous_id=None,extensions={})
        pf.append(self.f.path,self.f.rev,'facts',fact)
        first=rt.read(self.f.path,self.f.rev,a['id'],'原话全文','核对授权前的读取')['result']
        self.assertEqual(first['permitted_uses'],['analysis'])
        alone=self.update(targets=[a['id']],quote='这句可以公开用。',use_for_personalization=True,use_in_public_content=True)
        self.assertEqual(alone['facts_still_narrower'],[fact['id']])
        self.assertFalse(st.effective_permissions(self.f.state,fact)['use_in_public_content'])
        second=rt.read(self.f.path,self.f.rev,a['id'],'原话全文','授权放宽后的读取')['result']
        self.assertIn('public_content',second['permitted_uses'])
        both=self.update(targets=[a['id']],with_facts=True,quote='由这句整理出的事实也都可以。',use_for_personalization=True,use_in_public_content=True)
        self.assertEqual([x['id'] for x in both['targets']],[a['id'],fact['id']])
        self.assertTrue(st.effective_permissions(self.f.state,fact)['use_in_public_content'])
        self.update(targets=[a['id']],quote='收回公开。',use_in_public_content=False)
        state=self.f.state;evidence=find(state['evidence'],second['evidence_id'])
        self.assertIn('public_content',evidence['permitted_uses']);self.assertNotIn('public_content',st.effective_uses(state,evidence))
        third=rt.read(self.f.path,self.f.rev,a['id'],'原话全文','收回后的读取')['result']
        self.assertNotIn('public_content',third['permitted_uses'])

    @covers('CNS05','R024')
    def test_command_line(self):
        """consent update / consent show run from the command line and answer in JSON; a missing quote is refused with exit code 6."""
        sid,q,a=self.interview();cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        run=lambda *args:subprocess.run(cli+list(args),capture_output=True,text=True,encoding='utf-8')
        bad=run('consent','update','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),'--target',a['id'],'--public','yes')
        self.assertEqual(bad.returncode,6);self.assertFalse(json.loads(bad.stderr)['ok'])
        good=run('consent','update','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),'--target',a['id'],'--quote','都可以','--personalization','yes','--public','yes')
        self.assertEqual(good.returncode,0,good.stderr);out=json.loads(good.stdout)
        self.assertTrue(out['persistence_receipt']['readback_ok']);self.assertEqual(out['result']['change'],dict(use_for_personalization=True,use_in_public_content=True))
        shown=run('consent','show','--workspace',str(self.f.path),'--target',a['id'])
        self.assertEqual(shown.returncode,0,shown.stderr);self.assertTrue(json.loads(shown.stdout)['items'][0]['effective']['use_in_public_content'])

    @covers('CNS06','R024')
    def test_purge_keeps_other_targets_and_reports_reverted_consent(self):
        """Purging one target leaves the change in force for the others; purging the confirming words removes the change and the preview says whose consent reverts."""
        sid,q,a=self.interview();other=iv.make_turn('另一段只同意保存的合成原话，用来验证清除。',store_only(),sid,'user_answer',['Q01']);iv.append_turn(self.f.path,self.f.rev,other)
        result=self.update(targets=[a['id'],other['id']],quote='这两段都可以公开。',use_in_public_content=True)
        solo=self.f.turn('单独一段会被清除的合成原话，不在采访里。',public=False)
        second=self.update(targets=[a['id'],solo['id']],quote='这两段也可以用于个性化。',use_for_personalization=True)
        privacy.purge(self.f.path,solo['id'],True)
        state=self.f.state;event=find(state['consent_events'],second['consent_event_id'])
        self.assertEqual(event['targets'],[a['id']]);self.assertTrue(st.effective_scope(state,find(state['raw_turns'],a['id']))['use_for_personalization'])
        preview=privacy.purge(self.f.path,result['confirmation_turn_id'])
        self.assertIn(result['consent_event_id'],preview['object_ids']);self.assertEqual(preview['consent_reverted'],sorted([a['id'],other['id']]))
        privacy.purge(self.f.path,result['confirmation_turn_id'],True)
        state=self.f.state
        self.assertFalse(any(e['id']==result['consent_event_id'] for e in state['consent_events']))
        self.assertFalse(st.effective_scope(state,find(state['raw_turns'],a['id']))['use_in_public_content'])

if __name__=='__main__':unittest.main(verbosity=2)

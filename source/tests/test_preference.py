"""R-022: one-step preference command, scoped matching, and file errors that say what to run."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,permission,st,iv,pf,rt,WorkbenchError
from common import uid,now,read_json,write_json,find

QUOTE='把口播的叙述风格记成长期偏好：口播稿不用拟人化标点。'

class Preference(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-pref-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'偏好 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def add(self,**data):
        data.setdefault('rule','口播稿不用拟人化标点');data.setdefault('quote',QUOTE)
        return pf.add_preference(self.f.path,self.f.rev,data)
    def rules(self,platform,purpose):return [p['rule'] for p in rt.context(self.f.path,platform,purpose)['active_preferences']]

    @covers('PREF01','R022')
    def test_one_step_writes_confirmation_raw_file_and_preference(self):
        """preference add alone records the confirming words, their raw file and an active preference, and returns a readback receipt; context reads it for each purpose it lists."""
        before=self.f.rev
        out=self.add(platform='douyin',purpose='口播稿/Vlog');result=out['result'];back=result['readback']
        self.assertEqual(out['persistence_receipt']['committed_revision'],before+1);self.assertTrue(out['persistence_receipt']['readback_ok'])
        state=self.f.state;pref=find(state['preferences'],result['preference_id']);turn=find(state['raw_turns'],result['confirmation_turn_id'])
        self.assertEqual(result['preference'],pref)
        self.assertEqual((pref['kind'],pref['status'],pref['purpose'],pref['confirmation_ref'],pref['source_refs']),('explicit','active','口播稿/Vlog',turn['id'],[turn['id']]))
        self.assertEqual((turn['kind'],turn['raw_text'],turn['confirmation']),('review_confirmation',QUOTE,dict(action='preference',target_id=pref['id'])))
        self.assertEqual(read_json(self.f.path/result['raw_file']),turn)
        self.assertEqual((back['preference_saved'],back['confirmation_saved'],back['raw_file_matches'],back['active'],back['used_by_context'],back['confirmed_by']),(True,True,True,True,True,QUOTE))
        self.assertEqual(back['applies_to'],dict(platforms=['douyin'],purposes=['口播稿','Vlog']))
        for purpose in ('口播稿','Vlog','vlog','Vlog/图文'):self.assertEqual(self.rules('douyin',purpose),['口播稿不用拟人化标点'],purpose)
        self.assertEqual(self.rules('douyin','图文'),[]);self.assertEqual(self.rules('xhs','口播稿'),[])
        everywhere=self.add(rule='不写夸张承诺',quote='以后所有内容都不要写夸张承诺。')['result']
        self.assertEqual((everywhere['preference']['platform'],everywhere['preference']['purpose']),('*','*'))
        self.assertIn('不写夸张承诺',self.rules('xhs','图文'))

    @covers('PREF02','R022')
    def test_replacing_an_old_preference(self):
        """--replaces supersedes the named preference in the same step; a missing or already replaced ID is refused with a message that names it."""
        first=self.add(platform='*',purpose='口播稿',rule='口播稿用拟人化标点',quote='口播稿用拟人化标点。')['result']
        second=self.add(platform='*',purpose=['口播稿','Vlog'],replaces=first['preference_id'])['result']
        self.assertEqual(second['readback']['replaced_status'],'superseded')
        state=self.f.state
        self.assertEqual(st.effective_status(state,'preferences',find(state['preferences'],first['preference_id'])),'superseded')
        self.assertEqual(self.rules('douyin','口播稿'),['口播稿不用拟人化标点'])
        event=state['change_log'][-1]
        self.assertEqual((event['action'],event['entity_id'],event['related_id'],event['confirmation_ref']),('supersede',first['preference_id'],second['preference_id'],second['confirmation_turn_id']))
        self.assertIn('P-missing',self.rejected(lambda:self.add(replaces='P-missing')))
        self.assertIn(first['preference_id'],self.rejected(lambda:self.add(replaces=first['preference_id']),6))
        listed=pf.list_preferences(self.f.path)
        self.assertEqual(([x['id'] for x in listed['items']],listed['total']),([second['preference_id']],2))
        self.assertEqual(len(pf.list_preferences(self.f.path,True)['items']),2)

    @covers('PREF03','R022')
    def test_needs_own_words_and_respects_permission_flags(self):
        """No quote or no rule is refused and nothing is written; a preference saved without public use is stored but not handed to context, and the receipt says so."""
        before=self.f.state;raw=sorted(p.name for p in (self.f.path/'raw').glob('*'))
        self.rejected(lambda:pf.add_preference(self.f.path,self.f.rev,dict(rule='口播稿不用拟人化标点')),6)
        self.rejected(lambda:pf.add_preference(self.f.path,self.f.rev,dict(quote=QUOTE)))
        self.rejected(lambda:self.add(use_in_public_content='no'))
        self.rejected(lambda:self.add(purpose=' / '))
        self.assertEqual(self.f.state,before);self.assertEqual(sorted(p.name for p in (self.f.path/'raw').glob('*')),raw)
        private=self.add(use_in_public_content=False)['result']
        self.assertFalse(private['readback']['used_by_context']);self.assertIn('note',private['readback'])
        self.assertFalse(private['preference']['permissions']['use_in_public_content'])
        self.assertEqual(self.rules('douyin','口播稿'),[])

    @covers('PREF04','R022')
    def test_missing_raw_file_error_names_file_and_command(self):
        """Committing a snapshot whose confirming words were never written says which raw file is missing and which command writes it, instead of pointing at repair."""
        pid=uid('P');turn=iv.make_turn(QUOTE,permission(),kind='review_confirmation',confirmation_value=dict(action='preference',target_id=pid))
        perm=permission();perm['consent_event_id']=turn['id']
        state=self.f.state;state['raw_turns'].append(turn)
        state['preferences'].append(dict(id=pid,platform='*',purpose='*',rule='口播稿不用拟人化标点',kind='explicit',status='active',source_refs=[turn['id']],confirmation_ref=turn['id'],reference_id=None,replaces=None,created_at=now(),permissions=perm,extensions={}))
        message=self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),5)
        self.assertIn('raw/'+turn['id']+'.json',message);self.assertIn('interview append-turn',message);self.assertIn('preference add',message);self.assertNotIn('repair',message)
        snapshot=self.base_input(state)
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py'),'commit','--workspace',str(self.f.path),'--expected',str(self.f.rev),'--input',str(snapshot)],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,5);self.assertIn('raw/'+turn['id']+'.json',json.loads(proc.stderr)['error'])
        missing=self.rejected(lambda:read_json(Path(self.tmp.name)/'没有这个输入.json'),5)
        self.assertIn('没有这个输入.json',missing);self.assertNotIn('repair',missing)
    def base_input(self,state):
        path=Path(self.tmp.name)/'整份快照.json';write_json(path,state);return path

    @covers('PREF05','R022')
    def test_command_line(self):
        """preference add / preference list from the command line, with repeated --purpose and a replacement."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        run=lambda *args:subprocess.run(cli+list(args),capture_output=True,text=True,encoding='utf-8')
        first=run('preference','add','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),'--rule','口播稿用拟人化标点','--quote','口播稿用拟人化标点。','--purpose','口播稿')
        self.assertEqual(first.returncode,0,first.stderr);old=json.loads(first.stdout)['result']['preference_id']
        second=run('preference','add','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),'--rule','口播稿不用拟人化标点','--quote',QUOTE,'--platform','douyin','--purpose','口播稿','--purpose','Vlog','--replaces',old)
        self.assertEqual(second.returncode,0,second.stderr);out=json.loads(second.stdout)
        self.assertEqual(out['result']['preference']['purpose'],'口播稿/Vlog');self.assertEqual(out['result']['readback']['replaced_status'],'superseded')
        listed=run('preference','list','--workspace',str(self.f.path))
        self.assertEqual(listed.returncode,0,listed.stderr);self.assertEqual([x['rule'] for x in json.loads(listed.stdout)['items']],['口播稿不用拟人化标点'])
        context=run('context','--workspace',str(self.f.path),'--platform','douyin','--purpose','口播稿')
        self.assertEqual([x['rule'] for x in json.loads(context.stdout)['active_preferences']],['口播稿不用拟人化标点'])
        bad=run('preference','add','--workspace',str(self.f.path),'--expected-revision',str(self.f.rev),'--rule','只有规则没有原话')
        self.assertEqual(bad.returncode,6);self.assertFalse(json.loads(bad.stderr)['ok'])

    @covers('PREF06','R022')
    def test_scope_matching_reads_existing_combined_purposes(self):
        """A preference stored earlier with purpose “口播稿／Vlog、短视频” is read by context for any one of them; unrelated purposes and platforms still miss."""
        raw=self.f.turn('口播和Vlog都用短句。');pid=uid('P');perm=permission();perm['consent_event_id']=raw['id'];c=self.f.confirm('preference',pid)
        pf.append(self.f.path,self.f.rev,'preferences',dict(id=pid,platform='douyin、视频号',purpose='口播稿／Vlog、短视频',rule='用短句',kind='explicit',status='active',source_refs=[raw['id']],confirmation_ref=c['id'],reference_id=None,replaces=None,created_at=now(),permissions=perm,extensions={}))
        for platform,purpose in (('douyin','口播稿'),('视频号','Vlog'),('douyin','短视频')):self.assertEqual(self.rules(platform,purpose),['用短句'],(platform,purpose))
        for platform,purpose in (('douyin','口播'),('xhs','口播稿'),('douyin','trust')):self.assertEqual(self.rules(platform,purpose),[],(platform,purpose))
        self.assertTrue(st.scope_matches('*','任何'));self.assertFalse(st.scope_matches('口播稿','*'))
        self.assertEqual(st.scope_values(' 口播稿 / Vlog ｜口播稿'),['口播稿','Vlog'])

if __name__=='__main__':unittest.main(verbosity=2)

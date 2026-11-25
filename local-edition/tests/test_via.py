"""Confirmation source: every confirming quote records whether it was typed in the conversation (chat) or given by a confirm button on the workbench page (workbench)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,permission,st,sc,iv,pf,WorkbenchError
from common import uid,read_json,write_json,find

QUOTE='以后口播稿都不用拟人化标点。'
STATEMENT='我主要帮准备读研的本科生整理申请材料。'

class ConfirmationVia(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-via-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'确认来源 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def prefer(self,**data):
        data.setdefault('rule','口播稿不用拟人化标点');data.setdefault('quote',QUOTE)
        return pf.add_preference(self.f.path,self.f.rev,data)['result']

    @covers('VIA01')
    def test_confirming_commands_record_where_the_words_were_given(self):
        """preference add and consent update write via on the confirmation turn and its raw file: chat unless told otherwise, workbench when the page button gave the words; receipts and listings read it back."""
        typed=self.prefer();turn=find(self.f.state['raw_turns'],typed['confirmation_turn_id'])
        self.assertEqual((turn['via'],typed['readback']['confirmed_via']),('chat','chat'))
        self.assertEqual(read_json(self.f.path/typed['raw_file'])['via'],'chat')
        clicked=self.prefer(rule='标题不用感叹号',quote='标题不用感叹号',via='workbench');turn=find(self.f.state['raw_turns'],clicked['confirmation_turn_id'])
        self.assertEqual((turn['via'],turn['raw_text'],clicked['readback']['confirmed_via']),('workbench','标题不用感叹号','workbench'))
        self.assertEqual(turn['confirmation'],dict(action='preference',target_id=clicked['preference_id']))
        self.assertEqual(read_json(self.f.path/clicked['raw_file']),turn)
        self.assertEqual({x['id']:x['confirmed_via'] for x in pf.list_preferences(self.f.path)['items']},{typed['preference_id']:'chat',clicked['preference_id']:'workbench'})
        statement=self.f.turn(STATEMENT,public=False)
        widened=pf.update_consent(self.f.path,self.f.rev,dict(targets=[statement['id']],quote='可以公开',use_in_public_content=True,via='workbench'))['result']
        self.assertEqual(widened['confirmed_via'],'workbench')
        self.assertEqual(find(self.f.state['raw_turns'],widened['confirmation_turn_id'])['via'],'workbench')
        narrowed=pf.update_consent(self.f.path,self.f.rev,dict(targets=[statement['id']],quote='还是先别公开。',use_in_public_content=False))['result']
        self.assertEqual(narrowed['confirmed_via'],'chat')
        self.assertEqual([h['confirmed_via'] for h in pf.show_consent(self.f.path,[statement['id']])['items'][0]['history']],['workbench','chat'])

    @covers('VIA02')
    def test_schema_refuses_other_values_on_every_path(self):
        """A via outside chat/workbench is refused by the commands, by append-turn and by a direct commit, and nothing is written; via on a turn that is not a confirmation is refused too."""
        before=self.f.state;raw=sorted(p.name for p in (self.f.path/'raw').glob('*'))
        for bad in ('email','Workbench','button',1):
            self.rejected(lambda:self.prefer(via=bad))
            self.rejected(lambda:pf.update_consent(self.f.path,self.f.rev,dict(targets=['TURN-x'],quote='可以',use_in_public_content=True,via=bad)))
        confirming=iv.make_turn('确认',permission(),kind='review_confirmation',confirmation_value=dict(action='positioning',target_id='POS-x'))
        self.rejected(lambda:iv.append_turn(self.f.path,self.f.rev,confirming,'email'))
        self.rejected(lambda:iv.append_turn(self.f.path,self.f.rev,iv.make_turn(STATEMENT,permission()),'workbench'))
        self.rejected(lambda:iv.append_turn(self.f.path,self.f.rev,iv.make_turn(STATEMENT,permission(),via='workbench')))
        self.assertIn('workbench',self.rejected(lambda:iv.append_turn(self.f.path,self.f.rev,{**confirming,'via':'phone'})))
        self.assertEqual(self.f.state,before);self.assertEqual(sorted(p.name for p in (self.f.path/'raw').glob('*')),raw)
        for value,kind in (('phone','review_confirmation'),('workbench','user_volunteered')):
            state=self.f.state;turn=iv.make_turn('好',permission(),kind=kind,confirmation_value=dict(action='positioning',target_id='POS-x') if kind=='review_confirmation' else None)
            turn['via']=value;state['raw_turns'].append(turn);write_json(self.f.path/'raw'/(turn['id']+'.json'),turn)
            self.rejected(lambda:st.commit(self.f.path,state,self.f.rev));self.rejected(lambda:sc.validate(state))
        self.assertEqual(self.f.state,before)

    @covers('VIA03')
    def test_prepared_confirmations_and_older_records(self):
        """A confirmation appended for commands that cite a prepared turn (positioning confirm and the like) can be marked with append-turn --via; a confirmation recorded without via reads as chat."""
        position=self.f.position()
        confirming=iv.make_turn('就用这个定位',permission(),kind='review_confirmation',confirmation_value=dict(action='positioning',target_id=position['id']))
        receipt=iv.append_turn(self.f.path,self.f.rev,confirming,'workbench')['result']
        self.assertEqual(receipt['confirmed_via'],'workbench')
        stored=find(self.f.state['raw_turns'],confirming['id'])
        self.assertEqual(stored['via'],'workbench');self.assertEqual(read_json(self.f.path/'raw'/(confirming['id']+'.json')),stored)
        pf.confirm_positioning(self.f.path,self.f.rev,position['id'],confirming['id'])
        self.assertEqual(self.f.state['active_positioning_id'],position['id'])
        older=self.f.confirm('preference',uid('P'))
        self.assertNotIn('via',find(self.f.state['raw_turns'],older['id']));self.assertEqual(sc.confirmed_via(older),'chat')
        self.assertNotIn('via',self.f.turn(STATEMENT))

    @covers('VIA04')
    def test_command_line(self):
        """--via on preference add, consent update and interview append-turn; the default is chat and an unknown value is refused before anything is written."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,(json.loads(proc.stdout) if proc.returncode==0 else proc.stderr)
        statement=self.f.turn(STATEMENT,public=False)
        code,out=run('preference','add','--expected-revision',str(self.f.rev),'--rule','口播稿不用拟人化标点','--quote','口播稿不用拟人化标点','--via','workbench')
        self.assertEqual(code,0,out);self.assertEqual(out['result']['readback']['confirmed_via'],'workbench')
        code,out=run('preference','add','--expected-revision',str(self.f.rev),'--rule','不写夸张承诺','--quote','以后都不写夸张承诺。')
        self.assertEqual(code,0,out);self.assertEqual(out['result']['readback']['confirmed_via'],'chat')
        code,out=run('consent','update','--expected-revision',str(self.f.rev),'--target',statement['id'],'--quote','可以公开','--public','yes','--via','workbench')
        self.assertEqual(code,0,out);self.assertEqual(out['result']['confirmed_via'],'workbench')
        code,out=run('consent','show','--target',statement['id'])
        self.assertEqual((code,out['items'][0]['history'][0]['confirmed_via']),(0,'workbench'))
        confirming=iv.make_turn('确认这份报告',permission(),kind='review_confirmation',confirmation_value=dict(action='interview_report',target_id='REP-x'))
        path=Path(self.tmp.name)/'确认原话.json';write_json(path,confirming)
        code,out=run('interview','append-turn','--expected-revision',str(self.f.rev),'--input',str(path),'--via','workbench')
        self.assertEqual(code,0,out);self.assertEqual(out['result']['confirmed_via'],'workbench')
        self.assertEqual(find(self.f.state['raw_turns'],confirming['id'])['via'],'workbench')
        revision=self.f.rev
        code,_=run('preference','add','--expected-revision',str(revision),'--rule','用短句','--quote','用短句','--via','email')
        self.assertEqual(code,2);self.assertEqual(self.f.rev,revision)

if __name__=='__main__':unittest.main(verbosity=2)

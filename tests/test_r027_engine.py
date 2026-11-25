"""R-027 batch 1, the engine side: candidates from two method sets in equal shares (each candidate labelled, checked when declared), candidate groups that let the person pick several at once (uplift), and the experience check that only reminds in the four modules allowed to design stories while proof stays blocked everywhere."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,st,sc,pf,rt,wf,qa,WorkbenchError
from common import uid,now,read_json,write_json,find
import flow_service as fl
import candidates_service as cs

def openings(per_set=3,labels=None,**changes):
    """Placeholder openings for a hooks station: per_set from the Tianji formulas and per_set from the sixteen methods, each labelled with its set."""
    labels=labels or ['tianji']*per_set+['sixteen']*per_set
    items=[dict(name=('反常' if lab=='sixteen' else '提问式'),fields=dict(text=f'合成开头{k}：占位',scene='合成画面'),**({'method_set':lab} if lab else {})) for k,lab in enumerate(labels,1)]
    return {**dict(kind='openings',title='两套各出一半的开头',columns=[dict(key='text',label='文案'),dict(key='scene',label='画面')],sections=[dict(n=1,name='开头候选',items=items)],
                   expect=dict(total=len(labels),split_evenly=['tianji','sixteen'])),**changes}

def uplift_group(**changes):
    sections=[dict(n=1,name='位置1',lead=[dict(label='在这句之后',text='合成原句一')],items=[dict(id='OPT-r1',name='理性金句',fields=dict(text='合成理性金句')),dict(id='OPT-t1',name='理论拔高',fields=dict(text='合成理论拔高'))]),
              dict(n=2,name='位置2',lead=[dict(label='在这句之后',text='合成原句二')],items=[dict(id='OPT-e2',name='感性金句',fields=dict(text='合成感性金句'))])]
    return {**dict(kind='uplift',title='按原文位置的补充，可以选几项',columns=[dict(key='text',label='补充')],sections=sections,extras=[dict(id='none-of',label='保持原文')],multiple=True),**changes}

class R027Engine(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-r027e-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'引擎 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def flow(self,module='opening',title='合成：给涨价那篇设计开头'):
        return fl.start(self.f.path,self.f.rev,dict(module=module,title=title))['result']['flow_id']
    def save(self,fid,data):return cs.save(self.f.path,self.f.rev,fid,None,data)['result']
    def shown(self,gid):return cs.show(self.f.path,gid)['group']

    @covers('R27E01','R027')
    def test_two_method_sets_in_equal_shares_are_checked_when_declared(self):
        """A group that declares split_evenly must label every candidate with a registered method set and give each set the same number; the labels read back on the items and the group names the sets; a missing label, an unequal split, an undeclared or unregistered set is refused with nothing written; without the declaration only the labels are checked, and the full 48 of the sixteen methods still go through with sections 16 x 3."""
        fid=self.flow();saved=self.save(fid,openings(3))
        group=self.shown(saved['group_id'])
        self.assertEqual([i['method_set'] for i in group['sections'][0]['items']],['tianji']*3+['sixteen']*3)
        self.assertEqual(group['method_sets'],[dict(id='tianji',name='天机开头公式'),dict(id='sixteen',name='开头十六法')]);self.assertEqual(group['expect']['split_evenly'],['tianji','sixteen'])
        before=self.f.state
        self.assertIn('没写 method_set',self.rejected(lambda:self.save(fid,openings(labels=['tianji','tianji','sixteen',None]))))
        self.assertIn('数量要相等',self.rejected(lambda:self.save(fid,openings(labels=['tianji','tianji','tianji','sixteen']))))
        self.assertIn('2到4个',self.rejected(lambda:self.save(fid,openings(2,expect=dict(split_evenly=['tianji'])))))
        self.assertIn('不是登记过的方法套',self.rejected(lambda:self.save(fid,openings(2,expect=dict(split_evenly=['tianji','nineteen'])))))
        self.assertIn('没登记的方法套',self.rejected(lambda:self.save(fid,openings(labels=['tianji','made_up'],expect=None))))
        self.rejected(lambda:self.save(fid,openings(2,expect=dict(split_evenly='tianji'))))
        self.assertEqual(self.f.state,before)
        loose=self.save(fid,openings(labels=['tianji','tianji','sixteen'],expect=None));self.assertEqual(loose['items'],3)
        full=[dict(n=n,name=f'{n}．合成法',items=[dict(fields=dict(text=f'合成开头{n}-{k}',scene='合成画面'),method_set='sixteen') for k in (1,2,3)]) for n in range(1,17)]
        self.assertEqual(self.save(fid,dict(kind='openings',title='十六法各 3 案，共 48 个开头',columns=[dict(key='text',label='文案'),dict(key='scene',label='画面')],sections=full,expect=dict(sections=16,items_per_section=3,total=48)))['items'],48)
        gid=saved['group_id'];state=self.f.state;find(state['candidate_groups'],gid)['sections'][0]['items'][0]['method_set']='sixteen'
        self.assertIn('数量要相等',self.rejected(lambda:st.commit(self.f.path,state,self.f.rev)))

    @covers('R27E02','R027')
    def test_hook_options_can_declare_the_split_too(self):
        """workflow options for hooks accepts {"rows":[...],"split_evenly":[...]}: every row names its set in extensions.method_set and the sets are equal, otherwise nothing is saved; a plain list of options works as before."""
        t,topic,_,_=self.f.chain();tid=t['id']
        def row(text,label):return self.f.option(text,'HOOK',mechanism='反常' if label=='sixteen' else '提问')|dict(extensions={'method_set':label} if label else {})
        rows=[row('合成开头甲','tianji'),row('合成开头乙','tianji'),row('合成开头丙','sixteen'),row('合成开头丁','sixteen')]
        before=self.f.state
        bad=copy.deepcopy(rows);bad[3]['extensions']['method_set']='tianji'
        self.assertIn('数量要相等',self.rejected(lambda:wf.options(self.f.path,self.f.rev,tid,'hooks',dict(rows=bad,split_evenly=['tianji','sixteen']))))
        missing=copy.deepcopy(rows);missing[0]['extensions']={}
        self.assertIn('没写 method_set',self.rejected(lambda:wf.options(self.f.path,self.f.rev,tid,'hooks',dict(rows=missing,split_evenly=['tianji','sixteen']))))
        self.rejected(lambda:wf.options(self.f.path,self.f.rev,tid,'hooks',dict(rows=rows,split_evenly=['tianji','sixteen'],extra=1)))
        self.assertEqual(self.f.state,before)
        out=wf.options(self.f.path,self.f.rev,tid,'hooks',dict(rows=rows,split_evenly=['tianji','sixteen']))['result']
        self.assertEqual(len(out['option_ids']),4)
        saved=find(self.f.state['tasks'],tid)['hooks'];self.assertEqual([h['extensions']['method_set'] for h in saved[-4:]],['tianji','tianji','sixteen','sixteen'])
        self.assertEqual(len(wf.options(self.f.path,self.f.rev,tid,'hooks',[row('合成开头戊',None)])['result']['option_ids']),1)

    @covers('R27E03','R027')
    def test_a_group_can_let_the_person_pick_several(self):
        """A group saved with multiple lets the person pick several candidates in one confirmation; the readback lists them, the label names them all, context offers them for merging; merge takes all of them by default or a part of them, never one they did not pick; over max_select, extras mixed in, or two picks in an ordinary group are refused; ordinary groups read back as before."""
        fid=self.flow('uplift','合成：给关店那篇补金句');gid=self.save(fid,uplift_group(max_select=2))['group_id']
        group=self.shown(gid);self.assertEqual((group['multiple'],group['max_select'],group['selected_items']),(True,2,[]))
        self.assertIn('最多选2个',self.rejected(lambda:cs.select(self.f.path,self.f.rev,gid,['OPT-r1','OPT-t1','OPT-e2'],quote='三条都要')))
        self.assertIn('只能单独选',self.rejected(lambda:cs.select(self.f.path,self.f.rev,gid,['OPT-r1','none-of'],quote='第1和保持原文')))
        self.rejected(lambda:cs.select(self.f.path,self.f.rev,gid,['OPT-r1','OPT-r1'],quote='第1第1'))
        self.rejected(lambda:cs.select(self.f.path,self.f.rev,gid,['OPT-r1','OPT-e2']),6)
        picked=cs.select(self.f.path,self.f.rev,gid,['OPT-r1','OPT-e2'],quote='第1只要理性金句，第2要，口语一点')['result']
        self.assertEqual((picked['selected'],picked['selected_items'],picked['label'],picked['readback']['saved']),('OPT-r1',['OPT-r1','OPT-e2'],'理性金句、感性金句',True))
        group=self.shown(gid);self.assertEqual((group['status'],group['selected_items'],group['selection']['confirmed_by']),('selected',['OPT-r1','OPT-e2'],'第1只要理性金句，第2要，口语一点'))
        entry=find(self.f.state['candidate_groups'],gid)['history'][-1];self.assertEqual((entry['item_id'],entry['item_ids']),('OPT-r1',['OPT-r1','OPT-e2']))
        merge=rt.context(self.f.path,'douyin','trust')['flows']['items'][0]['to_merge'][0];self.assertEqual(merge['selected_items'],['OPT-r1','OPT-e2'])
        self.assertIn('本人选定的是',self.rejected(lambda:cs.merge(self.f.path,self.f.rev,gid,['OPT-t1']),6))
        part=cs.merge(self.f.path,self.f.rev,gid,['OPT-e2'])['result'];self.assertEqual((part['merged_item'],part['merged_items']),('OPT-e2',['OPT-e2']))
        self.assertEqual(self.shown(gid)['merged_items'],['OPT-e2'])
        whole=self.save(fid,uplift_group(sections=[dict(n=1,name='位置1',items=[dict(id='OPT-a',fields=dict(text='甲')),dict(id='OPT-b',fields=dict(text='乙'))])],extras=[]))['group_id']
        cs.select(self.f.path,self.f.rev,whole,['OPT-a','OPT-b'],via='workbench')
        self.assertIn('「位置1」第1个、「位置1」第2个',self.f.state['raw_turns'][-1]['raw_text'])
        self.assertEqual(cs.merge(self.f.path,self.f.rev,whole)['result']['merged_items'],['OPT-a','OPT-b'])
        plain=self.save(fid,dict(kind='choice',title='几选一',columns=[dict(key='text',label='方案')],sections=[dict(n=1,name='方案',items=[dict(id='OPT-x',fields=dict(text='甲')),dict(id='OPT-y',fields=dict(text='乙'))])]))['group_id']
        self.assertIn('只能选一个',self.rejected(lambda:cs.select(self.f.path,self.f.rev,plain,['OPT-x','OPT-y'],quote='都要')))
        one=cs.select(self.f.path,self.f.rev,plain,'OPT-x',quote='就甲')['result'];self.assertNotIn('selected_items',one)
        self.assertEqual((self.shown(plain)['multiple'],self.shown(plain)['selected_items'],self.shown(plain)['max_select']),(False,['OPT-x'],None))
        self.assertNotIn('item_ids',find(self.f.state['candidate_groups'],plain)['history'][-1])
        self.rejected(lambda:self.save(fid,uplift_group(multiple=False,max_select=2)));self.rejected(lambda:self.save(fid,uplift_group(max_select=9)));self.rejected(lambda:self.save(fid,uplift_group(multiple='yes')))

    @covers('R27E04','R027')
    def test_commits_cannot_forge_multiple_choices(self):
        """No commit path can give an ordinary group several picks, record a multiple group's pick without item_ids, exceed max_select, or merge a candidate the person did not pick."""
        fid=self.flow('uplift','合成：伪造检查');multi=self.save(fid,uplift_group(max_select=2))['group_id']
        plain=self.save(fid,dict(kind='choice',title='几选一',columns=[dict(key='text',label='方案')],sections=[dict(n=1,name='方案',items=[dict(id='OPT-x',fields=dict(text='甲')),dict(id='OPT-y',fields=dict(text='乙'))])]))['group_id']
        def commit(gid,change,code=None):
            state=self.f.state;change(find(state['candidate_groups'],gid),state);return self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),code)
        mine=self.f.confirm('select_candidate',plain);entry=lambda ref,**kw:dict(action='select',item_id='OPT-x',delegated=False,declined=False,confirmation_ref=ref,created_at=now())|kw
        commit(plain,lambda g,s:g['history'].append(entry(mine['id'],item_ids=['OPT-x','OPT-y'])))
        commit(plain,lambda g,s:g.update(max_select=2))
        theirs=self.f.confirm('select_candidate',multi)
        commit(multi,lambda g,s:g['history'].append(entry(theirs['id'],item_id='OPT-r1')))
        commit(multi,lambda g,s:g['history'].append(entry(theirs['id'],item_id='OPT-r1',item_ids=['OPT-r1','OPT-t1','OPT-e2'])))
        commit(multi,lambda g,s:g['history'].append(entry(theirs['id'],item_id='OPT-t1',item_ids=['OPT-r1','OPT-t1'])))
        state=self.f.state;find(state['candidate_groups'],multi)['history'].append(entry(theirs['id'],item_id='OPT-r1',item_ids=['OPT-r1','OPT-e2']));st.commit(self.f.path,state,self.f.rev)
        self.assertEqual(self.shown(multi)['selected_items'],['OPT-r1','OPT-e2'])
        commit(multi,lambda g,s:g.update(merged=dict(item_id='OPT-t1',item_ids=['OPT-t1'],version_id=None,merged_at=now())),6)
        commit(multi,lambda g,s:g.update(merged=dict(item_id='OPT-r1',version_id=None,merged_at=now())))

    @covers('R27E05','R027')
    def test_designed_experience_reminds_in_the_four_modules_and_proof_still_blocks(self):
        """The same unsupported personal experience is blocked in a writing task but only listed as a reminder in a props or situation task (stored on the version's receipt, not a blocker); an unsupported result or number blocks in both; the four new task types need no brief; a version can never be the source of a fact."""
        story='我小时候在外婆家的灶台边学会了等一锅汤'
        data='我的手冲课让学员两周涨粉5000'
        def claim(span,kind='personal_fact'):return dict(id=uid('C'),version_id='pending',text_span=span,claim_type=kind,evidence_refs=[],support_status='unsupported',review_note='为表达设计，档案里没有')
        t,_,hook,_=self.f.chain()
        written=self.f.version(t,hook,text=hook['text']+story+'。',claims=[claim(story)])
        self.assertIn('事实声明缺少类型与授权匹配的已读证据',written['validation']['blockers']);self.assertEqual(written['validation']['experience_check'],'block');self.assertNotIn('experience_reminders',written['validation'])
        for task_type in ('prop_design','situation_design','content_uplift','vlog_design'):
            task=wf.start(self.f.path,self.f.rev,dict(task_type=task_type,mode=None,platform='douyin',purpose='trust'))['result']
            text='这口锅我留了很多年。'+story+'。'
            out=wf.add_version(self.f.path,self.f.rev,task['id'],dict(text=text,claims=[claim(story)]))['result']
            v=out['validation'];self.assertEqual((v['blockers'],v['experience_check']),([],'remind'),task_type)
            self.assertEqual([r['text_span'] for r in v['experience_reminders']],[story]);self.assertIn('不写回档案',v['reminder_note'])
            stored=find(find(self.f.state['tasks'],task['id'])['versions'],out['version_id'])['validation_receipt']
            self.assertEqual((stored['status'],stored['reminders'][0]['text_span']),('needs_semantic_review',story))
            proof=wf.add_version(self.f.path,self.f.rev,task['id'],dict(text=data+'。',claims=[claim(data)]))['result']['validation']
            self.assertIn('这句当真实证明用（效果、客户反馈、数据或资历），设计稿里也要有依据',proof['blockers']);self.assertEqual(proof['experience_reminders'],[])
            bare=wf.add_version(self.f.path,self.f.rev,task['id'],dict(text=data+'。'))['result']['validation']
            self.assertIn('疑似本人资历或数量未经声明核对',bare['blockers'])
            self.assertTrue(any('列不出' in w for w in bare['warnings']))
        written_data=self.f.version(t,hook,text=hook['text']+data+'。',claims=[claim(data)])
        self.assertIn('事实声明缺少类型与授权匹配的已读证据',written_data['validation']['blockers'])
        task=self.f.state['tasks'][-1];vid=task['versions'][0]['id']
        fact=dict(id=uid('F'),kind='experience',section='经历与能力',text=story,status='confirmed',source_refs=[vid],valid_from=None,valid_to=None,permissions=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None),previous_id=None,extensions={})
        self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact));self.assertFalse(self.f.state['facts'])
        writing=wf.start(self.f.path,self.f.rev,dict(task_type='writing',mode=None,platform='douyin',purpose='trust'))['result']['id']
        self.assertIn('创作任务需保存简报',self.rejected(lambda:wf.add_version(self.f.path,self.f.rev,writing,dict(text='合成正文'))))

    @covers('R27E06','R027','R010')
    def test_new_fields_are_optional_and_emitted(self):
        """The new fields (multiple, max_select, item_ids, method_set, split_evenly, receipt reminders) are optional: a 0.3 state without them validates unchanged, and the emitted record schema carries them, so old workspaces need no migration."""
        fid=self.flow();self.save(fid,dict(kind='choice',title='旧式一组',columns=[dict(key='text',label='方案')],sections=[dict(n=1,name='方案',items=[dict(fields=dict(text='甲'))])]))
        state=self.f.state;sc.validate(copy.deepcopy(state));self.assertEqual(state['schema_version'],'0.3')
        group=state['candidate_groups'][0];self.assertFalse({'multiple','max_select'}&set(group));self.assertNotIn('method_set',group['sections'][0]['items'][0])
        emitted=json.dumps(read_json(SKILL/'schemas/record.schema.json'),ensure_ascii=False)
        for key in ('"multiple"','"max_select"','"item_ids"','"method_set"','"split_evenly"','"reminders"'):self.assertIn(key,emitted)
        group_schema=read_json(SKILL/'schemas/record.schema.json')['properties']['candidate_groups']['items']
        self.assertNotIn('multiple',group_schema['required']);self.assertNotIn('max_select',group_schema['required'])

    @covers('R27E07','R027')
    def test_command_line_takes_several_items(self):
        """From the command line --item can be repeated on candidates select and merge for a group that allows several picks; candidates show reads them back."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        fid=self.flow('uplift','合成：命令行多选');path=Path(self.tmp.name)/'补充.json';write_json(path,uplift_group())
        code,out=run('candidates','save','--flow',fid,'--input',str(path),'--expected-revision',str(self.f.rev));self.assertEqual(code,0,out)
        gid=out['result']['group_id'];self.assertTrue(out['result']['group']['multiple'])
        code,out=run('candidates','select','--group',gid,'--item','OPT-r1','--item','OPT-e2','--quote','第1和第2都用','--expected-revision',str(self.f.rev));self.assertEqual(code,0,out)
        self.assertEqual(out['result']['selected_items'],['OPT-r1','OPT-e2'])
        code,out=run('candidates','show','--id',gid);self.assertEqual(out['group']['selected_items'],['OPT-r1','OPT-e2'])
        code,out=run('candidates','merge','--group',gid,'--item','OPT-r1','--item','OPT-e2','--expected-revision',str(self.f.rev));self.assertEqual((code,out['result']['merged_items']),(0,['OPT-r1','OPT-e2']))

if __name__=='__main__':unittest.main(verbosity=2)

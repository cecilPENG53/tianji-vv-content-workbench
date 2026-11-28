"""Candidate groups on a creation flow: the host saves options for a station, the person chooses once (on the workbench page or in the conversation) and that is recorded as their confirmation, the host merges what was chosen. Also the inbox targets, the context section and the purge rules that go with flows and candidates."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,st,sc,iv,pf,rt,wf,privacy,migration,permission,WorkbenchError
from common import uid,now,read_json,write_json,find,digest
import flow_service as fl
import candidates_service as cs
import inbox_service as ib

ITEMS=dict(type='items',items=[dict(label='原题',text='合成原题：第一次涨价怎么跟老客人说')])
ONCE='一口气给我一条 IP 人设视频的完整终稿'
KEYS=['id','flow_id','station','kind','title','columns','sections','extras','allow_delegate','selected','delegated','status']

def openings(methods=16,per=3,**changes):
    """Placeholder openings in the agreed shape: sections are the methods, three items each."""
    sections=[dict(n=i,name=f'合成法{i}',items=[dict(fields=dict(text=f'合成开头{i}-{k}：占位文案',scene=f'合成画面{i}-{k}')) for k in range(1,per+1)]) for i in range(1,methods+1)]
    return {**dict(kind='openings',title='十六法各 3 案，共 48 个开头',columns=[dict(key='text',label='文案'),dict(key='scene',label='画面')],sections=sections,allow_delegate=True,expect=dict(sections=16,items_per_section=3,total=48)),**changes}

def choice_group(**changes):
    return {**dict(kind='choice',title='热点要不要用',columns=[dict(key='text',label='方案'),dict(key='why',label='为什么')],
                   sections=[dict(n=1,name='时效方案',items=[dict(id='OPT-a',name='方案甲',fields=dict(text='合成方案甲',why='离主攻层最近')),dict(id='OPT-b',name='方案乙',fields=dict(text='合成方案乙',why='更好拍'))])],
                   extras=[dict(id='keep',label='保留原题',note='不结合热点')]),**changes}

class Candidates(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-cand-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'候选 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def flow(self,module='ip',title='第一次涨价怎么跟老客人说',station=1,**data):
        fid=fl.start(self.f.path,self.f.rev,dict(module=module,title=title,**data))['result']['flow_id']
        if station>1:fl.advance(self.f.path,self.f.rev,fid,station)
        return fid
    def save(self,fid,data=None,station=None,**kw):return cs.save(self.f.path,self.f.rev,fid,station,data if data is not None else openings(),**kw)['result']
    def select(self,gid,item=None,**kw):return cs.select(self.f.path,self.f.rev,gid,item,**kw)['result']
    def shown(self,gid):return cs.show(self.f.path,gid)['group']
    def stored(self,gid):return find(self.f.state['candidate_groups'],gid)
    def flow_row(self,fid):return find(self.f.state['flows'],fid)
    def first(self,gid,section=0,k=0):return self.stored(gid)['sections'][section]['items'][k]['id']
    def files(self):return sorted(p.relative_to(self.f.path).as_posix() for p in self.f.path.rglob('*') if p.is_file())

    @covers('CAND01','R027','R028')
    def test_save_and_show_have_the_agreed_shape(self):
        """candidates save stores a group of 48 placeholder openings on the flow's current station, gives every option an ID, marks the step flow as waiting, and the group appears on that station in flow show; candidates show returns the agreed fields with nothing selected yet and marks the group as a host draft."""
        fid=self.flow(station=7);before=self.f.rev
        saved=self.save(fid);gid=saved['group_id']
        self.assertRegex(gid,r'^CAND-[0-9a-f]{16}$');self.assertEqual(self.f.rev,before+1)
        self.assertEqual((saved['station'],saved['sections'],saved['items'],saved['flow_waiting'],saved['drafted_by']),(7,16,48,True,'host'))
        self.assertIn('不要替本人选',saved['next_action'])
        self.assertEqual(([o['n'] for o in saved['options']],{len(o['ids']) for o in saved['options']},saved['extra_ids'],'sections' in saved['group'],saved['group']['status']),(list(range(1,17)),{3},[],False,'open'))
        self.assertEqual(saved['options'][7],dict(n=8,name='合成法8',ids=[i['id'] for i in self.stored(gid)['sections'][7]['items']]))
        group=self.shown(gid)
        self.assertEqual(list(group)[:len(KEYS)],KEYS)
        self.assertEqual((group['flow_id'],group['station'],group['kind'],group['title'],group['allow_delegate'],group['selected'],group['delegated'],group['status'],group['count']),(fid,7,'openings','十六法各 3 案，共 48 个开头',True,None,False,'open',48))
        self.assertEqual(group['columns'],[dict(key='text',label='文案'),dict(key='scene',label='画面')])
        self.assertEqual(([s['n'] for s in group['sections']],{len(s['items']) for s in group['sections']}),(list(range(1,17)),{3}))
        section=group['sections'][7];item=section['items'][1]
        self.assertEqual(list(section),['n','name','category','lead','items']);self.assertEqual(list(item)[:3],['id','fields','kept'])
        self.assertEqual((section['name'],section['category'],item['fields'],item['kept'],item['rows']),('合成法8',None,dict(text='合成开头8-2：占位文案',scene='合成画面8-2'),False,[]))
        ids=[i['id'] for s in group['sections'] for i in s['items']];self.assertEqual(len(set(ids)),48);self.assertTrue(all(i.startswith('OPT-') for i in ids))
        self.assertEqual((group['drafted_by'],group['extras'],group['selection'],group['expect']),('host',[],None,dict(sections=16,items_per_section=3,total=48)));self.assertIn('不是本人原话',group['note'])
        flow=fl.show(self.f.path,fid)['flow']
        self.assertEqual((flow['waiting'],flow['stations'][6]['waiting'],flow['stations'][6]['blocks']),(True,True,[dict(type='group',group_id=gid)]))
        fl.save_station(self.f.path,self.f.rev,fid,7,[dict(type='group',group_id=gid),ITEMS])
        self.assertEqual(fl.show(self.f.path,fid)['flow']['stations'][6]['blocks'],[dict(type='group',group_id=gid),ITEMS])
        other=self.flow('vlog','周一闭店日的 Vlog',2)
        sets=self.save(other,dict(kind='vlog_sets',title='三套方案，选一整套',row_columns=['场景','具体内容与行动','内心 OS'],sections=[dict(name='三套方案',items=[
            dict(name=f'合成第{k}套',lead=[dict(label='人物暗线',text='合成暗线'),dict(label='整体感觉',text='合成感觉')],rows=[[f'场景{n}','合成行动','—'] for n in range(1,16)]) for k in (1,2,3)])]))
        vlog=self.shown(sets['group_id']);one=vlog['sections'][0]['items'][0]
        self.assertEqual((vlog['row_columns'],vlog['allow_delegate'],one['name'],len(one['rows']),one['lead'][0],vlog['columns']),(['场景','具体内容与行动','内心 OS'],False,'合成第1套',15,dict(label='人物暗线',text='合成暗线'),[]))
        self.assertRaises(WorkbenchError,fl.save_station,self.f.path,self.f.rev,other,2,[dict(type='group',group_id=gid)])
        self.assertIn('CAND-missing',self.rejected(lambda:cs.show(self.f.path,'CAND-missing')))

    @covers('CAND02','R027')
    def test_structure_rules_are_generic_and_declared_expectations_are_enforced(self):
        """The engine checks structure only (unique option IDs, fields named by the columns, sizes); it knows no method's numbers, but a declared expectation such as 16 sections of 3 is enforced; selection, status and keep marks cannot be written by the host; nothing is written on refusal."""
        fid=self.flow(station=5);before=self.f.state;files=self.files()
        def bad(data,needle=None,code=None,**kw):
            message=self.rejected(lambda:self.save(fid,data,**kw),code)
            if needle:self.assertIn(needle,message)
        bad(openings(15),'声明16组');bad(openings(16,2),'声明每组3个')
        short=openings();short['sections'][4]['items'].pop();bad(short,'第5组')
        bad(openings(expect=dict(total=47)),'声明共47个');bad(openings(expect=dict(sections=0)));bad(openings(expect=dict(methods=16)))
        twin=choice_group();twin['sections'][0]['items'][1]['id']='OPT-a';bad(twin,'互不相同')
        clash=choice_group();clash['extras'][0]['id']='OPT-a';bad(clash,'互不相同')
        stray=choice_group();stray['sections'][0]['items'][0]['fields']['score']='9分';bad(stray,'columns')
        typed=choice_group();typed['sections'][0]['items'][0]['fields']['text']=5;bad(typed)
        empty=choice_group();empty['sections'][0]['items'][0]=dict(fields={});bad(empty,'空的')
        bad(choice_group(sections=[]));bad(choice_group(sections=[dict(n=1,name='空组',items=[])]));bad(choice_group(columns=[dict(key='text',label='甲'),dict(key='text',label='乙')]))
        rows=choice_group();rows['sections'][0]['items'][0]['rows']=[['一','二']];bad(rows,'row_columns')
        rows=choice_group(row_columns=['场景','行动','OS']);rows['sections'][0]['items'][0]['rows']=[['一','二']];bad(rows,'列数')
        order=choice_group();order['sections']=order['sections']+[dict(n=1,name='重号',items=[dict(fields=dict(text='x'))])];bad(order)
        bad(openings(41,1,expect=None));bad(openings(1,31,expect=None));bad(choice_group(title=''));bad(choice_group(title='长'*121));bad(choice_group(kind='Openings 48'));bad(choice_group(kind=None))
        bad(choice_group(extras=[dict(id=f'x{i}',label='多') for i in range(7)]));bad(choice_group(allow_delegate='yes'));bad('不是对象')
        for owned in (dict(selected='OPT-a'),dict(status='merged'),dict(delegated=True),dict(kept=['OPT-a']),dict(history=[]),dict(drafted_by='user')):bad({**choice_group(),**owned},'不由宿主')
        bad({**choice_group(),'score':1},'未知字段')
        bad(choice_group(),'flow advance',station=6);bad(choice_group(),station=9);bad(choice_group(),station=0)
        self.assertIn('FLOW-missing',self.rejected(lambda:self.save('FLOW-missing',choice_group())))
        secret=choice_group();secret['sections'][0]['items'][0]['fields']['text']='password=FAKE_TEST_SECRET_0123456789';bad(secret,code=4)
        self.assertEqual((self.f.state,self.files()),(before,files))
        loose=self.save(fid,openings(2,5,expect=None,title='两类各 5 个'));self.assertEqual((loose['sections'],loose['items']),(2,10))
        uneven=openings(3,2,expect=None);uneven['sections'][0]['items'].pop();self.assertEqual(self.save(fid,uneven)['items'],5)
        self.assertEqual(self.save(fid,openings(19,1,kind='topics',expect=dict(sections=19,items_per_section=1)))['items'],19)
        ended=self.flow('opening','已经结束的一条');fl.end(self.f.path,self.f.rev,ended,True)
        self.assertIn('已经结束',self.rejected(lambda:self.save(ended,choice_group())))

    @covers('CAND03','R025','R028')
    def test_selection_is_the_persons_confirmation_and_happens_once(self):
        """candidates select records the person's choice as a confirmation turn: a click on the workbench page (via workbench, the click itself is the words) or their words in the conversation; without either it is refused; the group reads back as selected, the flow stops waiting, and a second choice is refused."""
        fid=self.flow(station=7);gid=self.save(fid)['group_id'];item=self.first(gid,7,1);before=self.f.state;files=self.files()
        self.assertIn('原话',self.rejected(lambda:self.select(gid,item),6));self.rejected(lambda:self.select(gid,item,quote='  '),6)
        self.rejected(lambda:self.select(gid,'OPT-missing',via='workbench'));self.rejected(lambda:self.select(gid,item,via='email'))
        for wrong in (dict(),dict(item=item,delegate=True),dict(delegate=True,none=True)):self.rejected(lambda:cs.select(self.f.path,self.f.rev,gid,via='workbench',**wrong))
        self.assertEqual((self.f.state,self.files()),(before,files))
        picked=self.select(gid,item,via='workbench');turn=find(self.f.state['raw_turns'],picked['confirmation_turn_id'])
        self.assertEqual(self.f.rev,before['revision']+1)
        self.assertEqual((turn['kind'],turn['confirmation'],turn['via']),('review_confirmation',dict(action='select_candidate',target_id=gid),'workbench'))
        self.assertIn('「合成法8」第2个',turn['raw_text']);self.assertIn(gid,turn['raw_text']);self.assertEqual(read_json(self.f.path/picked['raw_file']),turn)
        self.assertEqual((picked['selected'],picked['delegated'],picked['label'],picked['confirmed_via'],picked['flow_waiting'],picked['by_rhythm']),(item,False,'「合成法8」第2个','workbench',False,False))
        self.assertEqual((picked['readback']['saved'],picked['readback']['status'],picked['readback']['raw_file_matches']),(True,'selected',True));self.assertIn('candidates merge',picked['next_action'])
        group=self.shown(gid)
        self.assertEqual((group['selected'],group['delegated'],group['status'],group['selection']['confirmed_via'],group['selection']['label']),(item,False,'selected','workbench','「合成法8」第2个'))
        self.assertEqual((self.flow_row(fid)['waiting'],fl.show(self.f.path,fid)['flow']['stations'][6]['waiting']),(False,False))
        event=[e for e in self.f.state['change_log'] if e['entity_id']==gid][-1]
        self.assertEqual((event['entity_type'],event['action'],event['related_id'],event['confirmation_ref']),('candidate_group','select',item,turn['id']))
        again=self.rejected(lambda:self.select(gid,self.first(gid),via='workbench'),6);self.assertIn('只能做一次',again);self.assertIn('candidates reopen',again)
        self.rejected(lambda:self.select(gid,item,via='workbench'),6);self.rejected(lambda:self.select(gid,delegate=True,via='workbench'),6)
        self.assertEqual(len(self.stored(gid)['history']),1)
        spoken=self.save(fid,choice_group())['group_id'];self.assertTrue(self.flow_row(fid)['waiting'])
        said=self.select(spoken,'keep',quote='保留原题吧，不蹭热点。')
        self.assertEqual((said['confirmed_via'],said['readback']['confirmed_by'],said['label'],self.shown(spoken)['selected']),('chat','保留原题吧，不蹭热点。','保留原题','keep'))
        named=self.save(fid,choice_group())['group_id'];words=self.select(named,'OPT-b',via='workbench',quote='就定方案乙')
        self.assertEqual((words['readback']['confirmed_by'],words['label'],words['confirmed_via']),('就定方案乙','方案乙','workbench'))

    @covers('CAND04','R027')
    def test_delegating_and_declining(self):
        """"You pick" is only recorded when the group allows it and the person said so; "none of these" is recorded the same way and is not a selection."""
        fid=self.flow(station=7);gid=self.save(fid)['group_id'];strict=self.save(fid,choice_group())['group_id']
        self.assertIn('自己选',self.rejected(lambda:self.select(strict,delegate=True,via='workbench'),6))
        self.rejected(lambda:self.select(gid,delegate=True),6)
        handed=self.select(gid,delegate=True,via='workbench')
        self.assertEqual((handed['selected'],handed['delegated'],handed['label'],handed['flow_waiting']),(None,True,'交给天机挑',True))
        group=self.shown(gid);self.assertEqual((group['selected'],group['delegated'],group['declined'],group['status']),(None,True,False,'selected'))
        self.assertIn('--item',handed['next_action'])
        none=self.select(strict,none=True,quote='这几个都不要，直接往下。')
        self.assertEqual((none['declined'],none['label'],none['flow_waiting']),(True,'都不要',False))
        group=self.shown(strict);self.assertEqual((group['selected'],group['delegated'],group['declined'],group['status']),(None,False,True,'declined'))
        self.rejected(lambda:self.select(strict,'OPT-a',via='workbench'),6)
        self.assertIn('都不要',self.rejected(lambda:cs.merge(self.f.path,self.f.rev,strict),6))

    @covers('CAND05','R028')
    def test_keep_marks_do_not_move_the_revision(self):
        """candidates keep ticks or unticks a candidate as kept to compare; it reads back on the item, is stored beside the records so the revision does not move, refuses unknown options, and is closed once the group is chosen."""
        fid=self.flow(station=7);gid=self.save(fid)['group_id'];a=self.first(gid,7,1);b=self.first(gid,0,2);revision=self.f.rev;records=sorted(p.name for p in (self.f.path/'records').glob('*'))
        kept=cs.keep(self.f.path,gid,a);self.assertEqual((kept['kept'],kept['kept_items']),(True,[a]))
        cs.keep(self.f.path,gid,b);cs.keep(self.f.path,gid,a)
        group=self.shown(gid);self.assertEqual(([i['id'] for s in group['sections'] for i in s['items'] if i['kept']],group['kept_count']),([b,a],2))
        gone=cs.keep(self.f.path,gid,b,True);self.assertEqual((gone['kept'],gone['kept_items']),(False,[a]));self.assertFalse(self.shown(gid)['sections'][0]['items'][2]['kept'])
        self.assertEqual((self.f.rev,sorted(p.name for p in (self.f.path/'records').glob('*'))),(revision,records))
        marks=self.f.path/'marks'/(gid+'.json');self.assertEqual(read_json(marks)['kept'],[a])
        self.rejected(lambda:cs.keep(self.f.path,gid,'OPT-missing'));self.rejected(lambda:cs.keep(self.f.path,'CAND-missing',a))
        extra=self.save(fid,choice_group())['group_id'];self.rejected(lambda:cs.keep(self.f.path,extra,'keep'))
        good=read_json(marks);write_json(marks,{**good,'owner':'someone'})
        damaged=self.shown(gid);self.assertIn(marks.name,damaged['kept_error']);self.assertEqual(damaged['kept_count'],0)
        write_json(marks,good);self.assertEqual(self.shown(gid)['kept_count'],1)
        self.select(gid,a,via='workbench')
        self.assertIn('不用再留',self.rejected(lambda:cs.keep(self.f.path,gid,b)))
        self.assertTrue(self.shown(gid)['sections'][7]['items'][1]['kept'])

    @covers('CAND06','R027')
    def test_merge_only_what_the_person_chose(self):
        """The host reads the choice back and marks the group merged: refused before any choice, only with the option the person chose, and with the option actually used when the person handed the choice over; a merged group is final."""
        t,_,hook,_=self.f.chain();version=self.f.version(t,hook)['version_id']
        fid=self.flow(station=7,task_id=t['id']);gid=self.save(fid)['group_id'];item=self.first(gid,2,0);other=self.first(gid,3,0)
        self.assertIn('还没选',self.rejected(lambda:cs.merge(self.f.path,self.f.rev,gid,item),6))
        self.select(gid,item,via='workbench');self.assertEqual(self.shown(gid)['selected'],item)
        self.assertIn('本人选的',self.rejected(lambda:cs.merge(self.f.path,self.f.rev,gid,other),6))
        self.rejected(lambda:cs.merge(self.f.path,self.f.rev,gid,version_id='V-missing'))
        merged=cs.merge(self.f.path,self.f.rev,gid,version_id=version)['result']
        self.assertEqual((merged['status'],merged['merged_item'],merged['label'],merged['version_id']),('merged',item,'「合成法3」第1个',version))
        group=self.shown(gid);self.assertEqual((group['status'],group['selected'],group['merged_item'],group['merged_version_id']),('merged',item,item,version))
        self.rejected(lambda:cs.merge(self.f.path,self.f.rev,gid),6);self.assertIn('另存一组',self.rejected(lambda:cs.reopen(self.f.path,self.f.rev,gid,'换一个开头')))
        self.rejected(lambda:self.select(gid,other,via='workbench'),6)
        handed=self.save(fid)['group_id'];self.select(handed,delegate=True,quote='你决定吧。')
        self.assertIn('--item',self.rejected(lambda:cs.merge(self.f.path,self.f.rev,handed)));self.rejected(lambda:cs.merge(self.f.path,self.f.rev,handed,'OPT-missing'))
        used=self.first(handed,9,2);done=cs.merge(self.f.path,self.f.rev,handed,used)['result']
        self.assertEqual((done['merged_item'],done['delegated']),(used,True))
        group=self.shown(handed);self.assertEqual((group['selected'],group['delegated'],group['merged_item'],group['status']),(None,True,used,'merged'))
        fl.advance(self.f.path,self.f.rev,fid,6);fl.end(self.f.path,self.f.rev,fid)

    @covers('CAND07','R027')
    def test_changing_a_choice_takes_the_persons_words_or_a_new_group(self):
        """A choice is changed only by reopening the group with the person's own words (the earlier choice stays in the history) or by saving a new group in its place; a replaced group drops off the station and can no longer be chosen from."""
        fid=self.flow(station=7);gid=self.save(fid,choice_group())['group_id']
        self.rejected(lambda:cs.reopen(self.f.path,self.f.rev,gid,'换一个'));self.select(gid,'OPT-a',via='workbench');self.assertFalse(self.flow_row(fid)['waiting'])
        self.assertIn('原话',self.rejected(lambda:cs.reopen(self.f.path,self.f.rev,gid,''),6))
        reopened=cs.reopen(self.f.path,self.f.rev,gid,'方案甲不要了，我重新选。')['result'];turn=find(self.f.state['raw_turns'],reopened['confirmation_turn_id'])
        self.assertEqual((reopened['status'],reopened['flow_waiting'],turn['confirmation'],turn['raw_text']),('open',True,dict(action='reopen_candidates',target_id=gid),'方案甲不要了，我重新选。'))
        group=self.shown(gid);self.assertEqual((group['status'],group['selected'],group['selection']),('open',None,None))
        self.select(gid,'OPT-b',via='workbench')
        self.assertEqual(([(e['action'],e['item_id']) for e in self.stored(gid)['history']],self.shown(gid)['selected']),([('select','OPT-a'),('reopen',None),('select','OPT-b')],'OPT-b'))
        newer=self.save(fid,choice_group(title='换一批方案'),replaces=gid)['group_id']
        self.assertEqual((self.shown(newer)['replaces'],self.shown(gid)['replaced_by'],self.flow_row(fid)['waiting']),(gid,newer,True))
        self.assertEqual(fl.show(self.f.path,fid)['flow']['stations'][6]['blocks'],[dict(type='group',group_id=newer)])
        self.rejected(lambda:cs.reopen(self.f.path,self.f.rev,gid,'回到旧的那组'));self.rejected(lambda:self.save(fid,choice_group(),replaces=gid))
        elsewhere=self.flow('opening','另一条流程');self.rejected(lambda:self.save(elsewhere,choice_group(),replaces=newer));self.rejected(lambda:self.save(fid,choice_group(),replaces='CAND-missing'))
        third=self.save(fid,choice_group(title='再换一批'),replaces=newer)['group_id']
        self.assertIn(third,self.rejected(lambda:self.select(newer,'OPT-a',via='workbench')));self.rejected(lambda:cs.keep(self.f.path,newer,'OPT-a'))

    @covers('CAND08','R027')
    def test_step_flows_wait_for_the_choice_and_once_flows_do_not(self):
        """A step flow cannot advance or be closed as done while its current station has candidates the person has not chosen from (it can be abandoned); a once flow keeps going, and "you pick" there rests on the words that asked for one go."""
        fid=self.flow(station=5);gid=self.save(fid,choice_group())['group_id']
        message=self.rejected(lambda:fl.advance(self.f.path,self.f.rev,fid),6);self.assertIn(gid,message);self.assertIn('candidates select',message)
        self.rejected(lambda:fl.advance(self.f.path,self.f.rev,fid,2),6);self.rejected(lambda:fl.end(self.f.path,self.f.rev,fid),6)
        state=self.f.state;find(state['flows'],fid).update(current=6,waiting=False);self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),6)
        self.select(gid,none=True,quote='都不要，直接往下。');self.assertEqual(fl.advance(self.f.path,self.f.rev,fid)['result']['current'],6)
        again=self.save(fid,choice_group())['group_id'];self.assertEqual(fl.end(self.f.path,self.f.rev,fid,True)['result']['state'],'abandoned')
        self.assertIn('已经结束',self.rejected(lambda:self.select(again,'OPT-a',via='workbench')))
        once=self.flow(rhythm='once',quote=ONCE,station=7);ref=self.flow_row(once)['rhythm_ref']
        saved=self.save(once);oid=saved['group_id'];self.assertEqual((saved['flow_waiting'],self.flow_row(once)['waiting']),(False,False));self.assertIn('--delegate',saved['next_action'])
        turns=len(self.f.state['raw_turns']);handed=self.select(oid,delegate=True)
        self.assertEqual((handed['by_rhythm'],handed['confirmation_turn_id'],handed['readback']['confirmed_by'],len(self.f.state['raw_turns'])),(True,ref,ONCE,turns))
        group=self.shown(oid);self.assertEqual((group['delegated'],group['selection']['by_rhythm'],group['selection']['confirmed_by']),(True,True,ONCE));self.assertIn('一口气',group['selection']['note'])
        used=self.first(oid,4,1);cs.merge(self.f.path,self.f.rev,oid,used);self.assertEqual(fl.end(self.f.path,self.f.rev,once)['result']['state'],'done')
        loose=self.flow(rhythm='once',quote=ONCE,station=2);lid=self.save(loose,choice_group(allow_delegate=True))['group_id']
        self.assertEqual(fl.advance(self.f.path,self.f.rev,loose)['result']['current'],3)
        self.rejected(lambda:self.select(lid,'OPT-a'),6)
        # The words of one flow cannot stand in for a choice in another flow, nor for choosing an option.
        step=self.flow(station=3);sid=self.save(step,choice_group(allow_delegate=True))['group_id']
        def forge(group,**entry):
            state=self.f.state;find(state['candidate_groups'],group)['history'].append(dict(action='select',item_id=None,delegated=True,declined=False,confirmation_ref=ref,created_at=now())|entry)
            return self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),6)
        forge(sid);forge(lid,item_id='OPT-a',delegated=False)

    @covers('CAND09','R027')
    def test_candidates_are_host_drafts_not_the_persons_words(self):
        """Candidate text is a host draft: the group, its options and the confirmation that chose among them cannot be the source of a personal fact, cannot be registered as the person's evidence, and no commit path can relabel a group as written by the person."""
        fid=self.flow(station=7);gid=self.save(fid,choice_group())['group_id'];picked=self.select(gid,'OPT-a',quote='就方案甲。')
        cs.reopen(self.f.path,self.f.rev,gid,'再想想，重新选。');reopen_turn=self.f.state['raw_turns'][-1]['id']
        result=fl.save_station(self.f.path,self.f.rev,fid,7,[ITEMS])['result']['result_id']
        def fact(source):
            return dict(id=uid('F'),kind='experience',section='经历与能力',text='合成方案甲',status='confirmed',source_refs=[source],valid_from=None,valid_to=None,permissions=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None),previous_id=None,extensions={})
        for source in (gid,'OPT-a',fid,result):self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact(source)))
        for source in (picked['confirmation_turn_id'],reopen_turn):self.assertIn('宿主生成的草稿',self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact(source))))
        self.assertFalse(self.f.state['facts'])
        real=self.f.turn('我第一次涨价是当面一个个说的。');receipt=rt.read(self.f.path,self.f.rev,real['id'],'原话全文','核对来源类型')['result']
        for source in (gid,'OPT-a',fid,result):
            state=self.f.state;find(state['evidence'],receipt['evidence_id'])['source_id']=source
            self.assertIn('草稿',self.rejected(lambda:st.commit(self.f.path,state,self.f.rev)))
        self.rejected(lambda:pf.update_consent(self.f.path,self.f.rev,dict(targets=[picked['confirmation_turn_id']],quote='这句可以公开',use_in_public_content=True)),4)
        state=self.f.state;find(state['candidate_groups'],gid)['drafted_by']='user';self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        group=self.shown(gid);self.assertEqual(group['drafted_by'],'host');self.assertIn('不能当本人事实的来源',group['note'])

    @covers('CAND10','R027')
    def test_schema_guards_every_commit_path(self):
        """A direct commit cannot change or delete a saved group, rewrite the choice history, record a choice without the person's confirmation for that group, choose twice, mark a group merged without a choice or with another option, or detach a group from its flow."""
        fid=self.flow(station=7);gid=self.save(fid,choice_group(allow_delegate=True))['group_id'];other=self.save(fid,choice_group())['group_id']
        def commit(change,code=None):
            state=self.f.state;change(find(state['candidate_groups'],gid),state);return self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),code)
        entry=lambda ref,**kw:dict(action='select',item_id='OPT-a',delegated=False,declined=False,confirmation_ref=ref,created_at=now())|kw
        commit(lambda g,s:g['sections'][0]['items'][0]['fields'].update(text='改写候选'));commit(lambda g,s:g.update(title='换标题'));commit(lambda g,s:g.update(allow_delegate=False));commit(lambda g,s:s['candidate_groups'].remove(g))
        commit(lambda g,s:g.update(flow_id='FLOW-missing'));commit(lambda g,s:g.update(station=9));commit(lambda g,s:g.update(replaces=g['id']));commit(lambda g,s:g.update(owner='someone'))
        commit(lambda g,s:g.update(merged=dict(item_id='OPT-a',version_id=None,merged_at=now())),6)
        commit(lambda g,s:g['history'].append(entry('TURN-missing')))
        statement=self.f.turn('我选方案甲。');commit(lambda g,s:g['history'].append(entry(statement['id'])),6)
        foreign=self.f.confirm('select_candidate',other);commit(lambda g,s:g['history'].append(entry(foreign['id'])),6)
        mine=self.f.confirm('select_candidate',gid)
        commit(lambda g,s:g['history'].append(entry(mine['id'],item_id='OPT-missing')));commit(lambda g,s:g['history'].append(entry(mine['id'],delegated=True)))
        commit(lambda g,s:g['history'].append(entry(mine['id'],item_id=None)));commit(lambda g,s:g['history'].extend([entry(mine['id']),entry(mine['id'],item_id='OPT-b')]),6)
        commit(lambda g,s:g['history'].append(dict(entry(mine['id']),action='reopen')))
        state=self.f.state;find(state['candidate_groups'],gid)['history'].append(entry(mine['id']));st.commit(self.f.path,state,self.f.rev)
        self.assertEqual(self.shown(gid)['selected'],'OPT-a')
        commit(lambda g,s:g['history'].clear());commit(lambda g,s:g['history'][0].update(item_id='OPT-b'))
        second=self.f.confirm('select_candidate',gid);commit(lambda g,s:g['history'].append(entry(second['id'],item_id='OPT-b')),6)
        commit(lambda g,s:g.update(merged=dict(item_id='OPT-b',version_id=None,merged_at=now())),6);commit(lambda g,s:g.update(merged=dict(item_id='OPT-a',version_id='V-missing',merged_at=now())))
        cs.merge(self.f.path,self.f.rev,gid);commit(lambda g,s:g.update(merged=None));commit(lambda g,s:g['merged'].update(merged_at=now()))

    @covers('CAND11','R025')
    def test_inbox_notes_can_point_at_flows_and_groups(self):
        """inbox add accepts a flow ID or a candidate group ID as its target and inbox list returns it unchanged; an unknown one is refused."""
        fid=self.flow(station=7);gid=self.save(fid)['group_id'];revision=self.f.rev
        a=ib.add(self.f.path,'这条流程的初稿再短一点',fid);b=ib.add(self.f.path,'第 3 法再出三个',gid)
        items=ib.listing(self.f.path)['items']
        self.assertEqual([(x['id'],x['target'],x['text']) for x in items],[(a['id'],fid,'这条流程的初稿再短一点'),(b['id'],gid,'第 3 法再出三个')])
        self.assertEqual(self.f.rev,revision)
        for missing in ('FLOW-missing','CAND-missing',self.first(gid)):self.assertIn(missing,self.rejected(lambda:ib.add(self.f.path,'指向不存在的对象',missing)))
        self.assertEqual(rt.context(self.f.path,'douyin','trust')['inbox']['items'][1]['target'],gid)

    @covers('CAND12','R027')
    def test_context_carries_flows_in_progress_within_budget(self):
        """context lists the flows in progress with where each stands, whether it waits for the person and what the host does next; a choice made on the page shows up as something to merge; closed flows are left out; the total budget still holds and the count stays."""
        self.assertEqual(rt.context(self.f.path,'douyin','trust')['flows'],dict(active_count=0,items=[]))
        fid=self.flow(station=7);fl.save_station(self.f.path,self.f.rev,fid,7,[ITEMS]);gid=self.save(fid)['group_id']
        closed=self.flow('vlog','已经放弃的一条');fl.end(self.f.path,self.f.rev,closed,True)
        flows=rt.context(self.f.path,'douyin','trust',task_type='writing')['flows'];row=flows['items'][0]
        self.assertEqual((flows['active_count'],len(flows['items'])),(1,1));self.assertIn('不重复开',flows['next_action'])
        self.assertEqual((row['id'],row['module'],row['title'],row['rhythm'],row['current'],row['total'],row['station'],row['waiting'],row['open_groups'],row['to_merge']),(fid,'ip','第一次涨价怎么跟老客人说','step',7,7,'开头处理与最终整合',True,[gid],[]))
        self.assertIn('不要替本人选',row['next_action']);self.assertIn(gid,row['next_action'])
        item=self.first(gid,7,1);self.select(gid,item,via='workbench')
        row=rt.context(self.f.path,'douyin','trust')['flows']['items'][0]
        self.assertEqual((row['waiting'],row['open_groups'],row['to_merge']),(False,[],[dict(group_id=gid,station=7,selected=item,delegated=False,declined=False,label='「合成法8」第2个')]))
        self.assertIn('candidates merge --group '+gid,row['next_action']);self.assertIn('「合成法8」第2个',row['next_action'])
        self.assertIn('flow end',row['next_action']);self.assertNotIn('flow advance',row['next_action'])
        cs.merge(self.f.path,self.f.rev,gid);row=rt.context(self.f.path,'douyin','trust')['flows']['items'][0]
        self.assertEqual(row['to_merge'],[]);self.assertIn('flow save-station',row['next_action']);self.assertIn('flow end',row['next_action']);self.assertNotIn('flow advance',row['next_action'])
        early=self.flow('marketing','还在前面的一条',2);self.assertIn('flow advance',rt.context(self.f.path,'douyin','trust')['flows']['items'][0]['next_action']);fl.end(self.f.path,self.f.rev,early,True)
        direct=self.flow('marketing','一口气的一条',2,rhythm='once',quote='一口气做完');pending=self.save(direct,choice_group(allow_delegate=True))
        hint=rt.context(self.f.path,'douyin','trust')['flows']['items'][0]['next_action'];self.assertIn('--delegate',hint);self.assertNotIn('等本人选',hint);self.assertIn('--delegate',pending['next_action'])
        self.assertIn('本人自己选',self.save(direct,choice_group())['next_action']);fl.end(self.f.path,self.f.rev,direct,True)
        fl.wait(self.f.path,self.f.rev,fid);self.assertIn('等本人拿主意',rt.context(self.f.path,'douyin','trust')['flows']['items'][0]['next_action'])
        more=[self.flow('opening',f'另外第{i}条开头') for i in range(4)]
        crowded=rt.context(self.f.path,'douyin','trust')['flows']
        self.assertEqual((crowded['active_count'],[x['id'] for x in crowded['items']]),(5,more[::-1][:3]));self.assertIn('flow list',crowded['next_action'])
        for i in range(4):ib.add(self.f.path,f'第{i}条留言：'+'很长的要求'*30)
        for budget in (1024,1400,2000,3000):
            small=rt.context(self.f.path,'douyin','trust',task_type='writing',budget=budget)
            self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),budget,budget);self.assertEqual((small['flows']['active_count'],small['inbox']['pending_count']),(5,4))
        tight=rt.context(self.f.path,'douyin','trust',task_type='writing',budget=1024)['flows']
        self.assertTrue(tight.get('truncated'));self.assertTrue(all(set(x)=={'id','current','total','waiting'} for x in tight['items']))
        self.assertEqual(len(rt.context(self.f.path,'douyin','trust',budget=8000)['flows']['items']),3)
        secret='只跟工作台说过的合成私事KD4402';self.f.fact(secret,public=False);hidden=self.flow('opening','标题里带了'+secret)
        row=rt.context(self.f.path,'douyin','trust')['flows']['items'][0]
        self.assertEqual((row['id'],set(row)),(hidden,{'id','current','total','waiting','withheld'}));self.assertNotIn(secret,json.dumps(rt.context(self.f.path,'douyin','trust'),ensure_ascii=False))

    @covers('CAND13','R027')
    def test_purge_takes_flows_and_groups_and_leaves_what_only_pointed_at_them(self):
        """privacy purge of a group removes it, the confirmations that chose in it, its keep marks and the notes about it, and its flow stays; purging a task only clears the flow's link; purging a flow removes all of it; purging words a flow quotes removes that flow; the preview says which."""
        secret='只跟工作台说过的合成私事QX7719';said=self.f.turn(secret,public=False)
        t,_,hook,_=self.f.chain();version=self.f.version(t,hook)['version_id']
        fid=self.flow(station=7,task_id=t['id']);fl.link(self.f.path,self.f.rev,fid,version_id=version)
        gid=self.save(fid,choice_group())['group_id'];keep_gid=self.save(fid)['group_id'];item=self.first(keep_gid,1,1)
        fl.save_station(self.f.path,self.f.rev,fid,7,[dict(type='group',group_id=gid)])
        cs.keep(self.f.path,gid,'OPT-a');cs.keep(self.f.path,keep_gid,item)
        used=self.save(fid,choice_group(title='已经合稿的一组'))['group_id'];self.select(used,'OPT-a',via='workbench');cs.merge(self.f.path,self.f.rev,used,version_id=version)
        picked=self.select(gid,'OPT-b',via='workbench');note=ib.add(self.f.path,'方案再出两个',gid);flow_note=ib.add(self.f.path,'整条流程慢一点',fid);plain=ib.add(self.f.path,'和流程无关的留言')
        quoting=self.flow('opening','引用了私事的一条');fl.save_station(self.f.path,self.f.rev,quoting,1,[dict(type='items',items=[dict(label='你的原话',text=secret)])])
        preview=privacy.purge(self.f.path,gid)
        self.assertTrue({gid,picked['confirmation_turn_id'],note['id']}<=set(preview['object_ids']));self.assertFalse({fid,keep_gid,t['id'],flow_note['id']}&set(preview['object_ids']))
        self.assertEqual((preview['candidate_groups_removed'],preview['flows_removed'],preview['flows_unlinked']),([gid],[],[fid]))
        privacy.purge(self.f.path,gid,True);state=self.f.state
        self.assertEqual([g['id'] for g in state['candidate_groups']],[keep_gid,used]);self.assertFalse(any(x['id']==picked['confirmation_turn_id'] for x in state['raw_turns']))
        self.assertFalse((self.f.path/'marks'/(gid+'.json')).exists());self.assertTrue((self.f.path/'marks'/(keep_gid+'.json')).exists())
        self.assertEqual([x['id'] for x in ib.listing(self.f.path,'all')['items']],[flow_note['id'],plain['id']])
        station=fl.show(self.f.path,fid)['flow']['stations'][6]
        self.assertEqual(station['blocks'][1:],[dict(type='group',group_id=keep_gid),dict(type='group',group_id=used)]);self.assertEqual(station['blocks'][0]['type'],'items')
        self.assertTrue(self.shown(keep_gid)['sections'][1]['items'][1]['kept']);self.rejected(lambda:cs.show(self.f.path,gid))
        preview=privacy.purge(self.f.path,t['id'])
        self.assertEqual((preview['flows_removed'],preview['flows_unlinked']),([],[fid]));self.assertNotIn(fid,preview['object_ids'])
        privacy.purge(self.f.path,t['id'],True);flow=self.flow_row(fid)
        self.assertEqual((flow['task_id'],flow['version_ids'],len(flow['results'])),(None,[],1))
        self.assertEqual((self.shown(used)['status'],self.shown(used)['merged_item'],self.shown(used)['merged_version_id']),('merged','OPT-a',None))
        preview=privacy.purge(self.f.path,said['id'])
        self.assertEqual((preview['flows_removed'],preview['candidate_groups_removed']),([quoting],[]));self.assertNotIn(fid,preview['object_ids'])
        privacy.purge(self.f.path,said['id'],True);self.assertEqual([f['id'] for f in self.f.state['flows']],[fid])
        for path in self.f.path.rglob('*'):
            if path.is_file():self.assertNotIn(secret.encode('utf-8'),path.read_bytes(),str(path))
        once=self.flow(rhythm='once',quote=ONCE,station=7);oid=self.save(once)['group_id'];self.select(oid,delegate=True);ref=self.flow_row(once)['rhythm_ref']
        preview=privacy.purge(self.f.path,ref);self.assertEqual((preview['flows_removed'],preview['candidate_groups_removed']),([once],[oid]))
        chosen=self.select(keep_gid,item,quote='就第二法第二个。')
        preview=privacy.purge(self.f.path,fid)
        self.assertEqual((preview['flows_removed'],preview['candidate_groups_removed'],preview['flows_unlinked']),([fid],sorted([keep_gid,used]),[]))
        self.assertTrue({fid,keep_gid,chosen['confirmation_turn_id'],flow_note['id']}<=set(preview['object_ids']));self.assertFalse({once,oid,ref,plain['id']}&set(preview['object_ids']))
        self.assertTrue(any('flows_removed' in line for line in preview['scope']))
        privacy.purge(self.f.path,fid,True);state=self.f.state
        self.assertEqual(([f['id'] for f in state['flows']],[g['id'] for g in state['candidate_groups']]),([once],[oid]))
        self.assertFalse(any(e['entity_id'] in (fid,keep_gid) for e in state['change_log']));self.assertFalse((self.f.path/'marks'/(keep_gid+'.json')).exists())
        self.assertEqual([x['id'] for x in ib.listing(self.f.path,'all')['items']],[plain['id']])
        for path in self.f.path.rglob('*'):
            if path.is_file():self.assertNotIn('就第二法第二个'.encode('utf-8'),path.read_bytes(),str(path))
        self.assertEqual(self.shown(oid)['delegated'],True);self.rejected(lambda:fl.show(self.f.path,fid))

    @covers('CAND14','R010')
    def test_workspace_written_before_candidates_gains_them_by_migrate(self):
        """A 0.3 workspace written before candidate groups existed is refused with the missing collection named; migrate adds it empty, and the packaged template and schema carry it."""
        chain=sorted((self.f.path/'records').glob('rev_*.json'));previous=None
        for snapshot in chain:
            data=read_json(snapshot);data.pop('candidate_groups');data.pop('flows')
            data['parent_hash']=digest(previous) if previous else None;write_json(snapshot,data);previous=data
        self.assertIn('candidate_groups',self.rejected(lambda:st.workspace(self.f.path),6))
        self.assertEqual(migration.migrate(self.f.path)['will_add']['collections'],['flows','candidate_groups'])
        migration.migrate(self.f.path,True);self.assertEqual((self.f.state['candidate_groups'],self.f.state['flows']),([],[]))
        self.assertTrue((self.f.path/'marks').is_dir());self.assertEqual(self.save(self.flow(station=7))['items'],48)
        template=(SKILL/'assets/blank-record.json').read_bytes()
        self.assertEqual(json.loads(template)['candidate_groups'],[]);self.assertEqual(template.count(b'\r\n'),template.count(b'\n'))
        emitted=read_json(SKILL/'schemas/record.schema.json');self.assertIn('candidate_groups',emitted['properties']);self.assertIn('flows',emitted['properties'])

    @covers('CAND15','R028')
    def test_command_line(self):
        """The whole path from the command line with the flags the workbench page uses: save, show, keep (no revision), select with --via workbench, merge, the inbox note on the group, and --help for every command the page probes."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        def rev():return '--expected-revision='+str(self.f.rev)
        fid=self.flow(station=7);data=Path(self.tmp.name)/'48 个开头.json';write_json(data,openings())
        code,out=run('candidates','save','--flow',fid,'--station','7','--input',str(data),rev());self.assertEqual(code,0,out)
        gid=out['result']['group_id'];self.assertEqual((out['result']['items'],out['persistence_receipt']['readback_ok']),(48,True))
        code,shown=run('candidates','show','--id='+gid);self.assertEqual(code,0);self.assertEqual(list(shown),['group']);self.assertEqual(list(shown['group'])[:len(KEYS)],KEYS)
        item=shown['group']['sections'][7]['items'][1]['id'];revision=self.f.rev
        code,kept=run('candidates','keep','--group='+gid,'--item='+item);self.assertEqual((code,kept['kept'],self.f.rev),(0,True,revision))
        self.assertTrue(run('candidates','show','--id',gid)[1]['group']['sections'][7]['items'][1]['kept'])
        code,kept=run('candidates','keep','--group='+gid,'--item='+item,'--remove');self.assertEqual((code,kept['kept']),(0,False))
        code,error=run('candidates','select','--group='+gid,'--item='+item,rev());self.assertEqual((code,error['ok']),(6,False))
        code,stale=run('candidates','select','--group='+gid,'--item='+item,'--via=workbench','--expected-revision=0');self.assertEqual(code,3)
        code,note=run('inbox','add','--text','第 8 法再出三个','--target',gid);self.assertEqual(code,0)
        self.assertEqual(run('inbox','list')[1]['items'][0]['target'],gid)
        code,picked=run('candidates','select','--group='+gid,'--item='+item,'--via=workbench',rev());self.assertEqual(code,0,picked)
        self.assertEqual((picked['result']['selected'],picked['result']['confirmed_via']),(item,'workbench'))
        group=run('candidates','show','--id='+gid)[1]['group'];self.assertEqual((group['selected'],group['delegated'],group['status']),(item,False,'selected'))
        code,again=run('candidates','select','--group='+gid,'--delegate','--via=workbench',rev());self.assertEqual(code,6)
        code,context=run('context','--platform','douyin','--purpose','trust');self.assertEqual((code,context['flows']['items'][0]['to_merge'][0]['selected']),(0,item))
        code,merged=run('candidates','merge','--group',gid,rev());self.assertEqual((code,merged['result']['merged_item']),(0,item))
        self.assertEqual(run('candidates','show','--id',gid)[1]['group']['status'],'merged')
        code,ended=run('flow','end','--id',fid,rev());self.assertEqual((code,ended['result']['state']),(0,'done'))
        code,preview=run('privacy','purge','--object-id',fid);self.assertEqual((code,preview['flows_removed'],preview['candidate_groups_removed']),(0,[fid],[gid]))
        for action,flags in (('show',['--id']),('select',['--group','--item','--delegate','--none','--quote','--via','--expected-revision']),('keep',['--group','--item','--remove']),('save',['--flow','--station','--input','--replaces']),('reopen',['--group','--quote','--via']),('merge',['--group','--item','--version-id'])):
            proc=subprocess.run(cli+['candidates',action,'--help'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0)
            for flag in flags:self.assertIn(flag,proc.stdout,(action,flag))
        proc=subprocess.run(cli+['candidates','keep','--help'],capture_output=True,text=True,encoding='utf-8');self.assertNotIn('--expected-revision',proc.stdout)

    @covers('R038')
    def test_promoted_opening_closes_the_gate(self):
        """R-038: the opening the person chose in a flow becomes the task's selected hook (copied, with where it came from); a draft without it is blocked, the draft saved before it was bound no longer matches, and a draft that opens with it passes the gate."""
        t,_,h,_=self.f.chain();before=self.f.version(t,h,text='先写正文，开头等流程里选。'+'先写下目标和已有材料。')
        fid=self.flow(station=7,task_id=t['id']);gid=self.save(fid)['group_id'];item=self.first(gid,2,1)
        self.select(gid,item,quote='就用第三法的第二个')
        self.rejected(lambda:cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook'),6)
        out=cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook',quote='开头就用流程里选的这个')['result']
        task=find(self.f.state['tasks'],t['id']);hook=find(task['hooks'],out['option_id'])
        self.assertEqual((task['selected_refs']['hook_id'],hook['text'],hook['mechanism'],hook['extensions']['source_group'],hook['extensions']['source_item'],out['replaced']),(out['option_id'],'合成开头3-2：占位文案','合成法3',gid,item,h['id']))
        self.assertTrue(task['requires_revalidation']);self.assertIsNone(task['brief_ref'])
        import quality_service as qa
        self.assertIn('稿件与当前选项不一致',qa.validate_artifact(self.f.path,t['id'],before['version_id'])['blockers'])
        # The brief has to be saved again for the new hook; then a draft without the hook is blocked and one that opens with it is not.
        fields=copy.deepcopy(task['briefs'][-1]['fields']);fields['selected_hook_id']=out['option_id']
        wf.brief(self.f.path,self.f.rev,t['id'],fields)
        bad=self.f.version(t,h,text='先写下目标和已有材料，再把不确定的要求列成问题。')
        self.assertIn('正文未保留已选钩子；需要新版本或明确选择变体',bad['validation']['blockers'])
        good=self.f.version(t,h,text='合成开头3-2：占位文案'+'先写下目标和已有材料，再把不确定的要求列成问题。')
        self.assertFalse([b for b in good['validation']['blockers'] if '钩子' in b or '选项' in b])

    @covers('R038')
    def test_promote_rules_and_reopen_marks_the_task(self):
        """R-038: only what the person chose can be promoted (a handed-over group names the one used); replacing a selection the task already has needs the person's words; reopening a group in a flow tied to a task marks that task for review; flow end reminds when a main line never promoted its topic and opening."""
        t=self.f.task();fid=self.flow(station=7,task_id=t['id']);gid=self.save(fid)['group_id']
        self.rejected(lambda:cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook'),6)
        self.select(gid,delegate=True,quote='你帮我挑')
        self.rejected(lambda:cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook'))
        first=cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook',self.first(gid))['result']
        self.assertTrue(find(find(self.f.state['tasks'],t['id'])['hooks'],first['option_id'])['extensions']['delegated'])
        cs.reopen(self.f.path,self.f.rev,gid,'我想换一个开头')
        self.assertTrue(find(self.f.state['tasks'],t['id'])['requires_revalidation'])
        self.select(gid,self.first(gid,1,0),quote='换成第二法第一个')
        self.rejected(lambda:cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook'),6)
        again=cs.promote(self.f.path,self.f.rev,gid,t['id'],'hook',quote='用第二法第一个替换原来的开头')['result']
        self.assertEqual((again['replaced'],find(self.f.state['tasks'],t['id'])['selected_refs']['hook_id']),(first['option_id'],again['option_id']))
        other=self.f.task();self.rejected(lambda:cs.promote(self.f.path,self.f.rev,gid,other['id'],'hook'))
        ended=fl.end(self.f.path,self.f.rev,fid)['result']
        self.assertEqual(len(ended['reminders']),1);self.assertIn('选题',ended['reminders'][0])
        lone=self.flow('marketing','没关联任务的一条',8);self.assertIn('还没关联写稿任务',fl.start(self.f.path,self.f.rev,dict(module='ip',title='再开一条'))['result']['next_action'])
        self.assertIn('没有关联写稿任务',fl.end(self.f.path,self.f.rev,lone)['result']['reminders'][0])
        made=fl.start(self.f.path,self.f.rev,dict(module='ip',title='带任务开的一条',platform='douyin',purpose='trust'))['result']
        self.assertTrue(made['task_created']);self.assertEqual(find(self.f.state['flows'],made['flow_id'])['task_id'],made['task_id'])
        self.rejected(lambda:fl.start(self.f.path,self.f.rev,dict(module='vlog',title='Vlog不开任务',platform='douyin',purpose='trust')))

if __name__=='__main__':unittest.main(verbosity=2)

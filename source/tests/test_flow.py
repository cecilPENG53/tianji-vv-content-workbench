"""Creation flows (foundation for R-027/R-028): the host opens a flow for a capability from the method catalog, saves what each station produced as append-only versions of display blocks, moves on or waits for the person, and closes it; the workbench page reads flow list and flow show."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,st,sc,iv,pf,wf,migration,permission,WorkbenchError
from common import uid,now,read_json,write_json,find,digest
import flow_service as fl

ITEMS=dict(type='items',items=[dict(label='你的原话 · 2 段',text='合成材料：第一次涨价前一晚没睡好。'),dict(text='合成观点：客人在意的是有没有被当回事。',warn='提醒：这句是效果，要有依据')])
TABLE=dict(type='table',title='第 1 场 · 家里阳台',columns=['行动','景别','视角','语言'],rows=[['浇花','全景','客观','—'],['看手机','特写','主观','今天不开店']],note='合成分镜')
LINKS=dict(type='links',title='参考音乐',items=[dict(title='合成曲目一',by='合成艺人',note='节奏轻',url='https://example.invalid/track/1'),dict(title='合成曲目二',url='')])
ONCE='一口气给我一条 IP 人设视频的完整终稿'

class CreationFlow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-flow-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'创作流程 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def start(self,module='ip',title='第一次涨价怎么跟老客人说',**data):
        return fl.start(self.f.path,self.f.rev,dict(module=module,title=title,**data))['result']
    def save(self,fid,station=None,blocks=None):
        return fl.save_station(self.f.path,self.f.rev,fid,station,blocks if blocks is not None else [ITEMS])['result']
    def advance(self,fid,to=None):return fl.advance(self.f.path,self.f.rev,fid,to)['result']
    def shown(self,fid,**kw):return fl.show(self.f.path,fid,**kw)['flow']
    def stored(self,fid):return find(self.f.state['flows'],fid)
    def files(self):return sorted(p.relative_to(self.f.path).as_posix() for p in self.f.path.rglob('*') if p.is_file())

    @covers('FLOW01','R027','R028')
    def test_start_takes_stations_from_the_catalog(self):
        """flow start opens a step flow on a catalog capability: the main line gets its seven stations by name, a capability without stations gets one station or the host's own names; unknown capabilities, empty titles and custom stations on a main line are refused."""
        before=self.f.rev;started=self.start()
        fid=started['flow_id'];flow=self.stored(fid)
        self.assertRegex(fid,r'^FLOW-[0-9a-f]{16}$');self.assertEqual(self.f.rev,before+1)
        self.assertEqual((flow['module'],flow['title'],flow['rhythm'],flow['rhythm_ref'],flow['state'],flow['current'],flow['waiting'],flow['results'],flow['task_id'],flow['version_ids']),('ip','第一次涨价怎么跟老客人说','step',None,'active',1,False,[],None,[]))
        self.assertEqual([s['name'] for s in flow['stations']],['材料与证据保真','需求与兴趣','内容供给与原选题','选题强化','最终选题','原子生成、全量增补、信息分层与完整初稿','开头处理与最终整合'])
        self.assertEqual((started['total'],started['readback']['saved'],started['flow']['module_name']),(7,True,'IP人设视频全流程'))
        self.assertIn('flow save-station',started['next_action'])
        self.assertEqual([s['name'] for s in self.stored(self.start('marketing','周末手冲体验课')['flow_id'])['stations']][-1],'开头处理与最终整合')
        self.assertEqual(len(self.stored(self.start('marketing','另一条')['flow_id'])['stations']),8)
        single=self.stored(self.start('opening','给涨价那篇设计开头')['flow_id'])
        self.assertEqual(single['stations'],[dict(n=1,name='开头处理')])
        custom=self.stored(self.start('prop','给涨价那篇想道具',stations=['九个道具构思','选定后的完整稿'])['flow_id'])
        self.assertEqual(custom['stations'],[dict(n=1,name='九个道具构思'),dict(n=2,name='选定后的完整稿')])
        count=len(self.f.state['flows']);revision=self.f.rev
        self.assertIn('modules list',self.rejected(lambda:self.start('no_such_module')))
        self.rejected(lambda:self.start(title=''));self.rejected(lambda:self.start(title='长'*121))
        self.rejected(lambda:self.start(rhythm='fast'))
        self.assertIn('方法目录',self.rejected(lambda:self.start(stations=['自己编的一站'])))
        self.rejected(lambda:self.start('prop','空站名',stations=['九个道具构思',' ']))
        self.rejected(lambda:self.start('prop','站太多',stations=['站']*13))
        self.rejected(lambda:self.start(id='F-wrong-prefix'));self.rejected(lambda:self.start(id=fid))
        self.rejected(lambda:self.start(task_id='TASK-missing'))
        self.rejected(lambda:self.start(title='api_key=FAKE_TEST_SECRET_0123456789'),4)
        self.assertEqual((len(self.f.state['flows']),self.f.rev),(count,revision))

    @covers('FLOW02','R027')
    def test_once_needs_the_persons_own_words(self):
        """A once flow is only opened with the person's words asking for it, recorded as a confirmation; without them nothing is written; step flows carry no quote; a capability without a one-go version cannot be once; the words cannot be used as a personal fact."""
        before=self.f.state;files=self.files()
        self.assertIn('一口气',self.rejected(lambda:self.start(rhythm='once'),6));self.rejected(lambda:self.start(rhythm='once',quote='   '),6)
        self.assertIn('两条主线',self.rejected(lambda:self.start('opening','只做开头',rhythm='once',quote=ONCE)))
        self.rejected(lambda:self.start(rhythm='step',quote=ONCE));self.rejected(lambda:self.start(rhythm='once',quote=ONCE,via='email'))
        self.assertEqual((self.f.state,self.files()),(before,files))
        started=self.start(rhythm='once',quote=ONCE);fid=started['flow_id'];flow=self.stored(fid);turn=find(self.f.state['raw_turns'],started['confirmation_turn_id'])
        self.assertEqual((flow['rhythm'],flow['rhythm_ref']),('once',turn['id']))
        self.assertEqual((turn['kind'],turn['raw_text'],turn['confirmation'],turn['via']),('review_confirmation',ONCE,dict(action='flow_once',target_id=fid),'chat'))
        self.assertEqual(read_json(self.f.path/started['raw_file']),turn)
        back=started['readback'];self.assertEqual((back['confirmation_saved'],back['confirmed_by'],back['confirmed_via'],back['raw_file_matches']),(True,ONCE,'chat',True))
        self.assertEqual(self.start('marketing','网页上点的一口气',rhythm='once',quote='一口气给我一条引流获客视频的完整终稿',via='workbench')['confirmed_via'],'workbench')
        event=next(e for e in self.f.state['change_log'] if e['entity_id']==fid);self.assertEqual((event['entity_type'],event['confirmation_ref']),('flow',turn['id']))
        fact=dict(id=uid('F'),kind='experience',section='经历与能力',text='我做过一条 IP 人设视频。',status='confirmed',source_refs=[turn['id']],valid_from=None,valid_to=None,permissions=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None),previous_id=None,extensions={})
        self.assertIn('不能证明个人事实',self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact)))
        # No commit path can make a once flow without those words, or move the words to another flow.
        def attempt(**changes):
            state=self.f.state;row=copy.deepcopy(self.stored(fid));row.update(id=uid('FLOW'),created_at=now(),updated_at=now(),**changes)
            state['flows'].append(row);return st.commit(self.f.path,state,self.f.rev)
        self.rejected(lambda:attempt(rhythm_ref=None),6);self.rejected(lambda:attempt(),6)
        statement=self.f.turn('我想一口气做完。');self.rejected(lambda:attempt(rhythm_ref=statement['id']),6)
        self.rejected(lambda:attempt(rhythm='step'))
        self.assertEqual(len([f for f in self.f.state['flows'] if f['rhythm']=='once']),2)

    @covers('FLOW03','R027')
    def test_station_results_are_blocks_saved_as_versions(self):
        """flow save-station stores the four block types for a station that has been reached; saving again adds a version and the earlier one stays; the result is marked as a host draft; a station not yet reached and malformed or oversized blocks are refused."""
        fid=self.start()['flow_id']
        first=self.save(fid,blocks=[ITEMS,TABLE,LINKS])
        self.assertEqual((first['station'],first['station_name'],first['version'],first['blocks'],first['drafted_by']),(1,'材料与证据保真',1,3,'host'))
        second=self.save(fid,1,dict(blocks=[ITEMS]))
        self.assertEqual((second['version'],[r['version'] for r in self.stored(fid)['results']]),(2,[1,2]))
        self.assertEqual(self.stored(fid)['results'][0]['blocks'],[ITEMS,TABLE,LINKS])
        shown=self.shown(fid);station=shown['stations'][0]
        self.assertEqual((station['blocks'],station['version'],station['result_id']),([ITEMS],2,second['result_id']))
        self.assertEqual((shown['drafted_by'],'versions' in station),('host',False));self.assertIn('不是本人原话',shown['note'])
        history=self.shown(fid,all_versions=True)['stations'][0]['versions']
        self.assertEqual([(v['version'],len(v['blocks'])) for v in history],[(1,3),(2,1)])
        self.assertIn('flow advance',self.rejected(lambda:self.save(fid,2)));self.rejected(lambda:self.save(fid,8));self.rejected(lambda:self.save(fid,0))
        revision=self.f.rev
        def bad(block,needle=None):
            message=self.rejected(lambda:self.save(fid,1,[block]))
            if needle:self.assertIn(needle,message)
        self.rejected(lambda:self.save(fid,1,[]));self.rejected(lambda:self.save(fid,1,dict(items=[ITEMS])));self.rejected(lambda:self.save(fid,1,[ITEMS]*41))
        bad(dict(type='chart',items=[]),'items');bad('一段文字');bad(dict(type='items',items=[]));bad(dict(type='items',items=[dict(text='')]));bad(dict(type='items',items=[dict(text='x',score=5)]))
        bad(dict(type='items',items=[dict(text='长'*4001)]),'稿件版本');bad(dict(type='items',items=[dict(text='x')]*61))
        bad({**TABLE,'rows':[['只有一格']]},'列数');bad({**TABLE,'columns':[]});bad({**TABLE,'columns':['列']*7,'rows':[['格']*7]});bad({**TABLE,'rows':[]});bad({**TABLE,'rows':[[1,2,3,4]]})
        bad({**LINKS,'items':[]});bad({**LINKS,'items':[dict(title='')]});bad({**LINKS,'items':[dict(title='曲目',url='听歌软件里搜')]},'核验');bad({**LINKS,'items':[dict(title='曲目',url='javascript:alert(1)')]})
        bad(dict(type='group',group_id='CAND-missing'),'candidates save');bad(dict(type='group',group_id='G-wrong'))
        bad(dict(type='items',items=[dict(text='password=FAKE_TEST_SECRET_0123456789')]))
        self.assertEqual((self.f.rev,len(self.stored(fid)['results'])),(revision,2))

    @covers('FLOW04','R027')
    def test_advance_wait_and_end(self):
        """flow advance moves to the next or a named station and clears the waiting mark; flow wait marks the current station as waiting for the person; flow end closes the flow as done or abandoned and a closed flow cannot be changed."""
        fid=self.start()['flow_id'];self.save(fid)
        waiting=fl.wait(self.f.path,self.f.rev,fid)['result'];self.assertEqual((waiting['waiting'],self.stored(fid)['waiting']),(True,True))
        self.assertEqual(fl.wait(self.f.path,self.f.rev,fid,True)['result']['waiting'],False)
        fl.wait(self.f.path,self.f.rev,fid);moved=self.advance(fid)
        self.assertEqual((moved['current'],moved['previous'],moved['station_name'],moved['waiting'],self.stored(fid)['waiting']),(2,1,'需求与兴趣',False,False))
        self.assertEqual(self.advance(fid,5)['current'],5);self.assertEqual(self.advance(fid,4)['current'],4)
        self.save(fid,5 - 1);self.save(fid,2)
        for bad in (0,8,4):self.rejected(lambda:self.advance(fid,bad))
        self.advance(fid,7);self.assertIn('flow end',self.rejected(lambda:self.advance(fid)))
        events=[e['details'] for e in self.f.state['change_log'] if e['entity_id']==fid and e['entity_type']=='flow']
        self.assertEqual([d.get('station') for d in events],[1,2,5,4,7])
        ended=fl.end(self.f.path,self.f.rev,fid)['result'];flow=self.stored(fid)
        self.assertEqual((ended['state'],flow['state'],flow['waiting'],bool(flow['ended_at'])),('done','done',False,True))
        for change in (lambda:self.save(fid,7),lambda:self.advance(fid,1),lambda:fl.wait(self.f.path,self.f.rev,fid),lambda:fl.end(self.f.path,self.f.rev,fid),lambda:fl.link(self.f.path,self.f.rev,fid,task_id='TASK-x')):
            self.assertIn('已经结束',self.rejected(change))
        dropped=self.start('vlog','周一闭店日的 Vlog')['flow_id'];fl.wait(self.f.path,self.f.rev,dropped)
        self.assertEqual(fl.end(self.f.path,self.f.rev,dropped,True)['result']['state'],'abandoned')
        self.assertEqual((self.stored(dropped)['waiting'],self.shown(dropped)['stations'][0]['state']),(False,'current'))
        self.assertIn('FLOW-missing',self.rejected(lambda:self.advance('FLOW-missing')))

    @covers('FLOW05','R028')
    def test_list_and_show_have_the_agreed_shape(self):
        """flow list returns id, module, title, rhythm, current, total, waiting and updated_at for flows in progress, newest first (--all adds closed ones); flow show returns every station with n, name, state, waiting and blocks, and stations not yet reached have no blocks."""
        self.assertEqual(fl.listing(self.f.path),dict(flows=[],active_count=0,total=0))
        a=self.start()['flow_id'];b=self.start('vlog','周一闭店日的 Vlog')['flow_id'];c=self.start('marketing','周末手冲体验课',rhythm='once',quote='一口气做完')['flow_id']
        self.save(a,blocks=[ITEMS]);self.advance(a);self.save(a,blocks=[TABLE,LINKS]);fl.wait(self.f.path,self.f.rev,a)
        fl.end(self.f.path,self.f.rev,b,True)
        listed=fl.listing(self.f.path)
        self.assertEqual(([x['id'] for x in listed['flows']],listed['active_count'],listed['total']),([a,c],2,3))
        row=listed['flows'][0]
        self.assertEqual(list(row),['id','module','title','rhythm','current','total','waiting','updated_at','state'])
        self.assertEqual((row['module'],row['title'],row['rhythm'],row['current'],row['total'],row['waiting'],row['state']),('ip','第一次涨价怎么跟老客人说','step',2,7,True,'active'))
        self.assertEqual(row['updated_at'],self.stored(a)['updated_at']);self.assertEqual(listed['flows'][1]['rhythm'],'once')
        self.assertEqual([x['id'] for x in fl.listing(self.f.path,True)['flows']],[b,a,c])
        flow=self.shown(a)
        self.assertEqual(list(flow)[:7],['id','module','title','rhythm','current','updated_at','stations'])
        self.assertEqual((flow['current'],flow['total'],flow['waiting'],flow['state'],flow['task_id']),(2,7,True,'active',None))
        self.assertEqual([(s['n'],s['state'],s['waiting']) for s in flow['stations']],[(1,'done',False),(2,'current',True)]+[(n,'pending',False) for n in range(3,8)])
        for s in flow['stations']:self.assertEqual(list(s)[:5],['n','name','state','waiting','blocks'])
        self.assertEqual([s['blocks'] for s in flow['stations']],[[ITEMS],[TABLE,LINKS]]+[[]]*5)
        self.assertIn('FLOW-missing',self.rejected(lambda:fl.show(self.f.path,'FLOW-missing')))

    @covers('FLOW06','R027')
    def test_flow_can_point_at_a_task_and_its_drafts(self):
        """A flow may be tied to an existing task at start or later, and to draft versions of that task; the links are optional, only added, and must resolve."""
        t,_,hook,_=self.f.chain();version=self.f.version(t,hook);other=self.f.task()
        fid=self.start(task_id=t['id'])['flow_id'];self.assertEqual(self.stored(fid)['task_id'],t['id'])
        linked=fl.link(self.f.path,self.f.rev,fid,version_id=version['version_id'])['result']
        self.assertEqual((linked['task_id'],linked['version_ids']),(t['id'],[version['version_id']]))
        self.assertEqual(fl.link(self.f.path,self.f.rev,fid,task_id=t['id'],version_id=version['version_id'])['result']['version_ids'],[version['version_id']])
        self.assertEqual((self.shown(fid)['task_id'],self.shown(fid)['version_ids']),(t['id'],[version['version_id']]))
        self.rejected(lambda:fl.link(self.f.path,self.f.rev,fid,task_id=other['id']));self.rejected(lambda:fl.link(self.f.path,self.f.rev,fid,version_id='V-missing'))
        self.rejected(lambda:fl.link(self.f.path,self.f.rev,fid))
        loose=self.start('opening','没有关联任务的一条')['flow_id']
        self.assertIn('先关联任务',self.rejected(lambda:fl.link(self.f.path,self.f.rev,loose,version_id=version['version_id'])))
        self.rejected(lambda:fl.link(self.f.path,self.f.rev,loose,task_id='TASK-missing'))
        fl.link(self.f.path,self.f.rev,loose,task_id=other['id']);self.assertEqual(self.stored(loose)['task_id'],other['id'])
        state=self.f.state;find(state['flows'],loose)['version_ids']=[version['version_id']];self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))

    @covers('FLOW07','R027')
    def test_schema_guards_every_commit_path(self):
        """A direct commit cannot rewrite or delete a saved result, change a flow's identity, rhythm or stations, reopen a closed flow, skip a version number, point past the last station or store a malformed block."""
        fid=self.start()['flow_id'];self.save(fid,blocks=[ITEMS]);self.save(fid,blocks=[TABLE])
        def commit(change,code=None):
            state=self.f.state;change(find(state['flows'],fid),state);return self.rejected(lambda:st.commit(self.f.path,state,self.f.rev),code)
        self.assertIn('追加',commit(lambda f,s:f['results'][0]['blocks'][0]['items'][0].update(text='改写历史')))
        commit(lambda f,s:f['results'].pop());commit(lambda f,s:f['results'].reverse())
        for key,value in (('module','marketing'),('title','换个标题'),('rhythm','once'),('stations',[dict(n=1,name='只剩一站')]),('created_at',now())):commit(lambda f,s:f.update({key:value}))
        commit(lambda f,s:s['flows'].remove(f))
        commit(lambda f,s:f.update(current=8));commit(lambda f,s:f.update(current=0));commit(lambda f,s:f.update(state='done'));commit(lambda f,s:f.update(ended_at=now()))
        commit(lambda f,s:f.update(state='done',ended_at=now(),waiting=True))
        extra=dict(id=uid('RES'),station=1,version=5,blocks=[ITEMS],drafted_by='host',created_at=now())
        commit(lambda f,s:f['results'].append(dict(extra)));commit(lambda f,s:f['results'].append({**extra,'version':3,'station':9}))
        commit(lambda f,s:f['results'].append({**extra,'version':3,'drafted_by':'user'}));commit(lambda f,s:f['results'].append({**extra,'version':3,'blocks':[dict(type='items',items=[])]}))
        commit(lambda f,s:f['results'].append({**extra,'version':3,'id':f['results'][0]['id']}))
        commit(lambda f,s:f.update(task_id='TASK-missing'));commit(lambda f,s:f.update(owner='someone'))
        state=self.f.state;find(state['flows'],fid)['results'].append({**extra,'version':3});st.commit(self.f.path,state,self.f.rev)
        self.assertEqual([r['version'] for r in self.stored(fid)['results']],[1,2,3])
        fl.end(self.f.path,self.f.rev,fid)
        self.assertIn('已结束',commit(lambda f,s:f.update(state='active',ended_at=None)));commit(lambda f,s:f.update(updated_at=now()))

    @covers('FLOW08','R010')
    def test_workspace_written_before_flows_gains_them_by_migrate(self):
        """A 0.3 workspace written before flows existed is refused with the missing collection named; migrate adds it empty and keeps every record; new blank records and the packaged template carry it."""
        self.f.fact();chain=sorted((self.f.path/'records').glob('rev_*.json'));previous=None
        for snapshot in chain:
            data=read_json(snapshot);data.pop('flows')
            data['parent_hash']=digest(previous) if previous else None;write_json(snapshot,data);previous=data
        message=self.rejected(lambda:st.workspace(self.f.path),6);self.assertIn('flows',message);self.assertIn('migrate',message)
        self.rejected(lambda:self.start(),6)
        preview=migration.migrate(self.f.path);self.assertEqual((preview['from_schema'],preview['will_add']['collections']),('0.3',['flows']))
        migration.migrate(self.f.path,True);state=self.f.state
        self.assertEqual((state['flows'],state['facts']),([],previous['facts']))
        self.assertEqual(self.start()['readback']['saved'],True)
        self.assertEqual(st.blank('x')['flows'],[])
        template=(SKILL/'assets/blank-record.json').read_bytes()
        self.assertEqual(json.loads(template)['flows'],[]);self.assertEqual(template.count(b'\r\n'),template.count(b'\n'))

    @covers('FLOW09','R028')
    def test_command_line(self):
        """flow start / save-station / advance / wait / link / end / list / show from the command line, with the flags the workbench page probes for."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        def rev():return str(self.f.rev)
        code,error=run('flow','start','--module','ip','--title','第一次涨价怎么跟老客人说','--rhythm','once','--expected-revision',rev())
        self.assertEqual((code,error['ok']),(6,False))
        code,out=run('flow','start','--module','ip','--title','第一次涨价怎么跟老客人说','--expected-revision',rev())
        self.assertEqual(code,0,out);fid=out['result']['flow_id'];self.assertEqual(out['persistence_receipt']['readback_ok'],True)
        blocks=Path(self.tmp.name)/'第一站 成果.json';write_json(blocks,dict(blocks=[ITEMS,TABLE,LINKS]))
        code,out=run('flow','save-station','--id',fid,'--station','1','--input',str(blocks),'--expected-revision',rev());self.assertEqual((code,out['result']['version']),(0,1))
        code,out=run('flow','save-station','--id',fid,'--input',str(blocks),'--expected-revision',rev());self.assertEqual((code,out['result']['station'],out['result']['version']),(0,1,2))
        code,error=run('flow','save-station','--id',fid,'--station','3','--input',str(blocks),'--expected-revision',rev());self.assertEqual(code,2)
        code,out=run('flow','advance','--id',fid,'--expected-revision',rev());self.assertEqual((code,out['result']['current']),(0,2))
        code,out=run('flow','wait','--id',fid,'--expected-revision',rev());self.assertEqual((code,out['result']['waiting']),(0,True))
        code,listed=run('flow','list');self.assertEqual(code,0);self.assertEqual(list(listed),['flows','active_count','total'])
        self.assertEqual([(x['id'],x['current'],x['total'],x['waiting']) for x in listed['flows']],[(fid,2,7,True)])
        code,shown=run('flow','show','--id='+fid);self.assertEqual(code,0);self.assertEqual(list(shown),['flow'])
        self.assertEqual((shown['flow']['stations'][0]['blocks'],shown['flow']['stations'][1]['waiting']),([ITEMS,TABLE,LINKS],True))
        code,stale=run('flow','advance','--id',fid,'--to','3','--expected-revision','0');self.assertEqual(code,3)
        task=self.f.task()
        code,out=run('flow','link','--id',fid,'--task-id',task['id'],'--expected-revision',rev());self.assertEqual((code,out['result']['task_id']),(0,task['id']))
        code,out=run('flow','end','--id',fid,'--abandon','--expected-revision',rev());self.assertEqual((code,out['result']['state']),(0,'abandoned'))
        self.assertEqual(run('flow','list')[1]['flows'],[]);self.assertEqual(len(run('flow','list','--all')[1]['flows']),1)
        code,error=run('flow','show','--id','FLOW-missing');self.assertEqual((code,error['ok']),(2,False))
        for action,flags in (('list',['--all']),('show',['--id','--all-versions']),('start',['--module','--title','--rhythm','--quote','--via','--task-id','--station','--expected-revision']),('save-station',['--id','--station','--input']),('advance',['--id','--to']),('wait',['--id','--clear']),('end',['--id','--abandon'])):
            proc=subprocess.run(cli+['flow',action,'--help'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0)
            for flag in flags:self.assertIn(flag,proc.stdout,(action,flag))

if __name__=='__main__':unittest.main(verbosity=2)

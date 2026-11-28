"""R-016: platform profiles. One positioning, one versioned profile per platform; context carries it or says it is missing; method cards follow the platform's knowledge route."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,permission,st,sc,iv,pf,rt,wf,privacy,WorkbenchError
from common import uid,now,read_json,write_json,find,digest
import platform_service as ps
import learning_service as lr

QUOTE='这份档案可以，就按这个来。'

def fields(**changes):
    f=dict(audience_slice='准备读研的大三大四学生，刷到时正在焦虑选校',tone_shift='比平时更口语，句子更短',
           format=dict(content_form='图文笔记',length='正文600字以内',title_style='不超过20字，点明人群和问题',cover='一张对比图加一行大字',script_structure='开头、步骤、依据、结尾'),
           cta_habits='结尾请读者保存清单',forbidden=['不承诺录取结果'],cadence='每周两篇')
    f.update(changes);return f

def tree(path):
    path=Path(path)
    return {p.relative_to(path).as_posix():(p.read_bytes() if p.is_file() else None) for p in sorted(path.rglob('*'))}

class PlatformProfile(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-platform-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'平台档案 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def save(self,platform='xhs',quote=QUOTE,via=None,**changes):
        return ps.save(self.f.path,self.f.rev,platform,fields(**changes),quote,via)['result']
    def context(self,platform,task_type='writing',**kw):return rt.context(self.f.path,platform,'trust',task_type=task_type,**kw)
    def rules(self,platform):return [p['rule'] for p in rt.context(self.f.path,platform,'trust')['active_preferences']]
    def task(self,platform='douyin'):return wf.start(self.f.path,self.f.rev,dict(task_type='writing',mode=None,platform=platform,purpose='trust'))['result']
    def stored_task(self,identifier):return find(self.f.state['tasks'],identifier)

    @covers('PLAT01','R016')
    def test_platform_names_have_one_spelling(self):
        """xhs, 小红书 and xiaohongshu are one platform, 推特 and twitter are X; the five platforms are listed; a preference filed under one spelling is read under the others; an unknown platform gets no profile."""
        spelled=dict(小红书=('xhs','小红书','XiaoHongShu',' 小红薯 '),X=('x','X','twitter',' 推特 '),视频号=('视频号','channels','微信视频号'),朋友圈=('朋友圈','moments','pyq'),抖音=('抖音','douyin','DOUYIN'))
        for name,forms in spelled.items():
            for form in forms:self.assertEqual(sc.canonical_platform(form),name,form)
        self.assertIsNone(sc.canonical_platform('bilibili'));self.assertEqual(sc.platform_name(' bilibili '),'bilibili')
        listed=ps.listing(self.f.path)
        self.assertEqual([p['platform'] for p in listed['platforms']],['小红书','抖音','视频号','X','朋友圈'])
        self.assertEqual(([p['key'] for p in listed['platforms']],listed['confirmed_count']),(['xhs','douyin','channels','x','moments'],0))
        message=self.rejected(lambda:ps.show(self.f.path,'bilibili'));self.assertIn('小红书',message);self.assertIn('bilibili',message)
        pf.add_preference(self.f.path,self.f.rev,dict(rule='标题不用感叹号',quote='以后小红书标题都不用感叹号。',platform='xhs'))
        pf.add_preference(self.f.path,self.f.rev,dict(rule='不带话题标签',quote='推特和朋友圈都不带话题标签。',platform=['推特','朋友圈']))
        for form in ('xhs','小红书','XHS','xiaohongshu'):self.assertEqual(self.rules(form),['标题不用感叹号'],form)
        for form in ('X','twitter','moments','微信朋友圈'):self.assertEqual(self.rules(form),['不带话题标签'],form)
        for form in ('douyin','视频号','bilibili'):self.assertEqual(self.rules(form),[],form)
        self.assertTrue(st.scope_matches('xhs','小红书',True));self.assertFalse(st.scope_matches('xhs','小红书'))

    @covers('PLAT02','R016')
    @covers('R041')
    def test_init_reads_a_long_positioning_whole(self):
        """R-041: a confirmed positioning longer than the context budget still gives platform init its starting values (feasibility included) instead of a KeyError; nothing is written."""
        position=self.f.position();long=copy.deepcopy(position)
        long.update(id=uid('POS'),previous_id=position['id'],profile_revision=self.f.state['profile_revision'])
        long['fields'].update(difference='明确材料与判断过程。'*800,feasibility='单机位口播，偶尔外拍')
        pf.append(self.f.path,self.f.rev,'positionings',long);confirming=self.f.confirm('positioning',long['id']);pf.confirm_positioning(self.f.path,self.f.rev,long['id'],confirming['id'])
        revision=self.f.rev
        for name in ('xhs','小红书'):
            out=ps.init(self.f.path,name)
            self.assertTrue(out['positioning'])
            self.assertEqual(out['suggested_defaults']['audience_slice'],dict(value='本科生',basis='positioning',source=long['id']))
            self.assertEqual(out['suggested_defaults']['forbidden']['source'],long['id'])
        self.assertEqual(self.f.rev,revision)

    def test_init_asks_and_suggests_without_writing(self):
        """platform init writes nothing: it returns the questions to ask, starting values traced to the positioning or the platform's method document, and what still has no answer; 视频号 says its methods are borrowed, X says it has none."""
        bare=ps.init(self.f.path,'xhs')
        self.assertIsNone(bare['positioning']);self.assertIn('audience_slice',bare['unanswered']);self.assertNotIn('audience_slice',bare['suggested_defaults'])
        self.assertIn('forbidden',bare['unanswered']);self.assertEqual(bare['input_template']['forbidden'],[])
        position=self.f.position();confirming=self.f.confirm('positioning',position['id']);pf.confirm_positioning(self.f.path,self.f.rev,position['id'],confirming['id'])
        before=tree(self.f.path);revision=self.f.rev
        out=ps.init(self.f.path,'xhs')
        self.assertEqual(tree(self.f.path),before);self.assertEqual(self.f.rev,revision)
        self.assertEqual((out['platform'],out['key'],out['writes_nothing'],out['existing_profile']),('小红书','xhs',True,None))
        self.assertEqual([q['field'] for q in out['questions']],['audience_slice','tone_shift','format','cta_habits','forbidden','cadence'])
        self.assertTrue(all('小红书' in q['question'] for q in out['questions']))
        self.assertEqual(out['suggested_defaults']['audience_slice'],dict(value='本科生',basis='positioning',source=position['id']))
        self.assertEqual(out['suggested_defaults']['forbidden'],dict(value=['不提供保录承诺'],basis='positioning',source=position['id']))
        title=out['suggested_defaults']['format.title_style'];self.assertEqual((title['basis'],title['source']),('platform_method','M02'));self.assertIn('20字',title['value'])
        self.assertIn('tone_shift',out['unanswered']);self.assertNotIn('tone_shift',out['suggested_defaults']);self.assertNotIn('forbidden',out['unanswered'])
        template=out['input_template']
        self.assertEqual((template['audience_slice'],template['tone_shift'],template['format']['title_style']),('本科生','',title['value']))
        self.assertEqual(template['knowledge_route'],dict(documents=['M02'],borrowed_from=None,note=''))
        self.assertTrue(out['method_cards']);self.assertTrue(all(c['document_id']=='M02' and c['read'] is False for c in out['method_cards']))
        self.assertIn('platform save --platform 小红书',out['next_action'])
        self.assertIn('tone_shift',self.rejected(lambda:ps.save(self.f.path,self.f.rev,'xhs',template,'好')))
        channels=ps.init(self.f.path,'视频号')
        self.assertEqual(channels['knowledge_route'],dict(documents=['M04','M05'],borrowed_from='抖音',note='借用抖音方法，受众不同'))
        self.assertEqual(channels['suggested_defaults']['format.script_structure']['basis'],'borrowed_method')
        self.assertTrue(any('借用抖音方法，受众不同' in n for n in channels['notes']));self.assertEqual({c['document_id'] for c in channels['method_cards']},{'M04','M05'})
        x=ps.init(self.f.path,'推特')
        self.assertEqual((x['platform'],x['method_cards'],x['knowledge_route']['documents']),('X',[],[]))
        self.assertEqual({v['basis'] for v in x['suggested_defaults'].values()},{'positioning'})
        self.assertTrue(any('靠本人确认和收藏箱积累' in n for n in x['notes']));self.assertIn('tone_shift',x['unanswered'])
        self.assertEqual(tree(self.f.path),before)

    @covers('PLAT03','R016')
    def test_save_needs_own_words_and_keeps_versions(self):
        """platform save needs the person's confirming words and every field; it records the confirmation and version 1; saving again appends version 2 and leaves version 1 as it was."""
        before=self.f.state;raw=sorted(p.name for p in (self.f.path/'raw').glob('*'))
        self.rejected(lambda:ps.save(self.f.path,self.f.rev,'xhs',fields()),6)
        self.rejected(lambda:ps.save(self.f.path,self.f.rev,'xhs',fields(),'   '),6)
        self.assertIn('tone_shift',self.rejected(lambda:self.save(tone_shift=' ')))
        self.assertIn('format.cover',self.rejected(lambda:self.save(format=dict(content_form='图文',length='短',title_style='短',script_structure='三段'))))
        self.rejected(lambda:self.save(nickname='多余字段'));self.rejected(lambda:self.save(forbidden='不承诺结果'))
        self.rejected(lambda:self.save(knowledge_route=dict(documents=['M99'],borrowed_from=None,note='')))
        self.rejected(lambda:self.save('bilibili'));self.rejected(lambda:ps.save(self.f.path,self.f.rev,'xhs',dict(fields(),platform='抖音'),QUOTE))
        self.assertEqual(self.f.state,before);self.assertEqual(sorted(p.name for p in (self.f.path/'raw').glob('*')),raw)
        first=self.save();state=self.f.state
        self.assertEqual((first['platform'],first['version'],first['previous_id'],first['confirmed_via']),('小红书',1,None,'chat'))
        row=find(state['platform_profiles'],first['profile_id']);turn=find(state['raw_turns'],first['confirmation_turn_id'])
        self.assertEqual(first['profile'],row);self.assertEqual(row['fields']['knowledge_route'],dict(documents=['M02'],borrowed_from=None,note=''))
        self.assertEqual((turn['kind'],turn['raw_text'],turn['confirmation'],turn['via']),('review_confirmation',QUOTE,dict(action='platform_profile',target_id=row['id']),'chat'))
        self.assertEqual(read_json(self.f.path/first['raw_file']),turn)
        back=first['readback'];self.assertEqual((back['profile_saved'],back['is_current'],back['confirmation_saved'],back['raw_file_matches'],back['confirmed_by']),(True,True,True,True,QUOTE))
        second=ps.save(self.f.path,self.f.rev,'小红书',dict(fields=fields(tone_shift='更克制，少用感叹'),quote='语气改克制一点，其他不变。'),via='workbench')['result']
        self.assertEqual((second['version'],second['previous_id'],second['confirmed_via'],second['readback']['versions_kept']),(2,first['profile_id'],'workbench',[first['profile_id'],second['profile_id']]))
        state=self.f.state;self.assertEqual(state['platform_profiles'][0],row);self.assertEqual(st.platform_profile(state,'xhs')['id'],second['profile_id'])
        shown=ps.show(self.f.path,'xhs')
        self.assertEqual((shown['status'],shown['profile']['id'],shown['profile']['fields']['tone_shift']),('confirmed',second['profile_id'],'更克制，少用感叹'))
        self.assertEqual([(v['version'],v['is_current'],v['confirmed_via']) for v in shown['versions']],[(1,False,'chat'),(2,True,'workbench')])
        self.assertEqual(ps.show(self.f.path,'小红书',True)['versions'][0]['fields']['tone_shift'],'比平时更口语，句子更短')
        listed={p['platform']:(p['has_profile'],p['version']) for p in ps.listing(self.f.path)['platforms']}
        self.assertEqual((listed['小红书'],listed['抖音']),((True,2),(False,None)))
        again=ps.init(self.f.path,'xhs')['existing_profile'];self.assertEqual((again['version'],again['fields']['tone_shift']),(2,'更克制，少用感叹'))

    @covers('PLAT04','R016')
    def test_schema_guards_every_commit_path(self):
        """A profile row cannot be committed without its own confirmation, under a non-canonical or unknown platform name, with a version gap or a route to a document that does not exist; an earlier version cannot be rewritten."""
        first=self.save()
        state=self.f.state;state['platform_profiles'][0]['fields']['cadence']='每天';self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        state=self.f.state;state['platform_profiles']=[];self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        pid=uid('PLAT')
        def attempt(confirmation_ref,**changes):
            state=self.f.state;row=copy.deepcopy(state['platform_profiles'][0])
            row.update(id=pid,version=2,previous_id=first['profile_id'],confirmation_ref=confirmation_ref,created_at=now());row.update(changes)
            state['platform_profiles'].append(row);return st.commit(self.f.path,state,self.f.rev)
        self.rejected(lambda:attempt(first['confirmation_turn_id']),6)
        self.rejected(lambda:attempt('TURN-missing'),6)
        confirming=self.f.confirm('platform_profile',pid)
        for bad in (dict(platform='xhs'),dict(platform='bilibili'),dict(version=3),dict(version=1),dict(previous_id=None),dict(platform='抖音'),dict(id='P-wrong-prefix'),
                    dict(fields=fields(knowledge_route=dict(documents=['M99'],borrowed_from=None,note=''))),dict(fields=fields(knowledge_route=dict(documents=['M02'],borrowed_from='小红书',note=''))),
                    dict(fields=fields(tone_shift='',knowledge_route=dict(documents=[],borrowed_from=None,note=''))),dict(positioning_id='POS-missing')):
            self.rejected(lambda:attempt(confirming['id'],**bad))
        self.assertEqual(len(self.f.state['platform_profiles']),1)
        attempt(confirming['id']);self.assertEqual([p['version'] for p in self.f.state['platform_profiles']],[1,2])

    @covers('PLAT05','R016')
    def test_context_carries_profile_or_says_it_is_missing(self):
        """context names the missing profile and the platform init step; once confirmed it carries the profile and pointers to what was filed under that platform; a private fact does not ride along in the profile."""
        missing=self.context('xhs')['platform_profile']
        self.assertEqual((missing['status'],missing['platform']),('missing','小红书'));self.assertIn('platform init --platform 小红书',missing['next_action'])
        other=self.context('bilibili');self.assertEqual((other['platform_profile']['status'],other['platform_materials']),('unregistered',None))
        saved=self.save()
        carried=self.context('小红书')['platform_profile']
        self.assertEqual((carried['status'],carried['id'],carried['version'],carried['fields']),('confirmed',saved['profile_id'],1,saved['profile']['fields']))
        self.assertIn('platform_exceptions',carried['inherit_rule']);self.assertEqual(self.context('douyin')['platform_profile']['status'],'missing')
        small=self.context('xhs',budget=1024)
        self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),1024)
        self.assertEqual((small['platform_profile']['status'],small['platform_profile']['id'],small['platform_profile']['fields'],small['platform_profile']['truncated']),('confirmed',saved['profile_id'],None,True))
        self.assertIn('platform show',small['platform_profile']['next_action'])
        mine=pf.add_preference(self.f.path,self.f.rev,dict(rule='标题不用感叹号',quote='以后小红书标题都不用感叹号。',platform='xhs'))['result']['preference_id']
        pf.add_preference(self.f.path,self.f.rev,dict(rule='不写夸张承诺',quote='所有平台都不写夸张承诺。'))
        lid=uid('LRN');turn=self.f.turn('收藏这条，只给我自己参考。',public=False,kind='review_confirmation',confirmation_value=dict(action='save_learning',target_id=lid))
        lr.save(self.f.path,self.f.rev,dict(id=lid,kind='work',title='小红书清单体拆解',source_text='先给结论，再列五条清单，每条一句话说明为什么，最后请读者保存。',access_mode='user_supplied',summary='清单体图文的结构。',mechanisms=['结论前置','五条清单'],platform='xiaohongshu',confirmation_ref=turn['id']))
        materials=self.context('xhs')['platform_materials']
        self.assertEqual((materials['platform'],materials['preferences'],[x['id'] for x in materials['learnings']],materials['counts']['preferences'],materials['counts']['learnings']),('小红书',[mine],[lid],1,1))
        elsewhere=self.context('douyin')['platform_materials'];self.assertEqual((elsewhere['preferences'],elsewhere['learnings']),([],[]))
        self.assertEqual(sorted(self.rules('小红书')),['不写夸张承诺','标题不用感叹号'])
        secret='只告诉过工作台的合成私事ZQ7731';self.f.fact(secret,public=False)
        self.save(forbidden=[secret])
        withheld=self.context('xhs')
        self.assertIsNone(withheld['platform_profile']['fields']);self.assertIn('withheld',withheld['platform_profile']);self.assertNotIn(secret,json.dumps(withheld,ensure_ascii=False))

    @covers('PLAT06','R016')
    def test_method_cards_follow_the_platform_route(self):
        """小红书 reads 02, 抖音 04 and 05, 视频号 borrows 04 and 05 and says so, 朋友圈 reads 06, X has no method document and says so; search and bundle use the same route; a confirmed profile's own route wins. (The teacher's packages, A-, join by task type on every platform and are left out of the route comparison.)"""
        def cards(platform,task_type='writing'):
            c=self.context(platform,task_type);return c['method_cards'],c['knowledge']['platform_route']
        xhs,route=cards('xhs')
        self.assertEqual(route,dict(platform='小红书',documents=['M02'],borrowed_from=None,note='',source='default'))
        self.assertEqual((xhs[0]['document_id'],xhs[0]['route']),('M02','platform'));self.assertLessEqual({c['document_id'] for c in xhs},{'M02','M03'})
        douyin,route=cards('抖音');self.assertEqual(route['documents'],['M04','M05']);self.assertEqual((douyin[0]['document_id'],douyin[0]['route']),('M04','platform'))
        channels,route=cards('视频号')
        self.assertEqual((route['borrowed_from'],route['note']),('抖音','借用抖音方法，受众不同'));self.assertEqual((channels[0]['document_id'],channels[0]['route']),('M04','borrowed'))
        moments,route=cards('朋友圈');self.assertEqual((route['documents'],moments[0]['document_id']),(['M06'],'M06'))
        x,route=cards('推特')
        self.assertEqual((route['platform'],route['documents'],route['note']),('X',[],'X没有方法文档，靠本人确认和收藏箱积累'))
        self.assertTrue(x);self.assertEqual({(c['document_id'],c['route']) for c in x},{('M03','general')})
        fallback,_=cards('xhs','storyboard');self.assertEqual({(c['document_id'],c['route']) for c in fallback},{('M05','module_fallback')})
        free,route=cards('bilibili');self.assertIsNone(route);self.assertLessEqual({c['document_id'] for c in free},{'M03','M05'})
        found=rt.search('writing','视频号','',30,self.f.path)
        self.assertEqual({c['document_id'] for c in found['candidates'] if not c['document_id'].startswith('A-')},{'M03','M04','M05'});self.assertEqual(found['platform_route']['borrowed_from'],'抖音')
        self.assertEqual({c['document_id'] for c in rt.search('writing','xhs','',30)['candidates'] if not c['document_id'].startswith('A-')},{'M02','M03'})
        method=next(m for m in rt.methods() if m['document_id']=='M04')
        rt.read(self.f.path,self.f.rev,method['id'],method['heading'],'视频号口播参考')
        self.assertIn(method['id'],[e['source_id'] for e in rt.bundle(self.f.path,'writing','视频号','trust','')['method_evidence']])
        self.assertNotIn(method['id'],[e['source_id'] for e in rt.bundle(self.f.path,'writing','小红书','trust','')['method_evidence']])
        self.save('X',knowledge_route=dict(documents=['M02'],borrowed_from='小红书',note='借用小红书图文方法，X上更短'))
        x,route=cards('x')
        self.assertEqual((route['source'],route['documents'],route['note']),('platform_profile',['M02'],'借用小红书图文方法，X上更短'));self.assertEqual((x[0]['document_id'],x[0]['route']),('M02','borrowed'))

    @covers('PLAT07','R016')
    def test_tasks_inherit_a_version_and_are_rechecked_when_it_changes(self):
        """A task and its brief record the profile version they inherit; a new version marks that platform's tasks in progress for revalidation and leaves others alone; review binds the task to the current version; a brief can list this piece's exceptions."""
        early=self.task();self.assertIsNone(early['platform_profile_id'])
        first=self.save('douyin')
        self.assertEqual(first['requires_revalidation'],[early['id']]);self.assertTrue(self.stored_task(early['id'])['requires_revalidation'])
        t,_,hook,brief=self.f.chain();elsewhere=self.task('xhs');shelved=self.task()
        self.assertEqual((self.stored_task(t['id'])['platform_profile_id'],brief['platform_profile_id'],elsewhere['platform_profile_id']),(first['profile_id'],first['profile_id'],None))
        self.assertFalse(self.stored_task(t['id'])['requires_revalidation'])
        state=self.f.state;find(state['tasks'],shelved['id'])['state']='archived';st.event(state,'task',shelved['id'],'transition',details=dict(state='archived'));st.commit(self.f.path,state,self.f.rev)
        second=self.save('抖音',tone_shift='更直接，开头不寒暄')
        self.assertEqual(sorted(second['requires_revalidation']),sorted([early['id'],t['id']]))
        self.assertTrue(self.stored_task(t['id'])['requires_revalidation'])
        self.assertFalse(self.stored_task(elsewhere['id'])['requires_revalidation']);self.assertFalse(self.stored_task(shelved['id'])['requires_revalidation'])
        carried=rt.context(self.f.path,'douyin','trust',t['id'])['platform_profile']
        self.assertEqual((carried['id'],carried['task_inherits']['profile_id'],carried['task_inherits']['is_current']),(second['profile_id'],first['profile_id'],False))
        updated=wf.brief(self.f.path,self.f.rev,t['id'],{**brief['fields'],'platform_exceptions':['这篇是合集，比档案规定的长度长']})['result']
        self.assertEqual((updated['platform_profile_id'],updated['fields']['platform_exceptions']),(second['profile_id'],['这篇是合集，比档案规定的长度长']))
        self.rejected(lambda:wf.brief(self.f.path,self.f.rev,t['id'],{**brief['fields'],'platform_exceptions':'更长'}))
        version=self.f.version(t,hook);vid=version['version_id'];text=find(self.stored_task(t['id'])['versions'],vid)['text'];confirming=self.f.confirm('approve_version',vid)
        wf.review(self.f.path,self.f.rev,t['id'],vid,dict(confirmation_event=confirming['id'],text_hash=digest(text),claims_complete=True,semantic_review_note='合成稿只有准备建议，已对照当前抖音档案核对语气。',revalidated_profile_revision=self.f.state['profile_revision']))
        done=self.stored_task(t['id']);self.assertEqual((done['platform_profile_id'],done['requires_revalidation'],done['state']),(second['profile_id'],False,'approved'))
        xhs=self.save('xhs')
        state=self.f.state;find(state['tasks'],early['id'])['platform_profile_id']=xhs['profile_id'];self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        state=self.f.state;find(state['tasks'],early['id'])['platform_profile_id']='PLAT-missing';self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))

    @covers('PLAT08','R016')
    def test_purge_removes_a_version_without_taking_tasks(self):
        """Purging a profile version removes it, later versions and its confirming words; tasks that inherited it stay and lose only the pointer; the earlier version is current again."""
        first=self.save();t=self.task('xhs');second=self.save(tone_shift='更克制');late=self.task('小红书')
        self.assertEqual((self.stored_task(t['id'])['platform_profile_id'],late['platform_profile_id']),(first['profile_id'],second['profile_id']))
        preview=privacy.purge(self.f.path,second['profile_id'])
        self.assertTrue({second['profile_id'],second['confirmation_turn_id']}<=set(preview['object_ids']))
        self.assertFalse({first['profile_id'],t['id'],late['id']}&set(preview['object_ids']))
        privacy.purge(self.f.path,second['profile_id'],True);state=self.f.state
        self.assertEqual([p['id'] for p in state['platform_profiles']],[first['profile_id']])
        self.assertEqual((self.stored_task(t['id'])['platform_profile_id'],self.stored_task(late['id'])['platform_profile_id']),(first['profile_id'],None))
        self.assertEqual(self.context('xhs')['platform_profile']['id'],first['profile_id'])
        privacy.purge(self.f.path,first['profile_id'],True);state=self.f.state
        self.assertEqual((state['platform_profiles'],len(state['tasks']),self.stored_task(t['id'])['platform_profile_id']),([],2,None))
        self.assertEqual(self.context('xhs')['platform_profile']['status'],'missing')
        self.assertEqual(self.save()['version'],1)

    @covers('PLAT09','R016')
    def test_command_line(self):
        """platform list / init / save / show from the command line, and context before and after the profile exists."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        code,listed=run('platform','list');self.assertEqual((code,[p['platform'] for p in listed['platforms']]),(0,['小红书','抖音','视频号','X','朋友圈']))
        code,context=run('context','--platform','xhs','--purpose','trust','--task-type','writing')
        self.assertEqual((code,context['platform_profile']['status']),(0,'missing'));self.assertIn('platform init --platform 小红书',context['platform_profile']['next_action'])
        code,asked=run('platform','init','--platform','xhs');self.assertEqual((code,asked['platform'],asked['writes_nothing'],len(asked['questions'])),(0,'小红书',True,6))
        path=Path(self.tmp.name)/'平台档案 输入.json';write_json(path,fields())
        code,error=run('platform','save','--platform','xhs','--input',str(path),'--expected-revision',str(self.f.rev))
        self.assertEqual((code,error['ok']),(6,False))
        code,saved=run('platform','save','--platform','xhs','--input',str(path),'--quote','就按这个来','--via','workbench','--expected-revision',str(self.f.rev))
        self.assertEqual(code,0,saved);result=saved['result']
        self.assertEqual((result['platform'],result['version'],result['confirmed_via'],result['readback']['confirmed_by']),('小红书',1,'workbench','就按这个来'))
        code,shown=run('platform','show','--platform','小红书');self.assertEqual((code,shown['status'],shown['profile']['id']),(0,'confirmed',result['profile_id']))
        code,context=run('context','--platform','小红书','--purpose','trust','--task-type','writing')
        self.assertEqual((code,context['platform_profile']['status'],context['platform_profile']['fields']['cadence']),(0,'confirmed','每周两篇'))
        code,error=run('platform','show','--platform','bilibili');self.assertEqual((code,error['ok']),(2,False))

if __name__=='__main__':unittest.main(verbosity=2)

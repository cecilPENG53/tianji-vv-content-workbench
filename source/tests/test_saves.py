"""R-013: save box. Light to put in (a nod is enough, but nothing gets in without it), findable, brought into writing as guidance only, and proposed for the learning library once it was actually used."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,permission,st,sc,iv,pf,rt,wf,privacy,migration,WorkbenchError
from common import uid,now,read_json,write_json,find,digest
import saves_service as sv
import learning_service as lr

HOOK_TEXT='别再用“大家好我是谁”开场了。前三秒先抛一个反常识的结论，再用一个具体数字接住，观众才会停下来把后面的内容看完。'
LIST_TEXT='清单体笔记的写法：标题直接说人群和问题，正文每条只讲一件事，每条后面跟一句为什么，最后请读者把清单保存下来。'
PACE_TEXT='口播节奏的要点：一句话只说一个意思，说完停半拍；重要的那句放慢，前后各留出一点空白，观众才跟得上。'
HOOK_TAGS=['题材:开头钩子','手法:反常识','情绪:好奇']

class SaveBox(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-saves-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'收藏箱 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def add(self,text=HOOK_TEXT,**data):
        data={**dict(text=text,gist='开头先抛反常识结论，再用具体数字接住',tags=list(HOOK_TAGS),quote='存'),**data}
        return sv.add(self.f.path,self.f.rev,data)['result']
    def listed(self,**kw):return [x['id'] for x in sv.listing(self.f.path,**kw)['items']]
    def brought(self,task_type,platform,query='',**kw):return rt.bundle(self.f.path,task_type,platform,'trust',query,**kw)
    def draft(self,task,hook,**data):
        data.setdefault('text',hook['text']+'先说一个和直觉相反的判断，再用身边的例子解释。')
        return wf.add_version(self.f.path,self.f.rev,task['id'],data)['result']

    @covers('SAVE01','R013')
    def test_three_light_ways_in_each_with_a_nod(self):
        """A pasted text, a link with text, and the host's account of a screenshot can each be saved with a gist, 3 to 5 tags and a short nod; the nod is recorded as a confirmation, the original is kept, and the save is personal use only."""
        before=self.f.rev
        pasted=self.add();row=find(self.f.state['saves'],pasted['save_id']);turn=find(self.f.state['raw_turns'],pasted['confirmation_turn_id'])
        self.assertEqual(self.f.rev,before+1)
        self.assertEqual((turn['kind'],turn['raw_text'],turn['confirmation'],turn['via']),('review_confirmation','存',dict(action='save_item',target_id=row['id']),'chat'))
        self.assertEqual(read_json(self.f.path/pasted['raw_file']),turn)
        self.assertEqual((row['gist'],row['access_mode'],row['viewed_scope'],row['origin'],row['platform'],row['confirmation_ref']),('开头先抛反常识结论，再用具体数字接住','user_supplied',None,None,'*',turn['id']))
        self.assertEqual(row['tags'],[dict(type='topic',value='开头钩子'),dict(type='technique',value='反常识'),dict(type='emotion',value='好奇')])
        self.assertEqual(row['permissions'],dict(store_allowed=True,use_for_personalization=True,use_in_public_content=False,consent_event_id=turn['id']))
        source=find(self.f.state['evidence'],row['evidence_id'])
        self.assertEqual((source['excerpt'],source['source_id'],source['source_type'],source['access_mode'],source['permitted_uses']),(HOOK_TEXT,row['id'],'reference_content','user_supplied',['analysis','personalization']))
        self.assertEqual((self.f.path/pasted['original_file']).read_text(encoding='utf-8'),HOOK_TEXT)
        back=pasted['readback'];self.assertEqual((back['saved'],back['confirmation_saved'],back['raw_file_matches'],back['original_saved'],back['confirmed_by'],back['confirmed_via']),(True,True,True,True,'存','chat'))
        self.assertEqual(back['permissions'],dict(store_allowed=True,use_for_personalization=True,use_in_public_content=False))
        linked=self.add(LIST_TEXT,gist='清单体：每条一件事加一句为什么',tags=['题材:清单体','手法:结论前置','平台:xhs','情绪:踏实'],origin='https://example.invalid/note/42',author_or_owner='合成账号',quote='好',via='workbench')
        row=find(self.f.state['saves'],linked['save_id'])
        self.assertEqual((row['origin'],row['author_or_owner'],row['platform'],linked['confirmed_via'],linked['readback']['confirmed_by']),('https://example.invalid/note/42','合成账号','小红书','workbench','好'))
        self.assertIn(dict(type='platform',value='小红书'),row['tags']);self.assertEqual(find(self.f.state['raw_turns'],linked['confirmation_turn_id'])['via'],'workbench')
        seen=self.add(PACE_TEXT,gist='口播一句一个意思，重点句放慢',tags=[dict(type='technique',value='口播节奏'),dict(type='topic',value='口播'),dict(type='emotion',value='从容')],platform=['douyin','视频号'],
                      access_mode='host_reported',viewed_scope='截图一张，只看到正文前三段',quote='这个好，存一下')
        row=find(self.f.state['saves'],seen['save_id']);source=find(self.f.state['evidence'],row['evidence_id'])
        self.assertEqual((row['access_mode'],row['viewed_scope'],row['platform'],source['verification_state']),('host_reported','截图一张，只看到正文前三段','抖音/视频号','host_reported'))
        self.assertIn('截图一张',source['locator'])
        self.assertEqual(len(self.f.state['saves']),3)

    @covers('SAVE02','R013')
    def test_no_nod_no_content_or_thin_labels_are_refused(self):
        """Without the person's nod nothing is saved; a link with no content, a host account with no stated scope, a missing gist, fewer than 3 or more than 5 tags, untyped tags and secrets are refused; nothing is written."""
        before=self.f.state;files=sorted(p.relative_to(self.f.path).as_posix() for p in self.f.path.rglob('*') if p.is_file())
        self.assertIn('点头',self.rejected(lambda:self.add(quote=''),6));self.rejected(lambda:self.add(quote='   '),6)
        for empty in ('','   ','https://example.invalid/post/1','看这个 https://example.invalid/a https://example.invalid/b'[4:],'www.example.invalid/x'):
            self.rejected(lambda:self.add(empty),4)
        self.rejected(lambda:self.add(access_mode='host_reported'),4);self.rejected(lambda:self.add(access_mode='host_reported',viewed_scope='  '),4)
        self.rejected(lambda:self.add(access_mode='local'),4)
        self.rejected(lambda:self.add(gist=''));self.rejected(lambda:self.add(gist='长'*(sc.SAVE_GIST_LIMIT+1)))
        for tags in ([],HOOK_TAGS[:2],HOOK_TAGS+['题材:口播','手法:数字','情绪:紧迫'],['开头钩子','反常识','好奇'],['题材:开头钩子','手法:反常识','心情:好奇'],['题材:开头钩子','题材: 开头钩子 ','手法:反常识'],['题材:','手法:反常识','情绪:好奇']):
            self.rejected(lambda:self.add(tags=tags))
        self.rejected(lambda:self.add(via='email'));self.rejected(lambda:self.add(id='S-wrong-prefix'))
        self.rejected(lambda:self.add(HOOK_TEXT+' api_key=FAKE_TEST_SECRET_0123456789'),4)
        self.assertEqual(self.f.state,before)
        self.assertEqual(sorted(p.relative_to(self.f.path).as_posix() for p in self.f.path.rglob('*') if p.is_file()),files)
        first=self.add();self.assertIn(first['save_id'],self.rejected(lambda:self.add(gist='同一段内容换个要点')))
        self.assertEqual(len(self.f.state['saves']),1)

    @covers('SAVE03','R013')
    def test_schema_guards_every_commit_path(self):
        """A save row cannot be committed without its own nod, as public, with thin tags or a foreign original; saves are append-only; someone else's content and the nod that saved it cannot become the person's own fact."""
        first=self.add();sid=uid('SAVE')
        state=self.f.state;state['saves'][0]['gist']='改写要点';self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        state=self.f.state;state['saves']=[];self.rejected(lambda:st.commit(self.f.path,state,self.f.rev))
        other=rt.ingest(self.f.path,self.f.rev,dict(source_id=sid,body=LIST_TEXT,source_type='reference_content',locator='全文',used_for='收藏箱原文',access_mode='user_supplied',permitted_uses=['analysis','personalization'],read_scope='body',store_allowed=True))['result']
        def attempt(confirmation_ref,**changes):
            state=self.f.state;row=copy.deepcopy(state['saves'][0])
            row.update(id=sid,evidence_id=other['evidence_id'],content_hash=other['content_hash'],confirmation_ref=confirmation_ref,created_at=now())
            row['permissions']={**row['permissions'],'consent_event_id':confirmation_ref};row.update(changes)
            state['saves'].append(row);return st.commit(self.f.path,state,self.f.rev)
        self.assertIn('点头',self.rejected(lambda:attempt('TURN-missing'),6))
        self.rejected(lambda:attempt(first['confirmation_turn_id']),6)
        statement=self.f.turn('这段我觉得写得好。');self.rejected(lambda:attempt(statement['id']),6)
        nod=iv.make_turn('存',dict(store_allowed=True,use_for_personalization=True,use_in_public_content=False,consent_event_id=None),kind='review_confirmation',confirmation_value=dict(action='save_item',target_id=sid))
        iv.append_turn(self.f.path,self.f.rev,nod)
        public=dict(store_allowed=True,use_for_personalization=True,use_in_public_content=True,consent_event_id=nod['id'])
        for bad,code in ((dict(permissions=public),4),(dict(tags=first['save']['tags'][:0]),None),(dict(tags=[dict(type='topic',value='开头钩子')]*3),None),(dict(tags=[dict(type='mood',value='好奇')]*3),None),
                         (dict(access_mode='host_reported'),None),(dict(evidence_id=first['evidence_id']),5),(dict(content_hash='0'*64),5),(dict(gist=' '),None),(dict(id='S-wrong-prefix'),None)):
            self.rejected(lambda:attempt(nod['id'],**bad),code)
        loud=iv.make_turn('存，这条可以公开用',permission(True),kind='review_confirmation',confirmation_value=dict(action='save_item',target_id=sid));iv.append_turn(self.f.path,self.f.rev,loud)
        self.assertIn('仅个人使用',self.rejected(lambda:attempt(loud['id'],permissions={**public,'consent_event_id':loud['id']}),4))
        self.assertEqual(len(self.f.state['saves']),1)
        attempt(nod['id']);self.assertEqual([x['id'] for x in self.f.state['saves']],[first['save_id'],sid])
        for source in (first['evidence_id'],first['confirmation_turn_id']):
            fact=dict(id=uid('F'),kind='experience',section='经历与能力',text='我总结过反常识开头的写法。',status='confirmed',source_refs=[source],valid_from=None,valid_to=None,permissions=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None),previous_id=None,extensions={})
            self.rejected(lambda:pf.append(self.f.path,self.f.rev,'facts',fact))
        self.assertFalse(self.f.state['facts'])

    @covers('SAVE04','R013')
    def test_list_and_show_answer_what_was_saved(self):
        """saves list finds entries by words, tags and platform (any spelling), newest first or best match first; saves show returns the original text and the nod that saved it."""
        hook=self.add()
        note=self.add(LIST_TEXT,gist='清单体：每条一件事加一句为什么',tags=['题材:清单体','手法:结论前置','平台:小红书'],origin='https://example.invalid/note/42')
        pace=self.add(PACE_TEXT,gist='口播一句一个意思，重点句放慢',tags=['手法:口播节奏','题材:口播','平台:抖音','情绪:从容'])
        everything=sv.listing(self.f.path)
        self.assertEqual(([x['id'] for x in everything['items']],everything['count'],everything['total'],everything['active_count']),([pace['save_id'],note['save_id'],hook['save_id']],3,3,3))
        item=everything['items'][2]
        self.assertEqual((item['gist'],item['tags'],item['platform'],item['use_count'],item['suggest_promote'],item['active']),('开头先抛反常识结论，再用具体数字接住',HOOK_TAGS,'*',0,False,True))
        asked=sv.listing(self.f.path,'我收藏过关于开头钩子的东西吗')
        self.assertEqual(asked['items'][0]['id'],hook['save_id']);self.assertIn('钩子',asked['items'][0]['match']['matched'])
        self.assertEqual(self.listed(query='保存清单'),[note['save_id']])
        self.assertEqual(self.listed(query='完全无关的量子力学'),[])
        self.assertEqual((self.listed(tags=['钩子']),self.listed(tags=['题材:清单体']),self.listed(tags=['手法:口播节奏','情绪:从容']),self.listed(tags=['题材:口播节奏'])),([hook['save_id']],[note['save_id']],[pace['save_id']],[]))
        for form in ('xhs','小红书','xiaohongshu'):self.assertEqual(self.listed(platform=form),[note['save_id'],hook['save_id']],form)
        self.assertEqual(self.listed(platform='douyin',tags=['平台:抖音']),[pace['save_id']])
        self.assertEqual(self.listed(query='开头',platform='抖音'),[hook['save_id']])
        shown=sv.show(self.f.path,note['save_id'])
        self.assertEqual((shown['text'],shown['origin'],shown['confirmation']['confirmed_by'],shown['confirmation']['confirmed_via'],shown['rule']),(LIST_TEXT,'https://example.invalid/note/42','存','chat',sv.RULE))
        self.assertEqual(shown['tag_details'][2],dict(type='platform',value='小红书'))
        self.assertIn('SAVE-missing',self.rejected(lambda:sv.show(self.f.path,'SAVE-missing')))
        privacy.disable(self.f.path,self.f.rev,'saves',pace['save_id'])
        self.assertEqual(self.listed(),[note['save_id'],hook['save_id']]);self.assertEqual(len(self.listed(include_inactive=True)),3)
        self.assertEqual(sv.listing(self.f.path)['active_count'],2)

    @covers('SAVE05','R013')
    def test_bundle_brings_a_few_relevant_saves_as_guidance(self):
        """knowledge bundle brings at most three saves chosen by platform, tags and word overlap, names each save, marks them guidance only and keeps them inside their share of the knowledge budget alongside learnings and methods."""
        hook=self.add()
        note=self.add(LIST_TEXT,gist='清单体：每条一件事加一句为什么',tags=['题材:清单体','手法:结论前置','平台:小红书'])
        pace=self.add(PACE_TEXT,gist='口播一句一个意思，重点句放慢',tags=['手法:口播节奏','题材:口播','平台:抖音'])
        hooks=self.brought('hooks','douyin')
        self.assertEqual([x['source_id'] for x in hooks['saves']],[hook['save_id'],pace['save_id']])
        row=hooks['saves'][0]
        self.assertEqual((row['usage'],row['gist'],row['tags'],row['use_count'],row['suggest_promote']),('guidance_only','开头先抛反常识结论，再用具体数字接住',HOOK_TAGS,0,False))
        self.assertIn('模块:钩子',row['match_reason']);self.assertIn('平台:抖音',hooks['saves'][1]['match_reason']);self.assertTrue(row['excerpt'] and row['excerpt'] in HOOK_TEXT)
        self.assertEqual(hooks['saves_rule'],sv.RULE);self.assertIn('save_refs',hooks['saves_next_action'])
        self.assertLessEqual(hooks['actual_characters']['saves'],hooks['target_budgets']['saves'])
        self.assertEqual(hooks['actual_characters']['saves'],len(json.dumps(hooks['saves'],ensure_ascii=False)))
        self.assertEqual([x['source_id'] for x in self.brought('writing','小红书','清单怎么写')['saves']],[note['save_id']])
        self.assertEqual([x['source_id'] for x in self.brought('writing','xhs','反常识的结论')['saves']],[hook['save_id'],note['save_id']])
        nothing=self.brought('review','视频号','完全无关的量子力学');self.assertEqual(nothing['saves'],[]);self.assertNotIn('saves_rule',nothing)
        for i in range(3):self.add(HOOK_TEXT+f'（合成补充{i}）',gist=f'开头钩子的第{i}种写法',tags=['题材:开头钩子','手法:提问','情绪:好奇'])
        crowded=self.brought('hooks','douyin','开头钩子')
        self.assertEqual(len(crowded['saves']),3);self.assertLessEqual(crowded['actual_characters']['saves'],crowded['target_budgets']['saves'])
        tight=self.brought('hooks','douyin','开头钩子',budget=4000)
        self.assertLessEqual(len(json.dumps(tight,ensure_ascii=False)),4000);self.assertLessEqual(tight['actual_characters']['saves'],tight['target_budgets']['saves']);self.assertTrue(tight['saves'])
        lid=uid('LRN');turn=self.f.turn('收藏这条，只给我自己参考。',public=False,kind='review_confirmation',confirmation_value=dict(action='save_learning',target_id=lid))
        lr.save(self.f.path,self.f.rev,dict(id=lid,kind='work',title='提问式开头拆解',source_text='先问一个观众正在纠结的问题，再给出判断标准，最后说自己的选择。',access_mode='user_supplied',summary='提问式开头。',mechanisms=['先问后答'],task_types=['hooks'],platform='douyin',confirmation_ref=turn['id']))
        method=next(m for m in rt.methods() if m['document_id']=='M04' and '开头' in m['heading']);rt.read(self.f.path,self.f.rev,method['id'],method['heading'],'钩子方法')
        mixed=self.brought('hooks','douyin','开头钩子')
        self.assertTrue(mixed['saves'] and mixed['learnings'] and mixed['method_evidence'])
        actual=mixed['actual_characters'];self.assertLessEqual(actual['saves']+actual['learnings']+actual['knowledge'],mixed['target_budgets']['knowledge'])
        privacy.disable(self.f.path,self.f.rev,'saves',pace['save_id'])
        self.assertNotIn(pace['save_id'],[x['source_id'] for x in self.brought('hooks','douyin')['saves']])
        materials=rt.context(self.f.path,'xhs','trust')['platform_materials']
        self.assertEqual((materials['saves'],materials['counts']['saves']),([dict(id=note['save_id'],gist='清单体：每条一件事加一句为什么')],1))
        self.assertEqual(rt.context(self.f.path,'抖音','trust')['platform_materials']['saves'],[])

    @covers('SAVE06','R013')
    def test_copy_gate_covers_saved_originals(self):
        """A draft that repeats 24 or more consecutive characters of a saved original is blocked like any guidance-only source; borrowing the idea in one's own words is not."""
        self.add();t,_,hook,_=self.f.chain()
        copied=self.draft(t,hook,text=hook['text']+HOOK_TEXT[14:44])['validation']['blockers']
        self.assertTrue(any('逐字搬用' in b for b in copied))
        own=self.draft(t,hook)['validation']['blockers']
        self.assertFalse(any('逐字搬用' in b for b in own))

    @covers('SAVE07','R013')
    def test_used_saves_are_counted_and_proposed_for_the_learning_library(self):
        """A saved version records the saves it drew on; a save used at least once is marked suggest_promote in saves list and bundle with the learning save step; promotion still needs the breakdown and the person's own confirmation."""
        saved=self.add();sid=saved['save_id'];t,_,hook,_=self.f.chain()
        self.assertEqual((saved['save']['use_count'],saved['save']['suggest_promote']),(0,False));self.assertNotIn('promote_next_action',saved['save'])
        self.assertIn('SAVE-missing',self.rejected(lambda:self.draft(t,hook,save_refs=['SAVE-missing'])))
        self.assertIn('列表',self.rejected(lambda:self.draft(t,hook,save_refs=sid)))
        first=self.draft(t,hook,save_refs=[sid,sid])
        used=first['saves_used'][0];self.assertEqual((used['id'],used['use_count'],used['suggest_promote']),(sid,1,True));self.assertIn('learning save',used['promote_next_action'])
        self.assertEqual(find(find(self.f.state['tasks'],t['id'])['versions'],first['version_id'])['save_refs'],[sid])
        plain=self.draft(t,hook,text=hook['text']+'这一版没有参考收藏。');self.assertNotIn('saves_used',plain)
        listing=sv.listing(self.f.path);item=listing['items'][0]
        self.assertEqual((item['use_count'],item['used_in'],item['suggest_promote'],listing['suggest_promote']),(1,[dict(task_id=t['id'],version_id=first['version_id'])],True,[sid]))
        self.assertIn('"from_save":"'+sid+'"',item['promote_next_action']);self.assertIn('不会自动完成',item['promote_next_action'])
        bundle=self.brought('hooks','douyin');row=bundle['saves'][0]
        self.assertEqual((row['source_id'],row['use_count'],row['suggest_promote']),(sid,1,True));self.assertIn('learning save',bundle['saves_next_action'])
        self.draft(t,hook,text=hook['text']+'第三版又用到了这条收藏的思路。',save_refs=[sid])
        self.assertEqual(sv.show(self.f.path,sid)['use_count'],2)
        self.assertEqual(lr.listing(self.f.path)['count'],0)
        lid=uid('LRN');breakdown=dict(id=lid,kind='work',title='反常识开头拆解',summary='先给反常识结论，再用数字接住。',mechanisms=['反常识结论开头','数字承接'],task_types=['hooks'],from_save=sid)
        self.rejected(lambda:lr.save(self.f.path,self.f.rev,{**breakdown,'confirmation_ref':saved['confirmation_turn_id']}),6)
        self.assertIn('SAVE-missing',self.rejected(lambda:lr.save(self.f.path,self.f.rev,{**breakdown,'from_save':'SAVE-missing','confirmation_ref':'TURN-x'})))
        turn=self.f.turn('收藏，升成学习条目，只给我自己参考。',public=False,kind='review_confirmation',confirmation_value=dict(action='save_learning',target_id=lid))
        learned=lr.save(self.f.path,self.f.rev,{**breakdown,'confirmation_ref':turn['id']})['result']
        self.assertEqual(learned['from_save'],sid)
        self.assertEqual(find(self.f.state['evidence'],learned['source_evidence_id'])['excerpt'],HOOK_TEXT)
        after=sv.show(self.f.path,sid);self.assertEqual((after['promoted_to'],after['suggest_promote'],sv.listing(self.f.path)['suggest_promote']),(lid,False,[]))
        self.assertEqual(lr.listing(self.f.path)['learnings'][0]['from_save'],sid)
        self.assertFalse(self.brought('hooks','douyin')['saves'][0]['suggest_promote'])
        privacy.disable(self.f.path,self.f.rev,'saves',sid)
        self.rejected(lambda:self.draft(t,hook,text=hook['text']+'停用以后不能再记成用到。',save_refs=[sid]),4)

    @covers('SAVE08','R013')
    def test_purge_deletes_the_original_and_keeps_the_drafts(self):
        """privacy purge of a save removes its row, original text, nod and any learning entry made from it from every file; drafts that drew on it stay and only lose the pointer."""
        gone=self.add(origin='https://example.invalid/post/7');kept=self.add(LIST_TEXT,gist='清单体：每条一件事加一句为什么',tags=['题材:清单体','手法:结论前置','平台:小红书'])
        t,_,hook,_=self.f.chain();version=self.draft(t,hook,save_refs=[gone['save_id'],kept['save_id']])
        lid=uid('LRN');turn=self.f.turn('收藏，升成学习条目。',public=False,kind='review_confirmation',confirmation_value=dict(action='save_learning',target_id=lid))
        learned=lr.save(self.f.path,self.f.rev,dict(id=lid,kind='work',title='反常识开头拆解',summary='先给反常识结论。',mechanisms=['反常识结论开头'],from_save=gone['save_id'],confirmation_ref=turn['id']))['result']
        preview=privacy.purge(self.f.path,gone['save_id'])
        self.assertTrue({gone['save_id'],gone['evidence_id'],gone['confirmation_turn_id'],lid}<=set(preview['object_ids']))
        self.assertFalse({t['id'],kept['save_id'],kept['evidence_id']}&set(preview['object_ids']));self.assertIn(learned['note_path'],preview['knowledge_paths'])
        privacy.purge(self.f.path,gone['save_id'],True);state=self.f.state
        for path in self.f.path.rglob('*'):
            if path.is_file():
                data=path.read_bytes()
                for secret in (HOOK_TEXT,'开头先抛反常识结论，再用具体数字接住','https://example.invalid/post/7'):self.assertNotIn(secret.encode('utf-8'),data,str(path))
        self.assertEqual([x['id'] for x in state['saves']],[kept['save_id']])
        self.assertFalse(any(e['evidence_id']==gone['evidence_id'] for e in state['evidence']));self.assertFalse(any(r['id']==lid for r in state['references']))
        task=find(state['tasks'],t['id']);self.assertEqual(find(task['versions'],version['version_id'])['save_refs'],[kept['save_id']])
        self.assertEqual((self.f.path/'artifacts'/(version['version_id']+'.txt')).read_text(encoding='utf-8'),find(task['versions'],version['version_id'])['text'])
        self.rejected(lambda:sv.show(self.f.path,gone['save_id']));self.assertEqual(sv.show(self.f.path,kept['save_id'])['use_count'],1)
        self.assertEqual(sv.show(self.f.path,kept['save_id'])['text'],LIST_TEXT)

    @covers('SAVE09','R013')
    def test_workspace_written_before_the_save_box_gains_it_by_migrate(self):
        """A 0.3 workspace written before the save box existed is refused with the missing collections named; migrate adds them empty, keeps every record, and saving then works."""
        self.f.fact();path=self.f.path/'records'/f'rev_{self.f.rev:06d}.json';chain=sorted((self.f.path/'records').glob('rev_*.json'))
        previous=None
        for snapshot in chain:
            data=read_json(snapshot)
            for key in ('saves','platform_profiles'):data.pop(key)
            data['parent_hash']=digest(previous) if previous else None;write_json(snapshot,data);previous=data
        message=self.rejected(lambda:st.workspace(self.f.path),6);self.assertIn('saves',message);self.assertIn('migrate',message)
        self.rejected(lambda:self.add(),6)
        preview=migration.migrate(self.f.path);self.assertEqual((preview['from_schema'],preview['will_add']['collections']),('0.3',['platform_profiles','saves']))
        migration.migrate(self.f.path,True);state=self.f.state
        self.assertEqual((state['saves'],state['platform_profiles'],state['facts']),([],[],previous['facts']))
        self.assertEqual(self.add()['readback']['saved'],True)

    @covers('SAVE10','R013')
    def test_command_line(self):
        """saves add / list / show from the command line, the bundle that brings the save in, the version that records using it, and the promotion hint."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        code,error=run('saves','add','--expected-revision',str(self.f.rev),'--text',HOOK_TEXT,'--gist','开头先抛反常识结论','--tag','题材:开头钩子','--tag','手法:反常识','--tag','平台:抖音')
        self.assertEqual((code,error['ok']),(6,False))
        code,error=run('saves','add','--expected-revision',str(self.f.rev),'--text','https://example.invalid/only-a-link','--gist','只有链接','--tag','题材:开头钩子','--tag','手法:反常识','--tag','平台:抖音','--quote','存')
        self.assertEqual((code,error['ok']),(4,False))
        code,out=run('saves','add','--expected-revision',str(self.f.rev),'--text',HOOK_TEXT,'--gist','开头先抛反常识结论','--tag','题材:开头钩子','--tag','手法:反常识','--tag','平台:抖音','--origin','https://example.invalid/post/9','--quote','存','--via','workbench')
        self.assertEqual(code,0,out);sid=out['result']['save_id']
        self.assertEqual((out['result']['confirmed_via'],out['result']['save']['platform'],out['result']['readback']['original_saved']),('workbench','抖音',True))
        code,listed=run('saves','list','--query','开头钩子','--platform','douyin','--tag','手法:反常识')
        self.assertEqual((code,[x['id'] for x in listed['items']],listed['count']),(0,[sid],1))
        code,shown=run('saves','show','--id',sid);self.assertEqual((code,shown['text'],shown['confirmation']['confirmed_via']),(0,HOOK_TEXT,'workbench'))
        code,bundle=run('knowledge','bundle','--task-type','hooks','--platform','抖音','--purpose','trust')
        self.assertEqual((code,[x['source_id'] for x in bundle['saves']],bundle['saves'][0]['usage']),(0,[sid],'guidance_only'))
        t,_,hook,_=self.f.chain();draft=Path(self.tmp.name)/'稿件 输入.json';write_json(draft,dict(text=hook['text']+'先说一个和直觉相反的判断，再用身边的例子解释。',save_refs=[sid]))
        code,version=run('workflow','add-version','--task-id',t['id'],'--input',str(draft),'--expected-revision',str(self.f.rev))
        self.assertEqual((code,version['result']['saves_used'][0]['suggest_promote']),(0,True))
        code,listed=run('saves','list');self.assertEqual((code,listed['suggest_promote'],listed['items'][0]['use_count']),(0,[sid],1))
        code,context=run('context','--platform','douyin','--purpose','trust');self.assertEqual((code,context['platform_materials']['saves'][0]['id']),(0,sid))
        code,_=run('privacy','disable','--collection','saves','--object-id',sid,'--expected-revision',str(self.f.rev));self.assertEqual(code,0)
        self.assertEqual(run('saves','list')[1]['items'],[]);self.assertEqual(len(run('saves','list','--all')[1]['items']),1)

if __name__=='__main__':unittest.main(verbosity=2)

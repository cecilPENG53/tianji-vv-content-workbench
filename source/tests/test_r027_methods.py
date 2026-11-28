"""R-027 batch 1, the method side: five method documents rewritten from the authorised methods (props, situations, uplift, Vlog, the sixteen opening methods) are in the packaged knowledge base, routed to their task types, reach the host through context and knowledge bundle within budget without pushing other modules' cards out, and nothing in source/ names the original author or the original skill identifiers."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import SKILL,SOURCE,Fixture,covers,rt,WorkbenchError
from common import read_json,digest
import modules_service as ms

NEW_DOCS={'M07':('knowledge/07_道具设计.md','prop_design'),'M08':('knowledge/08_情境设计.md','situation_design'),'M09':('knowledge/09_内容升华.md','content_uplift'),
          'M10':('knowledge/10_Vlog设计.md','vlog_design'),'M11':('knowledge/11_开头十六法.md','hooks')}
NEW_TASKS=('prop_design','situation_design','content_uplift','vlog_design')
SIXTEEN=['不稳定状态登场','关系补全','否定性力量','社会身份敏感','动物性本能','围观与热闹','窥探','反常','特殊消息','强节奏','人间美好','新奇有趣','情绪说破','情感关系','怀旧与失去','正义与反击']
SECTION_LIMIT=2000
ORIGINAL={'M01','M02','M03','M04','M05','M06'}

def body(doc):return (SKILL/NEW_DOCS[doc][0]).read_text(encoding='utf-8')

def whitelist():
    """The package's file lists: release-files.json in the original; the derived local edition lists its skill files in package-manifest.json and its root files in distribution-files.json."""
    if (SOURCE/'release-files.json').exists():return read_json(SOURCE/'release-files.json')
    return dict(files=[r['path'] for r in read_json(SKILL/'package-manifest.json')['files']],root_files=read_json(SOURCE/'distribution-files.json')['files'])

class R027Methods(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-r027m-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'方法 合成工作区')

    @covers('R27M01','R027')
    def test_new_documents_are_indexed_whitelisted_and_credited(self):
        """M07-M11 are indexed section by section with whole-file hashes that match, every section resolves and stays small enough for the bundle, each document opens with an overview that names its sections, the files are on the release whitelist, and their ownership rows credit VVAI."""
        index=read_json(SKILL/'knowledge/index.json')['methods'];allow=set(whitelist()['files'])
        own={r['file']:r for r in read_json(SKILL/'knowledge/source-ownership.json')['local_methods']}
        for doc,(file,task) in NEW_DOCS.items():
            rows=[m for m in index if m['document_id']==doc]
            headings=[l[3:].strip() for l in body(doc).splitlines() if l.startswith('## ')]
            self.assertEqual([m['heading'] for m in rows],headings,doc);self.assertGreaterEqual(len(rows),6,doc)
            self.assertEqual([m['id'] for m in rows],[f'{doc}-{n:02d}' for n in range(1,len(rows)+1)])
            self.assertIn(file,allow);self.assertEqual(own[file]['owner'],'VVAI 调整整理');self.assertEqual(own[file]['sha256'],digest((SKILL/file).read_bytes()))
            self.assertIn('来源：VVAI 调整整理',body(doc).splitlines()[2])
            for m in rows:
                self.assertEqual((m['file'],m['platform'],m['tasks'],m['sha256']),(file,'*',[task],digest((SKILL/file).read_bytes())))
                text=rt.read_method(m['id'])['body'];self.assertLessEqual(len(text),SECTION_LIMIT,m['id'])
            overview=rt.read_method(doc+'-01')['body']
            for m in rows[1:]:self.assertIn(m['id'],overview,(doc,m['id']))
        for name in ('prop-design','situation-design','content-uplift','vlog-design'):self.assertIn(f'references/modules/{name}.md',allow)
        routes=read_json(SKILL/'knowledge/routes.json')
        for doc,(file,task) in NEW_DOCS.items():self.assertIn(doc,routes[task]['documents'])
        self.assertEqual(routes['hooks']['documents'],['M03','M04','M11']);self.assertTrue(all(any(m['id']==x for m in index) for x in routes['hooks']['featured']))
        for task in NEW_TASKS:self.assertEqual(len(routes[task]['documents']),1)

    @covers('R27M02','R027')
    def test_method_bodies_keep_the_professional_definitions_counts_and_stops(self):
        """The rewritten bodies keep each method's own definitions, numbers, deliverable shape and stop points: props three kinds of three with pros and cons and an invitation in the same turn; situations two plus two with an opening each and a crowd comparison; uplift rational lines with theory and emotional lines by position, then which to adopt; Vlog three sets, scenes in three columns, four-column shots and ten verified songs; the sixteen opening methods in their fixed order, three each, 48 in all."""
        prop=body('M07')
        for needle in ('比喻型','载体型','准备型','A1、A2、A3','C1、C2、C3','共九个','优点','缺点','同一轮主动请本人选','不排名','完整融合稿','认得出什么','能理解什么关系','为什么会在意'):self.assertIn(needle,prop)
        situation=body('M08')
        for needle in ('情境化＝人物＋行动＋对抗（关系）','方案1、2你直接对镜头、对观众说','方案3、4你和现场的人或事互动，由第三方记录','情境和目的','前因与开场','交流与拍摄关系','匹配开头','更可能吸引谁','优点','缺点','用“你”称呼创作者','十二项','全文情境化','不能冒称第三方记录'):self.assertIn(needle,situation)
        uplift=body('M09')
        for needle in ('理性金句','理论拔高','感性金句','排比','按原文顺序','采用哪些、修改哪些','完整文案','真实存在','机制链','不自动加反方'):self.assertIn(needle,uplift)
        vlog=body('M10')
        for needle in ('人物暗线','整体感觉','50个候选','选15场','A01—A50','场景｜具体内容与行动｜内心OS','行动｜景别｜视角｜语言','“客观”或“主观”','10首','不是每场10首','16:9','9:16','只问一次','选一整套','没有联网能力','不编造歌名','一个行动可以拆2—3镜','整体感觉','第一套','第三套'):self.assertIn(needle,vlog)
        self.assertIn('天机目前的安装包里没有',vlog)
        sixteen=body('M11');positions=[sixteen.index(f'{n}．{name}') for n,name in enumerate(SIXTEEN,1)]
        self.assertEqual(positions,sorted(positions))
        for needle in ('每法三个实质不同的开头，共48个候选','精准欲望词','精准关键词','“文案”“画面”两列','不评分、不排序、不推荐','逐案检查','只写场景、氛围和灯光','十六张表'):self.assertIn(needle,sixteen)
        for doc in NEW_DOCS:
            text=body(doc)
            self.assertIn('效果',text);self.assertTrue('真实证明' in text or '真实案例' in text,doc)

    @covers('R27M03','R021','R027')
    def test_context_and_bundle_bring_the_new_methods_within_budget(self):
        """context --task-type for each new module returns at most five cards from its own document, the overview first, unread and within the total budget even at 1024 characters; knowledge bundle carries the sections the host actually read and never exceeds its budget; the hooks route shows the sixteen methods' overview next to the existing opening formulas."""
        for task in NEW_TASKS:
            doc=next(d for d,(f,t) in NEW_DOCS.items() if t==task)
            for platform in ('douyin','xhs','视频号'):
                c=rt.context(self.f.path,platform,'trust',task_type=task)
                cards=c['method_cards'];self.assertTrue(cards);self.assertLessEqual(len(cards),rt.CARD_LIMIT)
                self.assertEqual(cards[0]['source_id'],doc+'-01');self.assertTrue(all(x['document_id']==doc and x['read'] is False for x in cards))
                self.assertIn('knowledge bundle --task-type '+task,c['knowledge']['next_action'])
            for budget in (1024,2000,8000):
                small=rt.context(self.f.path,'douyin','trust',task_type=task,budget=budget)
                self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),budget,(task,budget));self.assertTrue(small['method_cards'],(task,budget))
            for m in [x for x in rt.methods() if x['document_id']==doc]:rt.read(self.f.path,self.f.rev,m['id'],m['heading'],'R-027 方法读取')
            for budget in (4000,8000):
                b=rt.bundle(self.f.path,task,'douyin','trust',budget=budget)
                self.assertLessEqual(len(json.dumps(b,ensure_ascii=False)),budget,(task,budget))
                self.assertTrue(b['method_evidence'],(task,budget));self.assertTrue(all(e['source_id'].startswith(doc) for e in b['method_evidence']))
        hooks=rt.context(self.f.path,'douyin','trust',task_type='hooks')['method_cards']
        self.assertEqual([c['source_id'] for c in hooks[:3]],['M11-01','M03-08','M04-04']);self.assertEqual(len(hooks),rt.CARD_LIMIT)
        self.assertTrue({c['document_id'] for c in hooks}>={'M11','M03','M04'})
        found=[c for c in rt.search('hooks','douyin','反常',5,self.f.path,_all=True)['candidates'] if not c['source_id'].startswith('LKB-')];self.assertEqual(found[0]['source_id'],'M11-03')

    @covers('R27M04','R021','R027')
    def test_existing_modules_keep_the_cards_they_had(self):
        """Adding M07-M11 does not push any existing module's cards out: for every task type other than hooks, on every platform and query tried, the cards are exactly those computed from the original 63 methods; hooks keeps its original documents and still shows the matching opening-formula sections when the query asks for them."""
        registry=read_json(SKILL/'assets/workflow-registry.json')['modules'];original=[m for m in rt.methods() if m['document_id'] in ORIGINAL]
        tasks=sorted({r['task_type'] for r in registry}-set(NEW_TASKS)-{'hooks'})
        for task in tasks:
            for platform in ('','douyin','视频号','X'):
                for query in ('','开头 复盘'):
                    now=rt.method_cards(self.f.path,self.f.state,task,platform,query)
                    with patch.object(rt,'methods',lambda:original):before=rt.method_cards(self.f.path,self.f.state,task,platform,query)
                    self.assertEqual(now,before,(task,platform,query))
        now=rt.method_cards(self.f.path,self.f.state,'hooks','xhs','标题')
        with patch.object(rt,'methods',lambda:original):before=rt.method_cards(self.f.path,self.f.state,'hooks','xhs','标题')
        self.assertTrue({c['source_id'] for c in before[:2]}<={c['source_id'] for c in now},(before,now))

    @covers('R27M05','R027')
    def test_source_names_no_original_author_or_skill_ids(self):
        """No file under source/ carries the original author's name or the original skill identifiers; the credit is VVAI everywhere it is given; the internal source map lives outside source/ and outside the package whitelist."""
        author='安'+'先生';ids=re.compile(r'\ban'+r'-(?:prop|situation|content|vlog|opening|deep|language|marketing|personal|topic|video)')
        hits=[]
        for path in SOURCE.rglob('*'):
            if not path.is_file() or path.suffix.lower() in ('.zip','.png','.jpg') or '__pycache__' in path.parts:continue
            text=path.read_bytes().decode('utf-8',errors='ignore')
            if author in text or ids.search(text):hits.append(str(path.relative_to(SOURCE)))
        self.assertEqual(hits,[])
        self.assertEqual(ms.listing()['credit'],'VVAI 调整整理')
        allow=whitelist();listed=allow['files']+allow['root_files']
        self.assertFalse(any('内部' in x or 'docs/' in x for x in listed))
        internal=SOURCE.parent/'docs'/'内部'/'方法来源对照.md'
        if (SOURCE.parent/'需求池.md').exists():
            self.assertTrue(internal.exists())
            for doc,(file,_) in NEW_DOCS.items():self.assertIn(Path(file).name,internal.read_text(encoding='utf-8'))

    @covers('R27M06','R027','R028')
    def test_registry_and_catalog_wire_the_new_modules(self):
        """The four new task types are registered without a brief requirement and with experience reminders instead of blocks; the hooks module lists its two method sets; the catalog maps prop, situation, uplift and vlog onto them and the Vlog entry says the storyboard waits for drawing ability."""
        registry={r['task_type']:r for r in read_json(SKILL/'assets/workflow-registry.json')['modules']}
        for task in NEW_TASKS:self.assertEqual((registry[task]['brief_required'],registry[task]['experience_check'],registry[task]['mode']),(False,'remind',None))
        for task in ('writing','hooks','rewrite','storyboard'):self.assertNotIn('experience_check',registry[task])
        self.assertEqual(registry['hooks']['method_sets'],[dict(id='tianji',name='天机开头公式'),dict(id='sixteen',name='开头十六法')])
        mods={m['id']:m for m in ms.listing()['modules']}
        self.assertEqual({k:[u['task_type'] for u in mods[k]['uses_modules']] for k in ('prop','situation','uplift','vlog','opening')},dict(prop=['prop_design'],situation=['situation_design'],uplift=['content_uplift'],vlog=['vlog_design'],opening=['hooks']))
        self.assertIn('故事板要等以后的做图能力',mods['vlog']['gets']);self.assertIn('各出一半',mods['opening']['uses_note']);self.assertIn('48',mods['opening']['uses_note'])

if __name__=='__main__':unittest.main(verbosity=2)

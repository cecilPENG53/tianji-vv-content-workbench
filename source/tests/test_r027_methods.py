"""R-027 batch 1, the method side, as R-040 left it: the rewritten documents M07-M11 are retired and the teacher's packages (in the tianji-* method skills, see test_family) carry the methods.
The modules still reach their methods through context and knowledge bundle within budget, without pushing other modules' cards out, and nothing in source/ names the original author or the original skill identifiers."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import SKILL,SOURCE,Fixture,covers,rt,WorkbenchError
from common import read_json,digest
import modules_service as ms
import knowledge_source

NEW_TASKS={'prop_design':'prop','situation_design':'situation','content_uplift':'uplift','vlog_design':'vlog'}
ORIGINAL={'M01','M02','M03','M04','M05','M06'}
RETIRED=('knowledge/07_道具设计.md','knowledge/08_情境设计.md','knowledge/09_内容升华.md','knowledge/10_Vlog设计.md','knowledge/11_开头十六法.md')

def whitelist():
    """The package's file lists: release-files.json in the original; the derived local edition lists its skill files in package-manifest.json and its root files in distribution-files.json."""
    if (SOURCE/'release-files.json').exists():return read_json(SOURCE/'release-files.json')
    return dict(files=[r['path'] for r in read_json(SKILL/'package-manifest.json')['files']],root_files=read_json(SOURCE/'distribution-files.json')['files'])

class R027Methods(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-r027m-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'方法 合成工作区')

    @covers('R27M01','R027','R040')
    def test_rewritten_documents_are_retired(self):
        """The rewritten first batch is gone from the package and the index; the four module routes no longer name a document (their original packages join by task type), the hooks route keeps the opening formulas and features the sixteen methods' entry."""
        allow=set(whitelist()['files'])
        for file in RETIRED:self.assertNotIn(file,allow);self.assertFalse((SKILL/file).exists())
        index=read_json(SKILL/'knowledge/index.json')['methods']
        self.assertEqual({m['document_id'] for m in index},ORIGINAL)
        routes=read_json(SKILL/'knowledge/routes.json')
        for task in NEW_TASKS:self.assertEqual(routes[task]['documents'],[])
        self.assertEqual(routes['hooks']['documents'],['M03','M04']);self.assertEqual(routes['hooks']['featured'][0],'A-opening-001')
        for name in ('prop-design','situation-design','content-uplift','vlog-design'):self.assertIn(f'references/modules/{name}.md',allow)

    @covers('R27M03','R021','R027','R040')
    def test_context_and_bundle_bring_the_original_methods_within_budget(self):
        """context --task-type for each of the four modules returns cards from its own original package, the entry first, unread and within the total budget even at 1024 characters; knowledge bundle carries the sections the host actually read and never exceeds its budget; the hooks route shows the sixteen methods' entry next to the existing opening formulas."""
        for task,short in NEW_TASKS.items():
            for platform in ('douyin','xhs','视频号'):
                c=rt.context(self.f.path,platform,'trust',task_type=task)
                cards=c['method_cards'];self.assertTrue(cards);self.assertLessEqual(len(cards),rt.CARD_LIMIT)
                self.assertEqual(cards[0]['source_id'],f'A-{short}-001');self.assertTrue(all(x['source_id'].startswith(f'A-{short}-') and x['read'] is False for x in cards))
                self.assertIn('knowledge bundle --task-type '+task,c['knowledge']['next_action'])
            for budget in (1024,2000,8000):
                small=rt.context(self.f.path,'douyin','trust',task_type=task,budget=budget)
                self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),budget,(task,budget));self.assertTrue(small['method_cards'],(task,budget))
            rows=[x for x in knowledge_source.family_sections() if x['id'].startswith(f'A-{short}-') and x['source_type']!='example'][:4]
            rt.read_many(self.f.path,self.f.rev,[dict(source_id=m['id'],locator=rt.read_method(m['id'])['locator'],used_for='R-027 方法读取') for m in rows])
            for budget in (4000,8000):
                b=rt.bundle(self.f.path,task,'douyin','trust',budget=budget)
                self.assertLessEqual(len(json.dumps(b,ensure_ascii=False)),budget,(task,budget))
                self.assertTrue(b['method_evidence'],(task,budget));self.assertTrue(all(e['source_id'].startswith(f'A-{short}-') for e in b['method_evidence']))
        hooks=rt.context(self.f.path,'douyin','trust',task_type='hooks')['method_cards']
        self.assertEqual([c['source_id'] for c in hooks[:3]],['A-opening-001','M03-08','M04-04']);self.assertEqual(len(hooks),rt.CARD_LIMIT)
        found=[c for c in rt.search('hooks','douyin','反常',5,self.f.path,_all=True)['candidates'] if not c['source_id'].startswith('LKB-')]
        self.assertTrue(found[0]['source_id'].startswith('A-opening-'),found[:3])

    @covers('R27M04','R021','R027','R040')
    def test_existing_modules_keep_the_cards_they_had(self):
        """The original packages do not push any module's existing cards out: for every task type other than the four modules and hooks, on every platform and query tried, the cards computed from the original 63 methods still come first and in the same order; package cards only fill places left over."""
        registry=read_json(SKILL/'assets/workflow-registry.json')['modules']
        original=[m for m in rt.methods() if m['document_id'] in ORIGINAL]
        tasks=sorted({r['task_type'] for r in registry}-set(NEW_TASKS)-{'hooks'})
        for task in tasks:
            for platform in ('','douyin','视频号','X'):
                for query in ('','开头 复盘'):
                    now=rt.method_cards(self.f.path,self.f.state,task,platform,query)
                    with patch.object(rt,'methods',lambda:original),patch.object(knowledge_source,'family_sections',lambda:[]):before=rt.method_cards(self.f.path,self.f.state,task,platform,query)
                    self.assertEqual(now[:len(before)],before,(task,platform,query))
                    self.assertTrue(all(c['source_id'].startswith('A-') for c in now[len(before):]),(task,platform,query))

    @covers('R27M05','R027')
    def test_source_names_no_original_author_or_skill_ids(self):
        """No file under source/ carries the original author's name or the original skill identifiers (the method skills included); the credit is VVAI everywhere it is given; the internal source map and the import lock live outside source/ and outside the package whitelist."""
        author='安'+'先生';ids=re.compile(r'\ban'+r'-(?:prop|situation|content|vlog|opening|deep|language|marketing|personal|topic|video|positioning-report|style-version)')
        hits=[]
        for path in SOURCE.rglob('*'):
            if not path.is_file() or path.suffix.lower() in ('.zip','.png','.jpg') or '__pycache__' in path.parts:continue
            text=path.read_bytes().decode('utf-8',errors='ignore')
            if author in text or ids.search(text):hits.append(str(path.relative_to(SOURCE)))
        self.assertEqual(hits,[])
        self.assertEqual(ms.listing()['credit'],'VVAI 调整整理')
        allow=whitelist();listed=allow['files']+allow['root_files']+[f for files in allow.get('family',{}).values() for f in files]
        self.assertFalse(any('内部' in x or 'docs/' in x for x in listed))
        if (SOURCE.parent/'需求池.md').exists():
            self.assertTrue((SOURCE.parent/'docs/内部/方法来源对照.md').exists());self.assertTrue((SOURCE.parent/'docs/内部/原包锁定.json').exists())

    @covers('R27M06','R027','R028','R040')
    def test_registry_and_catalog_wire_the_modules(self):
        """The four task types are registered without a brief requirement and with experience reminders instead of blocks; the hooks module lists its two method sets; the catalog maps every module to its method skill, and prop, situation, uplift and vlog onto their task types."""
        registry={r['task_type']:r for r in read_json(SKILL/'assets/workflow-registry.json')['modules']}
        for task in NEW_TASKS:self.assertEqual((registry[task]['brief_required'],registry[task]['experience_check'],registry[task]['mode']),(False,'remind',None))
        for task in ('writing','hooks','rewrite','storyboard'):self.assertNotIn('experience_check',registry[task])
        self.assertEqual(registry['hooks']['method_sets'],[dict(id='tianji',name='天机开头公式'),dict(id='sixteen',name='开头十六法')])
        mods={m['id']:m for m in ms.listing()['modules']}
        self.assertEqual({k:[u['task_type'] for u in mods[k]['uses_modules']] for k in ('prop','situation','uplift','vlog','opening')},dict(prop=['prop_design'],situation=['situation_design'],uplift=['content_uplift'],vlog=['vlog_design'],opening=['hooks']))
        self.assertEqual({m['id']:m['skill'] for m in mods.values()},dict(positioning='tianji-positioning',style='tianji-style',topics='tianji-topic',ip='tianji-ip',marketing='tianji-marketing',opening='tianji-opening',prop='tianji-prop',situation='tianji-situation',uplift='tianji-uplift',vlog='tianji-vlog',analysis='tianji-video'))
        self.assertIn('故事板要等以后的做图能力',mods['vlog']['gets']);self.assertIn('各出一半',mods['opening']['uses_note']);self.assertIn('48',mods['opening']['uses_note'])

if __name__=='__main__':unittest.main(verbosity=2)

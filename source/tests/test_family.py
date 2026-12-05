"""R-040 and R-044: the method family. Eleven tianji-* method skills sit beside the core skill.
R-044 made each one VV's own version in one piece: the method text is in SKILL.md and the files beside it, there is no orig/ copy, no lock file and no archive stubs.
These tests check that shape, the index of the method text, the family: path guard, the retired M07-M11 IDs, and the example-copy gate."""
import hashlib
import re
import tempfile
import unittest
from pathlib import Path
from test_acceptance import ROOT,SOURCE,SKILL,Fixture,covers,rt,wf,permission
from common import WorkbenchError,read_json,uid,child,workspace_root
import family
import quality_service as qa
import modules_service

SKILLS=SKILL.parent
MEMBERS=sorted(family.members())
STUBS=('session_store.py','style_store.py','project_state.py','positioning_context.py')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class Family(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(prefix='vv-family-');self.addCleanup(self.tmp.cleanup);self.f=Fixture(Path(self.tmp.name)/'家族 合成工作区')

    @covers('R040','R044')
    def test_eleven_members_registered_and_present(self):
        """family.json registers the eleven method skills, each on a module of the catalog; every member's SKILL.md carries the method and the 天机 wiring in one piece, and its openai.yaml keeps it out of Codex's implicit list."""
        self.assertEqual(MEMBERS,['tianji-ip','tianji-marketing','tianji-opening','tianji-positioning','tianji-prop','tianji-situation','tianji-style','tianji-topic','tianji-uplift','tianji-video','tianji-vlog'])
        modules={m['id']:m for m in modules_service.catalog()['modules']}
        for name,info in family.members().items():
            folder=SKILLS/name
            self.assertIn(info['module'],modules,name);self.assertEqual(modules[info['module']]['skill'],name)
            entry=(folder/'SKILL.md').read_text(encoding='utf-8')
            self.assertTrue(entry.startswith('---\nname: '+name+'\n'),name)
            description=re.search(r'^description: (.+)$',entry,re.M).group(1);self.assertLessEqual(len(description),80,name)
            for needle in ('.vv-workbench.json','无档案模式','## 天机档案','## 和天机做法不一样的地方','## 规矩','不逐字照搬','workbench.py',f'模块 `{info["module"]}`'):self.assertIn(needle,entry,name)
            self.assertNotIn('（待补：逐条写出本方法和天机本体做法不一样的地方。）',entry,name)
            self.assertEqual(re.search(r'^  version: (.+)$',entry,re.M).group(1),info['version'],name)
            yaml=(folder/'agents/openai.yaml').read_text(encoding='utf-8')
            self.assertIn('allow_implicit_invocation: false',yaml)
            for text in (entry,yaml):self.assertNotIn('原包原样',text,name)

    @covers('R044')
    def test_method_skills_are_one_piece(self):
        """No member keeps an orig/ copy, a METHOD.md, the import metadata or an archive stub; the method body sits in SKILL.md after its front matter. The release list names exactly the files on disk, and the lock file and import tool are gone."""
        # The original lists member files in release-files.json; the derived local edition only has each member's package-manifest.json.
        if (SOURCE/'release-files.json').exists():allow=read_json(SOURCE/'release-files.json')['family']
        else:allow={name:[r['path'] for r in read_json(SKILLS/name/'package-manifest.json')['files']] for name in MEMBERS}
        self.assertEqual(sorted(allow),MEMBERS)
        for name in MEMBERS:
            folder=SKILLS/name
            for gone in ('orig','METHOD.md','user_meta.json','agents/openai.original.yaml'):self.assertFalse((folder/gone).exists(),f'{name}/{gone}')
            self.assertFalse([p.name for p in folder.rglob('*.py') if p.name in STUBS],name)
            entry=(folder/'SKILL.md').read_text(encoding='utf-8')
            body=entry.split('\n---\n',1)[1]
            self.assertRegex(body.lstrip(),r'^# ',name)
            self.assertLess(body.index('## 天机档案'),body.index('## 和天机做法不一样的地方'),name)
            self.assertLess(body.index('## 和天机做法不一样的地方'),body.index('## 规矩'),name)
            on_disk=sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p.name!='package-manifest.json')
            self.assertEqual(sorted(allow[name]),on_disk,name)
        self.assertTrue((SKILLS/'tianji-video/scripts/prepare_video.py').is_file())
        self.assertFalse((ROOT/'docs/内部/原包锁定.json').exists());self.assertFalse((ROOT/'tools/import_originals.py').exists())

    @covers('R040')
    def test_no_author_name_old_ids_or_watermarks(self):
        """No member file names the teacher, the old an-* skill IDs or the resource-site watermark, in its text or its path."""
        bad=re.compile('安'+'先生|qi'+'cok|海量'+'资源|'+r'(?<![A-Za-z0-9_])a'+r'n-(?:deep-positioning|language-style|topic-recommendation|personal-ip|marketing|opening-design|prop-design|situation-design|content-uplift|vlog-design|video-analysis|positioning-report|style-version)(?![A-Za-z0-9_])')
        for name in MEMBERS:
            for p in (SKILLS/name).rglob('*'):
                if not p.is_file():continue
                self.assertIsNone(bad.search(p.relative_to(SKILLS).as_posix()),p)
                self.assertIsNone(bad.search(p.read_bytes().decode('utf-8','replace')),p)

    @covers('R040','R044')
    def test_index_covers_every_original_and_stays_in_budget(self):
        """The family index has sections for every member, none longer than the paragraph limit allows by much, files with no ## heading included; duplicate shared files are indexed once; every section reads back with its hash.
        R-044: paths have no orig/, the core sections are SKILL.md, and a section's version is the method version plus its file's hash, so editing a file retires the old readings of that file."""
        rows=family.sections();by={}
        for r in rows:by.setdefault(r['member'],[]).append(r)
        self.assertEqual(sorted(by),MEMBERS)
        self.assertTrue(all(r['id'].startswith('A-') and r['file'].startswith('family:'+r['member']+'/') and '/orig/' not in r['file'] for r in rows))
        for r in rows:
            self.assertEqual(r['version'],family.members()[r['member']]['version']+'-'+sha(family.family_file(r['file']))[:12],r['id'])
            self.assertEqual(r['core'],r['file']=='family:'+r['member']+'/SKILL.md',r['id'])
        self.assertTrue(family.registry()['duplicates'])
        indexed={r['file'] for r in rows};self.assertTrue(set(family.registry()['duplicates']).isdisjoint(indexed))
        self.assertIn('family:tianji-opening/SKILL.md',indexed)
        files={}
        for r in rows:
            body=rt.read_method(r['id'],r,files)['body'];self.assertTrue(body,r['id'])
            self.assertLessEqual(r['end']-r['start'],3200,r['id'])
        self.assertTrue(any(r['source_type']=='example' for r in rows))

    @covers('R040')
    def test_family_paths_cannot_escape(self):
        """family: paths resolve only into registered member folders: an unknown member, .., a drive, a colon or an absolute path is refused."""
        self.assertEqual(family.family_file('family:tianji-prop/SKILL.md'),(SKILLS/'tianji-prop/SKILL.md').resolve())
        for spec in ('family:tianji-nope/SKILL.md','family:tianji-prop/../vv-content-workbench/SKILL.md','family:../x/y','family:tianji-prop/C:/x','family:tianji-prop//etc/passwd','family:vv-content-workbench/SKILL.md','tianji-prop/SKILL.md','family:tianji-prop'):
            with self.assertRaises(WorkbenchError,msg=spec):family.family_file(spec)

    @covers('R040')
    def test_workspace_cannot_live_in_a_method_skill(self):
        """A workspace inside any registered method skill folder is refused, like one inside the core skill."""
        for folder in (SKILLS/'tianji-vlog',SKILL):
            with self.assertRaises(WorkbenchError):workspace_root(folder/'我的资料')

    @covers('R040')
    def test_example_is_guidance_only_and_copying_it_blocks(self):
        """Evidence read from an original package's example carries no public use; a draft that copies 24 characters of it in a row is blocked, and citing it as version evidence is refused by the gate."""
        ex=next(r for r in family.sections() if r['source_type']=='example' and len(rt.read_method(r['id'],r)['body'])>200)
        e=rt.read(self.f.path,self.f.rev,ex['id'],ex['heading'] if ex['heading'] else '全文','学写法')['result']
        self.assertEqual(sorted(e['permitted_uses']),['analysis','personalization'])
        t,_,h,_=self.f.chain()
        body=re.sub(r'\s+','',rt.read_method(ex['id'])['body'])
        piece=next(body[i:i+30] for i in range(0,len(body)-30) if re.fullmatch(r'[\u4e00-\u9fff，。、]{30}',body[i:i+30]))
        v=self.f.version(t,h,text=h['text']+piece+'。')
        self.assertTrue(any('逐字搬用' in b for b in v['validation']['blockers']))
        v=self.f.version(t,h,evidence_refs=[e['evidence_id']])
        self.assertIn('作品证据缺少用途或公开授权',v['validation']['blockers'])

    @covers('R040')
    def test_retired_first_batch_points_to_originals(self):
        """M07-M11 (the rewritten first batch) are gone from the index; their old IDs read the new original section with retired_from, and the old knowledge files are not shipped."""
        index=read_json(SKILL/'knowledge/index.json')
        self.assertFalse({m['document_id'] for m in index['methods']}&{'M07','M08','M09','M10','M11'})
        self.assertEqual(set(index['retired']['documents']),{'M07','M08','M09','M10','M11'})
        for old in ('07_道具设计.md','08_情境设计.md','09_内容升华.md','10_Vlog设计.md','11_开头十六法.md'):self.assertFalse((SKILL/'knowledge'/old).exists())
        for old,new in index['retired']['methods'].items():
            data=rt.read_method(old);self.assertEqual((data['id'],data['retired_from']),(new,old));self.assertTrue(data['body'])

    @covers('R040')
    def test_cards_and_search_reach_the_originals(self):
        """A module's method cards include its original package's entry sections; a query finds original text by its words."""
        cards=rt.context(self.f.path,'douyin','trust',task_type='prop_design')['method_cards']
        self.assertTrue(any(c['source_id'].startswith('A-prop-') for c in cards),cards)
        hits=rt.search('hooks','douyin','十六法 开头',10,self.f.path)['candidates']
        self.assertTrue(any(c['source_id'].startswith('A-opening-') for c in hits))

if __name__=='__main__':unittest.main(verbosity=2)

"""R-040: the method family. Eleven tianji-* method skills sit beside the core skill, each with a teacher's package copied whole into orig/.
These tests check the copy against the lock file (no edits beyond the agreed mechanical ones), the thin entries, the index of the original text, the family: path guard, the retired M07-M11 IDs, and the example-copy gate."""
import hashlib
import json
import os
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
LOCK=ROOT/'docs/内部/原包锁定.json'
MEMBERS=sorted(family.members())
# Where the teacher's packages sit on the developer's machine: VV_ORIGINALS, else what the import tool noted in the lock (outside source/). Absent: the re-import half is NOT_TESTED.
ORIGINALS=Path(os.environ.get('VV_ORIGINALS') or (read_json(LOCK).get('source_dir') if LOCK.exists() else '') or '.missing-originals')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class Family(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(prefix='vv-family-');self.addCleanup(self.tmp.cleanup);self.f=Fixture(Path(self.tmp.name)/'家族 合成工作区')

    @covers('R040')
    def test_eleven_members_registered_and_present(self):
        """family.json registers the eleven method skills, each on a module of the catalog; every member folder has the thin entry, an openai.yaml that keeps it out of Codex's implicit list, and orig/METHOD.md."""
        self.assertEqual(MEMBERS,['tianji-ip','tianji-marketing','tianji-opening','tianji-positioning','tianji-prop','tianji-situation','tianji-style','tianji-topic','tianji-uplift','tianji-video','tianji-vlog'])
        modules={m['id']:m for m in modules_service.catalog()['modules']}
        for name,info in family.members().items():
            folder=SKILLS/name
            self.assertIn(info['module'],modules,name);self.assertEqual(modules[info['module']]['skill'],name)
            entry=(folder/'SKILL.md').read_text(encoding='utf-8')
            self.assertTrue(entry.startswith('---\nname: '+name+'\n'),name)
            description=re.search(r'^description: (.+)$',entry,re.M).group(1);self.assertLessEqual(len(description),80,name)
            for needle in ('orig/METHOD.md','.vv-workbench.json','无档案模式','拦截桩','不逐字照搬','workbench.py'):self.assertIn(needle,entry,name)
            self.assertIn('allow_implicit_invocation: false',(folder/'agents/openai.yaml').read_text(encoding='utf-8'))
            self.assertTrue((folder/'orig/METHOD.md').is_file());self.assertFalse((folder/'orig/SKILL.md').exists());self.assertFalse((folder/'orig/agents/openai.yaml').exists())

    @covers('R040')
    def test_originals_match_the_lock(self):
        """Every file under orig/ is listed in the lock with the hash it had after import, and nothing else is there. When the teacher's packages are on this machine, the import is re-run and must give the same bytes; otherwise that half is NOT_TESTED."""
        lock=read_json(LOCK)
        for p in lock['packages']:
            listed={f['target']:f['target_sha256'] for f in p['files']}
            actual={x.relative_to(SKILLS/p['skill']).as_posix() for x in (SKILLS/p['skill']/'orig').rglob('*') if x.is_file()}
            self.assertEqual(actual,set(listed),p['skill'])
            for rel,digest in listed.items():self.assertEqual(sha(SKILLS/p['skill']/rel),digest,rel)
            for f in p['files']:
                self.assertTrue(set(f['transforms'])<={'watermark_name','rename_entry','archive_stub','author','skill_ids','entry_link','rules_link','old_rules_notice'},f)
                if not f['transforms']:self.assertEqual(f['source_sha256'],f['target_sha256'],f['target'])
        self.assertEqual(sha(SKILL/'references/方法总规则.md'),lock['rules']['target_sha256'])
        if not ORIGINALS.is_dir():self.performance=dict(reimport='NOT_TESTED：本机没有原包原材料');return
        import subprocess,sys
        done=subprocess.run([sys.executable,'-B','-X','utf8',str(ROOT/'tools/import_originals.py'),'--source',str(ORIGINALS),'--check'],capture_output=True,encoding='utf-8')
        self.assertEqual(done.returncode,0,done.stdout+done.stderr)

    @covers('R040')
    def test_no_author_name_old_ids_or_watermarks(self):
        """After import no file names the teacher, the old an-* skill IDs or the resource-site watermark, in its text or its path; archive scripts are stubs that refuse to run."""
        bad=re.compile('安'+'先生|qi'+'cok|海量'+'资源|'+r'(?<![A-Za-z0-9_])a'+r'n-(?:deep-positioning|language-style|topic-recommendation|personal-ip|marketing|opening-design|prop-design|situation-design|content-uplift|vlog-design|video-analysis|positioning-report|style-version)(?![A-Za-z0-9_])')
        for name in MEMBERS:
            for p in (SKILLS/name).rglob('*'):
                if not p.is_file():continue
                self.assertIsNone(bad.search(p.relative_to(SKILLS).as_posix()),p)
                self.assertIsNone(bad.search(p.read_bytes().decode('utf-8','replace')),p)
            for stub in (SKILLS/name/'orig/scripts').glob('*.py') if (SKILLS/name/'orig/scripts').exists() else []:
                if stub.name in ('session_store.py','style_store.py','project_state.py','positioning_context.py'):
                    import subprocess,sys
                    done=subprocess.run([sys.executable,'-B','-X','utf8',str(stub),'--help'],capture_output=True,encoding='utf-8',cwd=self.tmp.name)
                    self.assertEqual(done.returncode,4,stub);self.assertIn('workbench.py',json.loads(done.stdout)['error'])
                    self.assertEqual(list(Path(self.tmp.name).iterdir()),[Path(self.tmp.name)/'家族 合成工作区'])

    @covers('R040')
    def test_index_covers_every_original_and_stays_in_budget(self):
        """The family index has sections for every member, none longer than the paragraph limit allows by much, files with no ## heading included; duplicate shared files are indexed once; every section reads back with its hash."""
        rows=family.sections();by={}
        for r in rows:by.setdefault(r['member'],[]).append(r)
        self.assertEqual(sorted(by),MEMBERS)
        self.assertTrue(all(r['id'].startswith('A-') and r['file'].startswith('family:'+r['member']+'/orig/') for r in rows))
        self.assertTrue(family.registry()['duplicates'])
        indexed={r['file'] for r in rows};self.assertTrue(set(family.registry()['duplicates']).isdisjoint(indexed))
        self.assertIn('family:tianji-opening/orig/METHOD.md',indexed)
        files={}
        for r in rows:
            body=rt.read_method(r['id'],r,files)['body'];self.assertTrue(body,r['id'])
            self.assertLessEqual(r['end']-r['start'],3200,r['id'])
        self.assertTrue(any(r['source_type']=='example' for r in rows))

    @covers('R040')
    def test_family_paths_cannot_escape(self):
        """family: paths resolve only into registered member folders: an unknown member, .., a drive, a colon or an absolute path is refused."""
        self.assertEqual(family.family_file('family:tianji-prop/orig/METHOD.md'),(SKILLS/'tianji-prop/orig/METHOD.md').resolve())
        for spec in ('family:tianji-nope/orig/METHOD.md','family:tianji-prop/../vv-content-workbench/SKILL.md','family:../x/y','family:tianji-prop/C:/x','family:tianji-prop//etc/passwd','family:vv-content-workbench/SKILL.md','tianji-prop/orig/METHOD.md','family:tianji-prop'):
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

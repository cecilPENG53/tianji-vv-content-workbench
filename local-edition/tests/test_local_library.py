"""Observable local-edition behavior, without touching real user workspaces."""
import importlib.util
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture, SOURCE, SKILL
from common import WorkbenchError, digest, read_json
import retrieval_service as rt
import state_service as st
import workbench
import local_library as lib


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class LocalLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-local-')
        self.root=Path(self.tmp.name)
        self.f=Fixture(self.root/'学员 合成工作区')

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_source_byte_and_segment_is_verifiable(self):
        catalog=lib.catalog()
        self.assertEqual(catalog['markdown_files'],114)
        self.assertEqual(catalog['attachment_files'],83)
        self.assertEqual(catalog['section_count'],267)
        for entry in catalog['files']:
            self.assertEqual(digest((SKILL/lib.CORPUS/entry['path']).read_bytes()),entry['sha256'])
        for doc in catalog['documents']:
            if doc['kind']!='content':continue
            text=(SKILL/doc['file']).read_text(encoding='utf-8-sig')
            rows=[m for m in catalog['sections'] if m['document_id']==doc['id']]
            # Excerpts are contiguous slices of the original, never generated summaries.
            self.assertEqual(''.join(text[m['start']:m['end']] for m in rows),text)
            for m in rows:
                self.assertLessEqual(m['end']-m['start'],1800)
                self.assertEqual(rt.read_method(m['id'])['body'],text[m['start']:m['end']].strip())

    def test_all_relative_links_resolve_after_copy(self):
        target=self.root/'搬迁 资料库';shutil.copytree(SKILL/lib.CORPUS,target)
        count=0
        for p in target.rglob('*.md'):
            links,missing=lib.local_links(p.read_text(encoding='utf-8-sig'),p.relative_to(target).as_posix(),target)
            self.assertEqual(missing,[]);count+=len(links)
        self.assertEqual(count,88)

    def test_network_and_lark_process_are_unnecessary(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network attempted')), patch.object(subprocess,'run',side_effect=AssertionError('external process attempted')):
            initialized=st.initialize(self.f.path)
            self.assertTrue(initialized['existing_preserved'])
            check=workbench.doctor(self.f.path)
            self.assertTrue(check['local_ok'])
            self.assertFalse(check['remote']['onboarding_required'])
            self.assertEqual(check['remote']['status'],'not_required')
            result=rt.search('hooks','douyin','老板创始人IP自然流提问',5,self.f.path)
            chosen=next(c for c in result['candidates'] if c['source_id'].startswith('LKB-'))
            self.assertFalse(chosen['read'])
            e=rt.read(self.f.path,self.f.rev,chosen['source_id'],chosen['locator'],'设计采访开场')['result']
            self.assertEqual(e['verification_state'],'verified_local')
            value=rt.bundle(self.f.path,'hooks','douyin','trust','老板创始人IP自然流提问',budget=8000)
            self.assertIn(e['evidence_id'],value['read_ids'])
            self.assertFalse((self.f.path/'.vv-external-library.json').exists())

    def test_long_manual_enters_bounded_bundle_with_original_locator(self):
        query='决定人生的三个定位'
        result=rt.search('positioning','douyin',query,30,self.f.path)
        chosen=next(c for c in result['candidates'] if '100条爆款文案实战手册' in c.get('source_file',''))
        e=rt.read(self.f.path,self.f.rev,chosen['source_id'],chosen['locator'],'理解定位方法')['result']
        bundle=rt.bundle(self.f.path,'positioning','douyin','trust',query,budget=8000)
        self.assertIn(e['evidence_id'],bundle['read_ids'])
        self.assertLessEqual(len(json.dumps(bundle,ensure_ascii=False)),8000)
        self.assertIn('knowledge/library/',e['locator'])
        self.assertEqual(e['source_type'],'method')

    def test_navigation_does_not_pretend_to_be_method_content(self):
        nav={d['id'] for d in lib.catalog()['documents'] if d['kind']!='content'}
        self.assertEqual(len(nav),8)
        self.assertTrue(all(m['document_id'] not in nav for m in lib.catalog()['sections']))

    def test_image_only_page_is_discoverable_without_fake_ocr(self):
        result=rt.search('title','douyin','100个情绪化标题模版',5,self.f.path)
        resource=next(r for r in result['image_resources'] if r['title']=='100个情绪化标题模版')
        self.assertEqual(len(resource['image_files']),5)
        self.assertFalse(resource['read']);self.assertFalse(resource['ocr_performed'])
        self.assertTrue(all((SKILL/p).is_file() for p in resource['image_files']))
        self.assertNotIn(resource['source_id'],result['retrieval_receipt']['read_ids'])

    def test_integrity_error_is_visible(self):
        target=self.root/'损坏测试技能';shutil.copytree(SKILL,target)
        row=lib.catalog()['sections'][0]
        (target/row['file']).write_bytes(b'changed')
        with patch.object(rt,'SKILL',target),patch.object(lib,'SKILL',target),patch.object(workbench,'SKILL',target):
            with self.assertRaises(WorkbenchError):rt.read_method(row['id'])
            check=workbench.doctor(self.f.path)
            self.assertFalse(check['local_ok'])
            self.assertTrue(check['knowledge']['library']['failures'])

    def test_old_workspace_kept_and_original_edition_switched_only_on_request(self):
        self.f.fact('合成用户经营一家咖啡店。')
        old=self.f.state
        profile=self.root/'用户 根目录'
        original=profile/'.agents/skills/vv-content-workbench';original.mkdir(parents=True)
        (original/'sentinel.txt').write_text('原版安装保留',encoding='utf-8')
        installer=load('vv_local_installer_test',SOURCE/'install.py')
        # R-040: from v0.5.0 the two editions do not share a host. Without --switch-edition nothing changes; with it the original goes into the backup whole.
        with self.assertRaises(WorkbenchError) as cm:installer.install(profile,self.f.path)
        self.assertEqual(cm.exception.code,6);self.assertIn('--switch-edition',str(cm.exception))
        self.assertEqual((original/'sentinel.txt').read_text(encoding='utf-8'),'原版安装保留');self.assertEqual(st.workspace(self.f.path)[2],old)
        result=installer.install(profile,self.f.path,switch_edition=True)
        self.assertTrue(result['installed'])
        self.assertEqual(st.workspace(self.f.path)[2],old)
        self.assertFalse(original.exists());self.assertIn('vv-content-workbench',result['targets'][0]['removed'])
        self.assertEqual((Path(result['previous_install'])/'skills/vv-content-workbench/sentinel.txt').read_text(encoding='utf-8'),'原版安装保留')
        self.assertEqual(Path(result['skill_path']).name,'vv-content-workbench-local')
        again=installer.install(profile,self.f.path)
        self.assertTrue(again['existing_preserved'])
        self.assertEqual(st.workspace(self.f.path)[2],old)
        # Run from the installed location, with no access to the original export path needed.
        cli=Path(result['skill_path'])/'scripts/workbench.py'
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(cli),'knowledge','search','--workspace',str(self.f.path),'--task-type','hooks','--query','老板创始人IP自然流提问'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertTrue(any(c['source_id'].startswith('LKB-') for c in json.loads(proc.stdout)['candidates']))

    def test_local_sync_cannot_start_remote_access(self):
        args=workbench.parser().parse_args(['knowledge','sync','--workspace',str(self.f.path)])
        with patch.object(subprocess,'run',side_effect=AssertionError('lark attempted')):
            with self.assertRaises(WorkbenchError) as error:workbench.run(args)
            self.assertEqual(error.exception.code,4)
            check=workbench.run(workbench.parser().parse_args(['connection','check','--workspace',str(self.f.path)]))
            self.assertFalse(check['connected'])
            self.assertEqual(check['status'],'not_required')

    def test_update_snapshot_keeps_input_and_rejects_broken_links(self):
        export=self.root/'新导出';(export/'主题').mkdir(parents=True)
        path=export/'主题/新方法.md'
        data=('# 新方法\n\n'+'用明确受众、具体场景和实际案例设计选题。'*20).encode('utf-8')
        path.write_bytes(data)
        new_skill=self.root/'新技能';new_skill.mkdir()
        summary=lib.compile_export(export,new_skill)
        self.assertEqual(summary['content_documents'],1)
        self.assertEqual(path.read_bytes(),data)
        self.assertNotEqual(summary['corpus_sha256'],lib.catalog()['corpus_sha256'])
        path.write_bytes(data+b'\n![](missing.png)')
        other=self.root/'失败输出';other.mkdir()
        with self.assertRaises(WorkbenchError):lib.compile_export(export,other)

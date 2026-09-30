"""Build/install checks, including Windows PowerShell in isolated fake homes."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from test_acceptance import ROOT,SOURCE,SKILL,covers
from common import WorkbenchError,read_json,write_json

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def shells():
    """Stock Windows PowerShell 5.1 first (what new users have), then PowerShell 7 if installed."""
    found=[shutil.which(name) for name in ('powershell','pwsh')]
    return [s for i,s in enumerate(found) if s and s not in found[:i]]

class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='vv-package-');cls.base=Path(cls.tmp.name)
        cls.source=cls.base/'规范源码';shutil.copytree(SOURCE,cls.source)
        cls.builder=load('vv_builder_test',cls.source/'build_release.py')
        with contextlib.redirect_stdout(io.StringIO()):cls.first=cls.builder.build(cls.base/'build-one')
        cls.package=Path(cls.first['package']);cls.installer=load('vv_installer_test',cls.package/'install.py')
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    @covers('A01','A60')
    def test_manifest_rejects_changes_and_extras(self):
        """Hash tamper and unlisted sentinel fail both installation and builds."""
        source=self.installer.SOURCE
        self.installer.verified_files(source)
        f=source/'references/core-policy.md';old=f.read_bytes();f.write_bytes(old+b'changed')
        try:self.assertRaises(WorkbenchError,self.installer.verified_files,source)
        finally:f.write_bytes(old)
        extra=source/'not-in-manifest.txt';extra.write_text('harmless-sentinel')
        try:self.assertRaises(WorkbenchError,self.installer.verified_files,source)
        finally:extra.unlink()
        extra=self.builder.SKILL/'not-in-manifest.txt';extra.write_text('harmless-sentinel')
        try:self.assertRaises(WorkbenchError,self.builder.build,self.base/'blocked-build')
        finally:extra.unlink()
        extra=self.source/'private-workspace.json';extra.write_text('{"synthetic":true}')
        try:self.assertRaises(WorkbenchError,self.builder.build,self.base/'blocked-root-build')
        finally:extra.unlink()

    @covers('A02','A62')
    def test_identical_and_reproducible(self):
        """Two distributions match canonical bytes and repeat build archive hashes."""
        with contextlib.redirect_stdout(io.StringIO()):second=self.builder.build(self.base/'build-two')
        self.assertEqual(self.first['sha256'],second['sha256'])
        manifest=read_json(self.installer.SOURCE/'package-manifest.json')
        self.assertEqual(manifest['version'],read_json(SOURCE/'version.json')['version'])
        for filename,prefix in [('Codex_插件源码.zip','vv-content-workbench/skills/vv-content-workbench/'),('WorkBuddy_导入技能.zip','vv-content-workbench/')]:
            with zipfile.ZipFile(self.package/filename) as z:
                for row in manifest['files']:self.assertEqual(z.read(prefix+row['path']),(self.installer.SOURCE/row['path']).read_bytes())
        self.assertTrue((self.package/'validation/release-report.md').exists())
        self.assertTrue((self.package/'validation/build-verification.json').exists())

    @covers('A03')
    def test_install_repeat(self):
        """Python installs in fake home with Chinese spaces; repeat preserves state."""
        profile=self.base/'中文 空格 user';workspace=profile/'文档'/'个人 工作区'
        first=self.installer.install(profile,workspace);record=workspace/'records/rev_000000.json';before=record.read_bytes()
        again=self.installer.install(profile,workspace)
        self.assertTrue(first['installed']);self.assertTrue(again['existing_preserved']);self.assertEqual(before,record.read_bytes())
        self.assertEqual(first['external_library']['url'],'https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd')
        self.assertFalse(first['external_library']['connected'])
        run=self.installer.run_cli
        run(profile/'.agents/skills/vv-content-workbench',['connection','defer','--workspace',str(workspace)])
        deferred=self.installer.install(profile,workspace)
        self.assertEqual(deferred['external_library']['status'],'deferred')
        self.assertEqual(before,record.read_bytes())

    @covers('A61')
    def test_install_switch_rollback(self):
        """Failure after moving prior install restores exact old code and identity."""
        profile=self.base/'rollback-profile';workspace=profile/'documents/workspace'
        self.installer.install(profile,workspace);target=profile/'.agents/skills/vv-content-workbench'
        m=read_json(target/'package-manifest.json');m['version']='0.1.test';write_json(target/'package-manifest.json',m)
        before=(target/'package-manifest.json').read_bytes();record=(workspace/'records/rev_000000.json').read_bytes()
        with self.assertRaises(OSError):self.installer.install(profile,workspace,upgrade=True,fail_at='switch')
        self.assertEqual(before,(target/'package-manifest.json').read_bytes());self.assertEqual(record,(workspace/'records/rev_000000.json').read_bytes())
        result=self.installer.install(profile,workspace,upgrade=True);self.assertEqual(result['version'],read_json(SOURCE/'version.json')['version'])
        self.assertFalse(Path(result['previous_install']).is_relative_to(profile/'.agents/skills'))
        self.assertTrue((Path(result['previous_install'])/'SKILL.md').exists())

    @covers('A59','A61','A63:PowerShell')
    def test_actual_v01_upgrade_failure_and_retry(self):
        """Original 0.1.2 code/data survive failed upgrade, then successfully retry."""
        original=ROOT/'inputs/v0.1.2'
        if not original.exists():original=SOURCE/'tests/fixtures/v0.1.2'
        if not original.exists():self.skipTest('Original installer is in separate baseline evidence; not redistributed')
        profile=self.base/'真实旧版 升级夹具';workspace=profile/'个人 工作区'
        result=subprocess.run([sys.executable,'-B','-X','utf8',str(original/'install.py'),'--profile-root',str(profile),'--workspace',str(workspace)],capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(result.returncode,0,result.stderr)
        record=workspace/'records/rev_000000.json';old=read_json(record);old['synthetic']=True
        old['facts']=[dict(id='F-legacy',section='经历与能力',text='旧版合成资料必须保留',status='confirmed',source='合成用户提供',date='2026-09-26')];write_json(record,old)
        before=record.read_bytes();target=profile/'.agents/skills/vv-content-workbench';old_manifest=(target/'package-manifest.json').read_bytes()
        preview=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(preview['requires_migration']);self.assertEqual(before,record.read_bytes())
        with self.assertRaises(OSError):self.installer.install(profile,workspace,upgrade=True,apply_migration=True,fail_at='switch')
        self.assertEqual(before,record.read_bytes());self.assertEqual(old_manifest,(target/'package-manifest.json').read_bytes())
        shell=(shells() or [None])[0]
        if os.name=='nt' and shell:
            command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Python',sys.executable,'-Upgrade','-ApplyMigration']
            process=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(process.returncode,0,process.stderr);final=json.loads(process.stdout)
        else:final=self.installer.install(profile,workspace,upgrade=True,apply_migration=True)
        self.assertTrue(final['installed'])
        newest=read_json(sorted((workspace/'records').glob('rev_*.json'))[-1]);self.assertEqual(newest['extensions']['legacy_v01'],old)

    @covers('A63:PowerShell')
    def test_powershell_install_and_upgrade(self):
        """Native PowerShell forwards spaced Unicode paths and supports repeat/upgrade."""
        if os.name!='nt':self.skipTest('Windows only')
        if not shells():self.skipTest('PowerShell not available')
        self.tested_shells=[]
        for shell in shells():
            with self.subTest(shell=shell):
                profile=self.base/('PowerShell 中文 用户 '+Path(shell).stem);workspace=profile/'学习 工作区'
                command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Python',sys.executable]
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['installed'])
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['existing_preserved'])
                target=profile/'.agents/skills/vv-content-workbench';m=read_json(target/'package-manifest.json');m['version']='0.1.test';write_json(target/'package-manifest.json',m)
                result=subprocess.run(command+['-Upgrade'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr)
                self.tested_shells.append(Path(shell).stem)
        self.performance=dict(shells=self.tested_shells)

    @covers('A63:PowerShell-5.1')
    def test_powershell_scripts_readable_by_windows_powershell(self):
        """Non-ASCII .ps1 files carry a UTF-8 BOM so stock Windows PowerShell 5.1 does not misread them."""
        for path in [self.package/'Install-Codex.ps1',SOURCE/'Install-Codex.ps1']:
            data=path.read_bytes()
            if any(b>127 for b in data):self.assertTrue(data.startswith(b'\xef\xbb\xbf'),str(path)+' 含中文但没有 UTF-8 BOM')

if __name__=='__main__':unittest.main(verbosity=2)

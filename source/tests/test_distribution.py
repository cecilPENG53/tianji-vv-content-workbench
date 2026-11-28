"""Build/install checks, including Windows PowerShell in isolated fake homes."""
import contextlib
import hashlib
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
from test_acceptance import ROOT,SOURCE,SKILL,Fixture,covers,st,migration
from test_migration_v03 import old_workspace,tree
from common import WorkbenchError,read_json,write_json

NAME='vv-content-workbench'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def make_old(target):
    """Turn an installed copy into an 'older version': same verified files, different manifest version."""
    m=read_json(target/'package-manifest.json');m['version']='0.1.test';write_json(target/'package-manifest.json',m)
    return (target/'package-manifest.json').read_bytes()

def names(folder):
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []

def shells():
    """Stock Windows PowerShell 5.1 first (what new users have), then PowerShell 7 if installed."""
    found=[shutil.which(name) for name in ('powershell','pwsh')]
    return [s for i,s in enumerate(found) if s and s not in found[:i]]

class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='vv-package-');cls.base=Path(cls.tmp.name)
        cls.real=cls.base.resolve()  # long form of the same folder: the installer reports resolved paths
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
        self.assertTrue((Path(result['previous_install'])/'skills'/NAME/'SKILL.md').exists())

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
        preview=self.installer.install(profile,workspace,upgrade=True,apply_migration=False)
        self.assertTrue(preview['requires_migration']);self.assertEqual(before,record.read_bytes())
        with self.assertRaises(OSError):self.installer.install(profile,workspace,upgrade=True,apply_migration=True,fail_at='switch')
        self.assertEqual(before,record.read_bytes());self.assertEqual(old_manifest,(target/'package-manifest.json').read_bytes())
        shell=(shells() or [None])[0]
        if os.name=='nt' and shell:
            command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Python',sys.executable,'-Upgrade','-ApplyMigration','-Json']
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
                command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Python',sys.executable,'-Json']
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['installed'])
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['existing_preserved'])
                target=profile/'.agents/skills/vv-content-workbench';m=read_json(target/'package-manifest.json');m['version']='0.1.test';write_json(target/'package-manifest.json',m)
                result=subprocess.run(command+['-Upgrade'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr)
                self.tested_shells.append(Path(shell).stem)
        self.performance=dict(shells=self.tested_shells)

    @covers('A63:PowerShell-5.1')
    def test_powershell_scripts_readable_by_windows_powershell(self):
        """Non-ASCII .ps1 files carry a UTF-8 BOM so stock Windows PowerShell 5.1 does not misread them; the double-click launcher stays plain ASCII."""
        scripts=sorted(self.package.glob('*.ps1'))+sorted(SOURCE.glob('*.ps1'))
        self.assertEqual({p.name for p in scripts},{'Install-Codex.ps1','Install-Claude.ps1'})
        for path in scripts:
            data=path.read_bytes()
            if any(b>127 for b in data):self.assertTrue(data.startswith(b'\xef\xbb\xbf'),str(path)+' 含中文但没有 UTF-8 BOM')
        launcher=(self.package/'双击安装.bat').read_bytes()
        self.assertTrue(all(b<128 for b in launcher));self.assertEqual(launcher.count(b'\r\n'),launcher.count(b'\n'))
        self.assertIn(b'"%~dp0Install-Codex.ps1" -Target auto -Pause',launcher)

    # ---- R-010: safe upgrade -------------------------------------------------

    def old_install(self,profile,hosts=('codex',)):
        """A profile that already has an older copy installed for each host; returns {host:(target,manifest bytes)}."""
        self.installer.install(profile,hosts=hosts);found={}
        for h in hosts:
            target=profile/self.installer.HOSTS[h]['skills']/NAME;found[h]=(target,make_old(target))
        return found

    def assert_profile_clean(self,profile,host,backups=0):
        """Nothing half-done is left behind: no staging folder, only the group (the core and its method skills) in skills, and the expected number of backups."""
        h=self.installer.HOSTS[host];base=(profile/h['skills']).parent
        self.assertEqual(names(profile/h['skills']),sorted(self.installer.units()));self.assertFalse([n for n in names(base) if 'stage-' in n],names(base))
        self.assertEqual(len(names(profile/h['backups'])),backups)

    @covers('UPG01')
    def test_no_workspace_installs_skill_only(self):
        """Without an explicit workspace the installer installs the skill, touches no records, and says the first open will offer the upgrade."""
        profile=self.real/'只装技能 用户';legacy=profile/'Documents/VV-Content-Workbench'
        result=self.installer.install(profile)
        self.assertTrue(result['installed']);self.assertIsNone(result['workspace']);self.assertFalse(result['workspace_processed'])
        self.assertEqual(names(profile),['.agents']);self.assertFalse(legacy.exists())
        text='\n'.join(result['messages']);self.assertIn('只装了技能',text);self.assertIn('第一次用新版本打开旧资料时，天机会提示先升级',text)
        old_workspace(legacy);before=tree(legacy)
        again=self.installer.install(profile)
        self.assertTrue(again['existing_preserved']);self.assertEqual(tree(legacy),before)
        self.assertIn(str(legacy),'\n'.join(again['messages']));self.assertIn('没有动它','\n'.join(again['messages']))
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(self.package/'install.py'),'--profile-root',str(self.real/'只装技能 命令行')],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertEqual([t['host'] for t in out['targets']],['codex']);self.assertIsNone(out['workspace']);self.assertEqual(names(self.real/'只装技能 命令行'),['.agents'])

    @covers('UPG02')
    def test_upgrade_migrates_old_workspace_automatically(self):
        """Upgrading with a named 0.2 workspace backs up records, migrates to the current format, keeps every old file byte for byte and reports it in plain Chinese."""
        profile=self.real/'自动迁移 用户';workspace=self.real/'旧资料 0.2 工作区';target,_=self.old_install(profile)['codex']
        meta=old_workspace(workspace);before=tree(workspace);old=read_json(workspace/f"records/rev_{meta['latest_revision']:06d}.json")
        result=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(result['installed']);self.assertEqual(result['version'],read_json(SOURCE/'version.json')['version'])
        self.assertEqual((result['migration']['from_schema'],result['migration']['to_schema']),('0.2','0.3'))
        backup=Path(result['records_backup']);self.assertEqual(backup.parent,workspace/'backups');self.assertTrue(backup.name.startswith('pre-upgrade-'))
        saved=tree(backup);self.assertEqual(saved['.vv-workbench.json'],before['.vv-workbench.json'])
        self.assertEqual({k:v for k,v in saved.items() if k.startswith('records/') and v is not None},{k:v for k,v in before.items() if k.startswith('records/') and v is not None})
        engine_backup=workspace/result['migration']['engine_backup'];self.assertTrue(engine_backup.is_dir());self.assertNotEqual(engine_backup,backup)
        after=tree(workspace)
        for name,data in before.items():
            if name!='.vv-workbench.json':self.assertEqual(after[name],data,name)
        _,config,new=st.workspace(workspace)
        self.assertEqual((new['schema_version'],config['format_version'],new['revision']),('0.3','0.3',old['revision']+1))
        self.assertEqual(new['raw_turns'],old['raw_turns']);self.assertEqual(new['facts'],old['facts'])
        text='\n'.join(result['messages'])
        for needle in ('0.2 格式','已经升级到 0.3',str(backup),'收藏箱','平台档案','一个字都没改'):self.assertIn(needle,text)
        added=result['migration']['preview']['will_add']['collections'];self.assertEqual(set(added),{'consent_events','platform_profiles','saves','flows','candidate_groups'})
        for key in added:self.assertIn(self.installer.COLLECTION_NAMES[key],text);self.assertNotIn(key,text)
        self.assertTrue((workspace/'CLAUDE.md').exists());self.assert_profile_clean(profile,'codex',backups=1)
        again=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(again['existing_preserved']);self.assertIsNone(again['migration']);self.assertIn('不需要升级','\n'.join(again['messages']))
        self.assertEqual(st.workspace(workspace)[2],new)

    @covers('UPG03')
    def test_current_format_missing_collections_is_filled_in(self):
        """A workspace already on the current format but written before a collection existed is detected by the engine's dry run, not by its version number."""
        profile=self.real/'补集合 用户';workspace=self.real/'早期 0.3 工作区';Fixture(workspace)
        first=workspace/'records/rev_000000.json';state=read_json(first)
        for key in ('saves','platform_profiles'):state.pop(key)
        write_json(first,state);self.assertEqual(state['schema_version'],'0.3')
        with self.assertRaises(WorkbenchError) as cm:st.workspace(workspace)
        self.assertEqual(cm.exception.code,6)
        result=self.installer.install(profile,workspace)
        self.assertEqual((result['migration']['from_schema'],result['migration']['to_schema']),('0.3','0.3'))
        self.assertEqual(result['migration']['preview']['will_add']['collections'],['platform_profiles','saves'])
        self.assertIn('已经补齐','\n'.join(result['messages']));self.assertEqual(st.workspace(workspace)[2]['saves'],[])

    @covers('UPG04')
    def test_failed_migration_restores_records_and_skill(self):
        """When the migration fails, the engine rolls back, the workspace is byte-for-byte what it was, the old skill stays, and the message says so."""
        profile=self.real/'迁移失败 用户';workspace=self.real/'迁移失败 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        old_workspace(workspace);before=tree(workspace);real=self.installer.run_cli
        def faulty(source,args):
            # Same engine code as the command line, with its fault injection switched on for --apply.
            if args[0]=='migrate' and '--apply' in args:
                try:return migration.migrate(workspace,True,'after_commit')
                except WorkbenchError as e:raise WorkbenchError('工作区操作失败；原资料保留。详情：'+str(e),e.code) from None
            return real(source,args)
        with patch.object(self.installer,'run_cli',side_effect=faulty):
            with self.assertRaises(WorkbenchError) as cm:self.installer.install(profile,workspace,upgrade=True)
        self.assertEqual(cm.exception.code,5);self.assertIn('已自动回滚',str(cm.exception))
        self.assertEqual(tree(workspace),before);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest)
        self.assert_profile_clean(profile,'codex')
        notes='\n'.join(cm.exception.install_notes)
        for needle in ('技能没有更换','逐个文件核对一致','没有被改','重新运行安装'):self.assertIn(needle,notes)
        # A fault the real command line reaches: an evidence file is missing, so apply fails after its own backup and rolls back.
        lost=sorted((workspace/'evidence').glob('*.txt'))[0];body=lost.read_bytes();lost.unlink();damaged=tree(workspace)
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(self.package/'install.py'),'--profile-root',str(profile),'--workspace',str(workspace),'--upgrade'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,5,proc.stdout);out=json.loads(proc.stderr)
        self.assertFalse(out['installed']);self.assertIn('已自动回滚',out['error']);self.assertIn('逐个文件核对一致','\n'.join(out['messages']))
        self.assertEqual(tree(workspace),damaged);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest)
        lost.write_bytes(body);self.assertEqual(tree(workspace),before)
        result=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(result['installed']);self.assertEqual(st.workspace(workspace)[2]['schema_version'],'0.3')

    @covers('UPG05')
    def test_switch_failure_after_migration_undoes_both(self):
        """If replacing the skill fails after the records were migrated, the migration is rolled back too: old snapshots and marker are identical, the old skill is back."""
        profile=self.real/'切换失败 用户';workspace=self.real/'切换失败 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        meta=old_workspace(workspace);before=tree(workspace);old=read_json(workspace/f"records/rev_{meta['latest_revision']:06d}.json")
        with self.assertRaises(OSError) as cm:self.installer.install(profile,workspace,upgrade=True,fail_at='switch')
        after=tree(workspace)
        for name,data in before.items():
            if name.startswith(('records/','raw/','evidence/','artifacts/')) or name=='.vv-workbench.json':self.assertEqual(after[name],data,name)
        self.assertEqual({k for k in after if k.startswith('records/')},{k for k in before if k.startswith('records/')})
        self.assertEqual(st.read_records(workspace/'records'),old);self.assertFalse([n for n in names(workspace/'backups') if n.startswith('pre-upgrade-')])
        self.assertEqual((target/'package-manifest.json').read_bytes(),manifest);self.assert_profile_clean(profile,'codex')
        notes='\n'.join(cm.exception.install_notes);self.assertIn('技能已经恢复成安装前的样子',notes);self.assertIn('逐个文件核对一致',notes)
        self.assertTrue(self.installer.install(profile,workspace,upgrade=True)['installed'])

    @covers('UPG06')
    def test_no_migrate_previews_and_changes_nothing(self):
        """With automatic migration switched off, a workspace that needs it gets a preview and a plain explanation; skill and records stay exactly as they were."""
        profile=self.real/'关闭迁移 用户';workspace=self.real/'关闭迁移 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        old_workspace(workspace);before=tree(workspace)
        result=self.installer.install(profile,workspace,upgrade=True,apply_migration=False)
        self.assertFalse(result['installed']);self.assertTrue(result['requires_migration']);self.assertTrue(result['preview']['dry_run'])
        self.assertIn('consent_events',result['preview']['will_add']['collections'])
        text='\n'.join(result['messages'])
        for needle in ('关闭了自动升级','技能没有更换','资料没有动','去掉 --no-migrate'):self.assertIn(needle,text)
        self.assertEqual(tree(workspace),before);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest);self.assert_profile_clean(profile,'codex')
        command=[sys.executable,'-B','-X','utf8',str(self.package/'install.py'),'--profile-root',str(profile),'--workspace',str(workspace),'--upgrade','--no-migrate']
        proc=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,6,proc.stderr);self.assertTrue(json.loads(proc.stdout)['requires_migration']);self.assertEqual(tree(workspace),before)
        proc=subprocess.run(command+['--apply-migration'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,2);self.assertEqual(tree(workspace),before)
        fresh=self.real/'关闭迁移 新用户'
        proc=subprocess.run(command[:5]+['--profile-root',str(fresh),'--workspace',str(workspace),'--no-migrate'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,6,proc.stderr);self.assertFalse(fresh.exists(),'a run that installs nothing must not leave folders behind')

    @covers('UPG07')
    def test_old_skill_backups_keep_latest_two(self):
        """Each upgrade leaves the old copy in the host's backup folder; only the two newest installer-made copies survive, anything else there is untouched."""
        profile=self.real/'备份清理 用户';target,_=self.old_install(profile)['codex'];folder=profile/'.agents/vv-content-workbench-backups'
        for index,name in enumerate(('aaaa000001','bbbb000002','cccc000003')):
            old=folder/(NAME+'.previous-'+name);old.mkdir(parents=True);(old/'SKILL.md').write_text('旧版本 '+name,encoding='utf-8')
            os.utime(old,(1700000000+index*86400,)*2)
        manual=folder/'20261001-手工备份';manual.mkdir();(manual/'留着.txt').write_text('本人手工放的',encoding='utf-8');(folder/'说明.txt').write_text('别删',encoding='utf-8')
        result=self.installer.install(profile,upgrade=True);cleanup=result['targets'][0]['backup_cleanup']
        newest=Path(result['previous_install']).name
        self.assertRegex(newest,r'^vv-content-workbench\.previous-\d{8}-\d{6}-[0-9a-f]{6}$')
        self.assertEqual((cleanup['before'],cleanup['others_untouched'],cleanup['failed']),(4,2,[]))
        self.assertEqual(sorted(cleanup['removed']),[NAME+'.previous-aaaa000001',NAME+'.previous-bbbb000002'])
        self.assertEqual(sorted(cleanup['kept']),sorted([NAME+'.previous-cccc000003',newest]))
        self.assertEqual(names(folder),sorted(['20261001-手工备份',NAME+'.previous-cccc000003',newest,'说明.txt']))
        self.assertEqual((manual/'留着.txt').read_text(encoding='utf-8'),'本人手工放的')
        text='\n'.join(result['messages']);self.assertIn('清理前有 4 份',text);self.assertIn('只保留最近 2 份',text);self.assertIn('现在剩 2 份',text)
        make_old(target);third=self.installer.install(profile,upgrade=True)
        self.assertEqual(sorted(third['targets'][0]['backup_cleanup']['kept']),sorted([newest,Path(third['previous_install']).name]))
        self.assertEqual(len([n for n in names(folder) if n.startswith(NAME+'.previous-')]),2)
        # Installer-stamped names sort by their own time even when folder times disagree.
        lab=self.real/'备份排序';stamped=[NAME+'.previous-20260101-000000-aaaaaa',NAME+'.previous-20260301-000000-bbbbbb',NAME+'.previous-20260201-000000-cccccc']
        for index,name in enumerate(stamped):
            (lab/name).mkdir(parents=True);os.utime(lab/name,(1800000000-index*86400,)*2)
        self.assertEqual(self.installer.prune_backups(lab)['removed'],[stamped[0]])

    @covers('UPG08','A63:PowerShell')
    def test_powershell_upgrades_and_migrates_by_default(self):
        """The PowerShell entry upgrades and migrates a named old workspace with no extra switches, explains it in Chinese, and -NoMigration only previews."""
        if os.name!='nt':self.skipTest('Windows only')
        if not shells():self.skipTest('PowerShell not available')
        for shell in shells():
            with self.subTest(shell=shell):
                profile=self.real/('PS 自动迁移 '+Path(shell).stem);workspace=self.real/('PS 旧资料 '+Path(shell).stem);target,manifest=self.old_install(profile)['codex']
                old_workspace(workspace);before=tree(workspace)
                command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Python',sys.executable]
                held=subprocess.run(command+['-NoMigration'],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(held.returncode,6,held.stdout+held.stderr)
                for needle in ('没有安装（错误码 6）','关闭了自动升级','技能没有更换','资料没有动'):self.assertIn(needle,held.stdout)
                self.assertEqual(tree(workspace),before);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest)
                done=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                for needle in ('安装完成。','Codex：已升级到','已经升级到 0.3 格式','pre-upgrade-','旧版本备份'):self.assertIn(needle,done.stdout)
                self.assertEqual(st.workspace(workspace)[2]['schema_version'],'0.3');self.assert_profile_clean(profile,'codex',backups=1)
                broken=subprocess.run(command[:-2]+['-Python',str(self.real/'不存在的 python.exe')],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(broken.returncode,4);self.assertIn('什么都没有安装',broken.stdout)

    # ---- R-001: Claude Code as a host ------------------------------------------

    @covers('HOST01')
    def test_claude_install_repeat_and_upgrade(self):
        """--host claude installs to .claude/skills in a fake home with Chinese and spaces; repeat keeps it; upgrade moves the old copy outside skills."""
        profile=self.real/'克劳德 中文 用户';workspace=profile/'文档'/'克劳德 工作区';target=profile/'.claude/skills'/NAME
        first=self.installer.install(profile,workspace,hosts=('claude',))
        self.assertTrue(first['installed']);self.assertEqual(Path(first['skill_path']),target);self.installer.verified_files(target)
        self.assertEqual([t['host'] for t in first['targets']],['claude']);self.assertFalse((profile/'.agents').exists())
        self.assertIn('/'+NAME,first['next_action']);self.assertNotIn('$'+NAME,first['next_action'])
        record=workspace/'records/rev_000000.json';before=record.read_bytes()
        again=self.installer.install(profile,workspace,hosts=('claude',))
        self.assertTrue(again['existing_preserved']);self.assertEqual(before,record.read_bytes());self.assert_profile_clean(profile,'claude')
        make_old(target)
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(profile,workspace,hosts=('claude',))
        self.assertEqual(cm.exception.code,6);self.assertIn('Claude Code',str(cm.exception))
        result=self.installer.install(profile,workspace,upgrade=True,hosts=('claude',))
        self.assertEqual(result['version'],read_json(SOURCE/'version.json')['version']);self.installer.verified_files(target)
        previous=Path(result['previous_install'])
        self.assertEqual(previous.parent,profile/'.claude/vv-content-workbench-backups');self.assertFalse(previous.is_relative_to(profile/'.claude/skills'))
        self.assertTrue((previous/'skills'/NAME/'SKILL.md').exists());self.assertEqual(before,record.read_bytes());self.assert_profile_clean(profile,'claude',backups=1)
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(profile,profile/'.claude/skills/我的资料',hosts=('claude',))
        self.assertEqual(cm.exception.code,4)
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(profile,workspace,hosts=('cursor',))
        self.assertEqual(cm.exception.code,4)

    @covers('HOST02')
    def test_claude_switch_failure_restores_old_copy(self):
        """A failure while switching the Claude Code copy puts the exact old copy back and leaves no staging or backup folder."""
        profile=self.real/'克劳德 回滚 用户';target,manifest=self.old_install(profile,('claude',))['claude']
        with self.assertRaises(OSError) as cm:self.installer.install(profile,upgrade=True,fail_at='switch',hosts=('claude',))
        self.assertEqual((target/'package-manifest.json').read_bytes(),manifest);self.assertTrue((target/'SKILL.md').exists())
        self.assert_profile_clean(profile,'claude');self.assertEqual(names(profile/'.claude'),['agents','skills'])
        self.assertIn('技能已经恢复成安装前的样子（Claude Code）','\n'.join(cm.exception.install_notes))
        fresh=self.real/'克劳德 首装失败 用户'
        with self.assertRaises(OSError):self.installer.install(fresh,fail_at='switch',hosts=('claude',))
        self.assertFalse(fresh.exists())

    @covers('HOST03')
    def test_auto_installs_detected_hosts_all_or_nothing(self):
        """auto installs to the hosts the profile has (both when both or neither are found); if one host fails, every host is put back."""
        profile=self.real/'双宿主 用户';profile.mkdir()
        self.assertEqual(self.installer.detect_hosts(profile),(dict(codex=False,claude=False),['codex','claude']))
        (profile/'.claude').mkdir();self.assertEqual(self.installer.detect_hosts(profile)[1],['claude'])
        (profile/'.codex').mkdir();self.assertEqual(self.installer.detect_hosts(profile)[1],['codex','claude'])
        command=[sys.executable,'-B','-X','utf8',str(self.package/'install.py'),'--profile-root',str(profile),'--host','auto']
        proc=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertEqual([t['host'] for t in out['targets']],['codex','claude']);self.assertEqual(out['hosts_detected'],dict(codex=True,claude=True))
        targets={h:profile/self.installer.HOSTS[h]['skills']/NAME for h in ('codex','claude')}
        for target in targets.values():self.installer.verified_files(target)
        self.assertIn('$'+NAME,out['next_action']);self.assertIn('/'+NAME,out['next_action'])
        old={h:make_old(t) for h,t in targets.items()}
        with self.assertRaises(OSError) as cm:self.installer.install(profile,upgrade=True,fail_at='switch:claude',hosts=('codex','claude'))
        for h,t in targets.items():
            self.assertEqual((t/'package-manifest.json').read_bytes(),old[h],h);self.assert_profile_clean(profile,h)
        self.assertIn('Codex、Claude Code','\n'.join(cm.exception.install_notes))
        proc=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,6);self.assertIn('--upgrade',json.loads(proc.stderr)['error'])
        for h,t in targets.items():self.assertEqual((t/'package-manifest.json').read_bytes(),old[h],h)
        proc=subprocess.run(command+['--upgrade'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertEqual([(t['host'],t['existing_preserved']) for t in out['targets']],[('codex',False),('claude',False)])
        for h,t in targets.items():
            self.installer.verified_files(t);self.assert_profile_clean(profile,h,backups=1)
        only=self.real/'只有克劳德 用户';(only/'.claude').mkdir(parents=True)
        proc=subprocess.run(command[:6]+[str(only),'--host','auto'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual([t['host'] for t in json.loads(proc.stdout)['targets']],['claude']);self.assertFalse((only/'.agents').exists())
        nobody=self.real/'都没检测到 用户'
        proc=subprocess.run(command[:6]+[str(nobody),'--host','auto'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(proc.returncode,0,proc.stderr);out=json.loads(proc.stdout)
        self.assertEqual([t['host'] for t in out['targets']],['codex','claude']);self.assertIn('没有检测到 Codex 或 Claude Code',out['messages'][0])

    @covers('HOST04')
    def test_workspace_instructions_for_both_hosts(self):
        """init writes AGENTS.md and CLAUDE.md, adds a missing one to an existing workspace, never overwrites, and both name the new capabilities and the right way to call the skill."""
        skill=self.installer.SOURCE;workspace=self.real/'两份说明 工作区'
        run=self.installer.run_cli;created=run(skill,['init','--workspace',str(workspace),'--synthetic'])
        self.assertEqual(created['instructions_written'],['AGENTS.md','CLAUDE.md'])
        agents=(workspace/'AGENTS.md').read_text(encoding='utf-8');claude=(workspace/'CLAUDE.md').read_text(encoding='utf-8')
        self.assertEqual((workspace/'AGENTS.md').read_bytes(),(skill/'assets/workspace-AGENTS.md').read_bytes())
        self.assertEqual((workspace/'CLAUDE.md').read_bytes(),(skill/'assets/workspace-CLAUDE.md').read_bytes())
        self.assertIn('$'+NAME,agents);self.assertNotIn('/'+NAME,agents);self.assertIn('/'+NAME,claude);self.assertNotIn('$'+NAME,claude)
        for text in (agents,claude):
            for needle in ('收藏箱','saves add','平台档案','platform init','留言箱','inbox done','创作流程','flow show','“创作”页','workbench.py'):self.assertIn(needle,text)
        (workspace/'CLAUDE.md').write_text('# 我自己写的说明\n',encoding='utf-8');(workspace/'AGENTS.md').unlink()
        again=run(skill,['init','--workspace',str(workspace)])
        self.assertTrue(again['existing_preserved']);self.assertEqual(again['instructions_written'],['AGENTS.md'])
        self.assertEqual((workspace/'CLAUDE.md').read_text(encoding='utf-8'),'# 我自己写的说明\n')
        self.assertEqual(run(skill,['init','--workspace',str(workspace)])['instructions_written'],[])
        manual=(skill/'SKILL.md').read_text(encoding='utf-8');guide=(self.package/'00_安装与开始使用.md').read_text(encoding='utf-8')
        for text in (manual,guide):
            self.assertIn('Codex',text);self.assertIn('`$'+NAME+'`',text);self.assertIn('Claude Code',text);self.assertIn('`/'+NAME+'`',text)
        for needle in ('Install-Claude.ps1','--host claude','--host auto','-Target auto','--no-migrate','-NoMigration','pre-upgrade-'):self.assertIn(needle,guide)
        help_text=subprocess.run([sys.executable,'-B','-X','utf8',str(self.package/'install.py'),'--help'],capture_output=True,text=True,encoding='utf-8').stdout
        for flag in ('--host','--workspace','--upgrade','--no-migrate','--apply-migration','--profile-root'):self.assertIn(flag,help_text)

    @covers('HOST05','A63:PowerShell')
    def test_powershell_claude_and_auto_targets(self):
        """Install-Claude.ps1 installs to .claude/skills only; Install-Codex.ps1 -Target auto installs to every detected host; both report in Chinese."""
        if os.name!='nt':self.skipTest('Windows only')
        if not shells():self.skipTest('PowerShell not available')
        for shell in shells():
            with self.subTest(shell=shell):
                profile=self.real/('PS 克劳德 用户 '+Path(shell).stem);base=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File']
                command=base+[str(self.package/'Install-Claude.ps1'),'-ProfileRoot',str(profile),'-Python',sys.executable]
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                for needle in ('安装目标：Claude Code','安装完成。','Claude Code：已安装','只装了技能','/'+NAME):self.assertIn(needle,result.stdout)
                target=profile/'.claude/skills'/NAME;self.installer.verified_files(target);self.assertEqual(names(profile),['.claude'])
                result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn('没有改动',result.stdout)
                make_old(target)
                result=subprocess.run(command+['-Json'],capture_output=True,text=True,encoding='utf-8');self.assertEqual(result.returncode,0,result.stderr)
                out=json.loads(result.stdout);self.assertEqual([(t['host'],t['existing_preserved']) for t in out['targets']],[('claude',False)])
                self.assertTrue(Path(out['previous_install']).is_relative_to(profile/'.claude/vv-content-workbench-backups'))
                both=self.real/('PS 双宿主 用户 '+Path(shell).stem);(both/'.codex').mkdir(parents=True);(both/'.claude').mkdir()
                result=subprocess.run(base+[str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(both),'-Python',sys.executable,'-Target','auto'],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                for needle in ('Codex：已安装','Claude Code：已安装','$'+NAME,'/'+NAME):self.assertIn(needle,result.stdout)
                for h in ('codex','claude'):self.installer.verified_files(both/self.installer.HOSTS[h]['skills']/NAME)
                result=subprocess.run(base+[str(self.package/'Install-Codex.ps1'),'-ProfileRoot',str(both),'-Python',sys.executable,'-Host','claude','-Json'],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stderr);self.assertEqual([t['host'] for t in json.loads(result.stdout)['targets']],['claude'])

    # ---- R-040: the core and its method family install as one group -------------

    def rehash(self,core,rel):
        """After a test edits one installed file, update the copy's own manifest so it still verifies (as an older install would)."""
        m=read_json(core/'package-manifest.json')
        for row in m['files']:
            if row['path']==rel:row['sha256']=hashlib.sha256((core/rel).read_bytes()).hexdigest()
        m['version']='0.1.test';write_json(core/'package-manifest.json',m)

    @covers('R040')
    def test_group_install_upgrade_and_conflicts(self):
        """A host gets the core, the eleven method skills and (Claude Code) the tianji agent file together. A tianji-* folder the installer did not put there, or a tianji agent that is someone else's or was edited, stops the install before anything changes. A member the old core registered and the new one does not goes into the backup; another edition of the core needs --switch-edition and then goes into the backup too."""
        units=self.installer.units();self.assertEqual(len(units),12);self.assertEqual(units[0],NAME)
        profile=self.real/'整组 用户';self.installer.install(profile,hosts=('claude','codex'))
        for host in ('.claude','.agents'):
            self.assertEqual(names(profile/host/'skills'),sorted(units))
            for u in units:self.installer.verified_files(profile/host/'skills'/u,u)
        agent=profile/'.claude/agents/tianji.md';self.assertEqual(agent.read_bytes(),(self.package/'agents/tianji.md').read_bytes());self.assertFalse((profile/'.agents/agents').exists())
        stray=self.real/'整组 冲突';(stray/'.claude/skills/tianji-vlog').mkdir(parents=True);(stray/'.claude/skills/tianji-vlog/我的.md').write_text('我自己的',encoding='utf-8')
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(stray,hosts=('claude',))
        self.assertEqual(cm.exception.code,6);self.assertIn('不是天机装的',str(cm.exception));self.assertEqual(names(stray/'.claude/skills'),['tianji-vlog'])
        other=self.real/'整组 别人的 Agent';(other/'.claude/agents').mkdir(parents=True);(other/'.claude/agents/tianji.md').write_text('别人的 Agent',encoding='utf-8')
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(other,hosts=('claude',))
        self.assertEqual(cm.exception.code,6);self.assertFalse((other/'.claude/skills').exists())
        core=profile/'.claude/skills'/NAME;original=agent.read_bytes()
        agent.write_bytes(original+'\n我加的一行\n'.encode('utf-8'));make_old(core)
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(profile,upgrade=True,hosts=('claude',))
        self.assertIn('内容被改过',str(cm.exception));self.assertEqual(agent.read_bytes(),original+'\n我加的一行\n'.encode('utf-8'))
        agent.write_bytes(original)
        family=core/'knowledge/family.json';data=read_json(family);data['members']['tianji-old']=dict(data['members']['tianji-prop']);write_json(family,data);self.rehash(core,'knowledge/family.json')
        (profile/'.claude/skills/tianji-old').mkdir();(profile/'.claude/skills/tianji-old/SKILL.md').write_text('旧成员',encoding='utf-8')
        up=self.installer.install(profile,upgrade=True,hosts=('claude',))
        self.assertEqual(up['targets'][0]['removed'],['tianji-old']);self.assertFalse((profile/'.claude/skills/tianji-old').exists())
        previous=Path(up['previous_install']);self.assertTrue((previous/'skills/tianji-old/SKILL.md').exists());self.assertTrue((previous/'skills'/NAME/'SKILL.md').exists())
        self.assert_profile_clean(profile,'claude',backups=1)
        edition=self.real/'整组 另一版';local=edition/'.claude/skills/vv-content-workbench-local';local.mkdir(parents=True);(local/'SKILL.md').write_text('本地版',encoding='utf-8')
        with self.assertRaises(WorkbenchError) as cm:self.installer.install(edition,hosts=('claude',))
        self.assertEqual(cm.exception.code,6);self.assertIn('--switch-edition',str(cm.exception));self.assertTrue(local.exists())
        switched=self.installer.install(edition,hosts=('claude',),switch_edition=True)
        self.assertEqual(switched['targets'][0]['removed'],['vv-content-workbench-local']);self.assertFalse(local.exists())
        self.assertTrue((Path(switched['previous_install'])/'skills/vv-content-workbench-local/SKILL.md').exists())

    @covers('R040')
    def test_group_switch_failure_part_way_restores_every_member(self):
        """A failure after some of the twelve folders were switched puts every old folder and the agent file back exactly, and leaves no staging or backup folder."""
        profile=self.real/'整组 回滚 用户';self.old_install(profile,('claude',))
        skills=profile/'.claude/skills';before={u:(skills/u/'package-manifest.json').read_bytes() for u in self.installer.units()};agent=(profile/'.claude/agents/tianji.md').read_bytes()
        with self.assertRaises(OSError):self.installer.install(profile,upgrade=True,fail_at='switch:claude:5',hosts=('claude',))
        self.assertEqual({u:(skills/u/'package-manifest.json').read_bytes() for u in self.installer.units()},before)
        self.assertEqual((profile/'.claude/agents/tianji.md').read_bytes(),agent);self.assert_profile_clean(profile,'claude')

    @covers('R042')
    def test_linked_agents_folder_is_skipped_not_written_through(self):
        """R-042: when ~/.claude/agents is a junction (shared with another project), the skills install as usual, tianji.md is not written into the linked folder, and the result says so and how to place it by hand."""
        if os.name!='nt':self.skipTest('Windows junctions only')
        import _winapi
        profile=self.real/'联接 Agent 用户';other=self.real/'另一个项目的 agents';other.mkdir(parents=True);(other/'别人的.md').write_text('别人的 Agent',encoding='utf-8')
        (profile/'.claude').mkdir(parents=True);_winapi.CreateJunction(str(other),str(profile/'.claude/agents'))
        result=self.installer.install(profile,hosts=('claude',))
        self.assertTrue(result['installed']);self.assertEqual(names(profile/'.claude/skills'),sorted(self.installer.units()))
        self.assertEqual(names(other),['别人的.md']);target=result['targets'][0]
        self.assertIsNone(target['agent_path']);self.assertIn('不往链接里写',target['agent_skipped']);self.assertIn('agents/tianji.md','\n'.join(result['messages']))
        again=self.installer.install(profile,hosts=('claude',));self.assertTrue(again['existing_preserved'])

    @covers('R040')
    def test_package_paths_fit_a_default_double_extraction(self):
        """Inside the package the skills sit under skills/<name>/; with the folder a default Windows "extract all" adds twice (about 80 characters) the longest path stays within Install-Codex.ps1's 240."""
        longest=max(len(p.relative_to(self.package).as_posix()) for p in self.package.rglob('*') if p.is_file())
        prefix=len('C:\\Users\\abcdefghij\\Downloads\\')+2*len(self.package.name)+2
        self.assertLessEqual(prefix+longest,240,(prefix,longest));self.assertTrue((self.package/'skills'/NAME/'SKILL.md').exists());self.assertFalse((self.package/'codex').exists())

if __name__=='__main__':unittest.main(verbosity=2)

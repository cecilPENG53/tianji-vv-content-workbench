"""Installer upgrade safety (ported from the original edition's v0.3.0 UPG tests): records backup, automatic migration, all-or-nothing rollback, old copies pruned to two."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import SOURCE,Fixture,covers,st,migration
from test_local_library import load
from test_migration_v03 import old_workspace,tree
from common import WorkbenchError,read_json,write_json

NAME='vv-content-workbench-local'

def make_old(target):
    """Turn an installed copy into an 'older version': same verified files, different manifest version."""
    m=read_json(target/'package-manifest.json');m['version']='0.1.test';write_json(target/'package-manifest.json',m)
    return (target/'package-manifest.json').read_bytes()

def names(folder):
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []

def shells():
    found=[shutil.which(name) for name in ('powershell','pwsh')]
    return [s for i,s in enumerate(found) if s and s not in found[:i]]


class InstallerUpgrade(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-local-upgrade-');self.addCleanup(self.tmp.cleanup)
        self.real=Path(self.tmp.name).resolve()
        self.installer=load('vv_local_installer_upgrade',SOURCE/'install.py')

    def old_install(self,profile,hosts=('codex',)):
        """A profile that already has an older copy installed for each host; returns {host:(target,manifest bytes)}."""
        scratch=self.real/(profile.name+' 首装资料');Fixture(scratch)
        self.installer.install(profile,scratch,hosts=hosts);found={}
        for h in hosts:
            target=profile/self.installer.HOSTS[h]['skills']/NAME;found[h]=(target,make_old(target))
        return found

    def assert_profile_clean(self,profile,host,backups=0):
        h=self.installer.HOSTS[host];base=(profile/h['skills']).parent
        self.assertEqual(names(profile/h['skills']),sorted(self.installer.units()));self.assertFalse([n for n in names(base) if 'stage-' in n],names(base))
        self.assertEqual(len(names(profile/h['backups'])),backups)

    @covers('UPG02')
    def test_upgrade_migrates_old_workspace_automatically(self):
        """A 0.2 workspace is backed up, migrated to 0.3, every old file kept byte for byte, and the change explained in plain Chinese."""
        profile=self.real/'自动迁移 用户';workspace=self.real/'旧资料 0.2 工作区';target,_=self.old_install(profile)['codex']
        meta=old_workspace(workspace);before=tree(workspace);old=read_json(workspace/f"records/rev_{meta['latest_revision']:06d}.json")
        result=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(result['installed']);self.assertEqual(result['edition'],'local')
        self.assertEqual((result['migration']['from_schema'],result['migration']['to_schema']),('0.2','0.3'))
        backup=Path(result['records_backup']);self.assertEqual(backup.parent,workspace/'backups');self.assertTrue(backup.name.startswith('pre-upgrade-'))
        saved=tree(backup);self.assertEqual(saved['.vv-workbench.json'],before['.vv-workbench.json'])
        after=tree(workspace)
        for name,data in before.items():
            if name!='.vv-workbench.json':self.assertEqual(after[name],data,name)
        _,config,new=st.workspace(workspace)
        self.assertEqual((new['schema_version'],config['format_version'],new['revision']),('0.3','0.3',old['revision']+1))
        self.assertEqual(new['raw_turns'],old['raw_turns']);self.assertEqual(new['facts'],old['facts'])
        text='\n'.join(result['messages'])
        for needle in ('0.2 格式','已经升级到 0.3',str(backup),'收藏箱','平台档案','一个字都没改'):self.assertIn(needle,text)
        self.assertTrue((workspace/'CLAUDE.md').exists());self.assertIn('/vv-content-workbench-local',(workspace/'CLAUDE.md').read_text(encoding='utf-8'))
        self.assertTrue(result['knowledge']['library']['section_count']>0)
        self.assert_profile_clean(profile,'codex',backups=1)
        again=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(again['existing_preserved']);self.assertIsNone(again['migration']);self.assertIn('不需要升级','\n'.join(again['messages']))
        self.assertEqual(st.workspace(workspace)[2],new)

    @covers('UPG04')
    def test_failed_migration_restores_records_and_skill(self):
        """A failed migration leaves the workspace byte for byte as it was and keeps the old skill; a retry then succeeds."""
        profile=self.real/'迁移失败 用户';workspace=self.real/'迁移失败 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        old_workspace(workspace);before=tree(workspace);real=self.installer.run_cli
        def faulty(source,args):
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
        result=self.installer.install(profile,workspace,upgrade=True)
        self.assertTrue(result['installed']);self.assertEqual(st.workspace(workspace)[2]['schema_version'],'0.3')

    @covers('UPG05')
    def test_switch_failure_after_migration_undoes_both(self):
        """If replacing the skill fails after the records were migrated, the migration is rolled back and the old skill is back."""
        profile=self.real/'切换失败 用户';workspace=self.real/'切换失败 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        meta=old_workspace(workspace);before=tree(workspace);old=read_json(workspace/f"records/rev_{meta['latest_revision']:06d}.json")
        with self.assertRaises(OSError) as cm:self.installer.install(profile,workspace,upgrade=True,fail_at='switch')
        after=tree(workspace)
        for name,data in before.items():
            if name.startswith(('records/','raw/','evidence/','artifacts/')) or name=='.vv-workbench.json':self.assertEqual(after[name],data,name)
        self.assertEqual(st.read_records(workspace/'records'),old);self.assertFalse([n for n in names(workspace/'backups') if n.startswith('pre-upgrade-')])
        self.assertEqual((target/'package-manifest.json').read_bytes(),manifest);self.assert_profile_clean(profile,'codex')
        notes='\n'.join(cm.exception.install_notes);self.assertIn('技能已经恢复成安装前的样子',notes);self.assertIn('逐个文件核对一致',notes)
        self.assertTrue(self.installer.install(profile,workspace,upgrade=True)['installed'])

    @covers('UPG06')
    def test_no_migrate_previews_and_changes_nothing(self):
        """With automatic migration off, an old workspace gets a preview; skill and records stay exactly as they were."""
        profile=self.real/'关闭迁移 用户';workspace=self.real/'关闭迁移 0.2 工作区';target,manifest=self.old_install(profile)['codex']
        old_workspace(workspace);before=tree(workspace)
        result=self.installer.install(profile,workspace,upgrade=True,apply_migration=False)
        self.assertFalse(result['installed']);self.assertTrue(result['requires_migration']);self.assertTrue(result['preview']['dry_run'])
        text='\n'.join(result['messages'])
        for needle in ('关闭了自动升级','技能没有更换','资料没有动','去掉 --no-migrate'):self.assertIn(needle,text)
        self.assertEqual(tree(workspace),before);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest);self.assert_profile_clean(profile,'codex')
        command=[sys.executable,'-B','-X','utf8',str(SOURCE/'install.py'),'--profile-root',str(profile),'--workspace',str(workspace),'--host','codex','--upgrade','--no-migrate']
        proc=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,6,proc.stderr);self.assertTrue(json.loads(proc.stdout)['requires_migration']);self.assertEqual(tree(workspace),before)

    @covers('UPG07')
    def test_old_skill_backups_keep_latest_two(self):
        """Only the two newest local-edition copies survive in the backup folder; the original edition's copies and anything else there are untouched."""
        profile=self.real/'备份清理 用户';self.old_install(profile);folder=profile/'.agents/vv-content-workbench-backups'
        for index,name in enumerate(('aaaa000001','bbbb000002','cccc000003')):
            old=folder/(NAME+'.previous-'+name);old.mkdir(parents=True);(old/'SKILL.md').write_text('旧版本 '+name,encoding='utf-8')
            os.utime(old,(1700000000+index*86400,)*2)
        original=folder/'vv-content-workbench.previous-dddd000004';original.mkdir();(original/'SKILL.md').write_text('原版旧版本',encoding='utf-8')
        workspace=self.real/'备份清理 工作区';Fixture(workspace)
        result=self.installer.install(profile,workspace,upgrade=True,hosts=('codex',));cleanup=result['targets'][0]['backup_cleanup']
        newest=Path(result['previous_install']).name
        self.assertRegex(newest,r'^vv-content-workbench-local\.previous-\d{8}-\d{6}-[0-9a-f]{6}$')
        self.assertEqual((cleanup['before'],cleanup['others_untouched'],cleanup['failed']),(4,1,[]))
        self.assertEqual(sorted(cleanup['removed']),[NAME+'.previous-aaaa000001',NAME+'.previous-bbbb000002'])
        self.assertEqual(names(folder),sorted([NAME+'.previous-cccc000003',newest,'vv-content-workbench.previous-dddd000004']))
        self.assertEqual((original/'SKILL.md').read_text(encoding='utf-8'),'原版旧版本')

    @covers('UPG08')
    def test_powershell_upgrades_and_migrates_by_default(self):
        """Install-Codex.ps1 upgrades and migrates an old workspace with no extra switches; -NoMigration only previews."""
        if os.name!='nt':self.skipTest('Windows only')
        if not shells():self.skipTest('PowerShell not available')
        # The script writes its install log next to itself, so run it from a copy of the package, never from the source tree.
        package=self.real/'安装包副本';shutil.copytree(SOURCE,package,ignore=shutil.ignore_patterns('安装体检结果.txt'))
        for shell in shells():
            with self.subTest(shell=shell):
                profile=self.real/('PS 自动迁移 '+Path(shell).stem);workspace=self.real/('PS 旧资料 '+Path(shell).stem);target,manifest=self.old_install(profile)['codex']
                old_workspace(workspace);before=tree(workspace)
                command=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(package/'Install-Codex.ps1'),'-ProfileRoot',str(profile),'-Workspace',str(workspace),'-Host_','codex','-Python',sys.executable]
                held=subprocess.run(command+['-NoMigration'],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(held.returncode,6,held.stdout+held.stderr)
                for needle in ('错误码 6','关闭了自动升级','技能没有更换','资料没有动'):self.assertIn(needle,held.stdout)
                self.assertEqual(tree(workspace),before);self.assertEqual((target/'package-manifest.json').read_bytes(),manifest)
                done=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                for needle in ('安装完成','已升级到','已经升级到 0.3 格式','pre-upgrade-'):self.assertIn(needle,done.stdout)
                self.assertEqual(st.workspace(workspace)[2]['schema_version'],'0.3');self.assert_profile_clean(profile,'codex',backups=1)


if __name__=='__main__':
    unittest.main(verbosity=2)

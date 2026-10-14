"""Installer v0.2.6: environment check, Codex and Claude Code targets, rollback across hosts."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture, SOURCE
from test_local_library import load
import state_service as st

NAME = 'vv-content-workbench-local'


class InstallerHosts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='vv-hosts-')
        self.root = Path(self.tmp.name)
        self.profile = (self.root / '用户 根目录').resolve()
        self.profile.mkdir()
        self.f = Fixture(self.root / '学员 合成工作区')
        self.installer = load('vv_local_installer_hosts', SOURCE / 'install.py')

    def tearDown(self):
        self.tmp.cleanup()

    def no_commands(self):
        # Host detection must not depend on what happens to be on this machine's PATH.
        return patch.object(self.installer.shutil, 'which', return_value=None)

    def test_detects_hosts_from_profile_folders(self):
        """Only the hosts actually present are chosen; none present means both."""
        with self.no_commands():
            found, chosen = self.installer.detect_hosts(self.profile)
            self.assertEqual(found, dict(codex=False, claude=False))
            self.assertEqual(chosen, ['codex', 'claude'])
            (self.profile / '.claude').mkdir()
            found, chosen = self.installer.detect_hosts(self.profile)
            self.assertEqual(chosen, ['claude'])
            (self.profile / '.codex').mkdir()
            self.assertEqual(self.installer.detect_hosts(self.profile)[1], ['codex', 'claude'])

    def test_environment_report_lists_every_check(self):
        """The pre-install check reports Python, package, disk, path, both hosts and the workspace, each with a fix."""
        with self.no_commands():
            env = self.installer.environment(self.profile, self.f.path, ['codex', 'claude'])
        keys = [c['key'] for c in env['checks']]
        for key in ('python', 'package', 'disk', 'path', 'host_codex', 'host_claude', 'ai_app', 'workspace'):
            self.assertIn(key, keys)
        self.assertTrue(env['ok'])
        missing_app = next(c for c in env['checks'] if c['key'] == 'ai_app')
        self.assertFalse(missing_app['ok'])
        self.assertIn('Claude Code', missing_app['fix'])
        self.assertTrue(all(c['fix'] for c in env['checks'] if not c['ok']))

    def test_environment_works_before_profile_folders_exist(self):
        """A brand-new profile path (nothing created yet) still gets a disk-space reading instead of crashing."""
        fresh = self.root / '还没创建的用户目录'
        with self.no_commands():
            env = self.installer.environment(fresh, self.f.path, ['codex'])
        disk = next(c for c in env['checks'] if c['key'] == 'disk')
        self.assertIn('MB', disk['detail'])

    def test_installs_to_both_hosts_and_writes_claude_md(self):
        """Both copies are verified; workspace gets AGENTS.md and CLAUDE.md; personal records stay unchanged."""
        self.f.fact('合成用户经营一家咖啡店。')
        before = self.f.state
        (self.f.path / 'CLAUDE.md').unlink(missing_ok=True)
        result = self.installer.install(self.profile, self.f.path, hosts=('codex', 'claude'))
        self.assertTrue(result['installed'])
        paths = {t['host']: Path(t['skill_path']) for t in result['targets']}
        self.assertEqual(paths['codex'], self.profile / '.agents/skills' / NAME)
        self.assertEqual(paths['claude'], self.profile / '.claude/skills' / NAME)
        for p in paths.values():
            self.installer.verified_files(p)
        self.assertTrue((self.f.path / 'AGENTS.md').exists())
        self.assertTrue((self.f.path / 'CLAUDE.md').exists())
        self.assertEqual(st.workspace(self.f.path)[2], before)
        self.assertIn('/' + NAME, result['next_action'])
        self.assertIn('$' + NAME, result['next_action'])
        again = self.installer.install(self.profile, self.f.path, hosts=('codex', 'claude'))
        self.assertTrue(again['existing_preserved'])

    def test_failed_second_host_rolls_back_the_first(self):
        """If switching one host fails, the other host's new copy is removed and its old copy restored."""
        old = self.profile / '.agents/skills' / NAME
        old.mkdir(parents=True)
        (old / 'package-manifest.json').write_text(json.dumps(dict(name=NAME, version='0.0.1', files=[])), encoding='utf-8')
        real = self.installer.install_one

        def flaky(profile, host, manifest, upgrade, fail_at=None):
            return real(profile, host, manifest, upgrade, 'switch' if host == 'claude' else None)

        with patch.object(self.installer, 'install_one', side_effect=flaky):
            with self.assertRaises(OSError):
                self.installer.install(self.profile, self.f.path, upgrade=True, hosts=('codex', 'claude'))
        self.assertEqual(json.loads((old / 'package-manifest.json').read_text(encoding='utf-8'))['version'], '0.0.1')
        self.assertFalse((self.profile / '.claude/skills' / NAME).exists())
        leftovers = [p.name for p in (self.profile / '.claude/skills').iterdir()] if (self.profile / '.claude/skills').exists() else []
        self.assertEqual(leftovers, [])

    def test_readme_for_ai_points_at_real_entry_points(self):
        """README's AI steps name files that ship in the package and flags the installers really accept."""
        readme = (SOURCE / 'README.md').read_text(encoding='utf-8')
        self.assertIn('给 AI 的安装步骤', readme.split('---')[0])
        shipped = set(json.loads((SOURCE / 'distribution-files.json').read_text(encoding='utf-8'))['files'])
        for name in ('README.md', 'Install-Codex.ps1', 'install.py', '双击安装.bat', '02_使用手册.md'):
            self.assertIn(name, shipped)
        self.assertIn('Install-Codex.ps1"', readme)
        self.assertIn('install.py" --host auto --upgrade', readme)
        ps1 = (SOURCE / 'Install-Codex.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('[string]$Workspace', ps1)
        self.assertIn('[Console]::OutputEncoding = [System.Text.Encoding]::UTF8', ps1)
        help_text = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SOURCE / 'install.py'), '--help'],
                                   capture_output=True, text=True, encoding='utf-8').stdout
        for flag in ('--host', '--upgrade', '--workspace', '--check-only'):
            self.assertIn(flag, help_text)

    def test_check_only_cli_installs_nothing(self):
        """`install.py --check-only` prints the report and leaves both skill folders untouched."""
        proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SOURCE / 'install.py'), '--profile-root', str(self.profile),
                               '--workspace', str(self.f.path), '--host', 'claude', '--check-only'],
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertFalse(out['installed'])
        self.assertTrue(out['environment']['ok'])
        self.assertFalse((self.profile / '.claude/skills' / NAME).exists())
        self.assertFalse((self.profile / '.agents/skills' / NAME).exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

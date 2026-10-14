"""A whole workspace folder can be copied to another place (or computer) and keeps working there."""
import shutil
import tempfile
import unittest
from pathlib import Path
from test_acceptance import Fixture, rt, st, privacy
import test_learning
from common import uid
import learning_service as lr
import workbench


def cli(*args):
    return workbench.run(workbench.parser().parse_args([str(a) for a in args]))


class WorkspaceRelocation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='vv-move-')
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.f = Fixture(root / '旧电脑' / '资料 工作区')
        self.target = root / '新电脑 D盘' / '我的天机资料'

    def populate(self):
        """Fact, task chain with a draft version, a read knowledge excerpt and a confirmed learning."""
        f = self.f
        f.fact('合成用户经营一家咖啡店。')
        task, _, hook, _ = f.chain()
        f.version(task, hook)
        found = cli('knowledge', 'search', '--workspace', f.path, '--task-type', 'hooks', '--query', '老板创始人IP自然流提问')
        candidate = next(c for c in found['candidates'] if c['source_id'].startswith('LKB-'))
        read = cli('knowledge', 'read', '--workspace', f.path, '--source-id', candidate['source_id'], '--locator', candidate['locator'],
                   '--used-for', '搬迁测试', '--expected-revision', f.rev)
        self.assertTrue(read['persistence_receipt']['readback_ok'])
        helper = test_learning.Learning()
        helper.f = f
        lid = uid('LRN')
        turn = helper.confirm(lid)
        saved = lr.save(f.path, f.rev, helper.data(lid, turn))['result']
        return saved

    def test_copied_workspace_keeps_records_learnings_and_evidence(self):
        """After copying the folder elsewhere: same records, doctor passes, learnings and read evidence still work, no old path inside."""
        saved = self.populate()
        before = self.f.state
        old_root = str(self.f.path.resolve())
        shutil.copytree(self.f.path, self.target)
        moved = self.target

        self.assertEqual(st.workspace(moved)[2], before)
        doctor = cli('doctor', '--workspace', moved)
        self.assertTrue(doctor['local_ok'], doctor)
        self.assertTrue((moved / saved['note_path']).is_file())
        self.assertEqual([r['id'] for r in cli('learning', 'list', '--workspace', moved)['learnings']], [saved['learning_id']])
        bundle = rt.bundle(moved, 'hooks', 'douyin', 'trust', '')
        self.assertEqual([x['source_id'] for x in bundle['learnings']], [saved['learning_id']])
        for path in moved.rglob('*'):
            if path.is_file() and path.suffix in ('.json', '.md'):
                self.assertNotIn(old_root, path.read_text(encoding='utf-8', errors='ignore'), path)

        # The copy is independent: writing and purging in the new place leaves the original untouched.
        mover = Fixture.__new__(Fixture)
        mover.path = moved
        mover.fact('搬家后补充：周末做手冲课程。')
        privacy.purge(moved, saved['learning_id'], True)
        self.assertFalse((moved / saved['note_path']).exists())
        self.assertTrue((self.f.path / saved['note_path']).exists())
        self.assertEqual(st.workspace(self.f.path)[2], before)
        self.assertTrue(cli('doctor', '--workspace', moved)['local_ok'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

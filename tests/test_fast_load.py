"""R-034: a normal read trusts what the verification note vouches for and is unchanged on disk, checks the rest, and still catches changed or missing files; doctor always checks everything; batch runs read-only commands with one load."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture,covers
from common import *
import state_service as st
import workbench

class FastLoad(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-fast-');self.f=Fixture(Path(self.tmp.name)/'workspace')
        self.f.fact('我在社区里开了一家咖啡店，开了三年。');self.f.evidence()
        t,topic,hook,b=self.f.chain();self.f.version(t,hook)
    def tearDown(self):self.tmp.cleanup()

    def note(self):return json.loads((self.f.path/st.MARK).read_text(encoding='utf-8'))
    def fails(self,call,code=5):
        with self.assertRaises(WorkbenchError) as cm:call()
        self.assertEqual(cm.exception.code,code);return str(cm.exception)

    @covers('R34F01','R034')
    def test_note_lets_a_read_skip_old_snapshots(self):
        """After a load the note vouches for the newest snapshot; the next load reads only that one snapshot and no referenced file again."""
        rev=st.workspace(self.f.path)[2]['revision']
        self.assertEqual(self.note()['revision'],rev)
        seen=[]
        original=st.read_json
        def counting(path):seen.append(Path(path).parent.name);return original(path)
        with patch.object(st,'read_records',side_effect=AssertionError('不应重读整条快照链')),patch.object(st,'read_json',side_effect=counting):
            st.workspace(self.f.path)
        self.assertEqual(seen.count('records'),1)
        self.assertNotIn('raw',seen)

    @covers('R34F02','R034')
    def test_a_commit_extends_the_note(self):
        """A write checks only its new files and moves the note to the new snapshot, so the next read still skips the chain."""
        self.f.turn('又补充一句：周末店里人最多。')
        rev=self.f.rev
        self.assertEqual(self.note()['revision'],rev)
        with patch.object(st,'read_records',side_effect=AssertionError('不应重读整条快照链')):
            self.assertEqual(st.workspace(self.f.path)[2]['revision'],rev)

    @covers('R34F03','R034')
    def test_changed_or_missing_files_are_still_caught(self):
        """A changed original-words file, a missing draft text and a changed old snapshot are each caught on the next normal read."""
        st.workspace(self.f.path)
        state=self.f.state
        turn=state['raw_turns'][0];path=self.f.path/('raw/'+turn['id']+'.json')
        write_json(path,dict(turn,raw_text='被人改过的原话'))
        self.fails(lambda:st.workspace(self.f.path))
        write_json(path,turn);st.workspace(self.f.path)
        text=self.f.path/state['tasks'][0]['versions'][0]['text_ref'];body=text.read_bytes();text.unlink()
        self.fails(lambda:st.workspace(self.f.path))
        text.write_bytes(body);st.workspace(self.f.path)
        old=self.f.path/'records/rev_000001.json';value=json.loads(old.read_text(encoding='utf-8'));value['updated_at']='2020-01-01T00:00:00+00:00'
        write_json(old,value)
        self.fails(lambda:st.workspace(self.f.path))

    @covers('R34F04','R034')
    def test_only_doctor_sees_an_edit_that_keeps_size_and_time(self):
        """The documented limit: an old snapshot edited in place with its size and modification time restored passes a normal read; doctor (full check) still catches it."""
        st.workspace(self.f.path)
        old=self.f.path/'records/rev_000001.json';stamp=old.stat();data=old.read_bytes()
        i=data.index(b'"updated_at": "')+len(b'"updated_at": "');digit=data[i:i+1]
        old.write_bytes(data[:i]+(b'1' if digit!=b'1' else b'2')+data[i+1:])
        os.utime(old,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
        st.workspace(self.f.path)
        self.fails(lambda:st.workspace(self.f.path,full=True))
        self.fails(lambda:workbench.doctor(self.f.path))

    @covers('R34F05','R034')
    def test_a_damaged_note_means_a_full_check(self):
        """A broken or foreign note is ignored: the read does the full check and writes a fresh note."""
        rev=st.workspace(self.f.path)[2]['revision']
        (self.f.path/st.MARK).write_text('不是 JSON',encoding='utf-8')
        self.assertEqual(st.workspace(self.f.path)[2]['revision'],rev);self.assertEqual(self.note()['revision'],rev)
        note=self.note();note['learner_id']='learner-someone-else';write_json(self.f.path/st.MARK,note)
        self.assertEqual(st.workspace(self.f.path)[2]['revision'],rev);self.assertNotEqual(self.note()['learner_id'],'learner-someone-else')

    @covers('R34F06','R034')
    def test_batch_runs_reads_with_one_load(self):
        """batch runs several read-only commands, loads the workspace once, keeps a failing call to itself and refuses writes."""
        calls=dict(calls=[['status'],['inbox','list','--status','pending'],['saves','show','--id','SAVE-missing'],['platform','list']])
        name=self.f.path.parent/'calls.json';name.write_text(json.dumps(calls),encoding='utf-8')
        loads=[];real=st.load
        with patch.object(st,'load',side_effect=lambda *a,**k:loads.append(1) or real(*a,**k)):
            out=workbench.batch(str(self.f.path),str(name))['results']
        self.assertEqual(len(loads),1)
        self.assertEqual([r['ok'] for r in out],[True,True,False,True])
        self.assertEqual(out[0]['result']['state']['revision'],self.f.rev)
        name.write_text(json.dumps(dict(calls=[['status'],['inbox','add','--text','不能写']])),encoding='utf-8')
        out=workbench.batch(str(self.f.path),str(name))['results']
        self.assertEqual((out[0]['ok'],out[1]['ok']),(True,False));self.assertIn('只读',out[1]['error'])
        name.write_text(json.dumps(dict(calls=[['status','--workspace','elsewhere']])),encoding='utf-8')
        self.fails(lambda:workbench.batch(str(self.f.path),str(name)),2)
        self.assertIsNone(st._MEMO)

if __name__=='__main__':unittest.main()

"""Schema 0.2 -> 0.3 migration on a real workspace written by the v0.2.6 engine."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import SOURCE,SKILL,Fixture,covers,st,sc,iv,migration,privacy,permission,WorkbenchError
from common import read_json,digest

FIXTURE=Path(__file__).resolve().parent/'fixtures/v0.2.6-workspace.json'
V02_FOLDERS=('records','raw','evidence','artifacts','profile','outputs','knowledge-local','indexes','receipts','.transactions','backups')

def old_workspace(path):
    """Materialize the packed 0.2 workspace byte for byte; returns its metadata."""
    data=read_json(FIXTURE);path=Path(path)
    for name,text in data['files'].items():
        target=path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(text.encode('utf-8'))
    for folder in V02_FOLDERS:(path/folder).mkdir(exist_ok=True)
    return data['meta']

def tree(path):
    path=Path(path)
    return {p.relative_to(path).as_posix():(p.read_bytes() if p.is_file() else None) for p in sorted(path.rglob('*'))}

class MigrationV03(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-mig03-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'旧版 0.2 工作区';self.meta=old_workspace(self.root)
        self.old=read_json(self.root/f"records/rev_{self.meta['latest_revision']:06d}.json")
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)

    @covers('MIG01')
    def test_dry_run_reports_plan_and_changes_nothing(self):
        """A 0.2 workspace is refused until migrated; dry run names what will be added and kept, and writes nothing."""
        self.assertEqual(self.old['schema_version'],'0.2');before=tree(self.root)
        self.assertIn('migrate --dry-run',self.rejected(lambda:st.workspace(self.root),6))
        preview=migration.migrate(self.root)
        self.assertTrue(preview['dry_run']);self.assertEqual((preview['from_schema'],preview['to_schema']),('0.2','0.3'))
        self.assertEqual((preview['old_revision'],preview['new_revision']),(self.old['revision'],self.old['revision']+1))
        added=[k for k in sc.LISTS if k not in self.old];self.assertIn('consent_events',added)
        self.assertEqual(preview['will_add']['collections'],added);self.assertIn('inbox',preview['will_add']['folders'])
        self.assertEqual(preview['kept_unchanged']['raw_turns'],len(self.old['raw_turns']));self.assertEqual(preview['kept_unchanged']['facts'],len(self.old['facts']))
        self.assertTrue(preview['backup'].startswith('backups/migration-v0.2-'));self.assertEqual(preview['rollback'],'migrate --rollback --confirm')
        self.assertEqual(tree(self.root),before)
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py'),'migrate','--workspace',str(self.root),'--dry-run'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr);self.assertTrue(json.loads(proc.stdout)['dry_run']);self.assertEqual(tree(self.root),before)

    @covers('MIG02')
    def test_apply_keeps_every_old_record_and_hash(self):
        """Apply appends one 0.3 snapshot; old snapshot files, raw files, record content and hashes stay identical, and the workspace works again."""
        before=tree(self.root)
        result=migration.migrate(self.root,True)
        self.assertTrue(result['readback_ok']);self.assertTrue(result['old_snapshots_unchanged'])
        after=tree(self.root)
        for name,data in before.items():
            if name!='.vv-workbench.json':self.assertEqual(after[name],data,name)
        _,config,new=st.workspace(self.root)
        self.assertEqual((new['schema_version'],config['format_version'],new['revision']),('0.3','0.3',self.old['revision']+1))
        self.assertEqual(new['parent_hash'],digest(self.old));self.assertEqual(new['consent_events'],[])
        for key,value in self.old.items():
            if key not in ('schema_version','revision','parent_hash','updated_at','change_log'):self.assertEqual(new[key],value,key)
        self.assertEqual(new['change_log'][:-1],self.old['change_log'])
        self.assertEqual(new['change_log'][-1]['details']['from_schema'],'0.2');self.assertFalse(new['change_log'][-1]['details']['existing_records_rewritten'])
        self.assertEqual([t['sha256'] for t in new['raw_turns']],[digest(t['raw_text']) for t in self.old['raw_turns']])
        self.assertTrue((self.root/result['backup']/'records'/f"rev_{self.old['revision']:06d}.json").exists());self.assertTrue((self.root/'inbox').is_dir())
        self.assertTrue(migration.migrate(self.root,True)['already_migrated'])
        turn=iv.make_turn('迁移后追加的一句合成原话。',permission());iv.append_turn(self.root,new['revision'],turn)
        self.assertEqual(st.workspace(self.root)[2]['raw_turns'][-1]['id'],turn['id'])

    @covers('MIG03')
    def test_failed_apply_rolls_back_to_the_exact_prior_state(self):
        """A fault at any step of apply restores the pre-migration tree byte for byte and says so; a retry then succeeds."""
        before=tree(self.root)
        for at in ('before_commit','after_commit','after_marker'):
            message=self.rejected(lambda:migration.migrate(self.root,True,at),5)
            self.assertIn('已自动回滚',message);self.assertEqual(tree(self.root),before,at)
        with patch.object(migration,'workspace',side_effect=WorkbenchError('合成读回故障',5)):
            self.assertIn('合成读回故障',self.rejected(lambda:migration.migrate(self.root,True),5))
        self.assertEqual(tree(self.root),before);self.assertEqual(st.read_records(self.root/'records'),self.old)
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py'),'migrate','--workspace',str(self.root),'--apply'],capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(proc.returncode,0,proc.stderr);self.assertTrue(json.loads(proc.stdout)['readback_ok'])
        self.assertEqual(st.workspace(self.root)[2]['schema_version'],'0.3')

    @covers('MIG04')
    def test_manual_rollback_restores_old_chain_once(self):
        """migrate --rollback --confirm puts the 0.2 chain back, keeps the 0.3 snapshots aside, and does not roll back twice."""
        records={k:v for k,v in tree(self.root).items() if k.startswith('records/')}
        result=migration.migrate(self.root,True)
        turn=iv.make_turn('迁移后的新原话，回滚时要留在受控备份里。',permission());iv.append_turn(self.root,result['new_revision'],turn)
        self.rejected(lambda:migration.rollback(self.root),6)
        back=migration.rollback(self.root,True)
        self.assertEqual((back['revision'],back['schema_version'],back['restored_from']),(self.old['revision'],'0.2',result['backup']))
        self.assertEqual({k:v for k,v in tree(self.root).items() if k.startswith('records/')},records)
        kept=read_json(sorted((Path(back['preserved_current'])/'records').glob('rev_*.json'))[-1])
        self.assertEqual(kept['raw_turns'][-1]['id'],turn['id'])
        self.rejected(lambda:migration.rollback(self.root,True),6)
        self.assertTrue(migration.migrate(self.root,True)['readback_ok'])

    @covers('MIG05')
    def test_framework_takes_collections_added_later(self):
        """A collection registered after a workspace was written is reported, added empty by migrate, and present in new blank records; 0.1 records convert straight to the current format."""
        fresh=Fixture(Path(self.tmp.name)/'当前版本工作区');fresh.fact();current=fresh.state
        row=sc.obj(dict(id=sc.ID,note=sc.S))
        with patch.dict(sc.LISTS,{'clips':row}),patch.dict(sc.SCHEMA['properties'],{'clips':sc.arr(row)}),patch.dict(sc.SCHEMA,{'required':sc.SCHEMA['required']+['clips']}):
            self.assertEqual(st.blank('x')['clips'],[])
            self.assertIn('migrate --dry-run',self.rejected(lambda:st.workspace(fresh.path),6))
            preview=migration.migrate(fresh.path)
            self.assertEqual((preview['from_schema'],preview['will_add']['collections']),('0.3',['clips']))
            migration.migrate(fresh.path,True);new=st.workspace(fresh.path)[2]
            self.assertEqual(new['clips'],[]);self.assertEqual(new['facts'],current['facts']);self.assertEqual(new['raw_turns'],current['raw_turns'])
            both=migration.migrate(self.root)
            self.assertEqual(both['will_add']['collections'],[k for k in sc.LISTS if k not in self.old])
            self.assertEqual(both['will_add']['collections'][0],'consent_events');self.assertEqual(both['will_add']['collections'][-1],'clips')
        legacy=dict(schema_version='0.1',learner_id='legacy',revision=0,synthetic=True,facts=[dict(id='F-old',text='旧档事实',status='confirmed')],preferences=[],references=[],tasks=[])
        converted=migration.convert(legacy)
        self.assertEqual((converted['schema_version'],converted['consent_events'],converted['change_log'][-1]['details']['to_schema']),('0.3',[],'0.3'))

    @covers('MIG06')
    def test_purge_after_migration_rewrites_old_format_snapshots(self):
        """Privacy purge still works across the 0.2 snapshots kept in the chain, and the migration backup cannot bring purged data back."""
        result=migration.migrate(self.root,True);fact=self.old['facts'][0];secret=fact['text'].encode('utf-8')
        privacy.purge(self.root,fact['id'],True)
        for path in self.root.rglob('*'):
            if path.is_file():self.assertNotIn(secret,path.read_bytes(),str(path))
        state=st.workspace(self.root)[2];self.assertFalse(state['facts'])
        self.assertEqual(read_json(self.root/'records/rev_000003.json')['schema_version'],'0.2')
        self.assertFalse((self.root/result['backup']).exists())
        self.rejected(lambda:migration.rollback(self.root,True),6)

if __name__=='__main__':unittest.main(verbosity=2)

"""Inbox (engine part of R-025): notes left for the conversation, schema-checked, shown by context, removable by privacy purge."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_acceptance import SKILL,Fixture,covers,rt,privacy,st,WorkbenchError
from common import read_json,write_json
import inbox_service as ib

class Inbox(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='vv-inbox-');self.addCleanup(self.tmp.cleanup)
        self.f=Fixture(Path(self.tmp.name)/'留言箱 合成工作区')
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def ids(self,status='pending'):return [x['id'] for x in ib.listing(self.f.path,status)['items']]

    @covers('INBOX01','R025')
    def test_add_and_list(self):
        """inbox add stores one checked note file and answers {id,status}; the records revision does not move; list returns the five fields, oldest first; a target must be an existing task or version."""
        t,_,h,_=self.f.chain();v=self.f.version(t,h);revision=self.f.rev;snapshots=sorted(p.name for p in (self.f.path/'records').glob('*'))
        first=ib.add(self.f.path,'把这篇的开头改得更口语一点')
        self.assertEqual(set(first),{'id','status'});self.assertEqual(first['status'],'pending');self.assertIsNotNone(re.fullmatch(r'INBOX-[0-9a-f]{16}',first['id']))
        second=ib.add(self.f.path,'给这篇配三个标题候选',t['id']);third=ib.add(self.f.path,'这一版结尾太硬，换个收尾',v['version_id'])
        self.assertEqual(self.f.rev,revision);self.assertEqual(sorted(p.name for p in (self.f.path/'records').glob('*')),snapshots)
        stored=read_json(self.f.path/'inbox'/(second['id']+'.json'))
        self.assertEqual((stored['text'],stored['target'],stored['status'],stored['done_at']),('给这篇配三个标题候选',t['id'],'pending',None))
        items=ib.listing(self.f.path)['items']
        self.assertEqual([x['id'] for x in items],[first['id'],second['id'],third['id']])
        self.assertTrue(all(list(x)==['id','text','target','created_at','status'] for x in items))
        self.assertEqual([x['target'] for x in items],[None,t['id'],v['version_id']])
        count=len(list((self.f.path/'inbox').glob('*')))
        self.assertIn('TASK-missing',self.rejected(lambda:ib.add(self.f.path,'指向不存在的任务','TASK-missing')))
        for bad in ('','   ','字'*(ib.TEXT_LIMIT+1)):self.rejected(lambda:ib.add(self.f.path,bad))
        self.rejected(lambda:ib.add(self.f.path,'api_key=FAKE_TEST_SECRET_0123456789'),4)
        self.assertEqual(len(list((self.f.path/'inbox').glob('*'))),count)

    @covers('INBOX02','R025')
    def test_done_and_status_filter(self):
        """inbox done marks one note handled; pending, done and all filters agree; done twice is harmless; unknown or malformed IDs are refused."""
        a=ib.add(self.f.path,'第一条留言');b=ib.add(self.f.path,'第二条留言')
        result=ib.done(self.f.path,a['id'])
        self.assertEqual((result['id'],result['status']),(a['id'],'done'));self.assertTrue(result['done_at'])
        self.assertEqual((self.ids(),self.ids('done'),self.ids('all')),([b['id']],[a['id']],[a['id'],b['id']]))
        self.assertEqual(ib.done(self.f.path,a['id'])['done_at'],result['done_at'])
        self.assertIn('INBOX-0000000000000000',self.rejected(lambda:ib.done(self.f.path,'INBOX-0000000000000000')))
        for bad in ('../records/rev_000000','INBOX-XYZ',''):self.rejected(lambda:ib.done(self.f.path,bad))
        self.rejected(lambda:ib.listing(self.f.path,'archived'))

    @covers('INBOX03','R025')
    def test_notes_are_schema_checked(self):
        """A hand-edited note with an unknown field, a bad status or a mismatched ID is reported by file name; context still answers and carries the error."""
        a=ib.add(self.f.path,'正常的留言');path=self.f.path/'inbox'/(a['id']+'.json');good=read_json(path)
        for change in (dict(owner='someone'),dict(status='archived'),dict(id='INBOX-ffffffffffffffff'),dict(text=''),dict(status='done')):
            write_json(path,{**good,**change})
            message=self.rejected(lambda:ib.listing(self.f.path),5);self.assertIn(path.name,message)
            self.rejected(lambda:ib.done(self.f.path,a['id']),5)
            context=rt.context(self.f.path,'douyin','trust')
            self.assertIsNone(context['inbox']['pending_count']);self.assertIn(path.name,context['inbox']['error'])
        write_json(path,good);self.assertEqual(self.ids(),[a['id']])

    @covers('INBOX04','R025')
    def test_context_reports_pending_notes(self):
        """context carries the pending count and the oldest three notes, shortened, with what to do next; handled notes drop out; the budget still holds."""
        empty=rt.context(self.f.path,'douyin','trust')['inbox']
        self.assertEqual(empty,dict(pending_count=0,items=[]))
        made=[ib.add(self.f.path,text) for text in ('第一条：改开头','第二条：'+'很长的要求'*40,'第三条：换标题','第四条：补一个例子')]
        inbox=rt.context(self.f.path,'douyin','trust',task_type='writing')['inbox']
        self.assertEqual(inbox['pending_count'],4);self.assertEqual([x['id'] for x in inbox['items']],[m['id'] for m in made[:3]])
        self.assertEqual((inbox['items'][0]['text'],inbox['items'][0]['truncated']),('第一条：改开头',False))
        self.assertEqual((len(inbox['items'][1]['text']),inbox['items'][1]['truncated']),(ib.PREVIEW_CHARS,True))
        self.assertIn('inbox list',inbox['next_action']);self.assertIn('inbox done',inbox['next_action'])
        ib.done(self.f.path,made[0]['id'])
        after=rt.context(self.f.path,'douyin','trust')['inbox']
        self.assertEqual((after['pending_count'],after['items'][0]['id']),(3,made[1]['id']))
        small=rt.context(self.f.path,'douyin','trust',task_type='writing',budget=1024)
        self.assertLessEqual(len(json.dumps(small,ensure_ascii=False)),1024);self.assertEqual(small['inbox']['pending_count'],3)

    @covers('INBOX05','R025')
    def test_privacy_purge_removes_notes(self):
        """Purging a note deletes only that file; purging a task or a private fact also removes the notes that point at it or quote it."""
        secret='只告诉过工作台的合成私事ZQ5512';fact=self.f.fact(secret,public=False)
        t,_,h,_=self.f.chain();revision=self.f.rev
        plain=ib.add(self.f.path,'普通留言，不涉及任何对象');quoting=ib.add(self.f.path,'写稿时别提“'+secret+'”这件事');pointing=ib.add(self.f.path,'这个任务换个角度',t['id'])
        handled=ib.add(self.f.path,'已经处理过的留言');ib.done(self.f.path,handled['id'])
        preview=privacy.purge(self.f.path,handled['id'])
        self.assertEqual((preview['dry_run'],preview['object_ids'],preview['inbox_only']),(True,[handled['id']],True))
        self.assertTrue((self.f.path/'inbox'/(handled['id']+'.json')).exists())
        result=privacy.purge(self.f.path,handled['id'],True)
        self.assertTrue(result['purged']);self.assertEqual(self.f.rev,revision);self.assertEqual(self.ids('all'),[plain['id'],quoting['id'],pointing['id']])
        self.assertFalse((self.f.path/'.privacy-tombstones.json').exists());self.assertFalse((self.f.path/'inbox'/(handled['id']+'.json')).exists())
        self.assertIn(pointing['id'],privacy.purge(self.f.path,t['id'])['object_ids'])
        privacy.purge(self.f.path,t['id'],True);self.assertEqual(self.ids('all'),[plain['id'],quoting['id']])
        self.assertIn(quoting['id'],privacy.purge(self.f.path,fact['id'])['object_ids'])
        privacy.purge(self.f.path,fact['id'],True);self.assertEqual(self.ids('all'),[plain['id']])
        for path in self.f.path.rglob('*'):
            if path.is_file():self.assertNotIn(secret.encode('utf-8'),path.read_bytes(),str(path))
        self.rejected(lambda:privacy.purge(self.f.path,'INBOX-0000000000000000'))

    @covers('INBOX06','R025')
    def test_command_line(self):
        """inbox add / list / done from the command line return exactly the documented JSON."""
        t=self.f.task();cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args)+['--workspace',str(self.f.path)],capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,json.loads(proc.stdout or proc.stderr)
        code,added=run('inbox','add','--text','处理一下网页上的这条留言','--target',t['id'])
        self.assertEqual(code,0);self.assertEqual(list(added),['id','status']);self.assertEqual(added['status'],'pending')
        code,listed=run('inbox','list')
        self.assertEqual(code,0);self.assertEqual(list(listed),['items'])
        self.assertEqual(listed['items'],[dict(id=added['id'],text='处理一下网页上的这条留言',target=t['id'],created_at=listed['items'][0]['created_at'],status='pending')])
        code,context=run('context','--platform','douyin','--purpose','trust')
        self.assertEqual((code,context['inbox']['pending_count'],context['inbox']['items'][0]['id']),(0,1,added['id']))
        code,finished=run('inbox','done','--id',added['id'])
        self.assertEqual((code,finished['id'],finished['status']),(0,added['id'],'done'))
        self.assertEqual(run('inbox','list')[1],dict(items=[]));self.assertEqual(run('inbox','list','--status','done')[1]['items'][0]['status'],'done')
        code,error=run('inbox','add','--text','指向不存在的版本','--target','V-missing')
        self.assertEqual(code,2);self.assertFalse(error['ok'])

if __name__=='__main__':unittest.main(verbosity=2)

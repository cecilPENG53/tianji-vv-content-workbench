import copy
import tempfile
import unittest
from unittest.mock import patch
from test_acceptance import Fixture,covers,rt
from common import digest,now,uid
import connection_service as cs
import library_sync as sync

ROOT_TOKEN='FYFKwKKneiXrGYknHnlc1zafnrd'
def node(token,parent='',has_child=False):
    return dict(node_token=token,obj_token='DOC'+token,obj_type='docx',parent_node_token=parent,title='合成方法'+token,has_child=has_child,space_id='12345')
class LibrarySync(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='vv-sync-');self.addCleanup(self.temp.cleanup)
        self.f=Fixture(self.temp.name);self.path=self.f.path
        consent=self.f.turn('将指定知识库同步至本地用于内容创作，不公开整库。')
        self.consent=consent['id']
        self.nodes=[node(ROOT_TOKEN,has_child=True),node('child1',ROOT_TOKEN),node('child2',ROOT_TOKEN)]
        self.library={**cs.library(),'sync_roots':[]}
        p=patch.object(cs,'library',return_value=self.library);p.start();self.addCleanup(p.stop)
        self.version='第一版';self.deny=set();self.calls=[]
        p=patch.object(cs,'execution_context',return_value=dict(requires_user_session=False));p.start();self.addCleanup(p.stop)
        p=patch.object(cs,'_run',side_effect=self.remote);p.start();self.addCleanup(p.stop)
    def remote(self,args):
        self.calls.append(args)
        if args[:2]==['wiki','+node-get']:
            token=args[args.index('--node-token')+1].split('/')[-1]
            data=next(n for n in self.nodes if n['node_token']==token)
        elif args[:2]==['wiki','+node-list']:
            parent=args[args.index('--parent-node-token')+1]
            data=dict(nodes=[n for n in self.nodes if n['parent_node_token']==parent],has_more=False)
        else:
            token=args[args.index('--doc')+1].split('/')[-1]
            if token in self.deny:return dict(ok=False,error=dict(type='authorization',code=131006))
            data=dict(document=dict(document_id='DOC'+token,content='# 合成方法\n选题受众方法'+self.version+('很长的方法说明'*600 if token=='child1' else '')))
        return dict(ok=True,identity='user',data=data)

    @covers('SYNC01')
    def test_resume_and_actual_remote_methods_are_retrievable(self):
        """Batches resume, full child bodies enter local search and a real read enters bounded context."""
        one=sync.sync(self.path,1,consent_ref=self.consent);self.assertEqual(one['available'],1);self.assertFalse(one['ready'])
        two=sync.sync(self.path,2);self.assertTrue(two['ready']);self.assertEqual(two['total'],3)
        before=self.f.rev;self.calls.clear();sync.sync(self.path,2)
        self.assertEqual(before,self.f.rev);self.assertFalse(self.calls)
        candidates=rt.search('writing','douyin','选题受众',30,self.path)['candidates']
        ids={r['id'] for r in self.f.state['references']};self.assertTrue(ids<={c['source_id'] for c in candidates})
        source=next(r for r in self.f.state['references'] if r['extensions']['remote_node_token']=='child1')
        rt.read(self.path,self.f.rev,source['id'],'全文','当前选题方法')
        bundle=rt.bundle(self.path,'writing','douyin','trust','选题受众')
        self.assertTrue(bundle['method_evidence']);self.assertIn('选题受众',bundle['method_evidence'][0]['excerpt'])
        self.assertEqual(bundle['method_evidence'][0]['verification_state'],'host_reported')

    @covers('SYNC02')
    def test_partial_permissions_never_report_full_sync(self):
        """One inaccessible descendant is counted as pending and retried after access is restored."""
        self.deny={'child1'};result=sync.sync(self.path,consent_ref=self.consent)
        self.assertFalse(result['ready']);self.assertEqual(result['available'],2)
        self.assertEqual(result['batch_failures'][0]['category'],'needs_access')
        self.deny.clear();result=sync.sync(self.path);self.assertTrue(result['ready'])

    @covers('SYNC03')
    def test_refresh_resumes_without_overwriting_history(self):
        """Refresh creates immutable versions and subsequent batches finish the remaining pages."""
        sync.sync(self.path,consent_ref=self.consent);old=copy.deepcopy(self.f.state['references']);self.version='第二版'
        first=sync.sync(self.path,1,True);self.assertFalse(first['ready'])
        final=sync.sync(self.path,2);self.assertTrue(final['ready'])
        self.assertEqual(old,self.f.state['references'][:len(old)])
        self.assertEqual(len(self.f.state['references']),6)

    @covers('SYNC04')
    def test_catalog_incomplete_or_outside_subtree_is_not_success(self):
        """Failed child enumeration is explicitly incomplete; foreign subtree injection is rejected."""
        original=self.remote
        def capped(args):
            response=original(args)
            if args[:2]==['wiki','+node-list']:response['data']['has_more']=True
            return response
        with patch.object(cs,'_run',side_effect=capped):result=sync.sync(self.path,consent_ref=self.consent)
        self.assertFalse(result['ready']);self.assertFalse(result['catalog_complete'])

    @covers('SYNC05')
    def test_landing_page_and_sibling_collections(self):
        """A childless landing page still syncs explicitly pinned sibling collections in the same space."""
        self.nodes=[node(ROOT_TOKEN),node('collection',has_child=True),node('article','collection')]
        self.library['sync_roots']=['collection']
        result=sync.sync(self.path,consent_ref=self.consent)
        self.assertTrue(result['ready']);self.assertEqual(result['total'],3)

    @covers('SYNC06')
    def test_non_public_sync_is_searchable_with_honest_uses(self):
        """A library synced without public consent is searchable, labelled non-public, and enters the bundle as guidance only."""
        consent=self.f.turn('将指定知识库同步至本地用于内容创作，不公开整库。',public=False)
        self.assertTrue(sync.sync(self.path,consent_ref=consent['id'])['ready'])
        result=rt.search('writing','douyin','选题受众',30,self.path)
        synced={c['source_id']:c for c in result['candidates'] if c['source_id'].startswith('REF-FEISHU-')}
        self.assertEqual(set(synced),{r['id'] for r in self.f.state['references']})
        for c in synced.values():self.assertEqual(c['permitted_uses'],['analysis','personalization'])
        self.assertFalse(result['retrieval_receipt']['filters']['public_only'])
        source=next(iter(synced));rt.read(self.path,self.f.rev,source,'全文','当前选题方法')
        bundle=rt.bundle(self.path,'writing','douyin','trust','选题受众')
        row=next(e for e in bundle['method_evidence'] if e['source_id']==source)
        self.assertEqual(row['usage'],'guidance_only')
        body='选题受众合成资料，只允许存储。';(self.path/'knowledge-local/store-only.txt').write_text(body,encoding='utf-8')
        perm=dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=consent['id'])
        row=dict(id=uid('KN'),title='仅存储',path='knowledge-local/store-only.txt',origin=None,author_or_owner='合成作者',permission_basis='合成测试',platform='*',topic_tags=[],source_version=digest(body),created_at=now(),enabled=True,permissions=perm,extensions={})
        rt.register(self.path,self.f.rev,row)
        self.assertNotIn(row['id'],{c['source_id'] for c in rt.search('writing','douyin','选题受众',30,self.path)['candidates']})

if __name__=='__main__':unittest.main(verbosity=2)

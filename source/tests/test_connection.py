"""Synthetic connector responses; no personal credentials or remote bodies bundled."""
import copy
import json
import subprocess
import tempfile
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from unittest.mock import patch
from test_acceptance import Fixture, covers, WorkbenchError, read_json, write_json, rt, workbench
import connection_service as cs

URL='https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd'
TOKEN='FYFKwKKneiXrGYknHnlc1zafnrd'
NODE=dict(ok=True,identity='user',data=dict(node_token=TOKEN,obj_token='DOCsynthetic123',obj_type='docx'))
BODY=dict(ok=True,identity='user',data=dict(document=dict(document_id='DOCsynthetic123',content='# 合成入口\n这里只是合成正文，用于验证连接行为。')))

class Connection(unittest.TestCase):
    def setUp(self):
        self.context=patch.object(cs,'execution_context',return_value=dict(process_user='synthetic-user',requires_user_session=False))
        self.context.start();self.addCleanup(self.context.stop)
        self.temp=tempfile.TemporaryDirectory(prefix='vv-connection-')
        self.f=Fixture(self.temp.name);self.path=self.f.path
    def tearDown(self):self.temp.cleanup()

    @covers('CON01')
    def test_first_use_and_defer_survive_setup(self):
        """Setup pins supplied link without network; repeated setup preserves explicit defer and data."""
        before=self.f.state
        with patch.object(cs,'_run',side_effect=AssertionError('Setup must be offline')):
            initial=cs.setup(self.path)
            self.assertEqual(initial['url'],URL);self.assertFalse(initial['connected'])
            self.assertTrue(initial['onboarding_required'])
            cs.defer(self.path)
            again=cs.setup(self.path)
        self.assertEqual(again['status'],'deferred');self.assertFalse(again['onboarding_required'])
        self.assertEqual(before,self.f.state)

    @covers('CON02')
    def test_exact_page_body_and_doctor(self):
        """Real-format successful CLI envelopes require both node and matching nonempty document."""
        with patch.object(cs,'_run',side_effect=[NODE,BODY]) as run:
            result=cs.check(self.path)
        self.assertTrue(result['connected']);self.assertFalse(result['onboarding_required'])
        self.assertEqual(result['verification']['method'],'lark_cli')
        self.assertEqual(run.call_count,2)
        for call in run.call_args_list:
            self.assertIn(URL,call.args[0]);self.assertIn('user',call.args[0])
        report=workbench.doctor(self.path)
        self.assertEqual(report['remote']['status'],'sample_readable')
        self.assertFalse(report['remote']['independently_verified'])
        self.assertNotIn('合成正文',(self.path/cs.STATE_FILE).read_text(encoding='utf-8'))
        self.assertEqual(self.f.rev,0)

    @covers('CON03')
    def test_auth_resource_and_transport_failures_clear_old_success(self):
        """Missing login, expired token, resource denial and unavailable tool remain distinct."""
        cases=[({'type':'authentication','subtype':'token_missing'},'needs_authorization'),
               ({'type':'authorization','subtype':'missing_scope','missing_scopes':['wiki:node:retrieve']},'needs_authorization'),
               ({'type':'authentication','subtype':'token_expired'},'needs_reauth'),
               ({'type':'authorization','code':131006},'needs_access'),
               ({'type':'tool_unavailable'},'tool_unavailable'),
               ({'type':'transport_or_invalid_response'},'read_failed')]
        for error,expected in cases:
            with self.subTest(expected=expected,error=error):
                with patch.object(cs,'_run',side_effect=[NODE,BODY]):cs.check(self.path)
                error={**error,'message':'access_token=syntheticPRIVATE123456','hint':'secret=syntheticPRIVATE123456'}
                with patch.object(cs,'_run',return_value=dict(ok=False,error=error)) as run:
                    result=cs.check(self.path)
                self.assertEqual(result['status'],expected);self.assertFalse(result['connected'])
                self.assertIsNone(result['verification']);self.assertEqual(run.call_count,1)
                self.assertNotIn('syntheticPRIVATE',(self.path/cs.STATE_FILE).read_text(encoding='utf-8'))

    @covers('CON04')
    def test_metadata_wrong_identity_wrong_document_cannot_connect(self):
        """Node metadata, title-only body, bot access or unrelated page cannot pass verification."""
        badnode=copy.deepcopy(NODE);badnode['data']['node_token']='other'
        bot=copy.deepcopy(NODE);bot['identity']='bot'
        empty=copy.deepcopy(BODY);empty['data']['document']['content']='# 仅标题\n'
        wrong=copy.deepcopy(BODY);wrong['data']['document']['document_id']='other'
        denied=dict(ok=False,error=dict(type='authorization',code=131006))
        for responses in ([badnode],[bot],[NODE,empty],[NODE,wrong],[NODE,denied],[dict(ok=True,data=[])]):
            with self.subTest(responses=responses),patch.object(cs,'_run',side_effect=responses):
                self.assertFalse(cs.check(self.path)['connected'])

    @covers('CON05')
    def test_verification_expires_without_claiming_oauth_expiry(self):
        """An old successful sample is not displayed as a currently verified connection."""
        with patch.object(cs,'_run',side_effect=[NODE,BODY]):cs.check(self.path)
        path=self.path/cs.STATE_FILE;row=read_json(path)
        row['checked_at']=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat();write_json(path,row)
        result=cs.status(self.path)
        self.assertEqual(result['status'],'verification_expired');self.assertFalse(result['connected'])
        self.assertTrue(result['onboarding_required'])

    def ingest(self,mode='host_reported',origin=URL):
        return rt.ingest(self.path,self.f.rev,dict(source_id='SYNTHETIC-entry',body='合成正文供连接测试使用',
            source_type='reference_content',locator='入口正文',used_for='合成连接验证',access_mode=mode,
            read_scope='body',store_allowed=True,permitted_uses=['analysis'],origin=origin))['result']['evidence_id']

    @covers('CON06')
    def test_host_body_receipt_is_bound_to_fixed_entry(self):
        """Host fallback rejects user-pasted and unrelated evidence, accepts an actual registered body."""
        for mode,origin in [('user_supplied',URL),('host_reported','https://example.com/other')]:
            eid=self.ingest(mode,origin)
            self.assertRaises(WorkbenchError,cs.verify_evidence,self.path,eid)
        self.assertFalse(workbench.doctor(self.path)['remote']['connected'])
        eid=self.ingest();result=cs.verify_evidence(self.path,eid)
        self.assertTrue(result['connected']);self.assertEqual(result['verification']['method'],'host_reported')

    @covers('CON07')
    def test_cross_workspace_or_manual_connected_marker_rejected(self):
        """Copying another workspace connection or hand-writing success cannot bypass the receipt."""
        cs.setup(self.path);path=self.path/cs.STATE_FILE;original=read_json(path)
        other=copy.deepcopy(original);other['workspace_id']='other';write_json(path,other)
        self.assertRaises(WorkbenchError,cs.status,self.path)
        other=copy.deepcopy(original);other['status']='sample_readable';write_json(path,other)
        self.assertRaises(WorkbenchError,cs.status,self.path)

    @covers('CON08')
    def test_cli_json_envelopes_and_timeout(self):
        """Runner reads success stdout/error stderr and fails closed on timeouts or inconsistent envelopes."""
        with patch.object(cs.shutil,'which',return_value=None):
            self.assertEqual(cs._run([])['error']['type'],'tool_unavailable')
        with patch.object(cs.shutil,'which',return_value='synthetic-lark'):
            cases=[(subprocess.CompletedProcess([],0,json.dumps(NODE),''),True),
                   (subprocess.CompletedProcess([],1,'',json.dumps(dict(ok=False,error=dict(type='authentication')))),False),
                   (subprocess.CompletedProcess([],1,'',json.dumps(NODE)),False),
                   (subprocess.CompletedProcess([],0,'not json',''),False)]
            for process,ok in cases:
                with patch.object(cs.subprocess,'run',return_value=process):self.assertEqual(cs._run([])['ok'],ok)
            with patch.object(cs.subprocess,'run',side_effect=subprocess.TimeoutExpired('synthetic',25)):
                self.assertFalse(cs._run([])['ok'])

    @covers('CON09')
    def test_isolated_process_does_not_erase_success_or_request_login(self):
        """Codex isolated identity fails before network/lock, preserving prior real-user verification."""
        with patch.object(cs,'_run',side_effect=[NODE,BODY]):cs.check(self.path)
        before=(self.path/cs.STATE_FILE).read_bytes()
        with patch.object(cs,'execution_context',return_value=dict(process_user='CodexSandboxOnline',requires_user_session=True)),patch.object(cs,'_run',side_effect=AssertionError('No credential access')),patch.object(cs,'locked',side_effect=AssertionError('No workspace writes')):
            result=cs.check(self.path)
            self.assertEqual(result['status'],'execution_context_required');self.assertFalse(result['persisted'])
            self.assertTrue(result['previous_verification']['connected'])
            cs.setup(self.path)
        self.assertEqual(before,(self.path/cs.STATE_FILE).read_bytes())

    @covers('CON10')
    def test_preflight_before_workspace_exists(self):
        """First-run preflight works without creating the proposed workspace."""
        missing=self.path/'not-yet-created'
        with patch.object(cs,'execution_context',return_value=dict(process_user='CodexSandboxOnline',requires_user_session=True)):
            result=cs.diagnose(missing)
        self.assertFalse(result['workspace_initialized']);self.assertFalse(missing.exists())

class ExecutionContext(unittest.TestCase):
    @covers('CON11')
    def test_only_codex_sandbox_accounts_count_as_isolated(self):
        """A normal Windows account, which is what Claude Code was observed to run commands as, is not treated as isolated: diagnose answers ready_to_check or tool_unavailable and creates nothing."""
        for user,isolated in (('CodexSandboxOnline',True),('codexsandboxoffline',True),('Some User',False),('claude',False),(None,False)):
            with patch.object(cs,'_windows_process_user',return_value=user):
                self.assertEqual(cs.execution_context()['requires_user_session'],isolated,user)
        with tempfile.TemporaryDirectory(prefix='vv-context-') as tmp:
            missing=Path(tmp)/'还没建的 工作区'
            with patch.object(cs,'_windows_process_user',return_value='Some User'):
                for cli,status in (('C:/tools/lark-cli.exe','ready_to_check'),(None,'tool_unavailable')):
                    with patch.object(cs.shutil,'which',return_value=cli):result=cs.diagnose(missing)
                    self.assertEqual(result['status'],status);self.assertFalse(result['execution_context']['requires_user_session'])
                    self.assertFalse(result['persisted']);self.assertNotIn('沙箱',result['next_action'])
            self.assertFalse(missing.exists())

if __name__=='__main__':unittest.main(verbosity=2)

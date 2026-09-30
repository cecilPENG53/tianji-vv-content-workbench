"""Pinned per-workspace library onboarding; no credentials or remote bodies stored."""
from __future__ import annotations
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlsplit
from common import *
from state_service import workspace

STATE_FILE = '.vv-external-library.json'
STATES = {'not_checked','sample_readable','needs_authorization','needs_reauth',
          'needs_access','tool_unavailable','deferred','read_failed'}

def _windows_process_user():
    """Read the OS process identity, not inherited USERNAME/USERPROFILE variables."""
    if os.name!='nt':return None
    import ctypes
    from ctypes import wintypes
    buffer=ctypes.create_unicode_buffer(256);length=wintypes.DWORD(len(buffer))
    function=ctypes.WinDLL('advapi32',use_last_error=True).GetUserNameW
    function.argtypes=[wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    function.restype=wintypes.BOOL
    return buffer.value if function(buffer,ctypes.byref(length)) else None

def execution_context():
    user=_windows_process_user()
    restricted=bool(user and user.casefold().startswith('codexsandbox'))
    return dict(process_user=user,requires_user_session=restricted,
                credential_access='unavailable_in_isolated_account' if restricted else 'not_tested',
                note='受限Windows账号无法代表本人读取飞书凭证；不要据此重新授权' if restricted else '此诊断不读取或导出凭证')

def diagnose(path):
    """Read-only preflight, including before workspace creation. Never starts OAuth."""
    context=execution_context();available=shutil.which('lark-cli') is not None
    state='execution_context_required' if context['requires_user_session'] else ('ready_to_check' if available else 'tool_unavailable')
    return dict(status=state,connected=False,persisted=False,url=library()['url'],
                workspace_initialized=child(workspace_root(path),'.vv-workbench.json').exists(),
                execution_context=context,cli_available=available,
                next_action=('通过宿主正常审批，以当前Windows本人账号重新执行；无需管理员权限。不要在沙箱内重新登录、导出凭证或修改凭证存储。'
                             if context['requires_user_session'] else
                             ('运行 connection check 验证实际正文' if available else '当前环境缺少lark-cli；使用已有宿主正文工具或明确配置依赖')))

def library():
    source = read_json(SKILL/'knowledge/remote-library.json')
    parsed = urlsplit(source['url'])
    require(parsed.scheme=='https' and parsed.hostname=='my.feishu.cn'
            and parsed.netloc=='my.feishu.cn' and not parsed.query and not parsed.fragment
            and re.fullmatch(r'/wiki/[A-Za-z0-9]+',parsed.path), '固定知识库入口不合法',4)
    return source

def _fresh(config):
    source = library()
    # Legacy migrations retain their original marker, which may lack workspace_id.
    identity=config.get('workspace_id') or 'legacy-'+digest({k:config[k] for k in ('kind','learner_id')})
    return dict(format_version=1,workspace_id=identity,library_id=source['id'],
                url=source['url'],status='not_checked',checked_at=None,last_attempt_at=None,
                verification=None,error=None)

def _load(root,config):
    path=child(root,STATE_FILE)
    if not path.exists():return _fresh(config)
    row=read_json(path);expected=_fresh(config)
    require(set(row)==set(expected),'连接状态结构损坏；保留原文件待修复',5)
    require(all(row[k]==expected[k] for k in ('format_version','workspace_id','library_id','url')),
            '连接记录不属于本工作区或固定知识库；未覆盖原记录',4)
    require(row['status'] in STATES,'连接状态非法',5)
    if row['status']=='sample_readable':
        v=row['verification']
        require(isinstance(v,dict) and v.get('body_chars',0)>0
                and re.fullmatch('[0-9a-f]{64}',v.get('body_sha256',''))
                and v.get('url')==row['url'] and v.get('identity')=='user'
                and v.get('method') in ('lark_cli','host_reported'), '缺少正文读取验证',5)
        require(isinstance(row['checked_at'],str),'缺少验证时间',5)
    return row

def _save(root,row):
    reject_secrets(row)
    path=child(root,STATE_FILE);write_json(path,row)
    require(read_json(path)==row,'连接状态读回失败',5)

def _view(row):
    result=dict(row)
    if row['status']=='sample_readable':
        checked=datetime.fromisoformat(row['checked_at'])
        require(checked.tzinfo is not None,'验证时间缺少时区',5)
        age=(datetime.now(timezone.utc)-checked).total_seconds()
        if age<0 or age>library()['connection_policy']['recheck_after_seconds']:
            result['status']='verification_expired'
    result.update(configured=True,connected=result['status']=='sample_readable',
                  onboarding_required=result['status'] not in ('sample_readable','deferred'),
                  independently_verified=False,scope='only the pinned entry page body; descendants require separate reads',
                  next_action={'sample_readable':'入口正文已读通；创作时仍需按任务实际读取相关篇章',
                               'deferred':'已暂缓；本地继续，用户要求连接时重试',
                               'needs_access':'请知识库所有者给当前用户开放阅读权限；不要反复重新授权',
                               'needs_authorization':'引导当前用户完成最小读取权限授权，再运行 connection check',
                               'needs_reauth':'当前用户重新授权后运行 connection check',
                               'tool_unavailable':'使用宿主现有飞书/浏览器正文工具验证，或暂缓后本地继续'}.get(result['status'],
                                   '首次使用运行 connection check；按结果完成授权和正文验证'))
    return result

def status(path):
    root,config,_=workspace(path)
    return _view(_load(root,config))

def setup(path):
    root=workspace_root(path)
    # Reopening an initialized workspace is read-only; no unnecessary lock file.
    if child(root,STATE_FILE).exists():return status(root)
    with locked(root):
        _,config,_=workspace(root);row=_load(root,config)
        if not child(root,STATE_FILE).exists():_save(root,row)
        return _view(row)

def defer(path):
    root=workspace_root(path)
    with locked(root):
        _,config,_=workspace(root);row=_load(root,config)
        row.update(status='deferred',last_attempt_at=now(),error=None)
        _save(root,row);return _view(row)

def _run(args):
    executable=shutil.which('lark-cli')
    if not executable:return dict(ok=False,error=dict(type='tool_unavailable'))
    env={**os.environ,'LARKSUITE_CLI_NO_UPDATE_NOTIFIER':'1','LARKSUITE_CLI_NO_SKILLS_NOTIFIER':'1'}
    try:
        proc=subprocess.run([executable,*args],capture_output=True,text=True,encoding='utf-8',
                            timeout=25,env=env,shell=False)
        payload=json.loads(proc.stdout if proc.returncode==0 else proc.stderr)
        if not isinstance(payload,dict):raise ValueError()
        if proc.returncode!=0 and payload.get('ok') is True:raise ValueError()
        return payload
    except (OSError,subprocess.TimeoutExpired,ValueError,UnicodeError):
        # Never print raw CLI output: it can contain authentication material.
        return dict(ok=False,error=dict(type='transport_or_invalid_response'))

def _failure(row,payload):
    error=payload.get('error') if isinstance(payload.get('error'),dict) else {}
    kind=error.get('type');subtype=error.get('subtype');code=error.get('code')
    # Resource access cannot be repaired by repeated OAuth or switching identity.
    if str(code)=='131006' or subtype in ('permission_denied','resource_forbidden'):
        state='needs_access'
    elif kind=='tool_unavailable':state='tool_unavailable'
    elif subtype in ('token_expired','token_invalid','refresh_token_expired'):state='needs_reauth'
    elif kind in ('authentication','authorization') or subtype in ('token_missing','missing_scope'):
        state='needs_authorization'
    else:state='read_failed'
    scopes=error.get('missing_scopes',[])
    scopes=[s for s in scopes if isinstance(s,str) and re.fullmatch(r'[a-z0-9_:.-]+',s)] if isinstance(scopes,list) else []
    row.update(status=state,checked_at=None,verification=None,
               error=dict(category=state,missing_scopes=scopes))
    return row

def _verified(row,body,method,node_token=None,document_id=None,evidence_id=None):
    row.update(status='sample_readable',checked_at=now(),error=None,
               verification=dict(method=method,identity='user',url=row['url'],node_token=node_token,
                                 document_id=document_id,evidence_id=evidence_id,
                                 body_chars=len(body),body_sha256=digest(body)))
    return row

def check(path):
    """Explicit read-only network check. Installation itself only calls setup."""
    if execution_context()['requires_user_session']:
        result=diagnose(path)
        if child(workspace_root(path),'.vv-workbench.json').exists():
            previous=status(path)
            result['previous_verification']={k:previous[k] for k in ('status','checked_at','connected')}
        # Environment failure is an observation about this process, not an account change.
        return result
    root=workspace_root(path)
    with locked(root):
        _,config,_=workspace(root);row=_load(root,config);row['last_attempt_at']=now()
        node=_run(['wiki','+node-get','--node-token',row['url'],'--as','user','--format','json'])
        if node.get('ok') is not True:
            _failure(row,node)
        else:
            data=node.get('data',{});token=urlsplit(row['url']).path.split('/')[-1]
            valid=(node.get('identity')=='user' and isinstance(data,dict)
                   and data.get('node_token')==token and data.get('obj_type') in ('doc','docx')
                   and isinstance(data.get('obj_token'),str) and re.fullmatch('[A-Za-z0-9]+',data['obj_token']))
            if not valid:_failure(row,{})
            else:
                document=_run(['docs','+fetch','--doc',row['url'],'--as','user','--doc-format','markdown'])
                if document.get('ok') is not True:_failure(row,document)
                else:
                    detail=document.get('data',{})
                    detail=detail.get('document',{}) if isinstance(detail,dict) else {}
                    content=detail.get('content') if isinstance(detail,dict) else None
                    # A metadata/title-only response is not a body read.
                    body=re.sub(r'(?m)^\s*#.*$','',content).strip() if isinstance(content,str) else ''
                    if (document.get('identity')!='user' or not body
                            or detail.get('document_id')!=data['obj_token']):_failure(row,{})
                    else:_verified(row,content,'lark_cli',token,data['obj_token'])
        _save(root,row);return _view(row)

def verify_evidence(path,evidence_id):
    """Host adapter fallback: require an actual registered body for this exact entry."""
    root=workspace_root(path)
    with locked(root):
        _,config,state=workspace(root);row=_load(root,config)
        e=find(state['evidence'],evidence_id)
        require(e['access_mode']=='host_reported' and e['origin']==row['url']
                and e['source_type'] in ('method','reference_content') and e['excerpt'].strip(),
                '需要该固定入口实际读取并登记的host_reported正文；其他页面或用户粘贴不能证明连接',4)
        age=(datetime.now(timezone.utc)-datetime.fromisoformat(e['accessed_at'])).total_seconds()
        require(0<=age<=library()['connection_policy']['recheck_after_seconds'],'读取回执已过期，请重新读取',6)
        row['last_attempt_at']=now()
        _verified(row,e['excerpt'],'host_reported',evidence_id=evidence_id)
        row['checked_at']=e['accessed_at']
        _save(root,row);return _view(row)

"""Read-only diagnosis by default; recover only demonstrably dead locks."""
import os
import socket
from common import *

def process_alive(pid):
    if type(pid) is not int or pid<=0: return None
    if os.name=='nt':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.restype=ctypes.c_void_p
        handle=kernel.OpenProcess(0x1000,False,pid)
        if not handle: return False if ctypes.get_last_error()==87 else None
        code=ctypes.c_ulong()
        try:
            if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle),ctypes.byref(code)): return None
            return code.value==259
        finally: kernel.CloseHandle(ctypes.c_void_p(handle))
    try: os.kill(pid,0);return True
    except ProcessLookupError: return False
    except PermissionError: return None

def diagnose(path):
    from state_service import workspace,read_records
    root=workspace_root(path);issues=[];lockinfo=None
    lock=child(root,'.write.lock')
    if lock.exists():
        try:
            lockinfo=read_json(lock)
            lockinfo={k:lockinfo.get(k) for k in ('pid','host','created_at','token')}
            lockinfo['alive']=process_alive(lockinfo['pid']) if lockinfo['host']==socket.gethostname() else None
        except ValueError: lockinfo=dict(alive=None,malformed=True)
        issues.append('write_lock')
    try: _,_,s=workspace(root);revision=s['revision']
    except (ValueError,OSError): revision=None;issues.append('storage_integrity_or_migration')
    if child(root,'.transactions/init.json').exists(): issues.append('interrupted_initialization')
    if child(root,'.privacy-pending.json').exists(): issues.append('privacy_resume_required')
    if child(root,'.transactions/migration.json').exists(): issues.append('migration_recovery_available')
    return dict(issues=issues,revision=revision,lock=lockinfo,read_only=True,next_action='release-lock仅删除本机已确认死亡进程的锁；初始化重试init；迁移中断后重新运行migrate --apply，要退回迁移前用migrate --rollback --confirm；损坏快照先保留后人工核对')

def release_lock(path,token):
    root=workspace_root(path);lock=child(root,'.write.lock');data=read_json(lock)
    require(data.get('token')==token and token,'锁已改变，拒绝删除',5)
    require(data.get('host')==socket.gethostname() and process_alive(data.get('pid')) is False,'不能确认写入者已退出；活锁或未知锁保持不动',6)
    require(read_json(lock)==data,'锁已变化',5)
    lock.unlink()
    return dict(released=True,transaction_id=data.get('transaction_id'))

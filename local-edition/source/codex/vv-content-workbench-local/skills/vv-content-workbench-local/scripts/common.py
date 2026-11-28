"""Shared paths, errors and durable IO. No network or model calls."""
from __future__ import annotations
import hashlib
import json
import os
import re
import socket
import stat
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
NAME = 'vv-content-workbench'

class WorkbenchError(ValueError):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code

def require(condition, message, code=2):
    if not condition:
        raise WorkbenchError(message, code)

def now():
    return datetime.now(timezone.utc).isoformat()

def uid(prefix):
    return prefix + '-' + uuid.uuid4().hex[:16]

def digest(value):
    if not isinstance(value, bytes):
        value = value.encode('utf-8') if isinstance(value, str) else encode(value)
    return hashlib.sha256(value).hexdigest()

def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')

def no_links(path):
    path = Path(path).absolute()
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise WorkbenchError('拒绝符号链接路径', 4)
        if part.exists() and getattr(part.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 1024):
            raise WorkbenchError('拒绝重解析点路径', 4)
    return path

def child(root, relative):
    root = no_links(root).resolve()
    rel = Path(relative)
    require(not rel.is_absolute() and not rel.drive and '..' not in rel.parts, '路径必须位于所选目录内', 4)
    require(':' not in str(relative), '不允许设备流路径', 4)
    result = no_links(root / rel).resolve()
    require(result.is_relative_to(root), '路径越界', 4)
    return result

def workspace_root(path):
    root = no_links(Path(path).expanduser()).resolve()
    require(not root.is_relative_to(SKILL), '个人工作区不能位于技能目录内部', 4)
    # R-040: nor inside any method skill of the family; an upgrade replaces those folders whole.
    import family
    require(not family.inside_family(root), '个人工作区不能位于天机的方法 skill 目录内部', 4)
    return root

def read_json(path):
    try:
        return json.loads(no_links(path).read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise WorkbenchError(f'找不到文件 {Path(path).name}；请检查路径或先运行生成它的命令', 5) from None
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise WorkbenchError(f'无法读取完整 JSON（{Path(path).name}）；请运行 repair 诊断（原文件保留）', 5) from None

def write_bytes(path, data, exclusive=False):
    path = no_links(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if exclusive:
        if path.exists():
            require(path.read_bytes() == data, '不可变文件已存在且内容不同', 5)
            return
        with path.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    else:
        temp = path.with_name('.' + path.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            with temp.open('xb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)

def write_json(path, value, exclusive=False):
    write_bytes(path, encode(value), exclusive)

@contextmanager
def locked(root):
    root = workspace_root(root)
    root.mkdir(parents=True, exist_ok=True)
    lock = child(root, '.write.lock')
    data = dict(pid=os.getpid(), host=socket.gethostname(), created_at=now(), token=uid('LOCK'), transaction_id=uid('TX'))
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise WorkbenchError('工作区被锁定；运行 repair 诊断，不能按超时盲删', 5) from None
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(encode(data))
            f.flush()
            os.fsync(f.fileno())
        yield data
    finally:
        if lock.exists() and read_json(lock).get('token') == data['token']:
            lock.unlink()

@contextmanager
def transaction_lock(root,token=None):
    """Reuse only this process's exact lock while a service stages its artifacts."""
    if token is None:
        with locked(root) as data:yield data
    else:
        data=read_json(child(root,'.write.lock'))
        require(data.get('token')==token and data.get('pid')==os.getpid(),'事务锁归属不符',5)
        yield data

def reject_secrets(value):
    text = json.dumps(value, ensure_ascii=False)
    require(not re.search(r'(?i)(?:api[_ -]?key|access[_ -]?token|password|secret)\s*[\"\x27]?\s*[:=]\s*[\"\x27]?[A-Za-z0-9_\-]{8,}|\bsk-[A-Za-z0-9_\-]{16,}', text), '检测到疑似密钥；请先脱敏，原值不写入日志', 4)

def find(rows, identifier):
    row = next((x for x in rows if x.get('id', x.get('evidence_id', x.get('event_id'))) == identifier), None)
    require(row is not None, '引用的对象不存在')
    return row

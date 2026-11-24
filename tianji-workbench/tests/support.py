"""测试公用：合成工作区（只灌一次，每个测试拿一份拷贝）、起服务、发请求。"""
from __future__ import annotations

import atexit
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))

import bridge  # noqa: E402
import seed_synthetic  # noqa: E402
import serve  # noqa: E402

# 默认测仓库里的引擎；想对另一份引擎（比如更新的版本）跑同一套测试，设 TIANJI_TEST_ENGINE。
REAL_ENGINE = Path(os.environ.get('TIANJI_TEST_ENGINE') or bridge.REPO_ENGINE).resolve()
os.environ['TIANJI_REAL_ENGINE'] = str(REAL_ENGINE)  # 测试替身包在这份引擎外面
FAKE_ENGINE = Path(__file__).resolve().parent / 'fake_engine.py'
_base = None
_seed = None


def base() -> Path:
    global _base
    if _base is None:
        _base = Path(tempfile.mkdtemp(prefix='tianji-wb-tests-'))
        atexit.register(shutil.rmtree, _base, True)
    return _base


def seeded() -> tuple:
    """(模板工作区, 灌数据时返回的各条 ID)。整个测试进程只灌一次。"""
    global _seed
    if _seed is None:
        target = base() / 'template 合成工作区'
        _seed = (target, seed_synthetic.seed(REAL_ENGINE, target))
    return _seed


def fresh_workspace(name: str) -> tuple:
    template, ids = seeded()
    target = Path(tempfile.mkdtemp(prefix='ws-', dir=base())) / name
    shutil.copytree(template, target)
    return target, ids


def engine_has(group: str, action: str) -> bool:
    return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL_ENGINE), group, action, '--help'],
                          capture_output=True).returncode == 0


def engine_json(workspace: Path, *args: str) -> dict:
    """绕开网页，直接跑一条真引擎的只读命令。"""
    done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL_ENGINE), *args, '--workspace', str(workspace)],
                          capture_output=True, encoding='utf-8')
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def engine_write(workspace: Path, *args: str, payload=None) -> dict:
    """绕开网页，直接让真引擎写一步（给测试准备数据用）。"""
    revision = engine_status(workspace)['revision']
    extra = []
    handle = None
    if payload is not None:
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(payload, handle, ensure_ascii=False)
        handle.close()
        extra = ['--input', handle.name]
    try:
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL_ENGINE), *args, '--workspace', str(workspace),
                               '--expected-revision', str(revision), *extra], capture_output=True, encoding='utf-8')
    finally:
        if handle:
            os.unlink(handle.name)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def engine_status(workspace: Path) -> dict:
    """绕开网页，直接问真引擎，用来核对网页写进去的东西。"""
    done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL_ENGINE), 'status', '--workspace', str(workspace)],
                          capture_output=True, encoding='utf-8')
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)['state']


class Site:
    """一个跑在后台线程里的天机工作台。"""

    def __init__(self, workspace: Path, engine: Path = REAL_ENGINE, demo: bool = False):
        self.server = serve.create_server(str(workspace), str(engine), demo=demo)
        self.host, self.port = self.server.server_address
        self.token = self.server.token
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)

    def request(self, method: str, path: str, body=None, headers: dict | None = None, raw: bytes | None = None) -> tuple:
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=120)
        send = dict(headers or {})
        data = raw
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        if method == 'POST':
            send.setdefault('Content-Type', 'application/json')
            send.setdefault('X-Tianji-Token', self.token)
        try:
            conn.request(method, path, body=data, headers=send)
            response = conn.getresponse()
            payload = response.read()
            return response.status, dict(response.getheaders()), payload
        finally:
            conn.close()

    def get(self, path: str, **kw) -> tuple:
        status, headers, payload = self.request('GET', path, **kw)
        return status, headers, payload

    def get_json(self, path: str) -> dict:
        status, _, payload = self.request('GET', path)
        assert status == 200, (status, payload[:300])
        return json.loads(payload)

    def post(self, path: str, body=None, **kw) -> tuple:
        status, _, payload = self.request('POST', path, body=body, **kw)
        try:
            return status, json.loads(payload)
        except ValueError:
            return status, dict(raw=payload.decode('utf-8', 'replace'))

    def confirmed(self, path: str, body: dict) -> tuple:
        """两步修改：先拿到要确认的那句话，再凭条确认。返回 (那句话, 状态码, 结果)。"""
        status, data = self.post(path, body)
        assert status == 200, (status, data)
        done_status, done = self.post('/api/confirm', dict(ticket=data['ticket']))
        return data['sentence'], done_status, done

    def page(self, path: str) -> dict:
        return self.get_json(path)['page']

    def profile(self) -> dict:
        return self.get_json('/api/profile')['profile']

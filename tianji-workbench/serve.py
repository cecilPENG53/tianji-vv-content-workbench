"""天机工作台：本机网页。只监听 127.0.0.1，所有读写都交给引擎的 workbench.py。

用法：
    python -B -X utf8 tianji-workbench/serve.py --workspace <资料文件夹>
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bridge  # noqa: E402
import create_bridge  # noqa: E402

WEB = HERE / 'web'
SCRIPT = 'text/javascript; charset=utf-8'
STATIC = {'app.css': 'text/css; charset=utf-8', 'common.js': SCRIPT, 'home.js': SCRIPT, 'drafts.js': SCRIPT, 'saves.js': SCRIPT,
          'profile.js': SCRIPT, 'platforms.js': SCRIPT, 'icon.svg': 'image/svg+xml', 'create.js': SCRIPT, 'create.css': 'text/css; charset=utf-8'}
PAGES = {'/': 'home.html', '/create': 'create.html', '/drafts': 'drafts.html', '/saves': 'saves.html', '/profile': 'profile.html',
         '/platforms': 'platforms.html'}
MAX_BODY = 64 * 1024
DRAIN_LIMIT = 1024 * 1024   # 超长的请求读完再拒绝的上限；更大的直接断开
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def routes(wb: bridge.Workbench) -> dict:
    """POST 路径 → 动作。每个动作收到已解析的 JSON。"""
    actions = {
        '/api/facts/disable': lambda d: wb.disable('facts', d.get('id')),
        '/api/preferences/disable': lambda d: wb.disable('preferences', d.get('id')),
        '/api/preferences/prepare': lambda d: wb.prepare_preference(d.get('rule'), d.get('platform'), d.get('purpose')),
        '/api/preferences/prepare-pending': lambda d: wb.prepare_pending_preference(d.get('id')),
        '/api/consent/prepare': lambda d: wb.prepare_consent(d.get('id'), d.get('personalization'), d.get('public')),
        '/api/confirm': lambda d: wb.confirm(d.get('ticket')),
        '/api/inbox/add': lambda d: wb.inbox_add(d.get('text'), d.get('target')),
        '/api/portrait/confirm': lambda d: wb.portrait_action('confirm', d.get('id')),
        '/api/portrait/reject': lambda d: wb.portrait_action('reject', d.get('id')),
        '/api/portrait/edit': lambda d: wb.portrait_action('edit', d.get('id'), d.get('statement')),
        '/api/portrait/delete': lambda d: wb.portrait_action('delete', d.get('id')),
        '/api/drafts/save': lambda d: wb.save_version(d.get('task'), d.get('base'), d.get('paragraphs')),
        '/api/options/select': lambda d: wb.select_option(d.get('task'), d.get('stage'), d.get('option')),
        '/api/saves/disable': lambda d: wb.disable('saves', d.get('id')),
        # 下面三个只读不写。用 POST 是为了不把你搜的词、看的条目放进网址里。
        '/api/saves/search': lambda d: dict(ok=True, page=wb.saves(d.get('query'), d.get('tags'), d.get('platform'), d.get('include_stopped') is True)),
        '/api/saves/show': lambda d: wb.save_text(d.get('id')),
        '/api/platforms/show': lambda d: wb.platform(d.get('name')),
    }
    actions.update(create_bridge.actions(wb.creation))
    # 页面可以说“写完不用顺带回整页档案”（首页、稿件页自己会重读）。
    return {path: (lambda d, call=call: wb.act(lambda: call(d), d.get('view'))) for path, call in actions.items()}


class Handler(BaseHTTPRequestHandler):
    server_version = 'TianjiWorkbench'
    protocol_version = 'HTTP/1.1'

    # ---- 回应 ----
    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', CSP)
        self.end_headers()
        self.wfile.write(body)

    def json(self, status: int, value: dict) -> None:
        self.send(status, json.dumps(value, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def fail(self, status: int, message: str) -> None:
        self.json(status, dict(ok=False, error=message))

    # ---- 只认本机 ----
    def local_only(self) -> bool:
        port = self.server.server_address[1]
        if self.headers.get('Host', '') not in ('127.0.0.1:%d' % port, 'localhost:%d' % port):
            self.fail(403, '只接受本机访问。')
            return False
        return True

    def trusted_write(self) -> bool:
        port = self.server.server_address[1]
        origin = self.headers.get('Origin')
        if origin is not None and origin not in ('http://127.0.0.1:%d' % port, 'http://localhost:%d' % port):
            self.fail(403, '只接受从天机工作台页面发出的修改。')
            return False
        if not secrets.compare_digest(self.headers.get('X-Tianji-Token', ''), self.server.token):
            self.fail(403, '页面已过期，请刷新后再试。')
            return False
        if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
            self.fail(415, '只接受 JSON。')
            return False
        return True

    # ---- 读 ----
    def do_GET(self) -> None:
        if not self.local_only():
            return
        path, _, query = self.path.partition('?')
        wb = self.server.workbench
        if path in PAGES:
            page = (WEB / PAGES[path]).read_text(encoding='utf-8').replace('__TIANJI_TOKEN__', self.server.token)
            self.send(200, page.encode('utf-8'), 'text/html; charset=utf-8')
        elif path.startswith('/static/') and path[8:] in STATIC:
            self.send(200, (WEB / path[8:]).read_bytes(), STATIC[path[8:]])
        elif path == '/api/profile':
            self.act(wb.profile)
        elif path == '/api/home':
            self.act(wb.home, 'page')
        elif path == '/api/drafts':
            self.act(wb.drafts, 'page')
        elif path == '/api/saves':
            self.act(wb.saves, 'page')
        elif path == '/api/platforms':
            self.act(wb.platforms, 'page')
        elif path == '/api/draft':
            asked = urllib.parse.parse_qs(query)
            self.act(lambda: wb.draft((asked.get('task') or [None])[0], (asked.get('version') or [None])[0]), 'page')
        elif path.startswith('/api/create'):
            self.act(lambda: wb.creation.read(path, urllib.parse.parse_qs(query)), 'page')
        elif path == '/api/health':
            self.json(200, dict(ok=True, demo=self.server.workbench.demo))
        else:
            self.fail(404, '没有这个页面。')

    # ---- 写 ----
    def do_POST(self) -> None:
        length = self.headers.get('Content-Length', '')
        size = int(length) if length.isdigit() else -1
        if size < 0 or size > MAX_BODY:
            # 先把发来的内容读完（最多 1 MB、不解析）再回 413：否则对方还在发就被断开，在 Windows 上收到的是连接中止而不是这句话。
            left = size if 0 < size <= DRAIN_LIMIT else 0
            while left > 0:
                chunk = self.rfile.read(min(left, 64 * 1024))
                if not chunk:
                    break
                left -= len(chunk)
            self.close_connection = True
            self.fail(413, '内容太长或缺少长度。')
            return
        raw = self.rfile.read(size)
        if not self.local_only() or not self.trusted_write():
            return
        action = self.server.routes.get(self.path.split('?', 1)[0])
        if action is None:
            self.fail(404, '没有这个操作。')
            return
        try:
            data = json.loads(raw.decode('utf-8'))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, UnicodeError):
            self.fail(400, '请求内容不是合法的 JSON。')
            return
        self.act(lambda: action(data))

    def act(self, call, key: str = 'profile') -> None:
        try:
            result = call()
        except bridge.EngineError as error:
            self.json(error.status, dict(ok=False, error=error.message, engine_code=error.code))
        except Exception:  # 不把内部细节和资料内容漏给页面
            self.fail(500, '网页服务出了点问题，这次没有写入任何东西。')
            if self.server.verbose:
                raise
        else:
            self.json(200, result if 'ok' in result else {'ok': True, key: result})

    def log_message(self, fmt: str, *args) -> None:
        if self.server.verbose:
            super().log_message(fmt, *args)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def create_server(workspace: str, engine: str | None = None, demo: bool = False, port: int = 0,
                  verbose: bool = False) -> Server:
    """建好但不启动。workspace 不是天机资料文件夹时抛 bridge.EngineError。"""
    root = Path(workspace).expanduser().resolve()
    if not root.is_dir():
        raise bridge.Refused('资料文件夹不存在：' + str(root))
    wb = bridge.Workbench(bridge.Engine(bridge.find_engine(engine), root), demo=demo)
    try:
        wb.engine.run('status')
    except bridge.EngineError as error:
        raise bridge.Refused('这个文件夹不是天机的资料文件夹，或者里面的资料读不出来。引擎的原话：' + error.message) from None
    wb.creation = create_bridge.Creation(wb)
    server = Server(('127.0.0.1', port), Handler)
    server.workbench, server.routes, server.token, server.verbose = wb, routes(wb), secrets.token_urlsafe(24), verbose
    return server


def main(argv: list | None = None) -> int:
    p = argparse.ArgumentParser(description='天机工作台：在本机浏览器里看和管理你的档案。')
    p.add_argument('--workspace', required=True, help='资料文件夹（天机工作区）')
    p.add_argument('--engine', help='引擎 workbench.py 的位置；不填先找已安装的，再找仓库里的')
    p.add_argument('--port', type=int, default=0, help='端口；不填自动找一个空闲的')
    p.add_argument('--demo', action='store_true', help='用内置的虚构示例展示画像和留言箱（页面会标“示例数据”）')
    p.add_argument('--no-open', action='store_true', help='不自动打开浏览器')
    p.add_argument('--verbose', action='store_true', help='在终端里打印每次访问')
    a = p.parse_args(argv)
    try:
        server = create_server(a.workspace, a.engine, a.demo, a.port, a.verbose)
    except bridge.EngineError as error:
        print('没能启动：' + error.message, file=sys.stderr)
        return 2
    except OSError as error:
        print('没能启动：端口用不了（%s）。' % error, file=sys.stderr)
        return 2
    url = 'http://127.0.0.1:%d/' % server.server_address[1]
    wb = server.workbench
    print('天机工作台已启动：' + url, flush=True)
    print('资料文件夹：' + str(wb.engine.workspace))
    print('引擎：%s（版本 %s）' % (wb.engine.script, wb.engine_info()['version'] or '未知'))
    waiting = [bridge.FEATURE_NAMES[name] for name, f in wb.features().items() if f['state'] not in ('ready', 'demo')]
    if waiting:
        print('等引擎更新后才出现的功能：' + '、'.join(waiting))
    shown_as_demo = [bridge.FEATURE_NAMES[name] for name in ('portrait', 'inbox') if wb.feature(name)['state'] == 'demo']
    if shown_as_demo:
        print('示例模式：%s显示的是虚构示例，不会写进资料。' % '、'.join(shown_as_demo))
    elif a.demo:
        print('带了 --demo，但引擎已经有画像和留言箱，显示的都是真数据。')
    print('只有这台电脑能打开。按 Ctrl+C 关闭。', flush=True)
    if not a.no_open:
        threading.Timer(0.3, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n已关闭。')
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())

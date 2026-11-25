"""开发用：用本机的 Chrome 或 Edge 真打开天机工作台，点一遍，把每个板块存成截图。

只用标准库，通过浏览器自带的调试接口操作（真实鼠标点击，不是改页面）。
用法：
    python -B -X utf8 tianji-workbench/tools/shoot.py --url http://127.0.0.1:8765/ --out reports/某目录 --set static
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
BROWSERS = [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']
SECTIONS = [('1-facts', 'sec-facts'), ('2-preferences', 'sec-prefs'), ('3-positioning', 'sec-position'),
            ('4-interview', 'sec-turns'), ('5-portrait', 'sec-portrait'), ('6-inbox', 'sec-inbox')]
VIEWPORTS = dict(desktop=(1440, 900, 1, False), mobile=(390, 844, 2, True))


class Socket:
    """够用的 WebSocket 客户端：发文本帧，收（可能分片的）文本帧。"""

    def __init__(self, url: str):
        host, rest = url.split('://', 1)[1].split('/', 1)
        name, port = host.split(':')
        self.sock = socket.create_connection((name, int(port)), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(('GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                           'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (rest, host, key)).encode())
        head = b''
        while b'\r\n\r\n' not in head:
            head += self.sock.recv(1)
        if b' 101 ' not in head.split(b'\r\n', 1)[0]:
            raise RuntimeError('调试接口握手失败')

    def _read(self, n: int) -> bytes:
        data = b''
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise RuntimeError('浏览器断开了')
            data += chunk
        return data

    def send(self, text: str) -> None:
        payload = text.encode('utf-8')
        mask = os.urandom(4)
        n = len(payload)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack('>H', n)
                                if n < 65536 else bytes([0x80 | 127]) + struct.pack('>Q', n))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def recv(self) -> str:
        message = b''
        while True:
            first, second = self._read(2)
            opcode, n = first & 0x0F, second & 0x7F
            if n == 126:
                n = struct.unpack('>H', self._read(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._read(8))[0]
            data = self._read(n)
            if opcode == 9:  # ping
                self.sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))
                continue
            if opcode == 8:
                raise RuntimeError('浏览器关闭了连接')
            message += data
            if first & 0x80:
                return message.decode('utf-8')


class Browser:
    def __init__(self, exe: str | None = None):
        exe = exe or next((b for b in BROWSERS if Path(b).is_file()), None)
        if not exe:
            raise SystemExit('没找到 Chrome 或 Edge。')
        self.profile = tempfile.mkdtemp(prefix='tianji-shoot-')
        self.proc = subprocess.Popen([exe, '--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + self.profile,
                                      '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--hide-scrollbars',
                                      '--disable-extensions', '--force-color-profile=srgb', 'about:blank'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(self.profile) / 'DevToolsActivePort'
        for _ in range(100):
            if port_file.is_file() and port_file.read_text().strip():
                break
            time.sleep(0.1)
        port = port_file.read_text().splitlines()[0]
        pages = json.loads(urllib.request.urlopen('http://127.0.0.1:%s/json/list' % port, timeout=10).read())
        self.ws = Socket(next(p for p in pages if p['type'] == 'page')['webSocketDebuggerUrl'])
        self.n = 0
        self.errors = []
        for domain in ('Page', 'Runtime', 'Log'):
            self.call(domain + '.enable')

    def call(self, method: str, **params) -> dict:
        self.n += 1
        self.ws.send(json.dumps(dict(id=self.n, method=method, params=params)))
        while True:
            message = json.loads(self.ws.recv())
            if message.get('method') == 'Runtime.exceptionThrown':
                self.errors.append(message['params']['exceptionDetails'].get('text', '') + ' ' +
                                   str(message['params']['exceptionDetails'].get('exception', {}).get('description', '')))
            if message.get('method') == 'Log.entryAdded' and message['params']['entry']['level'] == 'error':
                self.errors.append(message['params']['entry']['text'])
            if message.get('id') == self.n:
                if 'error' in message:
                    raise RuntimeError(method + ': ' + json.dumps(message['error'], ensure_ascii=False))
                return message['result']

    def js(self, expression: str):
        result = self.call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=True)
        if 'exceptionDetails' in result:
            raise RuntimeError('页面脚本出错：' + json.dumps(result['exceptionDetails'], ensure_ascii=False)[:400])
        return result['result'].get('value')

    def viewport(self, name: str) -> None:
        width, height, scale, mobile = VIEWPORTS[name]
        self.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=scale, mobile=mobile)

    def open(self, url: str) -> None:
        # 先回到空白页并等它真的到了，再去目标页：保证每次都是重新打开，也避免两次跳转抢在一起
        self.call('Page.navigate', url='about:blank')
        self.wait('location.href === "about:blank" && document.readyState === "complete"')
        time.sleep(0.2)
        self.call('Page.navigate', url=url)
        # 每个页面读到数据、画完以后才会填页脚
        self.wait('document.querySelector("#page-foot") && document.querySelector("#page-foot").children.length > 0 && location.href !== "about:blank"')
        time.sleep(0.6)

    def wait(self, condition: str, seconds: float = 15) -> None:
        end = time.time() + seconds
        while time.time() < end:
            if self.js('!!(' + condition + ')'):
                return
            time.sleep(0.15)
        raise RuntimeError('等不到：' + condition)

    def point(self, finder: str) -> tuple:
        """finder 是一段返回元素的 JS。把它滚到视野里，返回中心点。"""
        box = self.js('(() => { const el = %s; if (!el) return null; el.scrollIntoView({block: "center"});'
                      'const r = el.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()' % finder)
        if not box:
            raise RuntimeError('页面上没有：' + finder)
        time.sleep(0.25)
        box = self.js('(() => { const r = (%s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()' % finder)
        return box[0], box[1]

    def hover(self, finder: str) -> None:
        x, y = self.point(finder)
        self.call('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
        time.sleep(0.45)

    def click(self, finder: str) -> None:
        x, y = self.point(finder)
        hit = self.js('(() => { const el = %s; const top = document.elementFromPoint(%f, %f); return !!top && (top === el || el.contains(top)); })()'
                      % (finder, x, y))
        if not hit:
            raise RuntimeError('点不到（被别的东西挡住了）：' + finder)
        self.call('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
        self.call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=1)
        self.call('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', clickCount=1)
        time.sleep(0.35)

    def type(self, finder: str, text: str) -> None:
        self.click(finder)
        self.call('Input.insertText', text=text)
        time.sleep(0.2)

    def shot(self, path: Path, selector: str | None = None, full: bool = False) -> None:
        params = dict(format='png')
        if selector:
            box = self.js('(() => { const el = document.querySelector(%s); el.scrollIntoView({block: "start"});'
                          'const r = el.getBoundingClientRect(); return [r.x + scrollX, r.y + scrollY, r.width, r.height]; })()'
                          % json.dumps(selector))
            time.sleep(0.3)
            params.update(captureBeyondViewport=True, clip=dict(x=max(box[0] - 8, 0), y=max(box[1] - 8, 0), width=box[2] + 16,
                                                                height=box[3] + 24, scale=1))
        elif full:
            size = self.call('Page.getLayoutMetrics')['cssContentSize']
            params.update(captureBeyondViewport=True, clip=dict(x=0, y=0, width=size['width'], height=size['height'], scale=1))
        data = self.call('Page.captureScreenshot', **params)['data']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(data))
        print('  截图', path.name)

    def close(self) -> None:
        try:
            self.call('Browser.close')
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


CHECKS = '''(() => {
  const small = [];
  for (const el of document.querySelectorAll('.row-text, .turn-text, .note-text, .report-text, .def dd, .lede, textarea, .field')) {
    if (parseFloat(getComputedStyle(el).fontSize) < 16) small.push(el.className);
  }
  const tiny = [...document.querySelectorAll('main *, nav *')].filter((el) => el.childElementCount === 0 && el.textContent.trim()
    && parseFloat(getComputedStyle(el).fontSize) < 13).length;
  const short = [...document.querySelectorAll('button, a.nav-link, a.nav-sub, summary')].filter((el) => {
    const r = el.getBoundingClientRect(); return r.width > 0 && r.height < 43.5; }).map((el) => el.textContent.trim().slice(0, 12));
  return { overflow: document.documentElement.scrollWidth - window.innerWidth, body_small: small, tiny_text: tiny, short_targets: short,
    dead_links: [...document.querySelectorAll('a[href^="#"]')].filter((a) => !document.getElementById(a.getAttribute('href').slice(1))).length };
})()'''

BUTTON = '[...document.querySelectorAll(%s)].find((b) => b.textContent.trim() === %s)'
# 撤销窗口已过、写入也有了结果（成功或失败的那句话已经出来）
SETTLED = ('!document.querySelector("#undo") && document.querySelector(".toast-text") && '
           '!document.querySelector(".toast-text").textContent.includes("正在写入")')


def button(scope: str, text: str) -> str:
    return BUTTON % (json.dumps(scope + ' button'), json.dumps(text))


def run_static(b: Browser, url: str, out: Path, tag: str) -> dict:
    report = {}
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(url)
        report[name] = b.js(CHECKS)
        print(name, json.dumps(report[name], ensure_ascii=False))
        b.shot(out / ('%s%s-0-full.png' % (tag, name)), full=True)
        for label, section in SECTIONS:
            b.shot(out / ('%s%s-%s.png' % (tag, name, label)), '#' + section)
    b.viewport('desktop')
    b.open(url)
    b.hover('document.querySelector("#tiles .tile")')
    b.hover('document.querySelector("#b-facts .row")')
    b.shot(out / (tag + 'desktop-hover-row.png'))
    b.click('document.querySelector("#tiles .tile-mint")')
    time.sleep(0.9)
    b.shot(out / (tag + 'desktop-tile-jump.png'))
    b.click('document.querySelector("#b-facts a[data-jump]")')
    time.sleep(0.9)
    b.shot(out / (tag + 'desktop-source-jump.png'))
    return report


def run_disable(b: Browser, url: str, out: Path, tag: str) -> dict:
    """停用一条偏好：先撤销一次，再真停用，前后各存一张。会真的改这个工作区。"""
    result = {}
    b.viewport('desktop')
    b.open(url)
    result['in_use_before'] = b.js('document.querySelector("#n-prefs").textContent')
    b.shot(out / (tag + 'disable-1-before.png'), '#sec-prefs')
    stop = button('#b-prefs', '停用')
    b.click(stop)
    b.shot(out / (tag + 'disable-2-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['after_undo_toast'] = b.js('document.querySelector(".toast-text").textContent')
    result['in_use_after_undo'] = b.js('document.querySelector("#n-prefs").textContent')
    b.shot(out / (tag + 'disable-3-undone.png'))
    b.click(stop)
    b.wait('document.querySelector(".toast-text") && document.querySelector(".toast-text").textContent.includes("读回核对")', 20)
    result['done_toast'] = b.js('document.querySelector(".toast-text").textContent')
    result['in_use_after'] = b.js('document.querySelector("#n-prefs").textContent')
    b.shot(out / (tag + 'disable-4-written.png'))
    b.open(url)
    result['in_use_after_reload'] = b.js('document.querySelector("#n-prefs").textContent')
    b.shot(out / (tag + 'disable-5-after-reload.png'), '#sec-prefs')
    b.viewport('mobile')
    b.open(url)
    b.click(button('#b-facts', '停用这条'))
    b.shot(out / (tag + 'mobile-disable-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['mobile_undo_toast'] = b.js('document.querySelector(".toast-text").textContent')
    return result


def run_demo(b: Browser, url: str, out: Path, tag: str) -> dict:
    """示例模式：画像的四个按钮都点一遍（引擎还没有画像命令）。"""
    result = {}
    b.viewport('desktop')
    b.open(url)
    count = 'document.querySelector("#n-portrait").textContent'
    result['traits_before'] = b.js(count)
    b.shot(out / (tag + 'portrait-1-before.png'), '#sec-portrait')
    b.click(button('#b-portrait', '说得对'))
    b.shot(out / (tag + 'portrait-2-confirm-pending.png'))
    b.wait(SETTLED, 20)
    result['confirm_toast'] = b.js('document.querySelector(".toast-text").textContent')
    b.click(button('#b-portrait', '不太对'))
    b.click('document.querySelector("#undo")')
    result['reject_undo_toast'] = b.js('document.querySelector(".toast-text").textContent')
    b.click(button('#b-portrait', '改一下'))
    b.shot(out / (tag + 'portrait-3-editing.png'))
    b.click('document.querySelector("#b-portrait textarea")')
    b.call('Input.insertText', text='（我自己补一句）')
    b.click(button('#b-portrait', '改好了'))
    b.wait(SETTLED, 20)
    result['edit_toast'] = b.js('document.querySelector(".toast-text").textContent')
    result['edit_shown'] = b.js('!!([...document.querySelectorAll("#b-portrait .row-text")].find((p) => p.textContent.includes("我自己补一句")))')
    b.click(button('#b-portrait', '删掉'))
    b.wait(SETTLED, 20)
    result['delete_toast'] = b.js('document.querySelector(".toast-text").textContent')
    result['traits_after'] = b.js(count)
    b.shot(out / (tag + 'portrait-4-after.png'), '#sec-portrait')

    return result


SWITCH = 'document.querySelector("#b-facts .row button.consent-item[aria-label^=\\"可以写进公开内容\\"]")'
WORDS = '(document.querySelector("#confirm-words") || {}).textContent'
WRITTEN = 'document.querySelector(".toast-text") && document.querySelector(".toast-text").textContent.includes("读回核对")'


def run_new(b: Browser, url: str, out: Path, tag: str) -> dict:
    """引擎 v0.3 的命令：改授权和记偏好（都要先确认一句话）、留言箱。会真的改这个工作区。"""
    result = {}
    toast = 'document.querySelector(".toast-text").textContent'
    b.viewport('desktop')
    b.open(url)
    state = 'document.querySelector("#b-facts .row .consent").textContent'
    result['consent_before'] = b.js(state)
    b.shot(out / (tag + 'consent-1-before.png'), '#sec-facts')
    b.click(SWITCH)
    b.wait('document.querySelector("#confirm-yes")')
    result['consent_sentence_shown'] = b.js(WORDS)
    b.shot(out / (tag + 'consent-2-confirm-sentence.png'))
    b.click('document.querySelector("#confirm-no")')
    result['consent_after_cancel'] = b.js(state)
    result['cancel_toast'] = b.js(toast)
    b.click(SWITCH)
    b.wait('document.querySelector("#confirm-yes")')
    b.click('document.querySelector("#confirm-yes")')
    b.wait(WRITTEN, 20)
    result['consent_toast'] = b.js(toast)
    result['consent_after'] = b.js(state)
    b.shot(out / (tag + 'consent-3-written.png'))
    b.open(url)
    result['consent_after_reload'] = b.js(state)
    b.shot(out / (tag + 'consent-4-after-reload.png'), '#sec-facts')
    b.click('document.querySelector("#b-turns .turn-a button.consent-item.is-no")')
    b.wait('document.querySelector("#confirm-yes")')
    result['turn_sentence_shown'] = b.js(WORDS)
    b.shot(out / (tag + 'consent-5-turn-confirm-sentence.png'))
    b.click('document.querySelector("#confirm-yes")')
    b.wait(WRITTEN, 20)
    result['turn_consent_toast'] = b.js(toast)
    b.shot(out / (tag + 'consent-6-turn-after.png'), '#sec-turns')

    count = 'document.querySelector("#n-prefs").textContent'
    result['prefs_before'] = b.js(count)
    b.type('document.querySelector("#b-prefs form textarea")', '标题不用感叹号')
    b.click(button('#b-prefs', '记成长期偏好'))
    b.wait('document.querySelector("#confirm-yes")')
    result['pref_sentence_shown'] = b.js(WORDS)
    b.shot(out / (tag + 'pref-add-1-confirm-sentence.png'))
    b.click('document.querySelector("#confirm-yes")')
    b.wait(WRITTEN, 20)
    result['pref_add_toast'] = b.js(toast)
    result['prefs_after'] = b.js(count)
    b.shot(out / (tag + 'pref-add-2-after.png'), '#sec-prefs')

    notes = 'document.querySelector("#n-inbox").textContent'
    result['notes_before'] = b.js(notes)
    b.shot(out / (tag + 'inbox-1-before.png'), '#sec-inbox')
    b.type('document.querySelector("#note")', '把涨价那篇的结尾改短一点')
    b.click(button('#b-inbox', '存进留言箱'))
    b.shot(out / (tag + 'inbox-2-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['note_undo_toast'] = b.js(toast)
    result['note_text_back_in_box'] = b.js('document.querySelector("#note").value')
    b.click(button('#b-inbox', '存进留言箱'))
    b.wait(WRITTEN, 20)
    result['note_toast'] = b.js(toast)
    result['notes_after'] = b.js(notes)
    b.call('Browser.grantPermissions', permissions=['clipboardReadWrite', 'clipboardSanitizedWrite'])
    b.click(button('#b-inbox', '复制这句话'))
    result['copy_toast'] = b.js(toast)
    result['clipboard'] = b.js('navigator.clipboard.readText()')
    b.shot(out / (tag + 'inbox-3-after.png'), '#sec-inbox')
    b.open(url)
    result['notes_after_reload'] = b.js(notes)

    b.viewport('mobile')
    b.open(url)
    b.click(SWITCH)
    b.wait('document.querySelector("#confirm-yes")')
    b.shot(out / (tag + 'mobile-consent-confirm-sentence.png'))
    b.click('document.querySelector("#confirm-no")')
    result['mobile'] = b.js(CHECKS)
    return result


TOAST = 'document.querySelector(".toast-text").textContent'
COUNT = 'document.querySelector("#%s").textContent'


def sections(b: Browser, out: Path, tag: str, name: str, ids: list) -> None:
    for number, section in enumerate(ids, 1):
        b.shot(out / ('%s%s-%d-%s.png' % (tag, name, number, section.replace('sec-', ''))), '#' + section)


def run_home(b: Browser, url: str, out: Path, tag: str) -> dict:
    """首页“今天”：四块逐个截图，点积木、选一个选题、确认一条猜的偏好、留一句话。会真的改这个工作区。"""
    result = {}
    blocks = ['sec-last', 'sec-waiting', 'sec-news', 'sec-inbox']
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(url)
        result[name] = b.js(CHECKS)
        b.shot(out / ('%shome-%s-0-full.png' % (tag, name)), full=True)
        sections(b, out, tag + 'home-', name, blocks)
    b.viewport('desktop')
    b.open(url)
    result['hero'] = b.js('document.querySelector("#hero-title").textContent')
    result['waiting_before'] = b.js(COUNT % 'n-waiting')
    result['news_first'] = b.js('document.querySelector(".news-text").textContent')
    b.js('window.scrollTo(0, 0)')
    b.hover('document.querySelector(".block-cyan")')
    b.shot(out / (tag + 'home-block-hover.png'))
    b.click('document.querySelector(".block-cyan")')
    time.sleep(0.9)
    result['lit'] = b.js('document.querySelector("#sec-waiting").classList.contains("is-lit")')
    b.shot(out / (tag + 'home-block-lights-section.png'))

    pick = 'document.querySelector(".opt")'
    b.click(pick)
    b.shot(out / (tag + 'home-pick-topic-1-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['pick_undo_toast'] = b.js(TOAST)
    result['waiting_after_undo'] = b.js(COUNT % 'n-waiting')
    b.click(pick)
    b.wait(WRITTEN, 20)
    result['pick_toast'] = b.js(TOAST)
    result['waiting_after_pick'] = b.js(COUNT % 'n-waiting')
    b.shot(out / (tag + 'home-pick-topic-2-written.png'))

    b.click(button('#b-waiting', '以后都这样'))
    b.wait('document.querySelector("#confirm-yes")')
    result['pref_sentence_shown'] = b.js(WORDS)
    b.shot(out / (tag + 'home-confirm-preference-1-sentence.png'))
    b.click('document.querySelector("#confirm-yes")')
    b.wait(WRITTEN, 20)
    result['pref_toast'] = b.js(TOAST)
    result['waiting_after_pref'] = b.js(COUNT % 'n-waiting')
    b.shot(out / (tag + 'home-confirm-preference-2-written.png'))

    b.type('document.querySelector("#note")', '周三烘豆子那篇，帮我起个头')
    b.click(button('#b-inbox', '存进留言箱'))
    b.shot(out / (tag + 'home-inbox-1-pending-undo.png'))
    b.wait(WRITTEN, 20)
    result['note_toast'] = b.js(TOAST)
    result['notes_after'] = b.js(COUNT % 'n-inbox')
    b.shot(out / (tag + 'home-inbox-2-after.png'), '#sec-inbox')
    b.open(url)
    result['news_after'] = b.js('[...document.querySelectorAll(".news-text")].slice(0, 3).map((n) => n.textContent)')
    b.shot(out / (tag + 'home-news-after.png'), '#sec-news')
    b.click('[...document.querySelectorAll("#b-last a")].find((a) => a.textContent.trim() === "打开这篇稿")')
    b.wait('location.pathname === "/drafts" && !document.querySelector("#d-one").hidden && document.querySelector("#b-body").children.length > 0')
    result['opens_draft'] = b.js('document.querySelector("#d-title").textContent')
    return result


def para_button(number: int, text: str) -> str:
    return '[...document.querySelectorAll("#b-body .para")][%d].querySelector(".para-actions").children[%d]' % (number - 1, 0 if text == '自己改' else 1)


def run_drafts(b: Browser, url: str, out: Path, tag: str) -> dict:
    """稿件页：列表、单篇各块截图；和上一版比、复制全文、自己改一段存成新版本、让天机改这段、改坏开头被拦下。会真的改这个工作区。"""
    result = {}
    base = url.rstrip('/')
    blocks = ['sec-title', 'sec-body', 'sec-check', 'sec-used', 'sec-notes']
    written = '[...document.querySelectorAll(".draft-card")].find((c) => c.textContent.includes("版 ·"))'
    one = '!document.querySelector("#d-one").hidden && document.querySelector("#b-body").children.length > 0'
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(base + '/drafts')
        result[name + '_list'] = b.js(CHECKS)
        b.shot(out / ('%sdrafts-%s-0-list.png' % (tag, name)), full=True)
        b.click(written)
        b.wait(one)
        time.sleep(0.5)
        result[name + '_one'] = b.js(CHECKS)
        b.shot(out / ('%sdrafts-%s-0-one-full.png' % (tag, name)), full=True)
        sections(b, out, tag + 'drafts-', name, blocks)
    b.viewport('desktop')
    b.open(base + '/drafts')
    b.hover(written)
    b.shot(out / (tag + 'drafts-list-hover.png'))
    b.click(written)
    b.wait(one)
    result['title'] = b.js('document.querySelector("#d-title").textContent')
    result['sub'] = b.js('document.querySelector("#d-sub").textContent')
    result['title_count'] = b.js('document.querySelector(".title-count").textContent')

    b.click('document.querySelector("#toggle-diff")')
    result['old_lines'] = b.js('[...document.querySelectorAll(".para-old")].map((p) => p.textContent)')
    b.shot(out / (tag + 'drafts-compare-with-previous.png'), '#sec-body')
    b.click('document.querySelector("#toggle-diff")')

    b.call('Browser.grantPermissions', permissions=['clipboardReadWrite', 'clipboardSanitizedWrite'])
    b.click('document.querySelector("#copy-all")')
    result['copy_toast'] = b.js(TOAST)
    result['clipboard'] = b.js('navigator.clipboard.readText()')

    b.click(para_button(2, '让天机改这段'))
    b.call('Input.insertText', text='改得更口语一点')
    b.shot(out / (tag + 'drafts-ask-1-typing.png'), '#sec-body')
    b.click(button('#b-body', '放进留言箱'))
    b.wait(WRITTEN, 20)
    result['ask_toast'] = b.js(TOAST)
    result['notes'] = b.js('[...document.querySelectorAll("#b-notes .note-text")].map((n) => n.textContent)')
    b.shot(out / (tag + 'drafts-ask-2-in-inbox.png'), '#sec-notes')

    b.click(para_button(3, '自己改'))
    b.js('(() => { const t = document.querySelector("#b-body textarea"); t.select(); })()')
    b.call('Input.insertText', text='豆子贵了，我不想换成便宜的。')
    b.shot(out / (tag + 'drafts-edit-1-editing.png'), '#sec-body')
    b.click(button('#b-body', '改好了'))
    result['save_button'] = b.js('document.querySelector("#save-version").textContent')
    result['sub_dirty'] = b.js('document.querySelector("#d-sub").textContent')
    b.js('window.scrollTo(0, 0)')
    time.sleep(0.3)
    b.shot(out / (tag + 'drafts-edit-2-unsaved.png'))
    b.click('document.querySelector("#save-version")')
    b.wait(WRITTEN, 30)
    result['save_toast'] = b.js(TOAST)
    result['sub_saved'] = b.js('document.querySelector("#d-sub").textContent')
    result['check_after_save'] = b.js('document.querySelector(".check-label").textContent')
    b.shot(out / (tag + 'drafts-edit-3-saved.png'))
    b.click('document.querySelector("#toggle-diff")')
    b.shot(out / (tag + 'drafts-edit-4-compare.png'), '#sec-body')
    b.click('document.querySelector("#toggle-diff")')

    b.js('(() => { const s = document.querySelector("#pick-version"); s.value = s.options[0].value; s.dispatchEvent(new Event("change")); })()')
    b.wait('document.querySelector("#d-sub").textContent.startsWith("第 1 版")')
    time.sleep(0.5)
    result['old_version_note'] = b.js('document.querySelector("#b-body .wait").textContent')
    result['old_version_can_edit'] = b.js('!!document.querySelector("#b-body .para-actions")')
    b.shot(out / (tag + 'drafts-older-version-read-only.png'))
    b.js('(() => { const s = document.querySelector("#pick-version"); s.value = s.options[s.options.length - 1].value; s.dispatchEvent(new Event("change")); })()')
    b.wait('document.querySelector("#d-sub").textContent.startsWith("第 3 版")')
    time.sleep(0.5)

    b.click(para_button(1, '自己改'))
    b.js('(() => { const t = document.querySelector("#b-body textarea"); t.select(); })()')
    b.call('Input.insertText', text='上个月我做了一个决定。')
    b.click(button('#b-body', '改好了'))
    b.click('document.querySelector("#save-version")')
    b.wait('document.querySelector(".toast-text") && document.querySelector(".toast-text").textContent.includes("已存成第 4 版")', 30)
    result['blocked_toast'] = b.js(TOAST)
    result['blocked_label'] = b.js('document.querySelector(".check-label").textContent')
    result['blocked_reasons'] = b.js('[...document.querySelectorAll("#b-check li")].map((n) => n.textContent)')
    b.shot(out / (tag + 'drafts-blocked-1-reasons.png'))
    b.shot(out / (tag + 'drafts-blocked-2-check.png'), '#sec-check')
    b.viewport('mobile')
    b.open(base + '/drafts')
    b.click(written)
    b.wait(one)
    b.click(para_button(2, '自己改'))
    b.shot(out / (tag + 'drafts-mobile-editing.png'))
    result['mobile_editing'] = b.js(CHECKS)
    b.click(button('#b-body', '不改了'))
    return result


def run_titles(b: Browser, url: str, out: Path, tag: str) -> dict:
    """标题超过 20 个字时的样子。打开的是还没选题的那篇（候选选题里有一条超长的）。"""
    result = {}
    base = url.rstrip('/')
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(base + '/drafts')
        b.click('[...document.querySelectorAll(".draft-card")].find((c) => c.textContent.includes("还没有正文"))')
        b.wait('!document.querySelector("#d-one").hidden && document.querySelector("#b-title").children.length > 0')
        time.sleep(0.5)
        result[name] = b.js('[...document.querySelectorAll(".title-row")].map((r) => [r.querySelector(".title-count").textContent, r.querySelector(".title-note").textContent, r.classList.contains("is-over")])')
        b.shot(out / ('%sdrafts-%s-title-over-limit.png' % (tag, name)), '#sec-title')
        b.shot(out / ('%sdrafts-%s-no-text-yet.png' % (tag, name)), full=True)
    return result


def run_saves(b: Browser, url: str, out: Path, tag: str) -> dict:
    """收藏箱：浏览、按词和标签找、看原文、留言让天机升格、停用。会真的改这个工作区。"""
    result = {}
    base = url.rstrip('/')
    gists = '[...document.querySelectorAll(".save-gist")].map((n) => n.textContent)'
    settled = 'document.querySelector("#found-line") && !document.querySelector("#load-error:not([hidden])")'
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(base + '/saves')
        result[name] = b.js(CHECKS)
        b.shot(out / ('%ssaves-%s-0-full.png' % (tag, name)), full=True)
    b.viewport('desktop')
    b.open(base + '/saves')
    result['sub'] = b.js('document.querySelector("#s-sub").textContent')
    result['all'] = b.js(gists)
    b.hover('document.querySelector(".save")')
    b.shot(out / (tag + 'saves-hover-row.png'))

    b.type('document.querySelector("#find-words")', '结尾')
    b.click(button('#b-saves', '找'))
    b.wait('document.querySelector("#found-line").textContent.includes("找到 1 条")')
    result['by_word'] = b.js(gists)
    b.shot(out / (tag + 'saves-find-1-by-word.png'))
    b.click('document.querySelector("#clear-find")')
    b.wait('document.querySelectorAll(".save").length === 3')
    b.click('[...document.querySelectorAll(".tag-line .tag")].find((t) => t.textContent === "朋友圈日常")')
    b.wait('document.querySelector("#found-line").textContent.includes("找到 1 条")')
    result['by_tag'] = b.js(gists)
    b.shot(out / (tag + 'saves-find-2-by-tag.png'))
    b.click('document.querySelector("#clear-find")')
    b.wait('document.querySelectorAll(".save").length === 3')
    b.js('(() => { const s = document.querySelector("#find-platform"); s.value = "抖音"; s.dispatchEvent(new Event("change")); })()')
    b.wait('document.querySelector("#found-line").textContent.includes("找到 1 条")')
    result['by_platform'] = b.js(gists)
    b.click('document.querySelector("#clear-find")')
    b.wait('document.querySelectorAll(".save").length === 3')
    b.type('document.querySelector("#find-words")', '火锅')
    b.click(button('#b-saves', '找'))
    b.wait('document.querySelector("#found-line").textContent.includes("找到 0 条")')
    result['nothing'] = b.js('document.querySelector("#found-line").textContent')
    b.shot(out / (tag + 'saves-find-3-nothing.png'))
    b.click('document.querySelector("#clear-find")')
    b.wait('document.querySelectorAll(".save").length === 3')
    b.click('document.querySelector("#show-stopped")')
    b.wait('document.querySelectorAll(".save").length === 4')
    result['with_stopped'] = b.js('[...document.querySelectorAll(".save")].map((n) => n.classList.contains("is-off"))')
    b.shot(out / (tag + 'saves-with-stopped.png'), '#sec-saves')
    b.click('document.querySelector("#show-stopped")')
    b.wait('document.querySelectorAll(".save").length === 3')

    used = '[...document.querySelectorAll(".save")].find((n) => n.textContent.includes("可以升格为学习条目"))'
    b.click('[...(%s).querySelectorAll("button")].find((x) => x.textContent.trim() === "看原文")' % used)
    b.wait('document.querySelector(".original-text")')
    time.sleep(0.8)   # 等展开的动画走完再拍
    result['original'] = b.js('document.querySelector(".original-text").textContent')
    result['said'] = b.js('document.querySelector(".original .quote").textContent')
    b.shot(out / (tag + 'saves-original.png'))
    b.click('[...(%s).querySelectorAll("button")].find((x) => x.textContent.trim() === "留言让天机来办")' % used)
    b.shot(out / (tag + 'saves-promote-1-pending-undo.png'))
    b.wait(WRITTEN, 20)
    result['promote_toast'] = b.js(TOAST)
    b.click('[...(%s).querySelectorAll("button")].find((x) => x.textContent.trim() === "停用")' % used)
    b.shot(out / (tag + 'saves-stop-1-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['stop_undo_toast'] = b.js(TOAST)
    result['count_after_undo'] = b.js(COUNT % 'n-saves')
    b.click('[...(%s).querySelectorAll("button")].find((x) => x.textContent.trim() === "停用")' % used)
    b.wait(WRITTEN, 20)
    result['stop_toast'] = b.js(TOAST)
    result['count_after_stop'] = b.js(COUNT % 'n-saves')
    result['left'] = b.js(gists)
    b.shot(out / (tag + 'saves-stop-2-written.png'))
    b.viewport('mobile')
    b.open(base + '/saves')
    b.click('[...document.querySelectorAll(".save button")].find((x) => x.textContent.trim() === "看原文")')
    b.wait('document.querySelector(".original-text")')
    time.sleep(0.8)   # 等展开的动画走完再拍
    result['mobile_original'] = b.js(CHECKS)
    b.shot(out / (tag + 'saves-mobile-original.png'))
    return result


def run_platforms(b: Browser, url: str, out: Path, tag: str) -> dict:
    """平台：五个平台、档案和历史版本、没建档的平台要问的问题、复制那句话、存进留言箱。只往留言箱写。"""
    result = {}
    base = url.rstrip('/')
    ready = 'document.querySelector("#b-platform .ask-box")'
    tile = 'document.querySelector("[data-platform=%s]")'
    for name in VIEWPORTS:
        b.viewport(name)
        b.open(base + '/platforms')
        b.wait(ready)
        result[name] = b.js(CHECKS)
        b.shot(out / ('%splatforms-%s-0-profile.png' % (tag, name)), full=True)
        b.click(tile % '视频号')
        b.wait('document.querySelector(".questions")')
        time.sleep(0.4)
        result[name + '_missing'] = b.js(CHECKS)
        b.shot(out / ('%splatforms-%s-1-no-profile.png' % (tag, name)), full=True)
    b.viewport('desktop')
    b.open(base + '/platforms')
    b.wait(ready)
    result['tiles'] = b.js('[...document.querySelectorAll("#tiles .tile")].map((t) => t.textContent)')
    result['first_shown'] = b.js('document.querySelector("#h-platform").textContent')
    result['current_note'] = b.js('document.querySelector(".confirmed-note").textContent')
    b.hover(tile % '抖音')
    b.shot(out / (tag + 'platforms-tile-hover.png'))
    b.click('[...document.querySelectorAll(".version-line button")].find((x) => x.textContent.startsWith("第 1 版"))')
    result['old_note'] = b.js('document.querySelector("#b-platform .wait").textContent')
    result['old_tone'] = b.js('[...document.querySelectorAll("#b-platform .def")].find((d) => d.textContent.startsWith("语气怎么变")).querySelector("dd").textContent')
    b.shot(out / (tag + 'platforms-older-version.png'))
    b.click(tile % '抖音')
    b.wait('document.querySelector("#h-platform").textContent === "抖音的档案" && ' + ready)
    result['douyin_versions'] = b.js('document.querySelectorAll(".version-line button").length')
    b.shot(out / (tag + 'platforms-douyin.png'), '#sec-platform')
    b.click(tile % 'X')
    b.wait('document.querySelector("#h-platform").textContent === "X的档案" && document.querySelector(".questions")')
    result['x_questions'] = b.js('document.querySelectorAll(".question").length')
    result['x_hints'] = b.js('[...document.querySelectorAll(".question")].map((q) => q.querySelectorAll(".hint-list li").length)')
    b.shot(out / (tag + 'platforms-x-no-method.png'), '#sec-platform')
    b.click(tile % '朋友圈')
    b.wait('document.querySelector("#h-platform").textContent === "朋友圈的档案" && document.querySelector(".questions")')
    result['ask_words'] = b.js('document.querySelector("#ask-words").textContent')
    b.call('Browser.grantPermissions', permissions=['clipboardReadWrite', 'clipboardSanitizedWrite'])
    b.click('document.querySelector("#copy-ask")')
    result['copy_toast'] = b.js(TOAST)
    result['clipboard'] = b.js('navigator.clipboard.readText()')
    b.click('document.querySelector("#ask-inbox")')
    b.shot(out / (tag + 'platforms-ask-1-pending-undo.png'))
    b.click('document.querySelector("#undo")')
    result['ask_undo_toast'] = b.js(TOAST)
    b.click('document.querySelector("#ask-inbox")')
    b.wait(WRITTEN, 20)
    result['ask_toast'] = b.js(TOAST)
    b.shot(out / (tag + 'platforms-ask-2-in-inbox.png'))
    b.open(base + '/')
    result['home_inbox'] = b.js('[...document.querySelectorAll("#b-inbox .note-text")].map((n) => n.textContent)')
    result['home_news_count'] = [b.js(COUNT % 'n-news'), b.js('document.querySelector("#news-count").textContent'),
                                 b.js('document.querySelectorAll(".news").length')]
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--url', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--set', choices=['static', 'disable', 'demo', 'new', 'home', 'drafts', 'titles', 'saves', 'platforms'], default='static')
    p.add_argument('--tag', default='', help='文件名前缀')
    p.add_argument('--browser')
    a = p.parse_args()
    b = Browser(a.browser)
    try:
        report = dict(static=run_static, disable=run_disable, demo=run_demo, new=run_new, home=run_home, drafts=run_drafts,
                      titles=run_titles, saves=run_saves, platforms=run_platforms)[a.set](b, a.url, Path(a.out), a.tag)
        report = dict(set=a.set, result=report, page_errors=b.errors)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        (Path(a.out) / (a.tag + a.set + '-checks.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    finally:
        b.close()
    return 1 if b.errors else 0


if __name__ == '__main__':
    sys.exit(main())

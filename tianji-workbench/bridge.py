"""网页和引擎之间的薄壳：所有读写都是子进程调用 workbench.py，拿 JSON 回来。"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pages
import views

HERE = Path(__file__).resolve().parent
REPO_ENGINE = HERE.parent / 'source/codex/vv-content-workbench/skills/vv-content-workbench/scripts/workbench.py'
INSTALLED_ENGINE = Path.home() / '.claude/skills/vv-content-workbench/scripts/workbench.py'
# 装好的引擎按这个顺序找：Claude Code 和 Codex 里的原版，再是本地知识库版；都没有才用开发仓库里的源码。
# 真实资料默认交给已安装、发过版的引擎，不交给开发中的源码。
INSTALLED_ENGINES = (
    INSTALLED_ENGINE,
    Path.home() / '.agents/skills/vv-content-workbench/scripts/workbench.py',
    Path.home() / '.claude/skills/vv-content-workbench-local/scripts/workbench.py',
    Path.home() / '.agents/skills/vv-content-workbench-local/scripts/workbench.py',
)
ID_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]{0,99}$')

# 引擎 v0.3 起陆续加的命令（旧引擎没有，所以要探测）。每个逻辑参数列出网页认得的写法，第一个是首选；True 表示必须有。
FUTURE = {
    'preference.add': dict(rule=(['--rule'], True), platform=(['--platform'], False),
                           purpose=(['--purpose', '--scope'], False),
                           quote=(['--quote', '--confirmation-text', '--raw-text'], False), via=(['--via'], False),
                           replaces=(['--replaces'], False)),
    'consent.update': dict(id=(['--target'], True), personalization=(['--personalization'], True),
                           public=(['--public'], True), quote=(['--quote'], True), via=(['--via'], False)),
    'consent.show': dict(id=(['--target'], True)),
    'inbox.add': dict(text=(['--text'], True), target=(['--target', '--target-id'], False)),
    'inbox.list': dict(status=(['--status'], False)),
    'saves.list': dict(query=(['--query'], False), tag=(['--tag'], False), platform=(['--platform'], False),
                       everything=(['--all'], False), limit=(['--limit'], False)),
    'saves.show': dict(id=(['--id'], True)),
    'platform.list': {},
    'platform.show': dict(name=(['--platform'], True), history=(['--all-versions'], False)),
    'platform.init': dict(name=(['--platform'], True)),
    'portrait.list': {},
    'portrait.confirm': dict(id=(['--id', '--trait-id', '--object-id'], True)),
    'portrait.reject': dict(id=(['--id', '--trait-id', '--object-id'], True)),
    'portrait.edit': dict(id=(['--id', '--trait-id', '--object-id'], True),
                          statement=(['--statement', '--text'], True)),
    'portrait.delete': dict(id=(['--id', '--trait-id', '--object-id'], True)),
}
# 页面上的一块功能要用到哪几条命令。
FEATURES = {
    'preference_add': ['preference.add'],
    'consent_update': ['consent.update', 'consent.show'],
    'inbox': ['inbox.add', 'inbox.list'],
    'saves': ['saves.list', 'saves.show'],
    'platforms': ['platform.list', 'platform.show', 'platform.init'],
    'portrait': ['portrait.list'],
    'portrait_actions': ['portrait.confirm', 'portrait.reject', 'portrait.edit', 'portrait.delete'],
}
WAITING = {
    'preference_add': '在网页上新增偏好，这部分等引擎更新后出现。现在想加规矩，回到对话里跟天机说。',
    'consent_update': '三个授权现在只能看。直接点开关修改，这部分等引擎更新后出现。',
    'inbox': '留言箱这部分等引擎更新后出现。现在想让天机做什么，直接在对话里说。',
    'saves': '收藏箱这部分等引擎更新后出现。到时候你点头让天机存下的好内容都会列在这里。',
    'platforms': '平台档案这部分等引擎更新后出现。到时候每个平台各有一份档案，天机给哪个平台写就照哪份来。',
    'portrait': '画像这部分等引擎更新后出现。到时候天机对你的每条理解都会列在这里，由你点头或推翻。',
    'portrait_actions': '画像现在只能看。“说得对、不太对、改一下、删掉”这部分等引擎更新后出现。',
}
FEATURE_NAMES = {'preference_add': '网页上新增偏好', 'consent_update': '点开关改授权', 'inbox': '留言箱', 'saves': '收藏箱', 'platforms': '平台档案',
                 'portrait': '画像', 'portrait_actions': '画像的点头和修改'}
MISMATCH = '引擎已经更新了这部分，但它要的填法和网页准备的不一样。要等网页跟着更新后才出现。'


class EngineError(Exception):
    def __init__(self, message: str, code: int = 2, status: int = 400):
        super().__init__(message)
        self.message, self.code, self.status = message, code, status


class Refused(EngineError):
    """网页这一层拒绝的请求（参数不对、功能还没有），没有调用引擎。"""


def engine_version(script: Path) -> str | None:
    try:
        manifest = Path(script).resolve().parents[1] / 'package-manifest.json'
        return json.loads(manifest.read_text(encoding='utf-8-sig')).get('version')
    except (OSError, ValueError):
        return None


def find_engine(explicit: str | None = None) -> Path:
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_file():
            raise Refused('找不到引擎文件：' + str(path))
        return path
    for path in (*INSTALLED_ENGINES, REPO_ENGINE):
        if path.is_file():
            return path.resolve()
    raise Refused('找不到引擎。请先安装天机，或用 --engine 指定 workbench.py 的位置。')


class Engine:
    def __init__(self, script: Path, workspace: Path, timeout: int = 120):
        self.script, self.workspace, self.timeout = Path(script), Path(workspace), timeout
        self.has_batch = None   # 引擎有没有 batch（v0.4.2 起有）；第一次用到时探测

    def batch_ready(self) -> bool:
        if self.has_batch is None:
            self.has_batch = self.probe('batch', '') is not None
        return self.has_batch

    def runs(self, calls: list, force: bool = False) -> list:
        """几条只读命令一起跑。引擎有 batch 就一个进程跑完（资料只加载一次）；没有就一条条跑。
        calls 里每条是参数列表；('tools', ...) 这类不带资料文件夹的命令照原样传。任何一条失败就抛它的错。
        force：只有一条也走 batch（参数放在输入文件里，不受命令行长度限制）。"""
        if not self.batch_ready() or (len(calls) == 1 and not force):
            return [self.run(*c, workspace=c[0] != 'tools') for c in calls]
        with input_file(dict(calls=[list(c) for c in calls])) as name:
            done = self.run('batch', '--input=' + name)
        out = []
        for item in done['results']:
            if not item.get('ok'):
                raise self._failed(str(item.get('error') or ''), int(item.get('exit_code') or 2))
            out.append(item['result'])
        return out

    def _spawn(self, args: list) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(self.script), *args], capture_output=True,
                                  encoding='utf-8', errors='replace', env=env, timeout=self.timeout,
                                  creationflags=flags, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            raise EngineError('引擎没有在规定时间内回应。', 5, 504) from None

    def run(self, *args: str, workspace: bool = True) -> dict:
        done = self._spawn([*args, '--workspace', str(self.workspace)] if workspace else list(args))
        if done.returncode != 0:
            raise self._error(done)
        try:
            return json.loads(done.stdout)
        except json.JSONDecodeError:
            raise EngineError('引擎返回的不是 JSON，网页没法读。', 5, 502) from None

    @staticmethod
    def _error(done: subprocess.CompletedProcess) -> EngineError:
        message, code = '', done.returncode
        for line in reversed((done.stderr or '').strip().splitlines()):
            try:
                data = json.loads(line)
                message, code = str(data.get('error') or ''), int(data.get('exit_code') or code)
                break
            except (ValueError, AttributeError, TypeError):
                continue
        if not message:
            message = ((done.stderr or '').strip().splitlines() or ['引擎报错，没有给出原因。'])[-1]
        return Engine._failed(message, code)

    @staticmethod
    def _failed(message: str, code: int) -> EngineError:
        if code == 3:
            return EngineError('资料刚被别处改过（比如对话里的天机正在写）。请再点一次。', 3, 409)
        if '锁定' in message:
            return EngineError('资料文件夹正被占用，可能对话里的天机正在保存。等几秒再点一次。', code, 423)
        return EngineError(message, code, 400)

    def probe(self, group: str, action: str) -> set | None:
        """命令存在就返回它认得的选项，不存在返回 None。action 为空时探测的是没有子命令的命令（比如 batch）。"""
        done = self._spawn([group, action, '--help'] if action else [group, '--help'])
        if done.returncode != 0:
            return None
        return set(re.findall(r'(?<![\w-])--[a-z][a-z0-9-]*', done.stdout))


def probe_all(engine: Engine) -> dict:
    with ThreadPoolExecutor(max_workers=6) as pool:
        found = list(pool.map(lambda name: engine.probe(*name.split('.')), FUTURE))
    commands = {}
    for name, flags in zip(FUTURE, found):
        if flags is None:
            commands[name] = dict(state='missing', flags=set())
            continue
        usable = all(any(c in flags for c in candidates) for candidates, required in FUTURE[name].values() if required)
        commands[name] = dict(state='ready' if usable else 'mismatch', flags=flags)
    return commands


def demo_seed() -> dict:
    """内置的虚构示例。只在 --demo 时出现，页面上会标“示例数据”。"""
    base = datetime.now(timezone.utc)

    def ago(**kw):
        return (base - timedelta(**kw)).isoformat()

    def trait(dimension, statement, confidence, status, evidence, **kw):
        return dict(id='TRAIT-demo' + uuid.uuid4().hex[:8], dimension=dimension, statement=statement,
                    evidence=evidence, confidence=confidence, status=status, updated_at=ago(**kw))

    traits = [
        trait('决策风格', '做决定前会先想到最坏的情况，但想清楚以后不拖。', 'high', 'confirmed',
              [dict(kind='interview', ref='', note='第 3 问'), dict(kind='interview', ref='', note='第 4 问')], days=6),
        trait('决策风格', '宁可少赚，也不愿意换掉自己认可的原料。', 'medium', 'proposed',
              [dict(kind='interview', ref='', note='第 4 问')], days=2),
        trait('表达习惯', '喜欢用具体的数字和具体的那一天来讲事情，很少讲大道理。', 'high', 'proposed',
              [dict(kind='interview', ref='', note='第 3 问'), dict(kind='writing', ref='', note='上周的朋友圈')], days=2),
        trait('表达习惯', '说话句子短，不喜欢“家人们”这类称呼。', 'high', 'confirmed',
              [dict(kind='chat', ref='', note='11 月 20 日的对话')], days=4),
        trait('价值观关键词', '当面、讲清楚、不糊弄。', 'medium', 'proposed',
              [dict(kind='interview', ref='', note='第 4 问')], days=2),
        trait('情绪触发点', '最怕老客人觉得“你变了”。', 'medium', 'proposed',
              [dict(kind='interview', ref='', note='第 3 问')], days=2),
        trait('对读者的态度', '把读者当成进店的熟客，不讨好，也不端着。', 'low', 'proposed',
              [dict(kind='writing', ref='', note='三篇旧文案')], days=1),
        trait('其他观察', '提到烘豆子的时候话会变多。', 'low', 'rejected',
              [dict(kind='chat', ref='', note='11 月 18 日的对话')], days=5),
    ]
    report = dict(period='11 月 10 日 至 11 月 23 日',
                  summary='这两周你讲得最多的是涨价那件事。天机的理解是：你在意的不是价钱，是老客人会不会觉得被怠慢。'
                          '你擅长把一件小事讲出前因后果，最近更愿意用口语、短句子。',
                  generated_at=ago(hours=20))
    items = [
        dict(id='INBOX-demo' + uuid.uuid4().hex[:8], text='把《涨价》那篇的开头改得更口语一点', target=None,
             created_at=ago(hours=3), status='pending'),
        dict(id='INBOX-demo' + uuid.uuid4().hex[:8], text='把上周那条口播压到 45 秒以内', target=None,
             created_at=ago(hours=26), status='pending'),
    ]
    return dict(traits=traits, report=report, items=items)


@contextmanager
def input_file(payload):
    """引擎有些命令只收 --input 文件。写一个临时文件，用完立刻删掉。"""
    handle, name = tempfile.mkstemp(prefix='tianji-input-', suffix='.json')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False)
        yield name
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


class Workbench:
    """档案页要用到的全部动作。每个动作做完都从引擎重读一遍再回给页面。"""

    def __init__(self, engine: Engine, demo: bool = False):
        self.engine, self.demo = engine, demo
        self.lock = threading.RLock()   # 只给写入用；读取不排队，切页时上一页没跑完的读取不会挡住下一页
        self.last_revision = None       # 最近一次读到的快照编号，写入时先用它
        self.commands = probe_all(engine)
        self.probed_at = self._engine_stamp()
        self.demo_data = demo_seed() if demo else None
        self.view = 'profile'  # 写完以后顺带回给页面的数据：档案页要整页档案，别的页自己重读
        self.tickets = {}  # 等本人点“确认”的修改：凭条 → (过期时间, 那句话, 要做的事)

    # ---- 能力探测 ----
    def _engine_stamp(self):
        try:
            return self.engine.script.stat().st_mtime_ns
        except OSError:
            return None

    def refresh_commands(self) -> None:
        """引擎文件变了（比如刚升级）就重新探测一次。"""
        stamp = self._engine_stamp()
        if stamp != self.probed_at:
            self.commands, self.probed_at = probe_all(self.engine), stamp

    def feature(self, name: str) -> dict:
        states = [self.commands[c]['state'] for c in FEATURES[name]]
        if all(s == 'ready' for s in states):
            return dict(state='ready', note='')
        demo_ok = name in ('inbox', 'portrait') or (name == 'portrait_actions'
                                                    and self.commands['portrait.list']['state'] != 'ready')
        if self.demo and demo_ok:
            return dict(state='demo', note='这一块是示例数据，人物和内容都是虚构的。在这里点的东西不会写进你的资料。')
        if any(s == 'mismatch' for s in states):
            return dict(state='mismatch', note=MISMATCH)
        return dict(state='missing', note=WAITING[name])

    def features(self) -> dict:
        return {name: self.feature(name) for name in FEATURES}

    def engine_info(self) -> dict:
        version = engine_version(self.engine.script)
        info = dict(version=version, path=str(self.engine.script))
        if REPO_ENGINE.is_file() and self.engine.script.resolve() != REPO_ENGINE.resolve():
            repo = engine_version(REPO_ENGINE)
            if repo and repo != version:
                info['note'] = '开发仓库里的引擎是 %s，网页用的是已安装的 %s' % (repo, version)
        return info

    # ---- 调用引擎 ----
    def _flag(self, command: str, key: str) -> str | None:
        flags = self.commands[command]['flags']
        return next((c for c in FUTURE[command][key][0] if c in flags), None)

    def _future_args(self, command: str, **values) -> list:
        if self.commands[command]['state'] != 'ready':
            raise Refused('引擎还没有这条命令，网页没有写入任何东西。', 2, 501)
        args = command.split('.')
        for key, value in values.items():
            flag = self._flag(command, key)
            for item in (value if isinstance(value, list) else [value]):
                if flag and item is True:   # 不带值的开关
                    args.append(flag)
                elif flag and item is not None and item is not False:
                    args.append(flag + '=' + str(item))
        return args

    def _status(self) -> dict:
        status = self.engine.run('status')
        self.last_revision = status['state']['revision']
        return status

    def _write(self, args: list, needs_revision: bool = True) -> dict:
        """带上最近读到的快照编号去写；撞上别处刚写过（编号对不上）就重读一次 status 再试。"""
        last = None
        for attempt in range(2):
            if needs_revision and (attempt or self.last_revision is None):
                self._status()
            extra = ['--expected-revision=' + str(self.last_revision)] if needs_revision else []
            try:
                done = self.engine.run(*args, *extra)
            except EngineError as error:
                if error.code != 3:
                    raise
                last = error
                continue
            receipt = done.get('persistence_receipt') if isinstance(done, dict) else None
            if isinstance(receipt, dict) and type(receipt.get('committed_revision')) is int:
                self.last_revision = receipt['committed_revision']
            return done
        raise last

    def _future_write(self, command: str, **values) -> dict:
        flags = self.commands[command]['flags']
        return self._write(self._future_args(command, **values),
                           needs_revision='--expected-revision' in flags or '--expected' in flags)

    # ---- 读 ----
    def profile(self) -> dict:
        self.refresh_commands()
        features = self.features()
        # 画像命令还没有哪个引擎有（现在只有测试替身提供），不放进 batch：batch 只认引擎自己的只读命令。
        calls = [('status',)]
        if features['inbox']['state'] == 'ready':
            calls.append(tuple(self._future_args('inbox.list', status='pending')))
        got = dict(zip([c[0] for c in calls], self.engine.runs(calls)))
        status = got['status']
        self.last_revision = status['state']['revision']
        page = views.profile_view(status, self._effective_consent(status['state'], features))
        known = {t['id'] for t in status['state']['raw_turns']}
        page.update(demo=self.demo, features=features, engine=self.engine_info(),
                    portrait=self._portrait(features, known), inbox=self._inbox(features, got.get('inbox')))
        return page

    def _effective_consent(self, state: dict, features: dict) -> dict | None:
        """授权改过以后，以引擎 consent show 算出的“现在生效的授权”为准。引擎有 batch 时一次问完；没有就按 150 条分批，免得命令行太长。"""
        if features['consent_update']['state'] != 'ready' or not state.get('consent_events'):
            return None
        targets, scopes = views.consent_targets(state), {}
        if not targets:
            return scopes
        size = len(targets) if self.engine.batch_ready() else 150
        calls = [tuple(self._future_args('consent.show', id=targets[start:start + size])) for start in range(0, len(targets), size)]
        for shown in self.engine.runs(calls, force=True):
            scopes.update({item['id']: item['effective'] for item in shown.get('items') or []})
        return scopes

    def _portrait(self, features: dict, known: set, listed: dict | None = None) -> dict | None:
        state = features['portrait']['state']
        if state == 'ready':
            return views.portrait_view(listed if listed is not None else self.engine.run('portrait', 'list'), known)
        if state == 'demo':
            return views.portrait_view(dict(traits=self.demo_data['traits'], report=self.demo_data['report']), known)
        return None

    def _inbox(self, features: dict, listed: dict | None = None) -> dict | None:
        state = features['inbox']['state']
        if state == 'ready':
            return views.inbox_view(listed if listed is not None else self.engine.run(*self._future_args('inbox.list', status='pending')))
        if state == 'demo':
            return views.inbox_view(dict(items=self.demo_data['items']))
        return None

    def act(self, call, view=None):
        """在锁里做一个动作。view 是页面说的“写完要不要顺带回整页档案”。"""
        with self.lock:
            self.view = 'none' if view == 'none' else 'profile'
            try:
                return call()
            finally:
                self.view = 'profile'

    def _done(self, message: str, verified: bool, **extra) -> dict:
        out = dict(ok=True, verified=verified, message=message, **extra)
        if self.view == 'profile':
            out['profile'] = self.profile()
        return out

    # ---- 读：首页和稿件页 ----
    def _notes(self, status: str) -> list:
        if self.feature('inbox')['state'] != 'ready':
            return []
        listed = self.engine.run(*self._future_args('inbox.list', status=status))
        return listed.get('result', listed).get('items') or []

    def _chrome(self, status: dict) -> dict:
        state = status['state']
        return dict(workspace=dict(name=views.file_name(status['workspace']), synthetic=bool(state.get('synthetic')),
                                   revision=state['revision'], updated_at=state['updated_at']),
                    demo=self.demo, features=self.features(), engine=self.engine_info())

    def home(self) -> dict:
        self.refresh_commands()
        features = self.features()
        inbox = features['inbox']['state'] == 'ready'
        calls = [('status',)] + ([tuple(self._future_args('inbox.list', status='all')),
                                  tuple(self._future_args('inbox.list', status='pending'))] if inbox else [])
        got = self.engine.runs(calls)
        status = got[0]
        self.last_revision = status['state']['revision']
        notes = (got[1].get('result', got[1]).get('items') or []) if inbox else []
        can_confirm = self.commands['preference.add']['state'] == 'ready' and '--replaces' in self.commands['preference.add']['flags']
        page = pages.home_view(status, notes, can_confirm)
        page.update(self._chrome(status), inbox=self._inbox(features, got[2]) if inbox else self._inbox(features))
        return page

    def drafts(self) -> dict:
        self.refresh_commands()
        status = self._status()
        page = pages.drafts_view(status['state'])
        page.update(self._chrome(status))
        return page

    def draft(self, task_id, version_id=None) -> dict:
        check_id(task_id)
        if version_id is not None:
            check_id(version_id)
        self.refresh_commands()
        status = self._status()
        page = pages.draft_view(status['state'], task_id, version_id)
        if page is None:
            raise Refused('这篇稿子已经不在了。', 2, 404)
        page.update(self._chrome(status))
        version, items = page['version'], page['titles']['items']
        inbox = self.feature('inbox')['state'] == 'ready'
        # 检查结果、标题字数、这篇的留言：一个引擎进程里一起读
        with input_file(dict(titles=[i['text'] for i in items])) as name:
            calls = []
            if version:
                calls.append(('artifact', 'validate', '--task-id=' + task_id, '--version-id=' + version['id']))
            if items:
                calls.append(('tools', 'title', '--input=' + name))
            if inbox:
                calls.append(tuple(self._future_args('inbox.list', status='pending')))
            got = list(self.engine.runs(calls)) if calls else []
        if version:
            version['check'] = pages.validation_view(got.pop(0), version.pop('reminders', None))
        if items:
            page['titles']['items'] = self._apply_titles(items, got.pop(0))
        targets = set(page.pop('target_ids'))
        listed = got.pop(0) if inbox else {}
        notes = [n for n in (listed.get('result', listed).get('items') or []) if n.get('target') in targets]
        page['notes'] = views.inbox_view(dict(items=notes)) if inbox else None
        return page

    def _check_titles(self, items: list) -> list:
        """标题字数用引擎的 tools title 数，不自己数。"""
        if not items:
            return items
        with input_file(dict(titles=[i['text'] for i in items])) as name:
            checked = self.engine.run('tools', 'title', '--input=' + name, workspace=False)
        return self._apply_titles(items, checked)

    @staticmethod
    def _apply_titles(items: list, checked: dict) -> list:
        for item, result in zip(items, checked['results']):
            item.update(count=result['counted_characters'], limit=checked['limit'], ok=result['ok'], over_by=result['over_by'])
        return items

    # ---- 读：收藏箱和平台 ----
    def saves(self, query=None, tags=None, platform=None, include_stopped=False) -> dict:
        query = clean_text(query, 100, '要找的词') if isinstance(query, str) and query.strip() else None
        platform = clean_text(platform, 40, '平台') if isinstance(platform, str) and platform.strip() else None
        tags = tags or []
        if not isinstance(tags, list) or len(tags) > 10 or not all(isinstance(t, str) and t.strip() for t in tags):
            raise Refused('标签格式不对。')
        tags = [clean_text(t, 60, '标签') for t in tags]
        self.refresh_commands()
        ready = self.feature('saves')['state'] == 'ready'
        plain = not (query or tags or platform) and include_stopped
        platforms = self.feature('platforms')['state'] == 'ready'
        calls = [('status',)]
        if ready:
            calls.append(tuple(self._future_args('saves.list', everything=True, limit=200)))
            if not plain:
                calls.append(tuple(self._future_args('saves.list', query=query, tag=tags, platform=platform,
                                                     everything=bool(include_stopped), limit=200)))
            if platforms:
                calls.append(tuple(self._future_args('platform.list')))
        got = list(self.engine.runs(calls))
        status = got.pop(0)
        self.last_revision = status['state']['revision']
        page = dict(self._chrome(status), saves=None)
        if ready:
            everything = got.pop(0)
            listed = everything if plain else got.pop(0)
            page['saves'] = pages.saves_view(listed, everything, pages.version_titles(status['state']))
            page['platform_names'] = [p['name'] for p in pages.platforms_view(got.pop(0))['items']] if platforms else []
        return page

    def save_text(self, identifier) -> dict:
        """一条收藏的原文和你当时点头的那句话。"""
        check_id(identifier)
        shown, status = self.engine.runs([tuple(self._future_args('saves.show', id=identifier)), ('status',)])
        return dict(ok=True, save=pages.save_detail(shown, status['state']))

    def _platform_rows(self) -> list:
        if self.feature('platforms')['state'] != 'ready':
            return []
        return pages.platforms_view(self.engine.run(*self._future_args('platform.list')))['items']

    def platforms(self) -> dict:
        self.refresh_commands()
        ready = self.feature('platforms')['state'] == 'ready'
        got = self.engine.runs([('status',)] + ([tuple(self._future_args('platform.list'))] if ready else []))
        status = got[0]
        self.last_revision = status['state']['revision']
        page = dict(self._chrome(status), platforms=None, inbox_ready=self.feature('inbox')['state'] == 'ready')
        if ready:
            page['platforms'] = pages.platforms_view(got[1])
        return page

    def platform(self, name) -> dict:
        """一个平台的档案和历史版本；还没建档的，带上建档要问的问题。"""
        name = clean_text(name, 40, '平台')
        # 建档要问的问题只读不写，和档案一起取，用不上就丢掉
        shown, init = self.engine.runs([tuple(self._future_args('platform.show', name=name, history=True)),
                                        tuple(self._future_args('platform.init', name=name))])
        return dict(ok=True, platform=pages.platform_detail(shown, None if shown.get('status') == 'confirmed' else init))

    # ---- 写：稿件 ----
    def save_version(self, task_id, base_id, paragraphs) -> dict:
        """自己改过几段，存成新版本。新版本从你看着的那一版出发，只换正文，依据和核对记录跟着带过去。"""
        check_id(task_id)
        check_id(base_id)
        if not isinstance(paragraphs, list) or not paragraphs or not all(isinstance(p, dict) for p in paragraphs):
            raise Refused('没有收到要保存的段落。')
        with self.lock:
            state = self.engine.run('status')['state']
            task = next((t for t in state['tasks'] if t['id'] == task_id), None)
            if task is None or not task['versions']:
                raise Refused('这篇稿子已经不在了，页面已重新读取。', 2, 404)
            base = task['versions'][-1]
            if base['id'] != base_id:
                raise Refused('这篇已经有更新的版本了（可能是对话里的天机刚存的）。请刷新，在最新一版上改。', 2, 409)
            if [p.get('id') for p in paragraphs] != [s['id'] for s in base['segments']]:
                raise Refused('段落和这一版对不上，请刷新后再改。', 2, 409)
            segments = [dict(id=p['id'], text=clean_text(p.get('text'), 5000, '段落')) for p in paragraphs]
            if [s['text'] for s in segments] == [s['text'] for s in base['segments']]:
                raise Refused('没有改动，不用存新版本。')
            text = '\n'.join(s['text'] for s in segments)
            kept = [c for c in base['claims'] if c['text_span'] in text]
            claims = [dict(c, id='CLAIM-' + uuid.uuid4().hex[:16], version_id='pending') for c in kept]
            extensions = {k: v for k, v in (base.get('extensions') or {}).items() if k != 'measured_seconds'}
            payload = dict(text=text, segments=segments, claims=claims, evidence_refs=base['evidence_refs'],
                           preference_ids=base['preference_ids'], task_override=base['task_override'], shots=base['shots'],
                           extensions=extensions, save_refs=base.get('save_refs', []))
            with input_file(payload) as name:
                result = self._write(['workflow', 'add-version', '--task-id=' + task_id, '--input=' + name])['result']
            after = self.engine.run('status')['state']
            saved = next((v for t in after['tasks'] if t['id'] == task_id for v in t['versions'] if v['id'] == result['version_id']), None)
            verified = bool(saved) and saved['text'] == text
            number = len(next(t for t in after['tasks'] if t['id'] == task_id)['versions'])
            check = pages.validation_view(result['validation'])
            message = '已存成第 %d 版。' % number + ('检查时被拦下了，原因写在“检查结果”里。' if not check['passed'] else '硬性检查通过。')
            dropped = len(base['claims']) - len(kept)
            if dropped:
                message += '有 %d 条逐句核对记录对应的原句被你改掉了，没有带到新版本。' % dropped
            return self._done(message if verified else '已提交给引擎，但没能读回这一版，请刷新后再看。', verified,
                              version_id=result['version_id'], version_number=number, check=check)

    def select_option(self, task_id, stage, option_id) -> dict:
        """在天机给的候选里选一个选题或开头。只能第一次选；想换，要回到对话里说。"""
        check_id(task_id)
        check_id(option_id)
        if stage not in ('topic', 'hook'):
            raise Refused('只能选选题或开头。')
        with self.lock:
            state = self.engine.run('status')['state']
            task = next((t for t in state['tasks'] if t['id'] == task_id), None)
            key = stage + '_id'
            if task is None or not any(o['id'] == option_id for o in task['topics' if stage == 'topic' else 'hooks']):
                raise Refused('这个候选已经不在了，页面已重新读取。', 2, 404)
            if task['selected_refs'][key] and task['selected_refs'][key] != option_id:
                raise Refused('这一项已经选过了。想换，回到对话里跟天机说。', 2, 409)
            if task['selected_refs'][key] != option_id:
                self._write(['workflow', 'select', '--task-id=' + task_id, '--stage=' + stage, '--option-id=' + option_id])
            after = self.engine.run('status')['state']
            verified = next(t for t in after['tasks'] if t['id'] == task_id)['selected_refs'][key] == option_id
            if not verified:
                raise EngineError('引擎说写好了，但重新读出来还没选上。请刷新后再看。', 5, 500)
            return self._done('选好了。回到对话里说“接着写”，天机就从这里往下做。', True)

    def prepare_pending_preference(self, identifier) -> dict:
        """天机猜的一条偏好，本人点头：先给出要确认的那句话。"""
        check_id(identifier)
        with self.lock:
            self._future_args('preference.add')
            if '--replaces' not in self.commands['preference.add']['flags']:
                raise Refused('引擎还不支持在网页上确认这种偏好，网页没有写入任何东西。', 2, 501)
            state = self.engine.run('status')['state']
            pref = next((p for p in state['preferences'] if p['id'] == identifier), None)
            if pref is None or views.effective_status(state, 'preferences', pref) != 'pending':
                raise Refused('这一条已经不在等你确认了，页面已重新读取。', 2, 404)
            sentence = '我确认：以后都这样——%s（用在：%s）' % (pref['rule'], views.scope_label(pref['platform'], pref['purpose']))
            return self._ticket(sentence, lambda said: self._confirm_pending_preference(pref, said))

    def _confirm_pending_preference(self, pref: dict, said: str) -> dict:
        self._future_write('preference.add', rule=pref['rule'], platform=pref['platform'], purpose=pref['purpose'],
                           replaces=pref['id'], quote=said, via='workbench')
        state = self.engine.run('status')['state']
        new = next((p for p in state['preferences'] if p.get('replaces') == pref['id']), None)
        verified = bool(new) and views.effective_status(state, 'preferences', new) == 'active'
        return self._done('记成长期偏好了，天机以后都照这条来。' if verified else '已提交给引擎，但没能读回核对，请到“你的档案”里看。', verified)

    # ---- 写：引擎现在就有的 ----
    def disable(self, collection: str, identifier: str) -> dict:
        check_id(identifier)
        with self.lock:
            state = self.engine.run('status')['state']
            row = next((r for r in state.get(collection, []) if r['id'] == identifier), None)
            if row is None:
                raise Refused('这一条已经不在档案里了，页面已重新读取。', 2, 404)
            if views.effective_status(state, collection, row) != 'disabled':
                self._write(['privacy', 'disable', '--collection=' + collection, '--object-id=' + identifier])
            after = self.engine.run('status')['state']
            row = next(r for r in after[collection] if r['id'] == identifier)
            verified = views.effective_status(after, collection, row) == 'disabled'
            if not verified:
                raise EngineError('引擎说写好了，但重新读出来这条还没停用。请刷新后再看。', 5, 500)
            return self._done('已停用，天机以后不再用这一条。', True)

    # ---- 写：等引擎加命令的 ----
    # ---- 写：要引用本人原话的（改授权、记偏好）----
    # 引擎要求这两种修改带上本人确认的原话。网页上是点按钮，所以分两步：
    # 先把一句完整的话交给页面显示；本人点了“确认”，才把显示过的这句话原样作为原话交给引擎。
    # 引擎认得 --via 时，同时标明这句确认来自工作台网页的确认按钮（不认得就不带）。
    def _ticket(self, sentence: str, action) -> dict:
        now = time.monotonic()
        for key in [k for k, v in self.tickets.items() if v[0] < now]:
            del self.tickets[key]
        while len(self.tickets) >= 50:
            del self.tickets[next(iter(self.tickets))]
        ticket = secrets.token_urlsafe(16)
        self.tickets[ticket] = (now + 600, sentence, action)
        return dict(ok=True, ticket=ticket, sentence=sentence)

    def confirm(self, ticket) -> dict:
        with self.lock:
            entry = self.tickets.pop(ticket, None) if isinstance(ticket, str) else None
            if entry is None or entry[0] < time.monotonic():
                raise Refused('这次确认已经过期，什么都没改。请重新点一次。', 2, 409)
            return entry[2](entry[1])

    def prepare_preference(self, rule: str, platform: str, purpose: str) -> dict:
        rule = clean_text(rule, 300, '规矩')
        platform = clean_text(platform or '*', 40, '平台')
        purpose = clean_text(purpose or '*', 60, '用途')
        with self.lock:
            self._future_args('preference.add')  # 引擎没有这条命令就在这里停下
            sentence = '我确认把这条记成长期偏好：%s（用在：%s）' % (rule, views.scope_label(platform, purpose))
            return self._ticket(sentence, lambda said: self._add_preference(rule, platform, purpose, said))

    def _add_preference(self, rule: str, platform: str, purpose: str, said: str) -> dict:
        before = {p['id'] for p in self.engine.run('status')['state']['preferences']}
        self._future_write('preference.add', rule=rule, platform=platform, purpose=purpose, quote=said, via='workbench')
        after = self.engine.run('status')['state']['preferences']
        verified = any(p['id'] not in before and p['rule'] == rule for p in after)
        return self._done('偏好已记下。' if verified else '已提交给引擎，但网页没能读回核对，请看列表里有没有。', verified)

    def prepare_consent(self, identifier: str, personalization=None, public=None) -> dict:
        check_id(identifier)
        changes = dict(personalization=personalization, public=public)
        if any(v is not None and type(v) is not bool for v in changes.values()) or all(v is None for v in changes.values()):
            raise Refused('要说清楚改哪一项授权，改成“可以”还是“不可以”。')
        with self.lock:
            self._future_args('consent.update')
            state = self.engine.run('status')['state']
            if any(f['id'] == identifier for f in state['facts']):
                what = '这条事实'
            elif any(t['id'] == identifier for t in state['raw_turns']):
                if identifier not in views.consent_targets(state):
                    raise Refused('提问和确认回复不是你陈述的原话，不能改授权。')
                what = '这段话'
            else:
                raise Refused('这一条已经不在档案里了，页面已重新读取。', 2, 404)
            parts = [('可以' if on else '不要') + label for label, on in
                     (('用来更懂我', personalization), ('写进公开内容', public)) if on is not None]
            sentence = '我确认：' + what + '，'.join(parts) + '。'
            return self._ticket(sentence, lambda said: self._update_consent(identifier, changes, said))

    def _update_consent(self, identifier: str, changes: dict, said: str) -> dict:
        values = {k: 'yes' if v else 'no' for k, v in changes.items() if v is not None}
        self._future_write('consent.update', id=identifier, quote=said, via='workbench', **values)
        shown = self.engine.run(*self._future_args('consent.show', id=identifier))
        item = next((i for i in shown.get('items') or [] if i.get('id') == identifier), None)
        keys = dict(personalization='use_for_personalization', public='use_in_public_content')
        verified = bool(item) and all(item['effective'].get(keys[k]) is v for k, v in changes.items() if v is not None)
        return self._done('授权已改好。' if verified else '已提交给引擎，但读回来的授权和你确认的不一样，请看这条现在显示的授权。', verified)

    def inbox_add(self, text: str, target: str | None = None) -> dict:
        text = clean_text(text, 2000, '留言')
        if target is not None:
            check_id(target)
        with self.lock:
            if self.feature('inbox')['state'] == 'demo':
                item = dict(id='INBOX-demo' + uuid.uuid4().hex[:8], text=text, target=target,
                            created_at=datetime.now(timezone.utc).isoformat(), status='pending')
                self.demo_data['items'].append(item)
                return self._done('示例留言已加上（没有写进你的资料）。', False, demo=True, id=item['id'])
            result = self._future_write('inbox.add', text=text, target=target)
            result = result.get('result', result)
            listed = self.engine.run(*self._future_args('inbox.list', status='pending'))
            listed = listed.get('result', listed)
            verified = any(i.get('id') == result.get('id') and i.get('target') == target for i in listed.get('items') or [])
            return self._done('留言已存进留言箱。' if verified else '已提交给引擎，但留言箱里没读到这条，请刷新后再看。',
                              verified, id=result.get('id'))

    def portrait_action(self, action: str, identifier: str, statement: str | None = None) -> dict:
        if action not in ('confirm', 'reject', 'edit', 'delete'):
            raise Refused('不认识的画像操作。')
        check_id(identifier)
        if action == 'edit':
            statement = clean_text(statement, 500, '这条特征')
        said = dict(confirm='已记下：这条说得对。', reject='已记下：这条不太对，天机不会再照它来。',
                    edit='已改成你写的说法。', delete='已删掉这条。')[action]
        with self.lock:
            if self.feature('portrait_actions')['state'] == 'demo':
                self._demo_trait(action, identifier, statement)
                return self._done(said + '（示例数据，没有写进你的资料）', False, demo=True)
            values = dict(id=identifier, statement=statement) if action == 'edit' else dict(id=identifier)
            self._future_write('portrait.' + action, **values)
            listed = self.engine.run('portrait', 'list')
            listed = listed.get('result', listed)
            trait = next((t for t in listed.get('traits') or [] if t.get('id') == identifier), None)
            verified = dict(confirm=lambda: bool(trait) and trait.get('status') == 'confirmed',
                            reject=lambda: bool(trait) and trait.get('status') == 'rejected',
                            edit=lambda: bool(trait) and trait.get('statement') == statement,
                            delete=lambda: trait is None)[action]()
            return self._done(said if verified else '已提交给引擎，但读回来的结果和预期不一样，请看这条现在的样子。', verified)

    def _demo_trait(self, action: str, identifier: str, statement: str | None) -> None:
        traits = self.demo_data['traits']
        trait = next((t for t in traits if t['id'] == identifier), None)
        if trait is None:
            raise Refused('这条特征已经不在了，页面已重新读取。', 2, 404)
        if action == 'delete':
            traits.remove(trait)
            return
        if action == 'edit':
            trait.update(statement=statement, status='confirmed')
        else:
            trait['status'] = 'confirmed' if action == 'confirm' else 'rejected'
        trait['updated_at'] = datetime.now(timezone.utc).isoformat()


def check_id(value) -> None:
    if not isinstance(value, str) or not ID_PATTERN.match(value):
        raise Refused('编号格式不对。')


def clean_text(value, limit: int, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Refused(name + '不能是空的。')
    value = value.strip()
    if len(value) > limit:
        raise Refused('%s太长了，最多 %d 个字。' % (name, limit))
    if '\x00' in value:
        raise Refused(name + '里有不能保存的字符。')
    return value

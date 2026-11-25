"""测试替身：只给天机工作台的测试用，它不是引擎。

包在真引擎外面，真引擎有的命令一律原样转过去。它只做三件事，由环境变量 TIANJI_FAKE_SHAPE 决定：
- expected（默认）：真引擎还没有的新命令（留言箱 inbox、画像 portrait，以及旧版引擎里的 consent、preference add），
  按网页预期的参数形状补上，数据放在工作区里的 .tianji-fake-future.json。真引擎一旦有了某条命令，就直接用真的。
- old：假装是一个什么新命令都没有的旧引擎，用来测“命令不存在时不显示、不假装成功”。
- other：留言箱的参数故意和网页预期的不一样，用来测“命令在但形状对不上”。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
REAL = Path(os.environ.get('TIANJI_REAL_ENGINE') or Path(__file__).resolve().parents[2] /
            'source/codex/vv-content-workbench/skills/vv-content-workbench/scripts/workbench.py')
SHAPE = os.environ.get('TIANJI_FAKE_SHAPE', 'expected')
FUTURE = ('preference', 'consent', 'inbox', 'portrait')
NEWER = FUTURE + ('saves', 'platform')   # old 模式下一并装作没有
STATEMENTS = ('user_answer', 'user_volunteered')


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def real(args: list) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL), *args], capture_output=True, encoding='utf-8')


def real_has(argv: list) -> bool:
    return len(argv) >= 2 and real([argv[0], argv[1], '--help']).returncode == 0


def real_json(*args: str) -> dict:
    done = real(list(args))
    if done.returncode != 0:
        sys.stderr.write(done.stderr)
        raise SystemExit(done.returncode)
    return json.loads(done.stdout)


def fail(message: str, code: int = 2):
    print(json.dumps(dict(ok=False, error=message, exit_code=code), ensure_ascii=False), file=sys.stderr)
    raise SystemExit(code)


class Side:
    def __init__(self, workspace: str):
        self.path = Path(workspace) / '.tianji-fake-future.json'
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding='utf-8'))
        else:
            self.data = dict(consent={}, preferences=[], inbox=[],
                             report=dict(period='测试周期', summary='测试用的阶段小结。', generated_at=now()), traits=[
                dict(id='TRAIT-fake0001', dimension='表达习惯', statement='喜欢用具体数字讲事情。',
                     evidence=[dict(kind='interview', ref='', note='第 3 问')], confidence='high', status='proposed', updated_at=now()),
                dict(id='TRAIT-fake0002', dimension='决策风格', statement='想清楚以后不拖。',
                     evidence=[dict(kind='chat', ref='', note='一次对话')], confidence='medium', status='proposed', updated_at=now()),
                dict(id='TRAIT-fake0003', dimension='没见过的维度', statement='归到其他观察里。',
                     evidence=[], confidence='low', status='proposed', updated_at=now())])

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding='utf-8')


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='command', required=True)
    groups = {name: sub.add_parser(name).add_subparsers(dest='action', required=True) for name in FUTURE}

    def cmd(group, name, mutating=True):
        c = groups[group].add_parser(name)
        c.add_argument('--workspace', required=True)
        if mutating:
            c.add_argument('--expected-revision', dest='expected', type=int, required=True)
        return c

    c = cmd('preference', 'add')
    c.add_argument('--rule'); c.add_argument('--quote'); c.add_argument('--platform', action='append'); c.add_argument('--purpose', action='append')
    c = cmd('consent', 'update')
    c.add_argument('--target', action='append', default=[]); c.add_argument('--quote')
    c.add_argument('--personalization', choices=['yes', 'no']); c.add_argument('--public', choices=['yes', 'no'])
    c = cmd('consent', 'show', False); c.add_argument('--target', action='append', default=[])
    c = cmd('inbox', 'add')
    c.add_argument('--message' if SHAPE == 'other' else '--text', dest='text', required=True)
    c.add_argument('--target')
    c = cmd('inbox', 'list', False); c.add_argument('--status', default='pending')
    c = cmd('inbox', 'done'); c.add_argument('--id', required=True)
    cmd('portrait', 'list', False)
    for name in ('confirm', 'reject', 'edit', 'delete'):
        c = cmd('portrait', name); c.add_argument('--id', required=True)
        if name == 'edit':
            c.add_argument('--statement', required=True)
    return p


def recorded(state: dict, identifier: str) -> dict:
    fact = next((f for f in state['facts'] if f['id'] == identifier), None)
    turn = next((t for t in state['raw_turns'] if t['id'] == identifier), None)
    if fact is None and turn is None:
        fail('找不到原话或事实 ' + identifier)
    if turn is not None and turn['kind'] not in STATEMENTS:
        fail(identifier + ' 是提问或确认回复，不是本人陈述的原话', 4)
    scope = fact['permissions'] if fact else turn['consent_scope']
    return {k: scope[k] for k in ('store_allowed', 'use_for_personalization', 'use_in_public_content')}


def future(argv: list) -> int:
    a = parser().parse_args(argv)
    state = real_json('status', '--workspace', a.workspace)['state']
    if getattr(a, 'expected', None) is not None and a.expected != state['revision']:
        fail('资料已更新', 3)
    side = Side(a.workspace)
    key = a.command + '.' + a.action
    if key == 'preference.add':
        if not (a.rule or '').strip() or not (a.quote or '').strip():
            fail('需要偏好规则和本人确认的原话', 6)
        row = dict(id='P-fake' + uuid.uuid4().hex[:12], platform=(a.platform or ['*'])[0], purpose=(a.purpose or ['*'])[0], rule=a.rule,
                   kind='explicit', status='active', source_refs=[], confirmation_ref=None, reference_id=None, replaces=None,
                   created_at=now(), extensions={},
                   permissions=dict(store_allowed=True, use_for_personalization=True, use_in_public_content=True, consent_event_id=None))
        side.data['preferences'].append(row)
        out = dict(result=dict(preference_id=row['id']))
    elif key == 'consent.update':
        if not a.target or not (a.quote or '').strip() or (a.personalization is None and a.public is None):
            fail('需要对象、本人确认的原话，和至少一项授权', 6)
        for identifier in a.target:
            scope = dict(recorded(state, identifier), **side.data['consent'].get(identifier, {}))
            if a.personalization:
                scope['use_for_personalization'] = a.personalization == 'yes'
            if a.public:
                scope['use_in_public_content'] = a.public == 'yes'
            side.data['consent'][identifier] = scope
        out = dict(result=dict(targets=a.target))
    elif key == 'consent.show':
        out = dict(items=[dict(id=i, recorded=recorded(state, i), effective=dict(recorded(state, i), **side.data['consent'].get(i, {})))
                          for i in (a.target or list(side.data['consent']))])
    elif key == 'inbox.add':
        item = dict(id='INBOX-' + uuid.uuid4().hex[:16], text=a.text, target=a.target, created_at=now(), status='pending')
        side.data['inbox'].append(item)
        out = dict(id=item['id'], status='pending')
    elif key == 'inbox.list':
        out = dict(items=[i for i in side.data['inbox'] if a.status in ('all', i['status'])])
    elif key == 'inbox.done':
        item = next((i for i in side.data['inbox'] if i['id'] == a.id), None) or fail('留言不存在')
        item['status'] = 'done'
        out = dict(id=a.id, status='done')
    elif key == 'portrait.list':
        out = dict(traits=side.data['traits'], report=side.data['report'])
    else:
        trait = next((t for t in side.data['traits'] if t['id'] == a.id), None) or fail('特征不存在')
        if a.action == 'delete':
            side.data['traits'].remove(trait)
        elif a.action == 'edit':
            trait.update(statement=a.statement, status='confirmed', updated_at=now())
        else:
            trait.update(status='confirmed' if a.action == 'confirm' else 'rejected', updated_at=now())
        out = dict(result=dict(id=a.id))
    side.save()
    print(json.dumps(out, ensure_ascii=False))
    return 0


def main() -> int:
    argv = sys.argv[1:]
    is_future = bool(argv) and argv[0] in FUTURE
    if SHAPE == 'old' and argv and argv[0] in NEWER:
        print("workbench.py: error: argument command: invalid choice: '%s'" % argv[0], file=sys.stderr)
        return 2
    if is_future and ((SHAPE == 'other' and argv[0] == 'inbox') or not real_has(argv)):
        return future(argv)
    done = real(argv)
    out = done.stdout
    if done.returncode == 0 and argv[:1] == ['status']:
        # 替身补的偏好和授权变更，要让 status 也读得到，网页才能照常读回核对。
        data = json.loads(out)
        side = Side(argv[argv.index('--workspace') + 1])
        if side.data['preferences'] or side.data['consent']:
            data['state']['preferences'] += side.data['preferences']
            if side.data['consent']:
                data['state'].setdefault('consent_events', []).append(dict(id='CONSENT-fake', targets=list(side.data['consent'])))
            out = json.dumps(data, ensure_ascii=False)
    sys.stdout.write(out)
    sys.stderr.write(done.stderr)
    return done.returncode


if __name__ == '__main__':
    sys.exit(main())

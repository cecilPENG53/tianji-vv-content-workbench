"""测试替身：只给创作页的测试用，它不是引擎。

包在真引擎外面，真引擎有的命令原样转过去。它按创作页向引擎要的形状，补上还没有的
flow list / flow show / candidates show / candidates select / candidates keep（以及可选的 modules list），
数据放在工作区里的 .tianji-fake-create.json，起始内容就是 create_demo 的虚构示例。
指向流程或候选组的留言也由它代收（真引擎现在只认任务和版本的编号）。

环境变量：
- TIANJI_FAKE_CREATE=other：candidates select 的参数故意和网页预期的不一样，测“命令在但形状对不上”。
- TIANJI_FAKE_MODULES=1：由替身给一份自己的 modules list，测“引擎给了目录就用引擎的”。
- TIANJI_FAKE_CREATE=none：假装是还没有 modules、flow、candidates 的旧引擎，测“命令不存在时不显示、不假装成功”。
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
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import create_demo  # noqa: E402

REAL = Path(os.environ.get('TIANJI_REAL_ENGINE') or Path(__file__).resolve().parents[2] /
            'source/codex/vv-content-workbench/skills/vv-content-workbench/scripts/workbench.py')
SHAPE = os.environ.get('TIANJI_FAKE_CREATE', 'expected')
GROUPS = ('flow', 'candidates') + (('modules',) if os.environ.get('TIANJI_FAKE_MODULES') else ())
HIDDEN = ('modules', 'flow', 'candidates')
MODULES = [
    dict(id='ip', name='IP人设视频全流程', group='route', use='替身目录里的主线', shape='七站', gives='材料', gets='终稿', stops='三处',
         reads='定位', prompt='一步步带我做一条 IP 人设视频', prompt_once='一口气给我终稿',
         stations=[dict(n=n, name='第%d站' % n, gives='成果', you='看', stop='pick' if n in (5, 7) else 'none') for n in range(1, 8)]),
    dict(id='opening', name='开头处理', group='shared', use='替身目录里的开头', shape='48 个', gives='稿', gets='开头', stops='给完就停',
         reads='受众', prompt='用开头处理'),
    dict(id='broken', name='', group='nowhere'),
]


def real(args: list) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(REAL), *args], capture_output=True, encoding='utf-8')


def fail(message: str, code: int = 2):
    print(json.dumps(dict(ok=False, error=message, exit_code=code), ensure_ascii=False), file=sys.stderr)
    raise SystemExit(code)


class Side:
    def __init__(self, workspace: str):
        self.path = Path(workspace) / '.tianji-fake-create.json'
        self.data = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else create_demo.seed()

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding='utf-8')


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='command', required=True)
    groups = {name: sub.add_parser(name).add_subparsers(dest='action', required=True) for name in GROUPS}

    def cmd(group, name, mutating=False):
        c = groups[group].add_parser(name)
        c.add_argument('--workspace', required=True)
        if mutating:
            c.add_argument('--expected-revision', dest='expected', type=int, required=True)
        return c

    if 'modules' in groups:
        cmd('modules', 'list')
    cmd('flow', 'list')
    cmd('flow', 'show').add_argument('--id', required=True)
    cmd('candidates', 'show').add_argument('--id', required=True)
    c = cmd('candidates', 'select', True)
    c.add_argument('--group', required=True)
    c.add_argument('--choice' if SHAPE == 'other' else '--item', dest='item')
    c.add_argument('--delegate', action='store_true')
    c.add_argument('--via', choices=['chat', 'workbench'])
    c = cmd('candidates', 'keep', True)
    c.add_argument('--group', required=True)
    c.add_argument('--item', required=True)
    c.add_argument('--remove', action='store_true')
    return p


def create(argv: list) -> int:
    a = parser().parse_args(argv)
    side = Side(a.workspace)
    data = side.data
    if getattr(a, 'expected', None) is not None:
        revision = json.loads(real(['status', '--workspace', a.workspace]).stdout)['state']['revision']
        if a.expected != revision:
            fail('资料已更新', 3)
    key = a.command + '.' + a.action
    if key == 'modules.list':
        out = dict(modules=MODULES)
    elif key == 'flow.list':
        out = dict(flows=[{k: v for k, v in f.items() if k != 'stations'} | dict(total=len(f['stations'])) for f in data['flows'].values()])
    elif key == 'flow.show':
        if a.id not in data['flows']:
            fail('找不到流程 ' + a.id)
        out = dict(result=dict(flow=data['flows'][a.id]))   # 故意包一层 result，网页两种都要认
    else:
        group = data['groups'].get(a.id if key == 'candidates.show' else a.group)
        if group is None:
            fail('找不到候选组')
        ids = {i['id'] for s in group['sections'] for i in s['items']}
        if key == 'candidates.select':
            if a.via != 'workbench':
                fail('网页上的选择要带 --via workbench', 6)
            if group['selected'] or group['delegated']:
                fail('这一组已经选过了')
            if not a.delegate and a.item not in ids | {e['id'] for e in group['extras']}:
                fail('找不到候选 ' + str(a.item))
            group.update(selected=None if a.delegate else a.item, delegated=bool(a.delegate), status='selected')
            flow = data['flows'][group['flow_id']]
            for s in flow['stations']:
                if s['n'] == group['station'] and s['state'] == 'current':
                    s['waiting'] = False
                    flow.update(waiting=False, updated_at=datetime.now(timezone.utc).isoformat())
            side.save()
        elif key == 'candidates.keep':
            if a.item not in ids:
                fail('找不到候选 ' + a.item)
            for s in group['sections']:
                for i in s['items']:
                    if i['id'] == a.item:
                        i['kept'] = not a.remove
            side.save()
        out = dict(group=group)
    print(json.dumps(dict(out, ok=True), ensure_ascii=False))
    return 0


def value(argv: list, flag: str):
    for i, arg in enumerate(argv):
        if arg == flag and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith(flag + '='):
            return arg.split('=', 1)[1]
    return None


def main() -> int:
    argv = sys.argv[1:]
    if SHAPE == 'none' and argv and argv[0] in HIDDEN:
        print("workbench.py: error: argument command: invalid choice: '%s'" % argv[0], file=sys.stderr)
        return 2
    if argv and argv[0] in GROUPS:
        return create(argv)
    target = value(argv, '--target')
    if argv[:2] == ['inbox', 'add'] and target and target.startswith(('FLOW-', 'CAND-')):
        side = Side(value(argv, '--workspace'))
        item = dict(id='INBOX-fake' + uuid.uuid4().hex[:8], text=value(argv, '--text'), target=target,
                    created_at=datetime.now(timezone.utc).isoformat(), status='pending')
        side.data['notes'].append(item)
        side.save()
        print(json.dumps(dict(ok=True, result=dict(id=item['id'])), ensure_ascii=False))
        return 0
    done = real(argv)
    out = done.stdout
    if done.returncode == 0 and argv[:2] == ['inbox', 'list'] and '--help' not in argv:
        data = json.loads(out)
        holder = data.get('result', data)
        holder['items'] = (holder.get('items') or []) + Side(value(argv, '--workspace')).data['notes']
        out = json.dumps(data, ensure_ascii=False)
    sys.stdout.write(out)
    sys.stderr.write(done.stderr)
    return done.returncode


if __name__ == '__main__':
    sys.exit(main())

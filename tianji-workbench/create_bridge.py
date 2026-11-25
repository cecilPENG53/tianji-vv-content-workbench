"""创作页和引擎之间的那一层。挂在 bridge.Workbench 上，用它的引擎、锁和留言箱，不改它。

引擎还没有的命令（方法目录、流程进度、候选的保存与选定）在这里探测；没有就不显示对应按钮，
带 --demo 时用 create_demo 的虚构示例走同一条整理路径。
"""
from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import bridge
import create_demo
import create_views as views
from bridge import EngineError, Refused, check_id, clean_text

# 每个逻辑参数列出网页认得的写法，第一个是首选；True 表示必须有。
FUTURE = {
    'modules.list': {},
    'flow.list': {},
    'flow.show': dict(id=(['--id', '--flow-id', '--flow'], True)),
    'candidates.show': dict(id=(['--id', '--group', '--group-id'], True)),
    'candidates.select': dict(group=(['--group', '--group-id', '--id'], True), item=(['--item', '--item-id', '--option-id'], True),
                              delegate=(['--delegate'], True), quote=(['--quote'], False), via=(['--via'], False)),
    'candidates.keep': dict(group=(['--group', '--group-id', '--id'], True), item=(['--item', '--item-id', '--option-id'], True),
                            remove=(['--remove'], True)),
}
FEATURES = {
    'modules': ['modules.list'],
    'flows': ['flow.list', 'flow.show'],
    'candidates': ['candidates.show'],
    'select': ['candidates.select'],
    'keep': ['candidates.keep'],
}
WAITING = {
    'modules': '',
    'flows': '流程走到哪一站、每一站交了什么，这部分等引擎更新后出现。现在想知道进度，回到对话里问天机。',
    'candidates': '这一站有一组候选，引擎还不能把候选交给网页显示，这部分等引擎更新后出现。现在想看候选、想选哪个，回到对话里说。',
    'select': '候选现在只能看。在网页上点着选，这部分等引擎更新后出现；现在想选哪个，回到对话里说。',
    'keep': '留下来比的那几个，现在只记在这个页面里，刷新就没了。',
}
DEMO_NOTE = '这一块是示例数据，人物和内容都是虚构的。在这里点的东西不会写进你的资料。'
SELECTED = '选好了。回到对话里说“接着做”，天机就从这里往下做。'


def pick_words(group: dict, items: list, delegate: bool) -> str:
    """按钮点下去时记成本人说的那句话；页面上标记和反馈条显示的也是这句。"""
    if delegate:
        return '这一组交给天机挑'
    said = views.selected_label(dict(group, selected=items[0], selected_items=list(items), delegated=False, declined=False))
    return ('就要这 %d 项：' % len(items) if len(items) > 1 else '就它了：') + said


def chosen_ids(group: dict) -> set:
    return set(group['selected_items'] or ([group['selected']] if group['selected'] else []))


class Creation:
    def __init__(self, wb: bridge.Workbench):
        self.wb = wb
        self.commands = self._probe()
        self.probed_at = wb._engine_stamp()
        self.demo_data = None

    # ---- 能力探测 ----
    def _probe(self) -> dict:
        engine = self.wb.engine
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

    def refresh(self) -> None:
        stamp = self.wb._engine_stamp()
        if stamp != self.probed_at:
            self.commands, self.probed_at = self._probe(), stamp

    def _ready(self, name: str) -> bool:
        return all(self.commands[c]['state'] == 'ready' for c in FEATURES[name])

    def showing_demo(self) -> bool:
        """带了 --demo、而引擎的流程和候选还没到齐时，整块用示例（48 个开头这种要候选才看得到）。到齐了就显示真数据。"""
        return self.wb.demo and not (self._ready('flows') and self._ready('candidates'))

    def feature(self, name: str) -> dict:
        if name != 'modules' and self.showing_demo():
            return dict(state='demo', note=DEMO_NOTE)
        states = [self.commands[c]['state'] for c in FEATURES[name]]
        if all(s == 'ready' for s in states):
            return dict(state='ready', note='')
        if any(s == 'mismatch' for s in states):
            return dict(state='mismatch', note=bridge.MISMATCH)
        return dict(state='missing', note=WAITING[name])

    def features(self) -> dict:
        return {name: self.feature(name) for name in FEATURES}

    def _demo(self) -> dict:
        if self.demo_data is None:
            self.demo_data = create_demo.seed()
        return self.demo_data

    def _args(self, command: str, **values) -> list:
        if self.commands[command]['state'] != 'ready':
            raise Refused('引擎还没有这条命令，网页没有写入任何东西。', 2, 501)
        flags = self.commands[command]['flags']
        args = command.split('.')
        for key, value in values.items():
            flag = next((c for c in FUTURE[command][key][0] if c in flags), None)
            if not flag or value is None or value is False:
                continue
            if isinstance(value, list):   # 可以写几次的参数，比如多选时的 --item
                args.extend(flag + '=' + str(v) for v in value)
                continue
            args.append(flag if value is True else flag + '=' + str(value))
        return args

    def _write(self, command: str, **values) -> dict:
        flags = self.commands[command]['flags']
        return self.wb._write(self._args(command, **values), needs_revision='--expected-revision' in flags or '--expected' in flags)

    # ---- 读 ----
    def _modules(self) -> tuple:
        raw = None
        if self._ready('modules'):
            try:
                raw = views.unwrap(self.wb.engine.run('modules', 'list'), 'modules')
            except EngineError:
                raw = None  # 目录读不出来不挡页面，退回内置的
        return views.catalog(raw)

    def _flow_raw(self, flow_id: str) -> dict:
        if self.showing_demo():
            flow = self._demo()['flows'].get(flow_id)
            if flow is None:
                raise Refused('这条流程已经不在了。', 2, 404)
            return dict(flow=flow)
        try:
            return self.wb.engine.run(*self._args('flow.show', id=flow_id))
        except Refused:
            raise
        except EngineError as error:
            raise Refused('这条流程读不出来。引擎的原话：' + error.message, 2, 404) from None

    def _group_raw(self, group_id: str) -> dict:
        if self.showing_demo():
            group = self._demo()['groups'].get(group_id)
            if group is None:
                raise Refused('这组候选已经不在了。', 2, 404)
            return dict(group=group)
        return self.wb.engine.run(*self._args('candidates.show', id=group_id))

    def _group(self, group_id: str) -> dict:
        group = views.group_view(self._group_raw(group_id))
        if group is None:
            raise Refused('这组候选读不出来。', 2, 404)
        return group

    def _chrome(self) -> dict:
        chrome = self.wb._chrome(self.wb.engine.run('status'))
        chrome['create'] = self.features()
        return chrome

    def home(self) -> dict:
        with self.wb.lock:
            self.wb.refresh_commands()
            self.refresh()
            modules, source = self._modules()
            flows = None
            if self.showing_demo():
                flows = views.flows_view(dict(flows=list(self._demo()['flows'].values())), modules)
            elif self._ready('flows'):
                flows = views.flows_view(self.wb.engine.run('flow', 'list'), modules)
            page = views.home_view(modules, source, flows)
            page.update(self._chrome())
            page['inbox'] = self.wb._inbox(page['features'])
            return page

    def flow(self, flow_id, station=None) -> dict:
        check_id(flow_id)
        with self.wb.lock:
            self.wb.refresh_commands()
            self.refresh()
            if not (self.showing_demo() or self._ready('flows')):
                raise Refused(WAITING['flows'], 2, 501)
            modules, _ = self._modules()
            page = views.flow_view(self._flow_raw(flow_id), modules)
            if page is None:
                raise Refused('这条流程读不出来。', 2, 404)
            numbers = [s['n'] for s in page['stations']]
            asked = int(station) if isinstance(station, str) and station.isdigit() else None
            page['view'] = asked if asked in numbers else (page['current'] if page['current'] in numbers else (numbers[0] if numbers else 0))
            targets = {flow_id} | ({page['task_id']} if page['task_id'] else set())
            candidates = self.showing_demo() or self._ready('candidates')
            for s in page['stations']:
                for block in s['blocks']:
                    if block['type'] != 'group':
                        continue
                    targets.add(block['group_id'])
                    if not candidates:
                        block['wait'] = WAITING['candidates']
                    elif s['n'] == page['view']:
                        try:
                            block['group'] = self._group(block['group_id'])
                        except EngineError as error:
                            block['error'] = error.message
            page.update(self._chrome())
            page['notes'] = self._notes(targets, page['features'], flow_id)
            return page

    def _notes(self, targets: set, features: dict, flow_id: str) -> dict | None:
        """这条流程名下、还等天机处理的留言：指向它、它的候选组或它关联的稿件的。"""
        if self.showing_demo():
            return bridge.views.inbox_view(dict(items=[n for n in self._demo()['notes'] if n['target'] in targets]))
        if features['inbox']['state'] != 'ready':
            return None
        return bridge.views.inbox_view(dict(items=[n for n in self.wb._notes('pending') if n.get('target') in targets]))

    def read(self, path: str, asked: dict) -> dict:
        def first(key):
            return (asked.get(key) or [None])[0]
        if path == '/api/create':
            return self.home()
        if path == '/api/create/flow':
            return self.flow(first('id'), first('station'))
        raise Refused('没有这个页面。', 2, 404)

    # ---- 写 ----
    def select(self, group_id, item_id=None, delegate=False, items=None) -> dict:
        """记下本人在一组候选里选了哪个（可以多选的组是哪几个），或者交给天机挑。只能第一次选；想换，要回到对话里说。"""
        check_id(group_id)
        delegate = delegate is True
        if delegate:
            items = []
        else:
            items = list(items) if isinstance(items, list) and items else [item_id]
            if len(items) > 30:
                raise Refused('一次选的太多了。')
            for i in items:
                check_id(i)
            if len(set(items)) != len(items):
                raise Refused('同一个候选不能选两次。')
        self.refresh()
        demo = self.showing_demo()
        if not demo and not self._ready('select'):
            raise Refused(WAITING['select'], 2, 501)
        group = self._group(group_id)
        options = {i['id'] for s in group['sections'] for i in s['items']}
        known = options | {e['id'] for e in group['extras']}
        if group['replaced_by']:
            raise Refused('这一组已经被新的一组候选替代了，页面已重新读取，请在新的那组里选。', 2, 409)
        if delegate and not group['allow_delegate']:
            raise Refused('这一组不能交给天机挑，要你自己选一个。')
        if any(i not in known for i in items):
            raise Refused('这个候选已经不在了，页面已重新读取。', 2, 404)
        if len(items) > 1:
            if not group['multiple']:
                raise Refused('这一组只能选一个。')
            if any(i not in options for i in items):
                raise Refused('“不换”这类额外选项只能单独选，不能和候选一起勾。')
            if group['max_select'] and len(items) > group['max_select']:
                raise Refused('这一组最多选 %d 个。' % group['max_select'])
        same = group['delegated'] if delegate else chosen_ids(group) == set(items)
        if (group['selected'] or group['delegated'] or group['declined']) and not same:
            raise Refused('这一组已经选过了。想换，回到对话里跟天机说。', 2, 409)
        words = pick_words(group, items, delegate)
        if demo:
            raw = self._demo()['groups'][group_id]
            raw.update(selected=items[0] if items else None, delegated=delegate, status='selected')
            if raw.get('multiple'):
                raw['selected_items'] = list(items)
            flow = self._demo()['flows'].get(raw.get('flow_id'))
            for s in (flow or {}).get('stations', []):
                if s['n'] == raw.get('station') and s['state'] == 'current':
                    s['waiting'] = False
                    flow.update(waiting=False, updated_at=datetime.now(timezone.utc).isoformat())
            after = self._group(group_id)
            return dict(ok=True, verified=False, demo=True, message=SELECTED + '（示例数据，没有写进你的资料）', label=views.selected_label(after), said=words)
        if not same:
            self._write('candidates.select', group=group_id, item=items or None, delegate=delegate, quote=words, via='workbench')
        after = self._group(group_id)
        verified = after['delegated'] if delegate else chosen_ids(after) == set(items)
        if not verified:
            raise EngineError('引擎说写好了，但重新读出来还没选上。请刷新后再看。', 5, 500)
        return dict(ok=True, verified=True, message='记下了你点的：“%s”。回到对话里说“接着做”，天机就从这里往下做。' % words if not same else SELECTED,
                    label=views.selected_label(after), said=words)

    def keep(self, group_id, item_id, keep=True) -> dict:
        """“留下来比一比”的标记。"""
        check_id(group_id)
        check_id(item_id)
        keep = keep is not False
        self.refresh()
        demo = self.showing_demo()
        if not demo and not self._ready('keep'):
            raise Refused(WAITING['keep'], 2, 501)
        group = self._group(group_id)
        if not any(i['id'] == item_id for s in group['sections'] for i in s['items']):
            raise Refused('这个候选已经不在了，页面已重新读取。', 2, 404)
        if group['selected'] or group['delegated'] or group['declined'] or group['replaced_by']:
            raise Refused('这一组已经选定或被替代了，不用再留下来比。', 2, 409)
        if demo:
            for s in self._demo()['groups'][group_id]['sections']:
                for i in s['items']:
                    if i['id'] == item_id:
                        i['kept'] = keep
            return dict(ok=True, verified=False, demo=True, message='留下了。' if keep else '拿掉了。')
        self._write('candidates.keep', group=group_id, item=item_id, remove=not keep)
        after = self._group(group_id)
        verified = any(i['id'] == item_id and i['kept'] is keep for s in after['sections'] for i in s['items'])
        return dict(ok=True, verified=verified, message=('留下了。' if keep else '拿掉了。') if verified else '已提交给引擎，但读回来的标记和你点的不一样，请刷新后再看。')

    def ask(self, text, target) -> dict:
        """针对一条流程或一组候选给天机留言（比如“这一法再出三个”）。"""
        text = clean_text(text, 2000, '留言')
        check_id(target)
        self.refresh()
        if self.showing_demo():
            data = self._demo()
            if target not in data['flows'] and target not in data['groups']:
                raise Refused('这条流程已经不在了，页面已重新读取。', 2, 404)
            data['notes'].append(dict(id='INBOX-demo' + uuid.uuid4().hex[:8], text=text, target=target,
                                      created_at=datetime.now(timezone.utc).isoformat(), status='pending'))
            return dict(ok=True, verified=False, demo=True, message='示例留言已加上（没有写进你的资料）。')
        return self.wb.inbox_add(text, target)


def actions(creation: Creation) -> dict:
    """POST 路径 → 动作，并进 serve.routes。"""
    return {
        '/api/create/select': lambda d: creation.select(d.get('group'), d.get('item'), d.get('delegate'), d.get('items')),
        '/api/create/keep': lambda d: creation.keep(d.get('group'), d.get('item'), d.get('keep')),
        '/api/create/ask': lambda d: creation.ask(d.get('text'), d.get('target')),
    }

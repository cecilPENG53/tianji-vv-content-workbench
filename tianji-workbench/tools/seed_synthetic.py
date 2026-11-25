"""用引擎命令灌一个合成工作区（虚构人物“林夏”），给天机工作台开发、测试、截图用。

只调用引擎的 workbench.py 命令，不直接写 records。人物和内容全部虚构。
用法：
    python -B -X utf8 tianji-workbench/tools/seed_synthetic.py --workspace <空目录>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO_ENGINE = HERE.parents[1] / 'source/codex/vv-content-workbench/skills/vv-content-workbench/scripts/workbench.py'


def uid(prefix: str) -> str:
    return prefix + '-' + uuid.uuid4().hex[:16]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def perm(personalization: bool = True, public: bool = True, consent: str | None = None) -> dict:
    return dict(store_allowed=True, use_for_personalization=personalization,
                use_in_public_content=public, consent_event_id=consent)


class Seeder:
    def __init__(self, engine: Path, workspace: Path):
        self.engine = Path(engine)
        self.workspace = Path(workspace)
        self.tmp = Path(tempfile.mkdtemp(prefix='tianji-seed-'))

    def run(self, *args: str) -> dict:
        env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(self.engine), *args],
                              capture_output=True, encoding='utf-8', env=env)
        if done.returncode != 0:
            raise SystemExit('引擎命令失败：' + ' '.join(args[:3]) + '\n' + done.stderr.strip())
        return json.loads(done.stdout)

    def has(self, group: str, action: str) -> bool:
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(self.engine), group, action, '--help'],
                              capture_output=True).returncode == 0

    def rev(self) -> int:
        return self.run('status', '--workspace', str(self.workspace))['state']['revision']

    def state(self) -> dict:
        return self.run('status', '--workspace', str(self.workspace))['state']

    def write(self, *args: str, payload=None) -> dict:
        extra = []
        if payload is not None:
            path = self.tmp / (uuid.uuid4().hex + '.json')
            path.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
            extra = ['--input', str(path)]
        return self.run(*args, '--workspace', str(self.workspace),
                        '--expected-revision', str(self.rev()), *extra)

    def turn(self, text: str, session: str | None = None, kind: str = 'user_volunteered',
             questions: list[str] | None = None, personalization: bool = True, public: bool = True,
             confirmation: dict | None = None, channel: str = 'text', extensions: dict | None = None) -> str:
        tid = uid('TURN')
        row = dict(id=tid, session_id=session, kind=kind, sequence=0, created_at=now(), raw_text=text,
                   input_channel=channel, question_ids=questions or [], consent_scope=perm(personalization, public),
                   sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(), is_review=False,
                   transcript_reviewed=channel != 'transcript', confirmation=confirmation,
                   extensions=extensions or {})
        self.write('interview', 'append-turn', payload=row)
        return tid

    def fact(self, text: str, section: str, kind: str, source: str, public: bool = True,
             status: str = 'confirmed') -> str:
        fid = uid('F')
        row = dict(id=fid, kind=kind, section=section, text=text, status=status, source_refs=[source],
                   valid_from=None, valid_to=None, permissions=perm(True, public, source),
                   previous_id=None, extensions={})
        self.write('profile', 'append', '--collection', 'facts', payload=row)
        return fid

    def preference(self, rule: str, said: str, platform: str = '*', purpose: str = '*',
                   confirmed: bool = True) -> str:
        pid = uid('P')
        source = self.turn(said)
        confirm = None
        if confirmed:
            confirm = self.turn('对，以后都这样。', kind='review_confirmation',
                                confirmation=dict(action='preference', target_id=pid))
        row = dict(id=pid, platform=platform, purpose=purpose, rule=rule,
                   kind='explicit' if confirmed else 'inferred', status='active' if confirmed else 'pending',
                   source_refs=[source], confirmation_ref=confirm, reference_id=None, replaces=None,
                   created_at=now(), permissions=perm(True, True, source), extensions={})
        self.write('profile', 'append', '--collection', 'preferences', payload=row)
        return pid


def seed(engine: Path, workspace: Path, long_title: bool = False) -> dict:
    s = Seeder(engine, workspace)
    s.run('init', '--workspace', str(workspace), '--synthetic')

    session = s.write('interview', 'start', '--type', 'initial')['result']['id']
    rounds = [
        ('Q01', '先说说你现在在做什么？', '我在老城区开了一家社区咖啡店，叫“转角”，今年是第三年。', True),
        ('Q02', '来店里的主要是什么人？', '一半是附近住了很多年的老街坊，一半是在旁边写字楼上班的年轻人。', True),
        ('Q03', '开店这几年，哪件事你印象最深？', '上个月我第一次涨价，拿铁从 22 块涨到 25 块。涨价前一晚我没睡好，怕老客人觉得我变了。', False),
        ('Q04', '你后来是怎么跟客人说的？', '我没有贴通知，站在吧台后面一个一个当面说：豆子贵了，我不想换便宜的。', True),
        ('Q05', '你希望通过做内容达到什么？', '想让更多附近的人知道这家店，也想把开小店的取舍讲明白。', True),
        ('Q06', '有什么是你不想公开讲的？', '房租和具体的营业额不想讲。', False),
    ]
    answers = {}
    for qid, question, answer, public in rounds:
        s.turn(question, session, 'assistant_question', [qid])
        answers[qid] = s.turn(answer, session, 'user_answer', [qid], public=public)
    extra = s.turn('对了，我每周三下午会闭店半天，去烘豆子。', session)
    note = s.turn('2022 年 9 月开店，之前在连锁咖啡品牌做了四年店长。', channel='file',
                  extensions=dict(source_file='00_待导入资料/林夏-开店笔记.md'))

    facts = dict(
        shop=s.fact('在老城区经营社区咖啡店“转角”，今年是第三年', '当前情况与目标', 'experience', answers['Q01']),
        goal=s.fact('希望让更多附近的人知道这家店，并把开小店的取舍讲明白', '当前情况与目标', 'goal', answers['Q05']),
        manager=s.fact('开店前在连锁咖啡品牌做过四年店长', '经历与能力', 'experience', note),
        roast=s.fact('每周三下午闭店半天，自己烘豆子', '经历与能力', 'capability', extra),
        audience=s.fact('顾客一半是住了很多年的老街坊，一半是附近写字楼的年轻上班族', '目标用户', 'audience', answers['Q02']),
        price=s.fact('上个月第一次涨价，拿铁从 22 元涨到 25 元，涨价前一晚没睡好', '故事与案例', 'experience',
                     answers['Q03'], public=False, status='self_reported'),
        told=s.fact('涨价没有贴通知，而是在吧台当面一位一位解释：豆子贵了，不想换便宜的', '故事与案例', 'experience', answers['Q04']),
        private=s.fact('不公开房租和具体营业额', '发布条件', 'constraint', answers['Q06'], public=False),
    )

    prefs = dict(
        address=s.preference('不用“家人们”“宝子们”这类称呼', '以后别用家人们、宝子们这种称呼。'),
        spoken=s.preference('口播稿不用书面的过渡词，句子要短', '口播稿别用书面的过渡词，句子短一点。', 'douyin', '口播稿'),
        number=s.preference('小红书标题里放一个具体数字', '这个带数字的标题我挺喜欢。', 'xiaohongshu', '*', confirmed=False),
        tags=s.preference('朋友圈不带话题标签', '朋友圈别带话题标签。', 'moments', '*'),
    )
    s.write('privacy', 'disable', '--collection', 'preferences', '--object-id', prefs['tags'])

    evidence = s.write('knowledge', 'read', '--source-id', answers['Q04'], '--locator', '原话全文',
                       '--used-for', '定位依据')['result']['evidence_id']
    pos = uid('POS')
    s.write('profile', 'append', '--collection', 'positionings', payload=dict(
        id=pos, created_at=now(), profile_revision=s.state()['profile_revision'],
        fields=dict(industry='社区咖啡店', audience='住在附近的老街坊和上班族', need='想找一家能安心坐下来的小店',
                    service='手冲和意式咖啡，自家烘的豆子', goal='让附近三公里的人知道这家店并愿意来',
                    role='把小店取舍讲明白的店主', difference='价格和选择都当面讲清楚',
                    boundaries='不讲房租和营业额，不贬低同行', feasibility='店里单机位口播，加图文',
                    credibility=[facts['told']], content_pillars=['开店的取舍', '老客人的故事', '咖啡豆和烘焙']),
        evidence_refs=[evidence], assumptions=['线上内容能不能带来到店的客人，还没验证'],
        previous_id=None, extensions={}))
    confirm = s.turn('对，就按这个定位来。', kind='review_confirmation',
                     confirmation=dict(action='positioning', target_id=pos))
    s.write('positioning', 'confirm', '--id', pos, '--confirmation-event', confirm)

    # 平台档案和收藏箱（引擎 v0.3 后半才有；旧引擎上跳过）。放在开始写稿之前，稿子一开始就继承当前档案。
    saves, platforms = {}, {}
    if s.has('platform', 'save') and s.has('saves', 'add'):
        def profile(platform, said, tone, cadence):
            fields = dict(audience_slice='住在附近、刷到本地小店内容会停下来的人', tone_shift=tone,
                          format=dict(content_form='单机位口播' if platform == '抖音' else '图文笔记', length='一分钟以内' if platform == '抖音' else '三百字上下',
                                      title_style='不超过 20 个字，说清是哪件事', cover='店里实拍，一张图只放一个重点',
                                      script_structure='开头一个画面，中间讲经过，结尾停在一句话上'),
                          cta_habits='结尾只说一句“路过可以进来坐坐”，不催关注', forbidden=['不讲房租和营业额', '不贬低同行'], cadence=cadence)
            return s.write('platform', 'save', '--platform', platform, '--quote', said, payload=fields)['result']['profile_id']

        platforms['抖音'] = [profile('抖音', '抖音就按这个来。', '比平时更口语，句子更短', '一周两条')]
        platforms['小红书'] = [profile('小红书', '小红书先这样。', '比平时更细一点，可以多写两句感受', '一周一条'),
                              profile('小红书', '小红书改成更短的，就这版。', '和口播一样短，不写大段感受', '一周两条')]

        def keep(key, text, gist, tags, said, **more):
            args = ['saves', 'add', '--text', text, '--gist', gist, '--quote', said]
            for tag in tags:
                args += ['--tag', tag]
            for name, value in more.items():
                args += ['--' + name.replace('_', '-'), value]
            saves[key] = s.write(*args)['result']['save_id']

        keep('number', '很多人开头喜欢铺垫背景。其实第一句直接给一个具体数字，比如“上个月我关了两家店”，读的人才会停下来。数字后面再讲那一天发生了什么。',
             '用一个具体数字开头，再讲数字背后的那一天', ['题材:开头钩子', '手法:具体数字', '平台:小红书', '情绪:好奇'], '好，存',
             origin='小红书帖子（虚构示例）', author='示例账号·店主阿青')
        keep('ending', '结尾不要总结道理。停在一个画面上，比如客人推门出去的那一下，比讲三句感悟更让人记住。',
             '结尾停在一个画面上，不总结道理', ['题材:结尾', '手法:画面收尾', '平台:抖音', '情绪:余味'], '存一下',
             access_mode='host_reported', viewed_scope='截图一张，只有正文后半段', origin='抖音视频文案（虚构示例）')
        keep('moments', '朋友圈发店里的事，写一件小事就够了：今天谁来了，说了什么。不用每条都带产品。',
             '朋友圈一条只写一件小事，不用每条带产品', ['题材:朋友圈日常', '手法:一事一条', '平台:朋友圈'], '这个留着')
        keep('clickbait', '震惊体标题能带来点击，但点进来的人发现对不上，会直接划走，下次也不信你了。',
             '震惊体标题带来的点击留不住人', ['题材:标题', '手法:反面例子', '情绪:警惕'], '存')
        s.write('privacy', 'disable', '--collection', 'saves', '--object-id', saves['clickbait'])

    task = s.write('workflow', 'start', payload=dict(task_type='writing', mode=None, platform='douyin',
                                                      purpose='trust'))['result']['id']

    def option(prefix, text, mechanism):
        return dict(id=uid(prefix), text=text, mechanism=mechanism, evidence_refs=[], personal_refs=[],
                    scores=dict(personal=4, knowledge=3, ai_suggestion=3),
                    reasons=dict(personal='来自本人讲的涨价经历', knowledge='故事型内容适合建立信任', ai_suggestion='角度具体'),
                    assumptions=['效果待验证'], tradeoff='讲得细，时长会偏长', extensions={})

    topic = option('TOPIC', '第一次涨价，我是怎么跟老客人说的', '亲身故事')
    s.write('workflow', 'options', '--task-id', task, '--stage', 'topics', payload=[topic])
    s.write('workflow', 'select', '--task-id', task, '--stage', 'topic', '--option-id', topic['id'])
    hook = option('HOOK', '有位老客人看着新价目表，愣了三秒。', '画面开头')
    s.write('workflow', 'options', '--task-id', task, '--stage', 'hooks', payload=[hook])
    s.write('workflow', 'select', '--task-id', task, '--stage', 'hook', '--option-id', hook['id'])
    s.write('workflow', 'brief', '--task-id', task, payload=dict(
        audience='住在附近的老街坊和上班族', mission='trust', mission_original=None,
        selected_topic_id=topic['id'], selected_hook_id=hook['id'], stance='涨价可以，但要当面讲清楚',
        takeaway='客人在意的是有没有被当回事', arguments=[dict(text='当面解释比贴通知更让人接受', kind='interpretation', evidence_refs=[])],
        personal_material_refs=[facts['told']], evidence_refs=[], tone='平实，像跟熟客聊天', forbidden_patterns=['家人们'],
        cta='', platform='douyin', format='单机位口播，约 60 秒', target_duration_seconds=60,
        production_constraints=dict(mode='single_camera'), assumptions=['具体数字以本人原话为准']))

    # 两版稿子：第 2 版改了两段。逐句声明挂在“当面说”那一句上，依据是采访第 4 问的原话。
    method = s.write('knowledge', 'read', '--source-id', 'M04-02', '--locator', '全文', '--used-for', '口播结构参考')['result']['evidence_id']

    def draft(paragraphs, used_saves=()):
        segments = [dict(id='SEG-linxia-%d' % (i + 1), text=text) for i, text in enumerate(paragraphs)]
        claim = dict(id=uid('CLAIM'), version_id='pending', text_span='站在吧台后面，一位一位当面说', claim_type='personal_fact',
                     evidence_refs=[evidence], support_status='supported', review_note='和采访第 4 问的原话一致')
        return s.write('workflow', 'add-version', '--task-id', task, payload=dict(
            text='\n'.join(paragraphs), segments=segments, claims=[claim], evidence_refs=[evidence, method],
            preference_ids=[prefs['spoken']], **(dict(save_refs=list(used_saves)) if used_saves else {})))['result']['version_id']

    first = draft([hook['text'], '涨价那天我在门口贴了一张通知，然后站在吧台后面，一位一位当面说。',
                   '豆子贵了，我不想换便宜的。', '后来我明白了一个道理。'])
    second = draft([hook['text'], '涨价那天我没有贴通知，站在吧台后面，一位一位当面说。',
                    '豆子贵了，我不想换便宜的。', '客人在意的不是那几块钱，是你有没有把他当回事。'],
                   [saves['ending']] if saves else ())

    # 另一个任务：天机给了三个选题，还没选。首页“等你点头”用。
    waiting = s.write('workflow', 'start', payload=dict(task_type='topics', mode=None, platform='xiaohongshu',
                                                         purpose='trust'))['result']['id']
    choices = [option('TOPIC', '开店第三年，我删掉了菜单上一半的东西', '取舍故事'),
               option('TOPIC', '今天有位客人问我，为什么不做外卖', '客人提问'),
               option('TOPIC', '每周三下午闭店，我在后面烘豆子', '日常记录')]
    if long_title:   # 一个超过 20 个字的候选，用来看“标题超字数”的样子
        choices.append(option('TOPIC', '开店三年第一次涨价，我是这样一句一句跟每位老客人解释清楚的', '亲身故事'))
    s.write('workflow', 'options', '--task-id', waiting, '--stage', 'topics', payload=choices)

    final = s.state()
    return dict(workspace=str(workspace), revision=final['revision'], facts=facts, preferences=prefs,
                positioning=pos, task=task, session=session, turns=len(final['raw_turns']), versions=[first, second],
                topic=topic['id'], hook=hook['id'], evidence=evidence, method_evidence=method, waiting_task=waiting,
                waiting_topics=[c['id'] for c in choices], answers=answers, saves=saves, platforms=platforms)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--workspace', required=True, help='一个还不存在或为空的目录')
    p.add_argument('--engine', default=str(REPO_ENGINE))
    p.add_argument('--long-title', action='store_true', help='多加一个超过 20 个字的候选选题')
    a = p.parse_args()
    target = Path(a.workspace)
    if target.exists() and any(target.iterdir()):
        print('目录不是空的，不灌数据：' + str(target), file=sys.stderr)
        return 2
    print(json.dumps(seed(Path(a.engine), target, a.long_title), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

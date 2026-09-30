"""Reproducible synthetic product walkthrough; not a native-client quality claim."""
import argparse
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ['VV_SOURCE']=str(ROOT);sys.path.insert(0,str(ROOT/'tests'));sys.dont_write_bytecode=True
from test_acceptance import Fixture,SKILL,permission
from common import *
import interview_service as iv
import profile_service as pf
import workflow_service as wf
import quality_service as qa
import retrieval_service as rt
import privacy
import duration

def run(output):
    output=Path(output).resolve();require(not output.exists(),'演示输出目录已存在，请指定新目录')
    output.mkdir(parents=True);f=Fixture(output/'S01_留学服务_合成');steps=[]
    def record(stage,result):steps.append(dict(stage=stage,actual=result))
    session=iv.start(f.path,f.rev)['result']
    f.turn('你希望通过内容帮助哪类人解决什么问题？',session_id=session['id'],kind='assistant_question',question_ids=['Q-first'])
    raw=f.turn('我在留学服务机构做硕士申请服务，面对本科在读学生，希望通过内容获得相关咨询。表达要温暖务实，我没有提供国家、录取率或客户人数。',session_id=session['id'],kind='user_answer',question_ids=['Q-first'])
    facts=[]
    for text,kind,section in [('提供硕士申请服务','product','产品或服务'),('目标受众为本科在读学生','audience','目标用户'),('希望通过内容获得相关咨询','goal','当前情况与目标')]:
        p=permission();p['consent_event_id']=raw['id']
        fact=dict(id=uid('F'),kind=kind,section=section,text=text,status='self_reported',source_refs=[raw['id']],valid_from=None,valid_to=None,permissions=p,previous_id=None,extensions={})
        pf.append(f.path,f.rev,'facts',fact);facts.append(fact)
    personal=f.evidence(raw['id'])
    method=next(m for m in rt.methods() if m['document_id']=='M03');me=rt.read(f.path,f.rev,method['id'],method['heading'],'区分内容选题机制与用户材料')['result']
    positions=[]
    for audience,role,pillars,difference in [('本科生','硕士申请决策陪伴者',['申请决策','材料逻辑','流程误区'],'重点帮助学生理清判断过程'),('准备整理材料的本科生','申请材料梳理者',['材料盘点','表达逻辑','准备节奏'],'更具体可执行，但方向范围较窄'),('尚未决定申请方向的本科生','申请前信息整理者',['目标梳理','信息核对','问题清单'],'适合早期受众，咨询转化需要更长观察')]:
        p=dict(id=uid('POS'),created_at=now(),profile_revision=f.state['profile_revision'],fields=dict(industry='留学服务',audience=audience,need='理清硕士申请准备',service='硕士申请服务',goal='获得相关咨询',role=role,difference=difference,boundaries='不承诺录取；不编国家、资质或成功人数',feasibility='单机位口播',credibility=[x['id'] for x in facts],content_pillars=pillars),evidence_refs=[personal['evidence_id'],me['evidence_id']],assumptions=['目标国家与具体院校尚未提供'],previous_id=None,extensions={})
        pf.append(f.path,f.rev,'positionings',p);positions.append(p)
    report=dict(id=uid('PR'),created_at=now(),text='# 合成人物与内容资产报告\n\n自述事实：提供硕士申请服务，面向本科生。目标：获得相关咨询。\n\n可用素材：真实表达样本；尚无可用成功案例、服务人数或录取数据。\n\n表达：希望温暖务实。候选方向：申请决策、材料梳理、申请前信息整理。\n\n未知：具体国家、院校、价格、资质、录取率。未自报MBTI，不生成类型。\n\n报告为部分整理，定位待本人选择。',source_refs=[raw['id']],positioning_ids=[p['id'] for p in positions],extensions={})
    pf.append(f.path,f.rev,'profile_reports',report)
    iv.transition(f.path,f.rev,session['id'],'partial_completed',report_id=report['id'])
    confirmation=f.confirm('positioning',positions[0]['id'])
    record('采访与三种定位',pf.confirm_positioning(f.path,f.rev,positions[0]['id'],confirmation['id']))
    task=f.task()
    themes=[('先申请还是先准备材料？','决策指南'),('一张表梳理自己的申请目标','工具方法'),('材料越多，申请表达就越清楚吗？','误区'),('写个人陈述前，先列哪三个问题','行动清单'),('如何区分官网要求与经验建议','证据判断'),('成绩一般时怎样整理自己的真实经历','场景共鸣'),('请教前辈之前，先核对哪些背景差异','边界分析'),('申请信息太多，如何安排核对顺序','流程拆解'),('为什么先弄清目标，再讨论选校名单','观点解释'),('每周一小时，怎样建立材料准备记录','资源计划')]
    topics=[f.option(text,'TOPIC',me['evidence_id'],mechanism) for text,mechanism in themes]
    record('十题与实际方法',wf.options(f.path,f.rev,task['id'],'topics',topics))
    wf.select(f.path,f.rev,task['id'],'topic',topics[0]['id'])
    hooks=[f.option(text,'HOOK',me['evidence_id'],mechanism) for text,mechanism in [('申请材料堆了一桌，下一步却还是不知道做什么？','场景痛点'),('准备申请，先列材料清单就够了吗？','提问'),('最值得先整理的，可能不是材料，而是你的目标。','反直觉建议'),('如果只能花半小时准备申请，你会先做哪一步？','时间取舍'),('别急着多写一份材料，先把三个问题写清楚。','行动开头')]]
    wf.options(f.path,f.rev,task['id'],'hooks',hooks);wf.select(f.path,f.rev,task['id'],'hook',hooks[0]['id'])
    brief=dict(audience='准备硕士申请的本科生',mission='忠诚使命',mission_original=None,selected_topic_id=topics[0]['id'],selected_hook_id=hooks[0]['id'],stance='先理清目标和未知，再安排材料',takeaway='写下目标、已有材料、待确认问题',arguments=[dict(text='建议先列目标与待核对问题',kind='advice',evidence_refs=[me['evidence_id']])],personal_material_refs=[],evidence_refs=[me['evidence_id']],tone='温暖务实',forbidden_patterns=['保录','百分百录取'],cta='先写下你最想确认的一个问题。',platform='douyin',format='口播',target_duration_seconds=65,production_constraints=dict(mode='single_camera',shoots_per_week=2),assumptions=['具体院校要求需另行核对'])
    record('已选钩子与信任简报',wf.brief(f.path,f.rev,task['id'],brief))
    bad=f.version(task,hooks[0],text=hooks[0]['text']+'我带过一百人申请成功。')
    try:qa.export(f.path,f.rev,task['id'],bad['version_id'],'approved');raise AssertionError('unsupported success exported')
    except WorkbenchError as e:record('故意添加百人业绩',dict(blocked=e.code==6,validation=bad['validation']))
    paragraphs=[hooks[0]['text'],'可以先停一下，写下三件事：你希望通过这次学习获得什么，手里已经有哪些材料，还有哪些要求没有确认。','先把确定的和不确定的分开，再按项目的正式要求逐项核对。别人的经验可以帮助你发现问题，但不能代替你自己的判断。','暂时没有答案也没关系，把问题写清楚，就是下一步。先写下你最想确认的一个问题。']
    segments=[dict(id=uid('SEG'),text=text) for text in paragraphs];shots=[];end=0
    for segment in segments:
        start=end;end+=round(duration.estimate(segment['text'],pause_seconds=2)['estimated_seconds'],2)
        shots.append(dict(segment_id=segment['id'],subtitle_segment_id=segment['id'],start=start,end=end,visual='正面口播，必要时展示本人手写问题清单',camera='固定中景，平视',material_source='本人拍摄与手写清单',alternative='保持单机位，只用口播解释'))
    good=f.version(task,hooks[0],text='\n'.join(paragraphs),segments=segments,shots=shots,evidence_refs=[me['evidence_id']])
    version=find(f.state['tasks'][0]['versions'],good['version_id']);assert not good['validation']['blockers'],good
    c=f.confirm('approve_version',good['version_id'])
    record('合成审阅与分镜',wf.review(f.path,f.rev,task['id'],good['version_id'],dict(confirmation_event=c['id'],text_hash=digest(version['text']),claims_complete=True,semantic_review_note='演示固定稿逐句为准备建议与条件判断；无本人数量成绩、未证实新闻或承诺结果。原开头、温暖语气、CTA保持一致。此为合成确认，不是实际用户批准。',reviewer='synthetic_demo_fixture')))
    record('导出',qa.export(f.path,f.rev,task['id'],good['version_id'],'approved'))
    timing=read_json(SKILL/'assets/demo-fixtures/timing-counterexample.json')
    record('515汉字65秒反例',duration.estimate('\n'.join(x['text'] for x in timing['segments']),65))
    record('无网降级',wf.hotspot_cards(f.state,[],'2026-09-24T00:00:00+10:00','2026-09-27T00:00:00+10:00','Australia/Sydney'))
    transformation=dict(source='合成商业参考：平台带来资源，但个人也要能解释自己的贡献。',single_content=dict(sample_count=1,account_conclusion=None,visible_metrics=None,mechanism='区分资源条件与个人判断'),same_industry='同属留学信息领域：区分机构提供的信息与申请者自己的选择理由，不移植原作者的客户或资历。',cross_industry=dict(original_scenario='商业中的平台依赖',abstract_mechanism='不要把判断完全交给单一渠道',target_problem='申请者核对建议的来源与适用条件',nontransferable='不推导机构欺诈、不继承创业导师资格',new_evidence_needed='目标项目正式要求及本人真实材料'),secondary_creation=dict(increment='新增来源核对清单与申请者决策步骤',new_draft='听到建议后，先问三个问题：它来自哪里？适用于什么情况？有哪些内容还需要回到正式要求核对？',cannot_inherit=['团队出走故事','百人创业成绩'],semantic_status='本次撰写的演示样本，非原生Skill触发稳定性验证'))
    record('单篇拆解/同行/跨行业/二创',transformation)
    record('两次拍摄的14天计划',wf.launch_plan(dict(days=14,sessions_per_week=2,minutes_per_session=60,topic_ids=[t['id'] for t in topics[:4]],material_refs=[],mission='trust')))
    record('未知分母复盘',wf.review_metrics(dict(platform='douyin',version_id=good['version_id'],window_start='2026-09-20T00:00:00+10:00',window_end='2026-09-26T00:00:00+10:00',metric_definition='相关咨询/有效播放，合成演练',numerator=2,denominator=None)))
    record('重开续接',rt.context(f.path,'douyin','trust',task['id']))
    supplement=iv.start(f.path,f.rev,'supplement')['result']
    f.turn('现在服务范围有什么新变化？',session_id=supplement['id'],kind='assistant_question',question_ids=['SUPP-Q1'])
    supplementary_raw=f.turn('新的已确认范围：只做申请材料梳理。',session_id=supplement['id'],kind='user_answer',question_ids=['SUPP-Q1'])
    supplementary_permission=permission();supplementary_permission['consent_event_id']=supplementary_raw['id']
    pf.append(f.path,f.rev,'facts',dict(id=uid('F'),kind='product',section='产品或服务',text=supplementary_raw['raw_text'],status='confirmed',source_refs=[supplementary_raw['id']],valid_from=None,valid_to=None,permissions=supplementary_permission,previous_id=facts[0]['id'],extensions={}))
    iv.transition(f.path,f.rev,supplement['id'],'partial_completed')
    record('补充资料影响旧稿',dict(requires_revalidation=f.state['tasks'][0]['requires_revalidation'],old_version_retained=len(f.state['tasks'][0]['versions'])==2))
    private=Fixture(output/'S02_隐私_合成');secret='S02专属私人经历：我曾因家庭原因暂停摄影半年。';fact=private.fact(secret,False)
    assert secret not in json.dumps(rt.context(private.path,'douyin','trust'),ensure_ascii=False)
    preview=privacy.purge(private.path,fact['id']);record('私人素材清除',privacy.purge(private.path,fact['id'],True))
    for p in private.path.rglob('*'):
        if p.is_file():assert secret.encode() not in p.read_bytes()
    for row in read_json(SKILL/'assets/demo-fixtures/creators.json')[2:]:
        creator=Fixture(output/(row['id']+'_合成'));creator.turn(json.dumps(row,ensure_ascii=False));record(row['id']+'最小起点',dict(industry=row['industry'],unknown=row['unknown'],no_invented_product=row.get('service','not_applicable') is None))
    summary=dict(synthetic=True,host_semantic_validation='NOT_TESTED_NATIVE_TRIGGER',steps=steps,generated_at=now(),user_data_accessed=False)
    write_json(output/'demo-results.json',summary)
    lines=['# v0.2.0 连续合成演示','本演示运行了本地业务服务。固定内容由实施阶段编写；合成确认不代表真实用户批准。原生宿主触发、首次生成与长期稳定性仍需实测。','']
    for step in steps:lines += ['## '+step['stage'],'```json',json.dumps(step['actual'],ensure_ascii=False,indent=2),'```']
    (output/'模块操作演示.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(dict(output=str(output),steps=len(steps),result=str(output/'demo-results.json')),ensure_ascii=False));return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();run(a.output)

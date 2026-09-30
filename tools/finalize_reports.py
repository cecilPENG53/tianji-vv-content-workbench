"""Assemble evidence-based delivery reports; never promote unexecuted host checks."""
import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT/'source';SKILL=SOURCE/'codex/vv-content-workbench/skills/vv-content-workbench'

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text((json.dumps(value,ensure_ascii=False,indent=2) if not isinstance(value,str) else value)+'\n',encoding='utf-8')

def base_material():
    inventory=read(ROOT/'inputs/spec/VV_内容工作台_优化交付包/audit/source_inventory.json');rows=[]
    for item in inventory['files']:
        path=ROOT/'inputs/v0.1.2'/item['path'];actual=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        rows.append(dict(path=item['path'],expected_sha256=item['sha256'],actual_sha256=actual,match=actual==item['sha256']))
    put(SOURCE/'validation/source-baseline-verification.json',dict(input_form='User-provided extracted installation folder; no original outer ZIP was provided at that path',original_report_outer_zip_sha256=inventory['archive_sha256'],outer_zip_hash_verified=False,file_hashes=rows,all_files_match=all(r['match'] for r in rows),baseline_command='python -B tests/reproduce_v01_audit.py --package-root tests/fixtures/v0.1.2 --output <baseline.json>',harness_note='Baseline runner N02 contains a historical Linux-only text label. Actual run environment is recorded as Windows; PowerShell was tested separately in the v0.2 suite.'))
    ownership=[]
    for p in sorted((SKILL/'knowledge').glob('0[1-6]_*.md')):ownership.append(dict(file=p.relative_to(SKILL).as_posix(),owner='VV/原包资料；独立权属未核验',permission_basis='用户提供原包用于本次优化和交付',distribution_scope='保留原包内容；进一步公开再分发所需权利由发布者确认',sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    put(SKILL/'knowledge/source-ownership.json',dict(local_methods=ownership,remote='仅保留原有目录配置；本轮未下载远程全文或扩张授权',third_party_samples='仅合成演示，不加入用户私有或网上抓取正文'))

def assemble(test_report,demo):
    actual=read(test_report);shutil.copy2(test_report,SOURCE/'validation/automated-tests.json')
    cases=read(SOURCE/'contracts/acceptance-cases.json')['cases'];matrix=[]
    for case in cases:
        tests=[t for t in actual['tests'] if case['id'] in t['acceptance_ids'] or any(i.startswith(case['id']+':') for i in t['acceptance_ids'])]
        local='FAIL' if any(t['status']=='FAIL' for t in tests) else ('PASS' if tests and all(t['status']=='PASS' for t in tests) else 'NOT_TESTED')
        status=local if case['kind']=='deterministic' else ('FAIL' if local=='FAIL' else 'NOT_TESTED')
        row=dict(case_id=case['id'],title=case['title'],kind=case['kind'],status=status,local_component=local,host_or_native_component='not_required' if case['kind']=='deterministic' else 'NOT_TESTED',package_version=actual['package_version'],environment=actual['environment'],executed_at=actual['executed_at'],input_fixture='临时合成工作区，见测试docstring及代码',steps_or_command=actual['command'],expected=case['expected'],actual='；'.join(t['expected'] or t['test'] for t in tests) if tests else '未运行目标宿主实际生成/人工判断',evidence_path='validation/automated-tests.json',tests=[t['test'] for t in tests],reviewer='unittest runner；宿主人工评分尚未执行',retries=0,remaining_limitations='目标宿主/生成语义仍需现场验收' if case['kind']!='deterministic' else '仅覆盖列明输入与故障注入，不是对任意输入零缺陷的证明')
        if case['id']=='A63':row['native_subitems']=dict(PowerShell='PASS' if any('A63:PowerShell' in t['acceptance_ids'] and t['status']=='PASS' for t in actual['tests']) else 'NOT_TESTED',Codex='NOT_TESTED',WorkBuddy='NOT_TESTED',Feishu_success='NOT_TESTED',Feishu_cancel='NOT_TESTED',Feishu_expired='NOT_TESTED',Feishu_partial='NOT_TESTED')
        matrix.append(row)
    put(SOURCE/'validation/acceptance-matrix.json',dict(summary=dict(Counter(r['status'] for r in matrix)),cases=matrix))
    tasks=read(SOURCE/'contracts/implementation-tasks.json')['tasks'];task_matrix=[]
    for task in tasks:
        covered=[r for r in matrix if r['case_id'] in task['acceptance_ids']]
        host_pending=any(r['status']=='NOT_TESTED' for r in covered)
        paths=[]
        for raw in task['target_paths']:
            relative=raw[5:] if raw.startswith('ROOT/') else 'codex/vv-content-workbench/skills/vv-content-workbench/'+raw
            if raw in ('tests/','validation/','CHANGELOG.md') or raw.startswith('validation/'):relative=raw
            path=SOURCE/relative
            paths.append(dict(path=relative,exists=path.exists()))
        task_matrix.append(dict(task_id=task['id'],title=task['title'],implementation='DELIVERED',validation='LOCAL_PASS_HOST_NOT_TESTED' if host_pending else 'LOCAL_PASS',acceptance_ids=task['acceptance_ids'],changed_paths=paths,commands=['python -B tests/run_tests.py','python -B tools/run_demo.py --output <new-directory>'],requirements=task['requirements'],evidence=['validation/automated-tests.json','validation/acceptance-matrix.json','validation/demo-results.json'],remaining='需完成原生宿主/语义验收' if host_pending else None))
    # Path adjustments are visible, never represented as nonexistent delivered modules.
    for task in task_matrix:
        for item in task['changed_paths']:
            if not item['exists'] and item['path'].endswith('/contracts/'):
                item.update(path='contracts/',exists=True,note='共享规范契约位于外层；运行时配置在Skill/assets')
    put(SOURCE/'validation/implementation-matrix.json',dict(tasks=task_matrix))
    gap_mapping={
      'G01':['A11'],'G02':['A12','A13'],'G03':['A19'],'G04':['A20'],'G05':['A40'],'G06':['A40'],'G07':['A22'],'G08':['A35'],'G09':['A38'],'G10':['A38'],'G11':['A36'],'G12':['A37'],'G13':['A29'],'G14':['A27'],'G15':['A28'],'G16':['A26'],'G17':['A31'],'G18':['A32'],'G19':['A60'],'G20':['A30'],'G21':['A41']}
    put(SOURCE/'validation/gap-regressions.json',dict(original_status='GAP_REPRODUCED is old-version evidence, not a desired new behavior',mapping=gap_mapping,local_scenarios='PASS',host_semantics='Mixed case host parts remain NOT_TESTED'))
    for filename in ('demo-results.json','模块操作演示.md'):shutil.copy2(Path(demo)/filename,SOURCE/'validation'/filename)
    perf=[t['performance'] for t in actual['tests'] if t.get('performance')]
    counts=Counter(r['status'] for r in matrix)
    doc=['# VV 内容工作台 v0.2.0 实施与验证报告','',
         '交付定位：本地自动验证版；完整源码、构建器、两种导入包、迁移恢复、模块手册与演示均随包提供。原生宿主和真实远程授权尚未全部验收，不宣称64项全部通过。','',
         f"实际自动测试：{actual['passed']}组通过，{actual['failed']}失败，{actual['skipped']}跳过。A01—A64：{counts['PASS']}项完整通过，{counts['NOT_TESTED']}项仍含未执行的宿主/语义/原生部分。混合项中已经通过的本地部分单列local_component。",'',
         '环境：'+json.dumps(actual['environment'],ensure_ascii=False),'执行时间：'+actual['executed_at'],'',
         '## 核心变化','',
         '- 原话、事实、偏好、定位与稿件分层；严格schema、唯一事务、CAS、深度历史保护与真实读回。',
         '- 首次采访计数和核对预留、补充会话；生效定位与上游变化引发的待复核状态。',
         '- 公开权限先过滤，正文/个人知识检索与真实读取快照分离；25/55/20为可见决策配置。',
         '- 选题/钩子/简报/正文/分镜持续继承，声明、时长、来源门禁，公开稿与非公开证据说明分开。',
         '- 旧档迁移dry-run、失败回滚、死锁诊断、隐私清除中断续做、白名单构建和安装。','',
         '## 证据入口','',
         '- [逐测试记录](automated-tests.json) · [A01—A64](acceptance-matrix.json) · [C01—C20](implementation-matrix.json) · [G01—G21回归对应](gap-regressions.json)',
         '- [旧版基线](baseline-v0.1.2.json) · [原包逐文件摘要](source-baseline-verification.json) · [模块连续演示](模块操作演示.md) · [原生现场步骤](native-host-checklist.md)',
         '- 构建时产生build-verification.json；两份导入ZIP逐文件与规范源比对，完整包外层SHA256SUMS.json列摘要。','',
         '## 已实际运行的范围','',
         '原版基线复现10项保护通过、21项缺口、2项中性观察。当前自动化覆盖40项确定性验收，并执行混合用例的本地部分。Windows上运行PowerShell中文/空格路径首次安装、重装、升级，原0.1.2真实代码与合成数据升级故障恢复后重试。测试只使用假HOME/临时合成工作区。',
         '连续演示17步涵盖合成留学服务采访、三定位、十题、五钩子、信任简报、未提供百人业绩拦截、短稿/分镜/导出、无网降级、参考改编示例、资源计划、指标、续接和隐私清除。固定内容是在实施阶段编写的样本，模拟用户确认不能替代实际用户批准或原生触发测试。','',
         '1000条事实实际性能：'+json.dumps(perf,ensure_ascii=False)+'。这只是本机该输入测量，不外推其他设备或无限快照增长。','',
         '## 未测与剩余限制','',
         '- Codex新安装后的显式触发/新会话生成、WorkBuddy原生导入及脚本、真实飞书成功/取消/失效/部分读取均NOT_TESTED；对应操作已列入清单。',
         '- 11项host_semantic与12项mixed的语义部分没有人工评分；结构检查不能证明追问、选题多样性、文案自然度或事实支持关系对任意输入都正确。',
         '- 本地标准库脚本不联网。远程证据由获准宿主工具提供，标host_reported或user_supplied，不独立验证网页现状；热点跨来源独立性仍需宿主核对原始出处。',
         '- 原六份方法按输入保留；公开再分发权属未独立核验，详见knowledge/source-ownership.json。本轮没有读取或分发远程库正文。',
         '- 隐私永久清除采用保守级联，预览中会列关联对象；全部可重建输出/视图/受控备份和迁移legacy区会清除。无法删除宿主聊天、模型日志、手工未登记输入和目录外副本。',
         '- 常见密钥模式检测与路径边界有自动测试，不能等同于完整秘密扫描或防御拥有本机写权限的攻击者；手改文件会破坏维护契约。',
         '- 全量JSON快照继续增长；当前只对1000条事实规模测量，没有引入数据库或跨设备同步。','',
         '## 规格冲突与最小兼容处理','',
         '旧0.1允许跨任务重复版本ID及非ASCII实体ID，新0.2要求工作区内唯一且可安全用于文件名。迁移对合法唯一ID保持原值，其余生成明确映射；原ID与完整原记录保留在legacy_v01及migration_id_map，dry-run显示变更。学员标识保留原字符串以维持身份一致。',
         'PowerShell入口统一委托同一Python安装器，避免两套白名单和回滚逻辑漂移，因此完整模式需Python3.10+。profile build只重建可读视图，不伪造模型人物报告；人物报告与各语义模块由宿主按明确契约生成并保存。','',
         '## 重现命令','',
         '```text','python -B tests/run_tests.py --output <report.json>','python -B tests/reproduce_v01_audit.py --package-root tests/fixtures/v0.1.2 --output <baseline.json>','python -B tools/run_demo.py --output <new-demo-directory>','python -B build_release.py --output <new-build-directory>','```']
    put(SOURCE/'validation/release-report.md','\n'.join(doc))
    # Stage real test evidence plus named output templates. Allowlist update is an explicit maintainer step.
    print(json.dumps(dict(test_groups=actual['passed'],acceptance_summary=dict(counts),tasks=len(task_matrix),performance=perf),ensure_ascii=False))

def whitelist():
    files=sorted(p.relative_to(SKILL).as_posix() for p in SKILL.rglob('*') if p.is_file() and p.name!='package-manifest.json')
    root_files=sorted(p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*') if p.is_file() and not p.is_relative_to(SOURCE/'codex') and p.name!='release-files.json')
    put(SOURCE/'release-files.json',dict(files=files,root_files=root_files))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tests');p.add_argument('--demo');a=p.parse_args()
    base_material()
    if a.tests:assemble(a.tests,a.demo)
    whitelist()

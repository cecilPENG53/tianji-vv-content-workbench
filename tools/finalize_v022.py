import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];source=ROOT/'source'
tests=json.loads((ROOT/'reports/v0.2.2-final-tests.json').read_text(encoding='utf-8'))
live=json.loads((ROOT/'reports/live-sync-v0.2.2.json').read_text(encoding='utf-8'))['final']
assert not tests['failed'] and not tests['skipped'] and live['ready']
shutil.copy2(ROOT/'reports/v0.2.2-final-tests.json',source/'validation/automated-tests.json')
feature=dict(package_version='0.2.2',tests=[x for x in tests['tests'] if x['test'].startswith(('test_connection.','test_library_sync.'))],
    live=dict(total=live['total'],available=live['available'],pending=live['pending'],catalog_complete=live['catalog_complete'],
              ready=live['ready'],failures=live['batch_failures'],credential_context_reproduction='sandbox token_missing; same-machine user session succeeds',
              library_structure='childless entry + five sibling collections in the same space'),
    limitations=['New-user OAuth and WorkBuddy native UI not tested','Text only; images/attachments/embedded resources not downloaded','No credentials or remote bodies in distribution'])
(source/'validation/connection-feature-tests.json').write_text(json.dumps(feature,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report=f'''# VV 内容工作台 v0.2.2 修复与验证报告

用户反馈首次远程知识库不可用。本次复现并修复两层问题：Codex隔离Windows账号无法读取本人凭证；入口页无直属子节点，五个集合与入口同级，旧版本只验证入口118字符，既未覆盖集合，也未同步正文。

## 修复后的行为

- connection diagnose在初始化和写入前只读识别实际Windows进程身份；隔离账号返回execution_context_required，通过宿主正常审批在本人环境重试，不盲目OAuth、不导出凭证、不修改系统安全设置。
- 受限检查不拿工作区写锁、不访问凭证、不覆盖既有成功验证。connection check未连通退出4并在stderr给出JSON，避免失败被当作成功。
- 固定入口与五个集合节点均校验为同一知识空间，递归目录含分页；正文分批同步到本人工作区并建立索引。支持断点续传、部分失败统计和保留旧版本的刷新。
- search/read/bundle实际使用同步的方法正文，长文按预算提取有来源定位的连续片段。正文、响应sidecar和个人记录不进入分发包。

## 结果

自动测试{tests['passed']}组通过，0失败，0跳过。含隔离进程无副作用、同级集合读取、续传、部分权限、刷新历史保护及实际检索上下文测试；测试时间{tests['executed_at']}。旧版升级回滚、Windows PowerShell安装及分发一致性回归通过。

真实知识库目录完整枚举{live['total']}篇；本人工作区已同步{live['available']}篇，待同步{live['pending']}篇，ready={str(live['ready']).lower()}。这是实际读取后的结果，未仅以目录数量代替正文同步结果。正文在knowledge-local/vv-feishu，引用元数据经正常事务保存，原历史快照保留。

只读隔离进程与本人环境分别实测：前者触发正常执行环境提示，后者可使用已有飞书授权。首次新用户OAuth完整交互及WorkBuddy原生UI仍未测；不宣称所有环境自动授权成功。同步范围为正文文本，不含图片、附件、画板或内嵌资源的二次下载。读取权限与逐字转载权不同。

## 证据

[自动测试](automated-tests.json) · [连接与同步专项](connection-feature-tests.json) · [构建校验](build-verification.json)。v0.2.0、v0.2.1历史报告保留原结论；历史A01—A64映射中的宿主及语义未测项不改为通过。

重跑测试：`python -B tests/run_tests.py --output <report>`；构建：`python -B build_release.py --output <new-directory>`。
'''
(source/'validation/release-report.md').write_text(report,encoding='utf-8')
print(json.dumps({'passed':tests['passed'],'synced':live['available'],'total':live['total']},ensure_ascii=False))

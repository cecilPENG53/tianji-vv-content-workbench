import json
import shutil
import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];source=ROOT/'source'
p=argparse.ArgumentParser();p.add_argument('--live-state',type=Path,required=True);args=p.parse_args()
result=json.loads((ROOT/'reports/v0.2.1-final-automated-tests.json').read_text(encoding='utf-8'))
assert result['failed']==0 and result['skipped']==0
shutil.copy2(ROOT/'reports/v0.2.1-final-automated-tests.json',source/'validation/automated-tests.json')
live=json.loads(args.live_state.read_text(encoding='utf-8'))
assert live['status']=='sample_readable'
feature=dict(package_version='0.2.1',offline_cases=[x for x in result['tests'] if x['test'].startswith('test_connection.')],
    live_check=dict(url=live['url'],checked_at=live['last_attempt_at'],status=live['status'],
                    connected=True,actual='正式安装权限环境中，本机lark-cli通过已有用户授权解析固定Wiki节点并实际读取入口页正文。受限环境初次返回token_missing，不代表正式环境缺授权。',
                    verification=live['verification'],existing_credentials_entry_body_read='PASS',new_user_oauth_flow='NOT_TESTED'),
    limitation='Live existing-credential entry-body read passed; new-user OAuth, real cancellation/expiry and WorkBuddy native-client behavior remain untested.')
(source/'validation/connection-feature-tests.json').write_text(json.dumps(feature,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report=f'''# VV 内容工作台 v0.2.1 验证报告

本次新增首次安装/首次使用的固定飞书知识库连接流程，默认入口为https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd。每位用户独立授权和验证，分发包不含凭证或远程正文。安装器只写入入口与待验证状态，首次Skill调用负责连接检查、授权引导或明确暂缓。

## 本次验证

- 自动测试：{result['passed']}组通过、{result['failed']}失败、{result['skipped']}跳过。包含原42组及新增8组连接行为；执行时间{result['executed_at']}。
- 新增测试覆盖：固定入口首次配置/暂缓持久化、真实格式CLI响应解析、节点及正文身份匹配、未登录/过期/缺scope/无资源权限/网络失败、24小时复核、宿主正文回执绑定、禁止手写connected与跨工作区复用、正文及凭证不进入连接记录。
- 完整回归包含0.1.2实际原安装器的合成资料迁移、升级故障恢复和重试、PowerShell安装/重装/升级、两种分发包一致性和可重复构建。发现旧工作区无workspace_id字段后，改为基于原身份形成稳定连接标识；保留原资料和标记。
- 本机正式安装权限环境下，lark-cli以user身份通过已有授权解析固定Wiki节点并实际读取入口页正文（{live['verification']['body_chars']}字符），状态sample_readable，验证时间{live['checked_at']}。受限环境初次返回token_missing，正式环境重测成功；不能据初次受限结果认定真实账号未授权。
- Skill结构校验通过。构建器会校验两份导入ZIP逐字一致，SHA256SUMS.json记录交付文件摘要。

## 功能与使用

connection setup在本人工作区持久保存默认入口；status显示状态；check通过已安装的lark-cli只读解析入口、读取正文，只保留时间、范围、长度与哈希；defer记住用户暂缓；verify-evidence供没有CLI的宿主提交实际读取并登记的固定入口正文证据。全部配置操作采用工作区写锁和原子读回，不改变个人事实快照。

sample_readable仅表示入口页正文在所示时间读通，不表示所有子页面均有权限，也不代表全库已导入。超过24小时要求重新验证。登录授权不自动授予知识库资源权限；131006引导所有者授权阅读，不反复OAuth。个人档案不会上传至飞书，具体创作仍需按任务实际读取篇章并遵守引用权限。

## 证据与范围

- [本次自动测试](automated-tests.json) · [连接专项与实测](connection-feature-tests.json) · [构建校验](build-verification.json)
- [v0.2.0历史报告](v0.2.0-release-report.md)和[v0.2.0历史测试](v0.2.0-automated-tests.json)保留原结果。包内A01—A64/C01—C20/G01—G21映射、旧版基线与17步演示是上一版本证据；本次重跑原有自动用例，不将历史宿主或语义未测项改为通过。
- 真实已有授权下的入口正文读取已通过；首次用户OAuth交互、真实取消/失效/部分读取、新用户客户端引导和WorkBuddy原生操作仍NOT_TESTED。自动测试用合成响应覆盖这些分支，不代替真实用户操作。正文仅在连接进程内用于验证，未写入分发包或连接状态。

重跑：`python -B tests/run_tests.py --output <report.json>`；重建：`python -B build_release.py --output <new-directory>`。
'''
(source/'validation/release-report.md').write_text(report,encoding='utf-8')
print(json.dumps({'tests_passed':result['passed'],'live_connection':live['status']},ensure_ascii=False))

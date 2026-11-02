"""VV内容工作台：标准库本地CLI；运行 --help 查看命令。"""
from __future__ import annotations
import argparse
import json
import sys
sys.dont_write_bytecode=True
from common import *
from state_service import initialize,workspace,commit as save
from retrieval_service import methods,read_method,search

def doctor(path):
    from local_library import connection_status, status as library_status
    root,config,s=workspace(path)
    failures=[]
    files={}
    for m in methods():
        try:read_method(m['id'],m,files)
        except (ValueError,OSError):failures.append(m['id'])
    probe=child(root,'receipts/doctor-'+uid('PROBE')+'.json')
    write_json(probe,dict(checked_at=now(),revision=s['revision']),True)
    require(read_json(probe)['revision']==s['revision'],'存储读回失败',5)
    local=library_status();remote=connection_status(path)
    return dict(package_version=read_json(SKILL/'package-manifest.json')['version'],edition='local',storage='pass',schema='pass',knowledge=dict(method_count=len(methods()),failures=failures,status='pass' if not failures else 'fail',library=local),host=dict(local_mode='full_local_tools',native_client='NOT_TESTED',declared=s['capabilities']),remote=remote,migration='0.2',write_readback=True,receipt=str(probe),local_ok=not failures and not local['failures'])

def parser():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    def cmd(name,group=None,mutating=False):
        c=(group or sub).add_parser(name);c.add_argument('--workspace',required=True)
        if mutating:c.add_argument('--expected-revision','--expected',dest='expected',type=int,required=True)
        return c
    for name in ('init','status','doctor','context','repair','migrate','import-state'):
        c=cmd(name)
        if name=='init':c.add_argument('--learner-id');c.add_argument('--synthetic',action='store_true')
        if name=='import-state':c.add_argument('--input',required=True)
        if name=='context':
            c.add_argument('--platform',required=True);c.add_argument('--purpose',required=True);c.add_argument('--task');c.add_argument('--query',default='');c.add_argument('--budget',type=int);c.add_argument('--task-type',dest='task_type')
        if name=='repair':c.add_argument('--release-lock');c.add_argument('--diagnose-only',action='store_true')
        if name=='migrate':
            c.add_argument('--to',default='0.2',choices=['0.2']);c.add_argument('--apply',action='store_true');c.add_argument('--dry-run',action='store_true');c.add_argument('--rollback',action='store_true');c.add_argument('--confirm',action='store_true')
    c=cmd('commit',mutating=True);c.add_argument('--input',required=True)
    c=sub.add_parser('read-method');c.add_argument('id')
    c=sub.add_parser('search');c.add_argument('--workspace');c.add_argument('--task',required=True);c.add_argument('--platform',default='');c.add_argument('--query',default='');c.add_argument('--limit',type=int,default=5)
    groups={}
    for name in ('interview','profile','positioning','workflow','knowledge','learning','artifact','privacy','tools','connection'):
        groups[name]=sub.add_parser(name).add_subparsers(dest='action',required=True)
    for name in ('setup','status','check','defer','verify-evidence','diagnose'):
        c=cmd(name,groups['connection'])
        if name=='verify-evidence':c.add_argument('--evidence-id',required=True)
    c=cmd('start',groups['interview'],True);c.add_argument('--type',default='initial',choices=['initial','supplement','story'])
    c=cmd('append-turn',groups['interview'],True);c.add_argument('--input',required=True)
    c=cmd('transition',groups['interview'],True);c.add_argument('--session-id',required=True);c.add_argument('--input',required=True)
    c=cmd('build',groups['profile'],True)
    c=cmd('append',groups['profile'],True);c.add_argument('--collection',required=True);c.add_argument('--input',required=True)
    c=cmd('confirm',groups['positioning'],True);c.add_argument('--id',required=True);c.add_argument('--confirmation-event',required=True)
    for name in ('start','options','select','brief','add-version','review'):
        c=cmd(name,groups['workflow'],True)
        if name!='start':c.add_argument('--task-id',required=True)
        if name!='select':c.add_argument('--input',required=True)
        if name in ('options','select'):c.add_argument('--stage',required=True)
        if name=='select':c.add_argument('--option-id',required=True);c.add_argument('--confirmation-event')
        if name=='review':c.add_argument('--version-id',required=True)
    for name in ('index','search','register','read','ingest','bundle','sync','sync-status','library-status'):
        c=cmd(name,groups['knowledge'],name in ('register','read','ingest'))
        if name in ('register','ingest'):c.add_argument('--input',required=True)
        if name=='sync':c.add_argument('--max-documents',type=int,default=20);c.add_argument('--refresh',action='store_true');c.add_argument('--consent-ref')
        if name=='read':c.add_argument('--source-id',required=True);c.add_argument('--locator',required=True);c.add_argument('--used-for',required=True)
        if name=='search':c.add_argument('--task-type',required=True);c.add_argument('--platform',default='');c.add_argument('--query',default='');c.add_argument('--limit',type=int,default=5)
        if name=='bundle':
            c.add_argument('--task-type',required=True);c.add_argument('--platform',required=True);c.add_argument('--purpose',required=True);c.add_argument('--task');c.add_argument('--query',default='');c.add_argument('--budget',type=int,default=8000)
    c=cmd('save',groups['learning'],True);c.add_argument('--input',required=True)
    cmd('list',groups['learning'])
    for name in ('validate','export'):
        c=cmd(name,groups['artifact'],name=='export');c.add_argument('--task-id',required=True);c.add_argument('--version-id',required=True)
        if name=='export':c.add_argument('--kind',choices=['draft','approved'],default='draft')
    c=cmd('disable',groups['privacy'],True);c.add_argument('--collection',required=True);c.add_argument('--object-id',required=True)
    for name in ('purge','resume'):
        c=cmd(name,groups['privacy']);c.add_argument('--object-id',required=name=='purge');c.add_argument('--confirm',action='store_true')
    for name in ('duration','title','hotspots','metrics','launch-plan'):
        c=groups['tools'].add_parser(name);c.add_argument('--input',required=True)
        if name=='hotspots':c.add_argument('--workspace',required=True)
    return p

def run(a):
    if a.command=='init':return initialize(a.workspace,a.learner_id,a.synthetic)
    if a.command=='import-state':return initialize(a.workspace,imported=read_json(a.input))
    if a.command=='status':
        root,config,state=workspace(a.workspace);return dict(workspace=str(root),config=config,state=state)
    if a.command=='doctor':return doctor(a.workspace)
    if a.command=='connection':
        from local_library import connection_status
        return connection_status(a.workspace)
    if a.command=='commit':return save(a.workspace,read_json(a.input),a.expected)
    if a.command=='read-method':return read_method(a.id)
    if a.command=='search':return search(a.task,a.platform,a.query,a.limit,a.workspace)
    if a.command=='context':
        from retrieval_service import context
        return context(a.workspace,a.platform,a.purpose,a.task,a.query,a.budget,a.task_type)
    if a.command=='repair':
        from repair import diagnose,release_lock
        return release_lock(a.workspace,a.release_lock) if a.release_lock else diagnose(a.workspace)
    if a.command=='migrate':
        from migration import migrate,rollback
        return rollback(a.workspace,a.confirm) if a.rollback else migrate(a.workspace,a.apply and not a.dry_run)
    if a.command=='interview':
        import interview_service as m
        if a.action=='start':return m.start(a.workspace,a.expected,a.type)
        if a.action=='append-turn':return m.append_turn(a.workspace,a.expected,read_json(a.input))
        if a.action=='transition':return m.transition(a.workspace,a.expected,a.session_id,**read_json(a.input))
    if a.command=='profile':
        import profile_service as m
        if a.action=='build':return m.build(a.workspace,a.expected)
        return m.append(a.workspace,a.expected,a.collection,read_json(a.input))
    if a.command=='positioning':
        from profile_service import confirm_positioning
        return confirm_positioning(a.workspace,a.expected,a.id,a.confirmation_event)
    if a.command=='workflow':
        import workflow_service as m
        if a.action=='start':return m.start(a.workspace,a.expected,read_json(a.input))
        if a.action=='options':return m.options(a.workspace,a.expected,a.task_id,a.stage,read_json(a.input))
        if a.action=='select':return m.select(a.workspace,a.expected,a.task_id,a.stage,a.option_id,a.confirmation_event)
        if a.action=='brief':return m.brief(a.workspace,a.expected,a.task_id,read_json(a.input))
        if a.action=='add-version':return m.add_version(a.workspace,a.expected,a.task_id,read_json(a.input))
        if a.action=='review':return m.review(a.workspace,a.expected,a.task_id,a.version_id,read_json(a.input))
    if a.command=='knowledge':
        import retrieval_service as m
        if a.action in ('sync','sync-status','library-status'):
            from local_library import status
            require(a.action!='sync','本地版不连接飞书；用 build_release.py --knowledge-dir <新版导出目录> 构建新资料快照',4)
            return status()
        if a.action=='index':return m.index(a.workspace)
        if a.action=='search':return m.search(a.task_type,a.platform,a.query,a.limit,a.workspace)
        if a.action=='read':return m.read(a.workspace,a.expected,a.source_id,a.locator,a.used_for)
        if a.action=='bundle':return m.bundle(a.workspace,a.task_type,a.platform,a.purpose,a.query,a.task,a.budget)
        return getattr(m,a.action)(a.workspace,a.expected,read_json(a.input))
    if a.command=='learning':
        import learning_service as m
        return m.save(a.workspace,a.expected,read_json(a.input)) if a.action=='save' else m.listing(a.workspace)
    if a.command=='artifact':
        import quality_service as m
        if a.action=='validate':return m.validate_artifact(a.workspace,a.task_id,a.version_id)
        return m.export(a.workspace,a.expected,a.task_id,a.version_id,a.kind)
    if a.command=='privacy':
        import privacy as m
        if a.action=='disable':return m.disable(a.workspace,a.expected,a.collection,a.object_id)
        return m.purge(a.workspace,a.object_id,a.confirm,a.action=='resume')
    if a.command=='tools':
        data=read_json(a.input)
        import workflow_service as m
        if a.action=='duration':
            from duration import estimate
            return estimate(**data)
        if a.action=='title':
            from quality_service import title_length
            return title_length(**data)
        if a.action=='metrics':return m.review_metrics(data)
        if a.action=='launch-plan':return m.launch_plan(data)
        if a.action=='hotspots':return m.hotspot_cards(workspace(a.workspace)[2],**data)
    raise WorkbenchError('未知命令')

def main():
    args=parser().parse_args([x for x in sys.argv[1:] if x!='--json'])
    try:
        result=run(args)
        if args.command=='doctor' and not result['local_ok']:
            print(json.dumps(result,ensure_ascii=False,indent=2),file=sys.stderr);return 5
        if args.command=='connection' and args.action=='check' and result.get('mode')!='bundled_local' and not result['connected']:
            result['exit_code']=4
            print(json.dumps(result,ensure_ascii=False,indent=2),file=sys.stderr);return 4
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except WorkbenchError as e:
        print(json.dumps(dict(ok=False,error=str(e),exit_code=e.code),ensure_ascii=False),file=sys.stderr);return e.code
    except (KeyError,TypeError,AttributeError,UnicodeError):
        print(json.dumps(dict(ok=False,error='输入字段缺失或类型不正确；请查看schemas与命令示例',exit_code=2),ensure_ascii=False),file=sys.stderr);return 2
    except ValueError:
        print(json.dumps(dict(ok=False,error='输入格式或日期不正确',exit_code=2),ensure_ascii=False),file=sys.stderr);return 2
    except OSError:
        print(json.dumps(dict(ok=False,error='文件操作失败；未报告保存成功。请status或repair核对',exit_code=5),ensure_ascii=False),file=sys.stderr);return 5

if __name__=='__main__':sys.exit(main())

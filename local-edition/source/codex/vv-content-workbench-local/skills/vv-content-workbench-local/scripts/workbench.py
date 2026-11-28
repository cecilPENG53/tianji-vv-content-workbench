"""VV内容工作台：标准库本地CLI；运行 --help 查看命令。"""
from __future__ import annotations
import argparse
import json
import sys
sys.dont_write_bytecode=True
from common import *
from state_service import initialize,workspace,commit as save
from schemas import CURRENT_VERSION,VIA_VALUES
from retrieval_service import methods,read_method,search

def family_status():
    """R-040: are the method skills beside this one all there and intact? A missing or damaged one is named; the core skill still works without it."""
    import family,hashlib
    rows=[]
    for name in sorted(family.members()):
        folder=SKILL.parent/name;state='ok'
        try:
            manifest=read_json(folder/'package-manifest.json')
            require(manifest['name']==name,'清单名字不对')
            for f in manifest['files']:
                require(hashlib.sha256((folder/f['path']).read_bytes()).hexdigest()==f['sha256'],'文件校验失败：'+f['path'])
        except FileNotFoundError:state='missing' if not folder.exists() else 'damaged'
        except (ValueError,KeyError,OSError):state='damaged'
        if state!='ok':rows.append(dict(skill=name,state=state))
    return dict(members=len(family.members()),problems=rows,status='pass' if not rows else 'incomplete',note='方法 skill 缺了或坏了只影响对应方法；重新安装整个安装包可以补齐' if rows else None)

def doctor(path):
    import knowledge_source
    # doctor always re-reads the whole snapshot chain and every referenced file, whatever the verification note says.
    root,config,s=workspace(path,full=True)
    failures=[];files={}
    for m in methods():
        try:read_method(m['id'],m,files)
        except (ValueError,OSError):failures.append(m['id'])
    probe=child(root,'receipts/doctor-'+uid('PROBE')+'.json')
    write_json(probe,dict(checked_at=now(),revision=s['revision']),True)
    require(read_json(probe)['revision']==s['revision'],'存储读回失败',5)
    # The probe only proves a write can be read back; it is removed so doctor runs leave nothing behind.
    probe.unlink()
    remote,library,library_failed=knowledge_source.doctor_fields(path)
    knowledge=dict(method_count=len(methods()),failures=failures,status='pass' if not failures else 'fail',family=family_status())
    # R-040: a workspace instruction file written by an older init does not know the method skills; init never overwrites it, so doctor says so.
    from state_service import INSTRUCTIONS
    stale=[name for name,_ in INSTRUCTIONS if child(root,name).is_file() and '天机的方法 skill' not in child(root,name).read_text(encoding='utf-8',errors='replace')]
    if library is not None:knowledge['library']=library
    return dict(package_version=read_json(SKILL/'package-manifest.json')['version'],edition=knowledge_source.EDITION,storage='pass',schema='pass',knowledge=knowledge,host=dict(local_mode='full_local_tools',native_client='NOT_TESTED',declared=s['capabilities']),remote=remote,migration=CURRENT_VERSION,workspace_instructions=dict(stale=stale,note='这几份工作区说明是旧版写的，不知道天机的方法 skill。init 不会覆盖本人改过的说明；本人同意的话，把天机安装包 assets 里对应模板的“天机的方法 skill”一段加进去' if stale else None),write_readback=True,receipt=dict(path=str(probe),removed_after_readback=True),local_ok=not failures and not library_failed)

def parser():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    def cmd(name,group=None,mutating=False):
        c=(group or sub).add_parser(name);c.add_argument('--workspace',required=True)
        if mutating:c.add_argument('--expected-revision','--expected',dest='expected',type=int,required=True)
        return c
    def via(c):c.add_argument('--via',choices=list(VIA_VALUES),help='本人这句确认原话是在哪里给的：chat=对话里打的字（默认）；workbench=天机工作台网页上显示这句话的确认按钮')
    for name in ('init','status','doctor','context','repair','migrate','import-state'):
        c=cmd(name)
        if name=='init':c.add_argument('--learner-id');c.add_argument('--synthetic',action='store_true')
        if name=='import-state':c.add_argument('--input',required=True)
        if name=='context':
            c.add_argument('--platform',required=True);c.add_argument('--purpose',required=True);c.add_argument('--task');c.add_argument('--query',default='');c.add_argument('--budget',type=int);c.add_argument('--task-type',dest='task_type')
        if name=='repair':c.add_argument('--release-lock');c.add_argument('--diagnose-only',action='store_true')
        if name=='migrate':
            c.add_argument('--to',default=CURRENT_VERSION,choices=[CURRENT_VERSION]);c.add_argument('--apply',action='store_true');c.add_argument('--dry-run',action='store_true');c.add_argument('--rollback',action='store_true');c.add_argument('--confirm',action='store_true')
    c=cmd('commit',mutating=True);c.add_argument('--input',required=True)
    c=cmd('batch');c.add_argument('--input',required=True,help='{"calls":[["status"],["inbox","list","--status","pending"]]}：只读命令，不写--workspace')
    c=sub.add_parser('read-method');c.add_argument('id')
    c=sub.add_parser('search');c.add_argument('--workspace');c.add_argument('--task',required=True);c.add_argument('--platform',default='');c.add_argument('--query',default='');c.add_argument('--limit',type=int,default=5)
    groups={}
    for name in ('interview','profile','positioning','preference','consent','inbox','platform','saves','modules','flow','candidates','workflow','knowledge','learning','artifact','privacy','tools','connection'):
        groups[name]=sub.add_parser(name).add_subparsers(dest='action',required=True)
    # The catalog ships with the skill and reads no workspace; --workspace is accepted so every shell can call it the same way.
    groups['modules'].add_parser('list').add_argument('--workspace')
    for name in ('setup','status','check','defer','verify-evidence','diagnose'):
        c=cmd(name,groups['connection'])
        if name=='verify-evidence':c.add_argument('--evidence-id',required=True)
    c=cmd('start',groups['interview'],True);c.add_argument('--type',default='initial',choices=['initial','supplement','story'])
    c=cmd('append-turn',groups['interview'],True);c.add_argument('--input',required=True);via(c)
    c=cmd('transition',groups['interview'],True);c.add_argument('--session-id',required=True);c.add_argument('--input',required=True)
    c=cmd('build',groups['profile'],True)
    c=cmd('append',groups['profile'],True);c.add_argument('--collection',required=True);c.add_argument('--input',required=True)
    c=cmd('confirm',groups['positioning'],True);c.add_argument('--id',required=True);c.add_argument('--confirmation-event',required=True)
    c=cmd('add',groups['inbox']);c.add_argument('--text',required=True);c.add_argument('--target')
    c=cmd('list',groups['inbox']);c.add_argument('--status',default='pending',choices=['pending','done','all'])
    c=cmd('done',groups['inbox']);c.add_argument('--id',required=True)
    c=cmd('add',groups['saves'],True);c.add_argument('--text');c.add_argument('--gist');c.add_argument('--tag',action='append');c.add_argument('--platform',action='append');c.add_argument('--origin');c.add_argument('--author')
    c.add_argument('--access-mode',dest='access_mode',choices=['user_supplied','host_reported']);c.add_argument('--viewed-scope',dest='viewed_scope');c.add_argument('--quote');c.add_argument('--input');via(c)
    c=cmd('list',groups['saves']);c.add_argument('--query',default='');c.add_argument('--tag',action='append');c.add_argument('--platform');c.add_argument('--all',action='store_true');c.add_argument('--limit',type=int,default=50)
    c=cmd('show',groups['saves']);c.add_argument('--id',required=True)
    cmd('list',groups['platform'])
    c=cmd('show',groups['platform']);c.add_argument('--platform',required=True);c.add_argument('--all-versions',action='store_true')
    c=cmd('init',groups['platform']);c.add_argument('--platform',required=True)
    c=cmd('save',groups['platform'],True);c.add_argument('--platform',required=True);c.add_argument('--input',required=True);c.add_argument('--quote');via(c)
    c=cmd('start',groups['flow'],True);c.add_argument('--module',required=True);c.add_argument('--title',required=True);c.add_argument('--rhythm',choices=['step','once'],default='step')
    c.add_argument('--quote',help='只在 --rhythm once 时用：本人要求一口气做完的原话');via(c);c.add_argument('--task-id',dest='task_id');c.add_argument('--station',action='append',help='方法目录没有给这样本事定站点时，自定站名；可重复')
    c.add_argument('--platform',help='只给两条主线：开流程时同时开一个写稿任务，和 --purpose 一起写');c.add_argument('--purpose')
    c=cmd('save-station',groups['flow'],True);c.add_argument('--id',required=True);c.add_argument('--station',type=int,help='第几站；不写就是当前站');c.add_argument('--input',required=True)
    c=cmd('advance',groups['flow'],True);c.add_argument('--id',required=True);c.add_argument('--to',type=int,help='直接去第几站；不写就是下一站')
    c=cmd('wait',groups['flow'],True);c.add_argument('--id',required=True);c.add_argument('--clear',action='store_true')
    c=cmd('link',groups['flow'],True);c.add_argument('--id',required=True);c.add_argument('--task-id',dest='task_id');c.add_argument('--version-id',dest='version_id')
    c=cmd('end',groups['flow'],True);c.add_argument('--id',required=True);c.add_argument('--abandon',action='store_true')
    c=cmd('list',groups['flow']);c.add_argument('--all',action='store_true')
    c=cmd('show',groups['flow']);c.add_argument('--id',required=True);c.add_argument('--all-versions',action='store_true')
    c=cmd('save',groups['candidates'],True);c.add_argument('--flow',required=True);c.add_argument('--station',type=int,help='第几站；不写就是当前站');c.add_argument('--input',required=True);c.add_argument('--replaces',help='这一组替代同一站的哪一组旧候选')
    c=cmd('show',groups['candidates']);c.add_argument('--id',required=True)
    c=cmd('select',groups['candidates'],True);c.add_argument('--group',required=True);c.add_argument('--item',action='append',help='本人选定的候选或额外选项的ID；可以多选的组（multiple）可写几次');c.add_argument('--delegate',action='store_true',help='本人交给天机挑');c.add_argument('--none',action='store_true',help='本人说这一组都不要')
    c.add_argument('--quote',help='本人做出这个选择的原话；网页点选不带时由引擎写一句固定的话');via(c)
    c=cmd('keep',groups['candidates']);c.add_argument('--group',required=True);c.add_argument('--item',required=True);c.add_argument('--remove',action='store_true')
    c=cmd('reopen',groups['candidates'],True);c.add_argument('--group',required=True);c.add_argument('--quote');via(c)
    c=cmd('promote',groups['candidates'],True);c.add_argument('--group',required=True);c.add_argument('--task',required=True);c.add_argument('--stage',required=True,choices=['topic','hook'])
    c.add_argument('--item',help='本人交给天机挑时，写明实际用的是哪个候选');c.add_argument('--field',default='text',help='候选的哪一栏是选题或开头的文字，默认 text');c.add_argument('--quote',help='任务里已经有选择、要换成这一个时，本人要换的原话');via(c)
    c=cmd('merge',groups['candidates'],True);c.add_argument('--group',required=True);c.add_argument('--item',action='append',help='本人交给天机挑时，写明实际用的是哪个候选；多选的组只合其中一部分时逐个写明');c.add_argument('--version-id',dest='version_id')
    c=cmd('add',groups['preference'],True);c.add_argument('--rule');c.add_argument('--quote');c.add_argument('--platform',action='append');c.add_argument('--purpose',action='append')
    c.add_argument('--replaces');c.add_argument('--no-personalization',action='store_true');c.add_argument('--no-public',action='store_true');c.add_argument('--input');via(c)
    c=cmd('list',groups['preference']);c.add_argument('--all',action='store_true')
    c=cmd('update',groups['consent'],True);c.add_argument('--target',action='append',default=[]);c.add_argument('--session-id');c.add_argument('--with-facts',action='store_true')
    c.add_argument('--quote');c.add_argument('--personalization',choices=['yes','no']);c.add_argument('--public',choices=['yes','no']);c.add_argument('--input');via(c)
    c=cmd('show',groups['consent']);c.add_argument('--target',action='append',default=[])
    for name in ('start','options','select','brief','add-version','review'):
        c=cmd(name,groups['workflow'],True)
        if name!='start':c.add_argument('--task-id',required=True)
        if name!='select':c.add_argument('--input',required=True)
        if name in ('options','select'):c.add_argument('--stage',required=True)
        if name=='select':c.add_argument('--option-id',required=True);c.add_argument('--confirmation-event')
        if name=='review':c.add_argument('--version-id',required=True)
    import knowledge_source
    for name in ('index','search','register','read','ingest','bundle','sync','sync-status')+(('library-status',) if knowledge_source.LOCAL else ()):
        c=cmd(name,groups['knowledge'],name in ('register','read','ingest'))
        if name in ('register','ingest'):c.add_argument('--input',required=True)
        if name=='sync':c.add_argument('--max-documents',type=int,default=20);c.add_argument('--refresh',action='store_true');c.add_argument('--consent-ref')
        if name=='read':c.add_argument('--source-id');c.add_argument('--locator');c.add_argument('--used-for');c.add_argument('--input',help='一次读几处：{"reads":[{"source_id":…,"locator":…,"used_for":…}]}，最多10条，一次提交')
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
        import knowledge_source
        return knowledge_source.connection(a.action,a.workspace,getattr(a,'evidence_id',None))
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
        if a.action=='append-turn':return m.append_turn(a.workspace,a.expected,read_json(a.input),a.via)
        if a.action=='transition':return m.transition(a.workspace,a.expected,a.session_id,**read_json(a.input))
    if a.command=='profile':
        import profile_service as m
        if a.action=='build':return m.build(a.workspace,a.expected)
        return m.append(a.workspace,a.expected,a.collection,read_json(a.input))
    if a.command=='positioning':
        from profile_service import confirm_positioning
        return confirm_positioning(a.workspace,a.expected,a.id,a.confirmation_event)
    if a.command=='inbox':
        import inbox_service as m
        if a.action=='add':return m.add(a.workspace,a.text,a.target)
        return m.listing(a.workspace,a.status) if a.action=='list' else m.done(a.workspace,a.id)
    if a.command=='saves':
        import saves_service as m
        if a.action=='list':return m.listing(a.workspace,a.query,a.tag,a.platform,a.all,a.limit)
        if a.action=='show':return m.show(a.workspace,a.id)
        data=read_json(a.input) if a.input else {}
        for key,value in (('text',a.text),('gist',a.gist),('tags',a.tag),('platform',a.platform),('origin',a.origin),('author_or_owner',a.author),('access_mode',a.access_mode),('viewed_scope',a.viewed_scope),('quote',a.quote),('via',a.via)):
            if value is not None:data[key]=value
        return m.add(a.workspace,a.expected,data)
    if a.command=='modules':
        import modules_service as m
        return m.listing()
    if a.command=='flow':
        import flow_service as m
        if a.action=='list':return m.listing(a.workspace,a.all)
        if a.action=='show':return m.show(a.workspace,a.id,a.all_versions)
        if a.action=='start':return m.start(a.workspace,a.expected,dict(module=a.module,title=a.title,rhythm=a.rhythm,quote=a.quote,via=a.via,task_id=a.task_id,stations=a.station,platform=a.platform,purpose=a.purpose))
        if a.action=='save-station':return m.save_station(a.workspace,a.expected,a.id,a.station,read_json(a.input))
        if a.action=='advance':return m.advance(a.workspace,a.expected,a.id,a.to)
        if a.action=='wait':return m.wait(a.workspace,a.expected,a.id,a.clear)
        if a.action=='link':return m.link(a.workspace,a.expected,a.id,a.task_id,a.version_id)
        return m.end(a.workspace,a.expected,a.id,a.abandon)
    if a.command=='candidates':
        import candidates_service as m
        if a.action=='show':return m.show(a.workspace,a.id)
        if a.action=='keep':return m.keep(a.workspace,a.group,a.item,a.remove)
        if a.action=='save':return m.save(a.workspace,a.expected,a.flow,a.station,read_json(a.input),a.replaces)
        if a.action=='select':return m.select(a.workspace,a.expected,a.group,a.item,a.delegate,a.none,a.quote,a.via)
        if a.action=='reopen':return m.reopen(a.workspace,a.expected,a.group,a.quote,a.via)
        if a.action=='promote':return m.promote(a.workspace,a.expected,a.group,a.task,a.stage,a.item,a.field,a.quote,a.via)
        return m.merge(a.workspace,a.expected,a.group,a.item,a.version_id)
    if a.command=='platform':
        import platform_service as m
        if a.action=='list':return m.listing(a.workspace)
        if a.action=='show':return m.show(a.workspace,a.platform,a.all_versions)
        if a.action=='init':return m.init(a.workspace,a.platform)
        return m.save(a.workspace,a.expected,a.platform,read_json(a.input),a.quote,a.via)
    if a.command=='preference':
        import profile_service as m
        if a.action=='list':return m.list_preferences(a.workspace,a.all)
        data=read_json(a.input) if a.input else {}
        for key,value in (('rule',a.rule),('quote',a.quote),('platform',a.platform),('purpose',a.purpose),('replaces',a.replaces),('via',a.via)):
            if value is not None:data[key]=value
        if a.no_personalization:data['use_for_personalization']=False
        if a.no_public:data['use_in_public_content']=False
        return m.add_preference(a.workspace,a.expected,data)
    if a.command=='consent':
        import profile_service as m
        if a.action=='show':return m.show_consent(a.workspace,a.target)
        data=read_json(a.input) if a.input else {}
        if a.target:data['targets']=a.target
        for key,value in (('session_id',a.session_id),('quote',a.quote),('with_facts',a.with_facts or None),('via',a.via)):
            if value is not None:data[key]=value
        for key,value in (('use_for_personalization',a.personalization),('use_in_public_content',a.public)):
            if value is not None:data[key]=value=='yes'
        return m.update_consent(a.workspace,a.expected,data)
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
            import knowledge_source
            return knowledge_source.sync(a.action,a.workspace,getattr(a,'max_documents',20),getattr(a,'refresh',False),getattr(a,'consent_ref',None))
        if a.action=='index':return m.index(a.workspace)
        if a.action=='search':return m.search(a.task_type,a.platform,a.query,a.limit,a.workspace)
        if a.action=='read':
            if a.input:
                require(not (a.source_id or a.locator or a.used_for),'--input 和 --source-id/--locator/--used-for 二选一')
                data=read_json(a.input);require(isinstance(data,dict) and set(data)=={'reads'},'--input 写成 {"reads":[...]}')
                return m.read_many(a.workspace,a.expected,data['reads'])
            require(a.source_id and a.locator and a.used_for,'knowledge read 要写 --source-id、--locator、--used-for；一次读几处用 --input')
            return m.read(a.workspace,a.expected,a.source_id,a.locator,a.used_for)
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

def failure(e):
    """The JSON error a command prints, with its exit code."""
    if isinstance(e,WorkbenchError):return dict(ok=False,error=str(e),exit_code=e.code)
    if isinstance(e,(KeyError,TypeError,AttributeError,UnicodeError)):return dict(ok=False,error='输入字段缺失或类型不正确；请查看schemas与命令示例',exit_code=2)
    if isinstance(e,ValueError):return dict(ok=False,error='输入格式或日期不正确',exit_code=2)
    return dict(ok=False,error='文件操作失败；未报告保存成功。请status或repair核对',exit_code=5)

# Commands a batch may run: they only read (a read may refresh the rebuildable verification note, nothing else).
READ_ONLY={('status',None),('context',None),('consent','show'),('preference','list'),('inbox','list'),('saves','list'),('saves','show'),
           ('platform','list'),('platform','show'),('platform','init'),('flow','list'),('flow','show'),('candidates','show'),('modules','list'),
           ('learning','list'),('artifact','validate'),('knowledge','sync-status'),('knowledge','library-status'),('connection','status'),('tools','title'),('tools','duration')}

def batch(workspace,path):
    """Run several read-only commands in one process: the workspace is loaded and checked once. Each call is an argument list without --workspace; each result stands alone, so one failing call does not hide the others."""
    import state_service
    calls=read_json(path).get('calls')
    require(isinstance(calls,list) and 0<len(calls)<=50 and all(isinstance(c,list) and c and all(isinstance(x,str) for x in c) for c in calls),'batch 输入是 {"calls":[["status"],["inbox","list","--status","pending"],...]}，1到50条，每条是参数字符串列表')
    results=[];state_service._MEMO={}
    try:
        for argv in calls:
            require('--workspace' not in argv,'batch 里的命令不写 --workspace，统一用 batch 的 --workspace')
            try:
                try:args=parser().parse_args([*argv,'--workspace',workspace] if argv[0] not in ('tools',) else argv)
                except SystemExit:raise WorkbenchError('参数不对：'+' '.join(argv),2) from None
                key=(args.command,getattr(args,'action',None))
                require(key in READ_ONLY,'batch 只能跑只读命令：'+' '.join(argv[:2]),2)
                results.append(dict(ok=True,result=run(args)))
            except (WorkbenchError,KeyError,TypeError,AttributeError,UnicodeError,ValueError,OSError) as e:
                results.append(failure(e))
    finally:
        state_service._MEMO=None
    return dict(results=results)

def main():
    args=parser().parse_args([x for x in sys.argv[1:] if x!='--json'])
    try:
        result=batch(args.workspace,args.input) if args.command=='batch' else run(args)
        if args.command=='doctor' and not result['local_ok'] and result.get('edition')=='local':
            print(json.dumps(result,ensure_ascii=False,indent=2),file=sys.stderr);return 5
        if args.command=='connection' and args.action=='check' and result.get('mode')!='bundled_local' and not result['connected']:
            result['exit_code']=4
            print(json.dumps(result,ensure_ascii=False,indent=2),file=sys.stderr);return 4
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (WorkbenchError,KeyError,TypeError,AttributeError,UnicodeError,ValueError,OSError) as e:
        out=failure(e);print(json.dumps(out,ensure_ascii=False),file=sys.stderr);return out['exit_code']

if __name__=='__main__':sys.exit(main())

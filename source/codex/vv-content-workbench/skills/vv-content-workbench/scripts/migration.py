"""Old records -> current schema: dry run, one new snapshot, automatic rollback on failure and controlled manual rollback."""
import copy
import re
import shutil
from common import *
from state_service import blank,read_records,workspace,derive,validate_files,FOLDERS,event
from schemas import validate,LISTS,CURRENT_VERSION

JOURNAL='.transactions/migration.json'
LEGACY_BACKUP='backups/migration-v01'

def safe_permission():
    return dict(store_allowed=True,use_for_personalization=False,use_in_public_content=False,consent_event_id=None)

def convert(old):
    original=copy.deepcopy(old);old=copy.deepcopy(old);used=set();id_map=[]
    def migrate_id(value,scope):
        candidate=value if isinstance(value,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,99}',value) and value not in used else 'MIG-'+digest(scope+':'+str(value))[:24]
        require(candidate not in used,'旧档存在不可消解的重复ID')
        used.add(candidate)
        if candidate!=value:id_map.append(dict(scope=scope,original_id=value,migrated_id=candidate))
        return candidate
    for collection in ('facts','preferences','references'):
        for row in old.get(collection,[]):row['id']=migrate_id(row['id'],collection)
    for t in old.get('tasks',[]):
        task_original=t['id'];t['id']=migrate_id(t['id'],'task')
        mapping={}
        for v in t.get('versions',[]):
            prior=v['id'];v['id']=migrate_id(prior,'task:'+str(task_original)+':version');mapping[prior]=v['id']
        for key in ('selected_version','published_version'):
            if t.get(key):t[key]=mapping.get(t[key],t[key])
        if not isinstance(t.get('content_id'),str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,99}',t['content_id']):t['content_id']='CONTENT-'+digest(str(task_original))[:24]
    state=blank(old['learner_id'],old['synthetic'])
    # Entire legacy object stays read-only for fidelity, including unknown fields.
    state['extensions']['legacy_v01']=original
    state['extensions']['migration_id_map']=id_map
    for f in old.get('facts',[]):
        require(type(f) is dict and f.get('id'),'旧事实结构无效')
        eid=migrate_id('LEGACY-'+digest('fact:'+f['id'])[:24],'legacy-evidence')
        text=f.get('text') or '[旧记录缺少正文，待本人补充]'
        body=json.dumps(f,ensure_ascii=False,sort_keys=True)
        e=dict(evidence_id=eid,source_type='personal',source_id=f['id'],snapshot_ref='evidence/'+eid+'.txt',locator='legacy_v01/facts/'+f['id'],excerpt=body,content_hash=digest(body),accessed_at=now(),access_mode='legacy',verification_state='legacy_unverified',permitted_uses=['analysis'],used_for='保留旧事实来源；不可作为新公开稿已核验证据',receipt_ref='receipts/read-'+eid+'.json',origin=None,published_at=None,source_version='0.1',low_trust=True,extensions={})
        state['evidence'].append(e)
        section=f.get('section','经历与能力')
        if section not in state['profile_sections']: section='经历与能力'
        status=f.get('status','self_reported');status='inferred' if status=='pending' else status
        if status not in ('confirmed','self_reported','inferred','disputed','superseded','retracted'):status='self_reported'
        state['facts'].append(dict(id=f['id'],kind='experience',section=section,text=text,status=status,source_refs=[eid],valid_from=None,valid_to=None,permissions=safe_permission(),previous_id=None,extensions=dict(legacy=f)))
    for p in old.get('preferences',[]):
        # Old active preference remains available in legacy view, but cannot gain new consent.
        eid=migrate_id('LEGACY-'+digest('preference:'+p['id'])[:24],'legacy-evidence');body=json.dumps(p,ensure_ascii=False,sort_keys=True)
        state['evidence'].append(dict(evidence_id=eid,source_type='personal',source_id=p['id'],snapshot_ref='evidence/'+eid+'.txt',locator='legacy_v01/preferences/'+p['id'],excerpt=body,content_hash=digest(body),accessed_at=now(),access_mode='legacy',verification_state='legacy_unverified',permitted_uses=['analysis'],used_for='保留旧偏好，公开权限待确认',receipt_ref='receipts/read-'+eid+'.json',origin=None,published_at=None,source_version='0.1',low_trust=True,extensions={}))
        state['preferences'].append(dict(id=p['id'],platform=p.get('platform','*'),purpose=p.get('purpose','*'),rule=p.get('rule','[待补充]'),kind=p.get('kind') if p.get('kind') in ('explicit','inferred') else 'inferred',status='pending',source_refs=[eid],confirmation_ref=None,reference_id=None,replaces=None,created_at=now(),permissions=safe_permission(),extensions=dict(legacy=p)))
    for r in old.get('references',[]):
        state['references'].append(dict(id=r['id'],title=r.get('title') or r.get('name') or '旧参考资料',path=None,origin=r.get('url') or None,author_or_owner='旧档未核验',permission_basis='原0.1记录保留；授权需核对',platform=r.get('platform') or '*',topic_tags=[],source_version='legacy-0.1',created_at=now(),enabled=False,permissions=safe_permission(),extensions=dict(legacy=r)))
    for old_task in old.get('tasks',[]):
        t=dict(id=old_task['id'],content_id=old_task.get('content_id',uid('CONTENT')),task_type='writing',mode=None,platform=old_task.get('platform','unknown'),purpose=old_task.get('purpose','unknown'),state='review_pending',source_profile_revision=0,positioning_id=None,selected_refs=dict(topic_id=None,hook_id=None,positioning_id=None,brief_version_id=None),brief_ref=None,versions=[],topics=[],hooks=[],briefs=[],requires_revalidation=True,quality_state='needs_semantic_review',selected_version=old_task.get('selected_version'),published_version=old_task.get('published_version'),extensions=dict(legacy=old_task))
        for v in old_task.get('versions',[]):
            text=v.get('text') or '[旧稿无正文]';vid=v['id']
            t['versions'].append(dict(id=vid,created_at=now(),parent_version_id=t['versions'][-1]['id'] if t['versions'] else None,text=text,text_ref='artifacts/'+vid+'.txt',artifact_refs=[],claim_refs=[],claims=[],evidence_refs=[],preference_ids=[],task_override=v.get('task_override',{}),validation_receipt=None,segments=[dict(id=uid('SEG'),text=text)],shots=[],brief_id=None,selected_refs=copy.deepcopy(t['selected_refs']),extensions=dict(legacy=v)))
        state['tasks'].append(t)
    state['revision']=old['revision']+1;state['parent_hash']=digest(original)
    event(state,'system','SYSTEM','migrate',details=dict(from_schema='0.1',to_schema=CURRENT_VERSION,legacy_sources='unverified'))
    derive(state);validate(state)
    return state

def migrate_legacy(root,old,apply=False,fail_at=None):
    candidate=convert(old)
    preview=dict(dry_run=not apply,from_schema='0.1',to_schema=CURRENT_VERSION,learner_id=old['learner_id'],old_revision=old['revision'],new_revision=candidate['revision'],facts=len(candidate['facts']),preferences=len(candidate['preferences']),tasks=len(candidate['tasks']),identifier_mappings=candidate['extensions']['migration_id_map'],warnings=['旧原话不存在时不补编','旧来源legacy_unverified','公开与个性化权限待确认','旧未知字段及采访摘要保留于只读extensions.legacy_v01；不伪装成新采访','旧ID符合新约束且不冲突时保持；其余显式映射，原ID完整保留在legacy与映射表'],backup=LEGACY_BACKUP,rollback='migrate --rollback --confirm')
    if not apply: return preview
    with locked(root):
        require(read_records(child(root,'records'))==old,'迁移期间资料已变化',3)
        require(not child(root,'.privacy-tombstones.json').exists(),'已有隐私清除记录，禁止从旧档恢复',6)
        backup=child(root,preview['backup'])
        if backup.exists():
            require(read_records(backup/'records')==old,'已有备份不对应当前旧档；停止复用',5)
            require(read_json(backup/'.vv-workbench.json')['learner_id']==old['learner_id'],'备份学员不一致',5)
        else:
            backup.mkdir(parents=True)
            shutil.copytree(child(root,'records'),backup/'records')
            shutil.copy2(child(root,'.vv-workbench.json'),backup/'.vv-workbench.json')
        for folder in FOLDERS:child(root,folder).mkdir(exist_ok=True)
        journal=child(root,JOURNAL)
        write_json(journal,dict(old_revision=old['revision'],backup=preview['backup'],phase='prepared'))
        destination=child(root,f"records/rev_{candidate['revision']:06d}.json")
        try:
            for e in candidate['evidence']:
                previous_receipt=child(root,e['receipt_ref'])
                if previous_receipt.exists():
                    prior=read_json(previous_receipt)
                    require(all(prior.get(k)==e[k] for k in ('evidence_id','source_id','content_hash','access_mode','verification_state')),'旧迁移回执与本次源内容不同',5)
                    e['accessed_at']=prior['accessed_at']
                write_bytes(child(root,e['snapshot_ref']),e['excerpt'].encode('utf-8'),True)
                write_json(child(root,e['receipt_ref']),{k:e[k] for k in ('evidence_id','source_id','content_hash','accessed_at','access_mode','verification_state')},True)
            for t in candidate['tasks']:
                for v in t['versions']:write_bytes(child(root,v['text_ref']),v['text'].encode('utf-8'),True)
            validate(candidate);validate_files(root,candidate)
            if fail_at=='before_commit': raise OSError('synthetic migration fault')
            write_json(destination,candidate,True)
            if fail_at=='after_commit': raise OSError('synthetic migration fault')
            config=read_json(child(root,'.vv-workbench.json'));config['format_version']=CURRENT_VERSION;write_json(child(root,'.vv-workbench.json'),config)
            _,_,saved=workspace(root);require(saved==candidate,'迁移读回不一致',5)
            journal.unlink()
        except Exception:
            destination.unlink(missing_ok=True)
            shutil.copy2(backup/'.vv-workbench.json',child(root,'.vv-workbench.json'))
            raise
    return {**preview,'dry_run':False,'readback_ok':True}

def missing_collections(state):
    return [k for k in LISTS if k not in state]

def upgrade(old,backup):
    """0.2 -> current (also a current record written before a collection was added). Existing rows are carried over untouched; the only additions are empty new collections, the version stamp and one migrate event."""
    state=copy.deepcopy(old);added=missing_collections(old)
    for key in added:state[key]=[]
    state['schema_version']=CURRENT_VERSION
    state['revision']=old['revision']+1;state['parent_hash']=digest(old);state['updated_at']=now()
    event(state,'system','SYSTEM','migrate',details=dict(from_schema=old['schema_version'],to_schema=CURRENT_VERSION,added_collections=added,backup=backup,existing_records_rewritten=False))
    stamped=('schema_version','revision','parent_hash','updated_at','change_log')
    require(all(state[k]==old[k] for k in old if k not in stamped) and state['change_log'][:-1]==old['change_log'],'迁移不得改写原有记录',5)
    validate(state)
    return state

def record_hashes(root):
    return {p.name:digest(p.read_bytes()) for p in sorted(child(root,'records').glob('rev_*.json'))}

def migrate_upgrade(root,old,apply=False,fail_at=None):
    version=old['schema_version'];added=missing_collections(old)
    backup=f"backups/migration-v{version}-rev{old['revision']:06d}"
    candidate=upgrade(old,backup)
    destination=child(root,f"records/rev_{candidate['revision']:06d}.json")
    folders=[f for f in FOLDERS if not child(root,f).exists()]
    preview=dict(dry_run=not apply,from_schema=version,to_schema=CURRENT_VERSION,learner_id=old['learner_id'],old_revision=old['revision'],new_revision=candidate['revision'],
                 will_add=dict(snapshot='records/'+destination.name,collections=added,folders=folders),
                 kept_unchanged={k:len(old[k]) for k in LISTS if k in old},
                 steps=['备份 records 和工作区标记到 '+backup,'追加一份新快照 records/'+destination.name+'（数据格式'+CURRENT_VERSION+'）；旧快照文件不改写','新增空集合：'+('、'.join(added) or '无'),'工作区标记 format_version 改为 '+CURRENT_VERSION,'读回校验；任何一步失败都自动回滚到迁移前状态'],
                 warnings=['原话、事实、偏好、稿件等原有记录和哈希保持不变；授权不会被放宽','迁移后数据格式'+version+'的旧版引擎读不了这个工作区；要退回旧版先运行 migrate --rollback --confirm'],
                 backup=backup,rollback='migrate --rollback --confirm')
    if not apply:return preview
    with locked(root):
        require(read_records(child(root,'records'))==old,'迁移期间资料已变化',3)
        require(not child(root,'.privacy-pending.json').exists(),'隐私清除未完成；先运行 privacy resume',5)
        marker=child(root,'.vv-workbench.json');marker_before=marker.read_bytes();before=record_hashes(root)
        store=child(root,backup);journal=child(root,JOURNAL);made_backup=False;made_folders=[]
        try:
            if store.exists():
                require(read_records(store/'records')==old and read_json(store/'.vv-workbench.json').get('learner_id')==old['learner_id'],'已有备份不对应当前旧档；停止复用',5)
            else:
                made_backup=True;store.mkdir(parents=True)
                shutil.copytree(child(root,'records'),store/'records');shutil.copy2(marker,store/'.vv-workbench.json')
            for folder in FOLDERS:
                target=child(root,folder)
                if not target.exists():target.mkdir();made_folders.append(target)
            write_json(journal,dict(old_revision=old['revision'],backup=backup,phase='prepared'))
            validate_files(root,candidate)
            if fail_at=='before_commit':raise OSError('synthetic migration fault')
            require(not destination.exists(),'目标快照已存在',5)
            write_json(destination,candidate)
            if fail_at=='after_commit':raise OSError('synthetic migration fault')
            config=read_json(marker);config['format_version']=CURRENT_VERSION;write_json(marker,config)
            if fail_at=='after_marker':raise OSError('synthetic migration fault')
            _,_,saved=workspace(root);require(saved==candidate,'迁移读回不一致',5)
            after=record_hashes(root);after.pop(destination.name)
            require(after==before,'旧快照文件在迁移中发生变化',5)
            journal.unlink()
        except Exception as error:
            # Automatic rollback: drop the new snapshot, put the marker back byte for byte, remove what this attempt created.
            destination.unlink(missing_ok=True);write_bytes(marker,marker_before);journal.unlink(missing_ok=True)
            for target in reversed(made_folders):
                if not any(target.iterdir()):target.rmdir()
            if made_backup and store.exists():shutil.rmtree(no_links(store))
            restored=record_hashes(root)==before and read_records(child(root,'records'))==old
            reason=str(error) if isinstance(error,WorkbenchError) else type(error).__name__
            if restored:raise WorkbenchError(f"迁移失败，已自动回滚到迁移前状态（第{old['revision']}版，数据格式{version}），原有记录未改动。原因：{reason}",5) from None
            raise WorkbenchError('迁移失败且自动回滚未能确认完成；保留现场，请运行 repair 诊断。原因：'+reason,5) from None
    return {**preview,'dry_run':False,'readback_ok':True,'old_snapshots_unchanged':True}

def finish_marker(root):
    """A current record whose marker or journal lagged behind (the process ended after the snapshot was written): bring the marker in line and drop the journal."""
    with locked(root):
        marker=child(root,'.vv-workbench.json');config=read_json(marker)
        if config.get('format_version')!=CURRENT_VERSION:config['format_version']=CURRENT_VERSION;write_json(marker,config)
        child(root,JOURNAL).unlink(missing_ok=True)

def migrate(path,apply=False,fail_at=None):
    root=workspace_root(path);old=read_records(child(root,'records'));version=old.get('schema_version')
    if version==CURRENT_VERSION and not missing_collections(old):
        if apply:finish_marker(root)
        return dict(already_migrated=True,schema_version=CURRENT_VERSION,revision=old['revision'])
    if version=='0.1':return migrate_legacy(root,old,apply,fail_at)
    require(version in ('0.2',CURRENT_VERSION),f'不支持的数据格式{version}；本版本只能把0.1、0.2迁移到{CURRENT_VERSION}',6)
    return migrate_upgrade(root,old,apply,fail_at)

def rollback(path,confirm=False):
    root=workspace_root(path)
    require(confirm,'回滚需要--confirm；会保留当前快照到受控备份',6)
    try:current=read_records(child(root,'records'))
    except WorkbenchError:current=None
    if current is None:
        # Damaged chain: fall back to the newest controlled backup.
        later=sorted(p.name for p in child(root,'backups').glob('migration-v0.*-rev*')) if child(root,'backups').exists() else []
        relative='backups/'+later[-1] if later else LEGACY_BACKUP
    else:
        events=[e for e in current.get('change_log',[]) if e.get('action')=='migrate'] if current.get('schema_version')==CURRENT_VERSION else []
        relative=(events[-1]['details'].get('backup') or LEGACY_BACKUP) if events else LEGACY_BACKUP
    tomb=child(root,'.privacy-tombstones.json')
    if tomb.exists():
        # A 0.1 backup cannot be checked by ID; a later backup may be restored only if it holds none of the purged objects.
        require(relative!=LEGACY_BACKUP and child(root,relative).exists(),'已有清除清单；禁止旧备份复活已清除对象',6)
        from privacy import strings
        purged=set(read_json(tomb)['object_ids'])
        require(not any(strings(read_json(p))&purged for p in sorted(child(root,relative+'/records').glob('rev_*.json'))),'已有清除清单；禁止旧备份复活已清除对象',6)
    require(current is None or current.get('schema_version')==CURRENT_VERSION,'当前数据格式不是本版本迁移后的结果，没有可回滚的迁移；不会再往更早的备份回退',6)
    backup=child(root,relative);require(backup.exists(),'没有受控迁移备份',5)
    with locked(root):
        destination=child(root,'backups/pre-rollback-'+uid('B'))
        shutil.copytree(child(root,'records'),destination/'records')
        # Targets are confined and checked before recursive operations.
        current=child(root,'records');shutil.rmtree(current);shutil.copytree(backup/'records',current)
        shutil.copy2(backup/'.vv-workbench.json',child(root,'.vv-workbench.json'))
        child(root,JOURNAL).unlink(missing_ok=True)
    restored=read_records(child(root,'records'))
    return dict(rolled_back=True,revision=restored['revision'],schema_version=restored.get('schema_version'),restored_from=relative,preserved_current=str(destination))

"""0.1 -> 0.2 dry run, atomic new snapshot and controlled rollback."""
import copy
import re
import shutil
from common import *
from state_service import blank,read_records,workspace,derive,validate_files,FOLDERS,event
from schemas import validate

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
    event(state,'system','SYSTEM','migrate',details=dict(from_schema='0.1',to_schema='0.2',legacy_sources='unverified'))
    derive(state);validate(state)
    return state

def migrate(path,apply=False,fail_at=None):
    root=workspace_root(path);old=read_records(child(root,'records'))
    if old.get('schema_version')=='0.2': return dict(already_migrated=True,revision=old['revision'])
    require(old.get('schema_version')=='0.1','只支持0.1→0.2')
    candidate=convert(old)
    preview=dict(dry_run=not apply,from_schema='0.1',to_schema='0.2',learner_id=old['learner_id'],old_revision=old['revision'],new_revision=candidate['revision'],facts=len(candidate['facts']),preferences=len(candidate['preferences']),tasks=len(candidate['tasks']),identifier_mappings=candidate['extensions']['migration_id_map'],warnings=['旧原话不存在时不补编','旧来源legacy_unverified','公开与个性化权限待确认','旧未知字段及采访摘要保留于只读extensions.legacy_v01；不伪装成新采访','旧ID符合新约束且不冲突时保持；其余显式映射，原ID完整保留在legacy与映射表'],backup='backups/migration-v01',rollback='migrate --rollback')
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
        journal=child(root,'.transactions/migration.json')
        write_json(journal,dict(old_revision=old['revision'],backup=preview['backup'],phase='prepared'),True)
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
            config=read_json(child(root,'.vv-workbench.json'));config['format_version']='0.2';write_json(child(root,'.vv-workbench.json'),config)
            _,_,saved=workspace(root);require(saved==candidate,'迁移读回不一致',5)
            journal.unlink()
        except Exception:
            destination.unlink(missing_ok=True)
            shutil.copy2(backup/'.vv-workbench.json',child(root,'.vv-workbench.json'))
            raise
    return {**preview,'dry_run':False,'readback_ok':True}

def rollback(path,confirm=False):
    root=workspace_root(path)
    require(confirm,'回滚需要--confirm；会保留当前快照到受控备份',6)
    require(not child(root,'.privacy-tombstones.json').exists(),'已有清除清单；禁止旧备份复活已清除对象',6)
    backup=child(root,'backups/migration-v01');require(backup.exists(),'没有受控迁移备份',5)
    with locked(root):
        destination=child(root,'backups/pre-rollback-'+uid('B'))
        shutil.copytree(child(root,'records'),destination/'records')
        # Targets are confined and checked before recursive operations.
        current=child(root,'records');shutil.rmtree(current);shutil.copytree(backup/'records',current)
        shutil.copy2(backup/'.vv-workbench.json',child(root,'.vv-workbench.json'))
        child(root,'.transactions/migration.json').unlink(missing_ok=True)
    return dict(rolled_back=True,revision=read_records(child(root,'records'))['revision'],preserved_current=str(destination))

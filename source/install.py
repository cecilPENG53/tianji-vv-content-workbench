"""VV portable installer: verified whitelist, staged switch, explicit upgrade."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
sys.dont_write_bytecode=True
NAME='vv-content-workbench'
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'codex'/NAME/'skills'/NAME
sys.path.insert(0,str(SOURCE/'scripts'))
from common import require,child,no_links,write_json,read_json,WorkbenchError

def verified_files(source):
    source=no_links(source).resolve();manifest=read_json(child(source,'package-manifest.json'))
    require(manifest['name']==NAME,'安装包名称不正确')
    entries=manifest['files'];listed=[r['path'] for r in entries]
    require(len(set(listed))==len(listed),'清单路径重复')
    actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    require(actual==set(listed)|{'package-manifest.json'},'目录含清单外文件或缺失文件；停止安装')
    for row in entries:
        p=child(source,row['path']);require(hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'文件校验失败：'+row['path'],5)
    return manifest

def copy_verified(source,destination):
    manifest=verified_files(source);destination.mkdir(parents=True)
    for name in [r['path'] for r in manifest['files']]+['package-manifest.json']:
        target=child(destination,name);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(child(source,name),target)
    verified_files(destination)

def run_cli(source,args):
    r=subprocess.run([sys.executable,'-B','-X','utf8',str(source/'scripts/workbench.py'),*args],capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    require(r.returncode==0,'工作区操作失败；原资料保留。详情：'+(r.stderr.strip() or r.stdout.strip()),r.returncode if r.returncode in range(2,7) else 5)
    return json.loads(r.stdout)

def install(profile,workspace,upgrade=False,apply_migration=False,fail_at=None):
    profile=no_links(Path(profile).expanduser()).resolve();workspace=no_links(Path(workspace).expanduser()).resolve()
    target=child(profile,'.agents/skills/'+NAME)
    require(not workspace.is_relative_to(target) and not target.is_relative_to(workspace),'个人工作区与安装目录必须分开',4)
    require(not workspace.is_relative_to(SOURCE),'不能将资料写入安装包',4)
    manifest=verified_files(SOURCE);same=False
    if target.exists():
        current=verified_files(target)
        same=current==manifest
        require(same or upgrade,'已有不同版本；使用--upgrade显式升级，个人资料独立保留',6)
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=child(target.parent,NAME+'.stage-'+uuid.uuid4().hex[:10])
    backup=child(profile,'.agents/vv-content-workbench-backups/'+NAME+'.previous-'+uuid.uuid4().hex[:10])
    migration_applied=False;old_moved=False;new_moved=False
    try:
        copy_verified(SOURCE,stage)
        marker=child(workspace,'.vv-workbench.json')
        if marker.exists():
            from state_service import read_records
            state=read_records(child(workspace,'records'))
            if state['schema_version']=='0.1':
                preview=run_cli(stage,['migrate','--workspace',str(workspace),'--dry-run'])
                if not apply_migration:return dict(installed=False,requires_migration=True,preview=preview,next_action='查看预览后添加--upgrade --apply-migration')
                run_cli(stage,['migrate','--workspace',str(workspace),'--apply']);migration_applied=True
            init=run_cli(stage,['init','--workspace',str(workspace)])
        else:init=run_cli(stage,['init','--workspace',str(workspace)])
        connection=run_cli(stage,['connection','setup','--workspace',str(workspace)])
        check=run_cli(stage,['doctor','--workspace',str(workspace)])
        require(check['local_ok'],'新版本本地doctor未通过',5)
        if same:return dict(installed=True,existing_preserved=True,skill_path=str(target),workspace=str(workspace),initialization=init,external_library=connection)
        if target.exists():
            backup.parent.mkdir(parents=True,exist_ok=True)
            os.replace(target,backup);old_moved=True
        if fail_at=='switch':raise OSError('synthetic switch failure')
        os.replace(stage,target);new_moved=True
        verified_files(target)
        return dict(installed=True,version=manifest['version'],skill_path=str(target),workspace=str(workspace),initialization=init,external_library=connection,previous_install=str(backup) if old_moved else None,next_action='在Codex打开工作区，显式调用 $vv-content-workbench；首次使用先完成固定飞书知识库授权和正文验证，也可明确暂缓。本地安装完成不代表远程已连接。WorkBuddy请导入独立技能ZIP')
    except Exception:
        if new_moved and target.exists():shutil.rmtree(no_links(target))
        if old_moved and backup.exists():os.replace(backup,target)
        if migration_applied:
            run_cli(SOURCE,['migrate','--workspace',str(workspace),'--rollback','--confirm'])
        raise
    finally:
        if stage.exists():shutil.rmtree(no_links(stage))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile-root',default=str(Path.home()));p.add_argument('--workspace');p.add_argument('--upgrade',action='store_true');p.add_argument('--apply-migration',action='store_true');a=p.parse_args()
    try:
        result=install(a.profile_root,a.workspace or str(Path(a.profile_root)/'Documents/VV-Content-Workbench'),a.upgrade,a.apply_migration)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result.get('installed') else 6
    except WorkbenchError as e:print(json.dumps(dict(installed=False,error=str(e)),ensure_ascii=False),file=sys.stderr);return e.code
    except OSError:print(json.dumps(dict(installed=False,error='安装文件切换失败，已尝试恢复原安装；运行repair核对工作区'),ensure_ascii=False),file=sys.stderr);return 5

if __name__=='__main__':sys.exit(main())

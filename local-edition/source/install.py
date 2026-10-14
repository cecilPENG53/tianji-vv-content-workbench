"""VV portable installer: environment check, verified whitelist, staged switch, Codex and Claude Code targets."""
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
NAME='vv-content-workbench-local'
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'codex'/NAME/'skills'/NAME
sys.path.insert(0,str(SOURCE/'scripts'))
from common import require,child,no_links,write_json,read_json,WorkbenchError

# Each host keeps personal skills in its own folder; backups stay outside skills so they are not loaded twice.
HOSTS={'codex':dict(label='Codex',skills='.agents/skills',backups='.agents/vv-content-workbench-backups',
                    markers=('.codex','.agents'),commands=('codex',),invoke='$'+NAME,
                    download='https://developers.openai.com/codex'),
       'claude':dict(label='Claude Code',skills='.claude/skills',backups='.claude/vv-content-workbench-backups',
                     markers=('.claude',),commands=('claude',),invoke='/'+NAME,
                     download='https://claude.com/download')}
NEED_FREE_BYTES=300*1024*1024

def detect_hosts(profile):
    """Which AI hosts this profile already uses; neither found means install to both and say so."""
    found={k:any((profile/m).is_dir() for m in h['markers']) or any(shutil.which(c) for c in h['commands']) for k,h in HOSTS.items()}
    chosen=[k for k,v in found.items() if v] or list(HOSTS)
    return found,chosen

def writable(folder):
    try:
        folder.mkdir(parents=True,exist_ok=True);probe=folder/('.vv-write-test-'+uuid.uuid4().hex[:8])
        probe.write_bytes(b'ok');probe.unlink();return True
    except OSError:return False

def environment(profile,workspace,hosts):
    """Pre-install check. Python itself is checked by the double-click script before this runs."""
    found,_=detect_hosts(profile);checks=[]
    def add(key,label,ok,detail,fix=None):checks.append(dict(key=key,label=label,ok=bool(ok),detail=detail,fix=fix))
    add('python','Python 3.10+',sys.version_info>=(3,10),sys.executable+' '+sys.version.split()[0])
    try:manifest=verified_files(SOURCE);add('package','安装包完整',True,f"{len(manifest['files'])} 个文件校验通过")
    except WorkbenchError as e:add('package','安装包完整',False,str(e),'重新完整解压安装包后再双击安装')
    existing=next(p for p in (profile,*profile.parents) if p.exists())
    free=shutil.disk_usage(existing).free
    add('disk','磁盘空间',free>=NEED_FREE_BYTES,f'可用 {free//1024//1024} MB，需要约 {NEED_FREE_BYTES//1024//1024} MB','清理磁盘后重试')
    longest=max((len(str(profile/HOSTS[h]['skills']/NAME/p.relative_to(SOURCE))) for h in hosts for p in SOURCE.rglob('*') if p.is_file()),default=0)
    add('path','安装路径长度',longest<250,f'最长 {longest} 字符（Windows 上限约 260）','把安装位置改到更短的路径')
    for key,h in HOSTS.items():
        state='已检测到' if found[key] else '未检测到'
        if key in hosts:
            folder=child(profile,h['skills']);ok=writable(folder)
            add('host_'+key,h['label'],ok,f"{state}；安装到 {folder}",None if ok else '关闭杀毒软件拦截或检查用户目录权限后重试')
        else:add('host_'+key,h['label'],True,state+'；本次不安装')
    if not any(found.values()):
        add('ai_app','AI 工具',False,'没有检测到 Codex 或 Claude Code；技能已同时放进两边的目录，装好任意一个就能用',
            '安装 Codex（'+HOSTS['codex']['download']+'）或 Claude Code（'+HOSTS['claude']['download']+'）并登录账号')
    add('workspace','资料工作区',not workspace.is_relative_to(SOURCE) and writable(workspace),str(workspace),'换一个普通文件夹作为资料工作区')
    return dict(ok=all(c['ok'] for c in checks if c['key']!='ai_app'),checks=checks,hosts_found=found)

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

def install_one(profile,host,manifest,upgrade,fail_at=None):
    """Stage, verify and switch one host's copy; returns what the caller needs to roll it back."""
    h=HOSTS[host];target=child(profile,h['skills']+'/'+NAME);same=False
    if target.exists():
        same=verified_files(target)==manifest
        require(same or upgrade,'已有不同版本；使用--upgrade显式升级，个人资料独立保留',6)
    if same:return dict(host=host,skill_path=str(target),existing_preserved=True,backup=None)
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=child(target.parent,NAME+'.stage-'+uuid.uuid4().hex[:10])
    backup=child(profile,h['backups']+'/'+NAME+'.previous-'+uuid.uuid4().hex[:10]);old_moved=False
    try:
        copy_verified(SOURCE,stage)
        if target.exists():
            backup.parent.mkdir(parents=True,exist_ok=True);os.replace(target,backup);old_moved=True
        if fail_at=='switch':raise OSError('synthetic switch failure')
        os.replace(stage,target);verified_files(target)
    except Exception:
        if not target.exists() and old_moved and backup.exists():os.replace(backup,target)
        raise
    finally:
        if stage.exists():shutil.rmtree(no_links(stage))
    return dict(host=host,skill_path=str(target),existing_preserved=False,backup=str(backup) if old_moved else None)

def install(profile,workspace,upgrade=False,apply_migration=False,fail_at=None,hosts=('codex',)):
    profile=no_links(Path(profile).expanduser()).resolve();workspace=no_links(Path(workspace).expanduser()).resolve()
    hosts=list(dict.fromkeys(hosts));require(hosts and all(h in HOSTS for h in hosts),'安装目标只能是codex或claude',4)
    for h in hosts:
        target=child(profile,HOSTS[h]['skills']+'/'+NAME)
        require(not workspace.is_relative_to(target) and not target.is_relative_to(workspace),'个人工作区与安装目录必须分开',4)
    require(not workspace.is_relative_to(SOURCE),'不能将资料写入安装包',4)
    manifest=verified_files(SOURCE);migration_applied=False;done=[]
    try:
        marker=child(workspace,'.vv-workbench.json')
        if marker.exists():
            from state_service import read_records
            state=read_records(child(workspace,'records'))
            if state['schema_version']=='0.1':
                preview=run_cli(SOURCE,['migrate','--workspace',str(workspace),'--dry-run'])
                if not apply_migration:return dict(installed=False,requires_migration=True,preview=preview,next_action='查看预览后添加--upgrade --apply-migration')
                run_cli(SOURCE,['migrate','--workspace',str(workspace),'--apply']);migration_applied=True
        init=run_cli(SOURCE,['init','--workspace',str(workspace)])
        connection=run_cli(SOURCE,['connection','setup','--workspace',str(workspace)])
        check=run_cli(SOURCE,['doctor','--workspace',str(workspace)])
        require(check['local_ok'],'新版本本地doctor未通过',5)
        for h in hosts:done.append(install_one(profile,h,manifest,upgrade,fail_at))
    except Exception:
        # Put every host back the way it was; personal records are never touched by the switch.
        for d in reversed(done):
            target=Path(d['skill_path'])
            if not d['existing_preserved'] and target.exists():shutil.rmtree(no_links(target))
            if d['backup'] and Path(d['backup']).exists():os.replace(d['backup'],target)
        if migration_applied:run_cli(SOURCE,['migrate','--workspace',str(workspace),'--rollback','--confirm'])
        raise
    first=done[0]
    invoke='；'.join(f"{HOSTS[d['host']]['label']} 里输入 {HOSTS[d['host']]['invoke']}" for d in done)
    return dict(installed=True,version=manifest['version'],edition='local',skill_path=first['skill_path'],
                existing_preserved=all(d['existing_preserved'] for d in done),targets=done,workspace=str(workspace),
                initialization=init,knowledge=check['knowledge'],external_library=connection,
                previous_install=first['backup'],
                next_action='重启 AI 工具后打开资料工作区，'+invoke+'。知识库已随包安装，无需飞书授权；先knowledge search/read，再bundle。使用说明见安装包里的《02_使用手册》')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile-root',default=str(Path.home()));p.add_argument('--workspace');p.add_argument('--upgrade',action='store_true');p.add_argument('--apply-migration',action='store_true')
    p.add_argument('--host',action='append',choices=['auto',*HOSTS],help='安装目标，可重复；默认auto：检测到哪个装哪个，都没检测到就两个都装')
    p.add_argument('--check-only',action='store_true',help='只做安装前环境自检，不安装');a=p.parse_args()
    profile=Path(a.profile_root).expanduser().resolve();workspace=Path(a.workspace or profile/'Documents/VV-Content-Workbench-Local').expanduser().resolve()
    hosts=[h for h in (a.host or ['auto']) if h!='auto'] or detect_hosts(profile)[1]
    try:
        env=environment(profile,workspace,hosts)
        if a.check_only or not env['ok']:
            print(json.dumps(dict(installed=False,environment=env),ensure_ascii=False,indent=2));return 0 if env['ok'] else 4
        result=install(profile,workspace,a.upgrade,a.apply_migration,hosts=hosts);result['environment']=env
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result.get('installed') else 6
    except WorkbenchError as e:print(json.dumps(dict(installed=False,error=str(e)),ensure_ascii=False),file=sys.stderr);return e.code
    except OSError:print(json.dumps(dict(installed=False,error='安装文件切换失败，已尝试恢复原安装；运行repair核对工作区'),ensure_ascii=False),file=sys.stderr);return 5

if __name__=='__main__':sys.exit(main())

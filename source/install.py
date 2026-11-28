"""VV portable installer: environment check, verified whitelist, staged switch, Codex and Claude Code targets, safe data upgrade. One copy serves both editions; the package's version.json says which (its name, and edition "local" for the local knowledge edition).

R-040: the package is a group: the core skill, its method family (the tianji-* skills its knowledge/family.json registers) and, for Claude Code, the tianji agent file.
A host gets the whole group or nothing. The group is staged in one folder laid out like the real one, checked there, then switched in; the old copies go into one backup."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path
sys.dont_write_bytecode=True
if sys.version_info<(3,10):
    sys.stderr.write(json.dumps(dict(installed=False,error='需要 Python 3.10 或更高版本，当前是 '+sys.version.split()[0]+'；什么都没有安装'),ensure_ascii=False)+'\n');sys.exit(4)
ROOT=Path(__file__).resolve().parent
PACKAGE=json.loads((ROOT/'version.json').read_text(encoding='utf-8-sig'))
NAME=PACKAGE['name']
# The local edition always works on a workspace (the one named, else DEFAULT_WORKSPACE) and installs to every detected host by default; the original touches a workspace only when one is named.
LOCAL=PACKAGE.get('edition')=='local'
# Packages from v0.5.0 keep the skills under skills/ (short paths); the older layout under codex/<name>/skills/ still installs.
SKILLS=ROOT/'skills' if (ROOT/'skills'/NAME).is_dir() else ROOT/'codex'/NAME/'skills'
SOURCE=SKILLS/NAME
AGENT=ROOT/'agents/tianji.md'
AGENT_MARK='<!-- tianji-agent'
EDITIONS=('vv-content-workbench','vv-content-workbench-local')
sys.path.insert(0,str(SOURCE/'scripts'))
from common import require,child,no_links,write_json,read_json,WorkbenchError

# Each host keeps personal skills in its own folder. Backups and staging stay outside skills so the host never loads a second copy.
HOSTS={'codex':dict(label='Codex',skills='.agents/skills',backups='.agents/vv-content-workbench-backups',agents=None,
                    markers=('.codex','.agents'),commands=('codex',),invoke='$'+NAME,restart='完全退出并重新打开 Codex',
                    download='https://developers.openai.com/codex'),
       'claude':dict(label='Claude Code',skills='.claude/skills',backups='.claude/vv-content-workbench-backups',agents='.claude/agents',
                     markers=('.claude',),commands=('claude',),invoke='/'+NAME,restart='在 Claude Code 里新开一个会话',
                     download='https://claude.com/download')}
KEEP_BACKUPS=2
PREVIOUS=NAME+'.previous-'
LEGACY_DEFAULT_WORKSPACE='Documents/VV-Content-Workbench'
DEFAULT_WORKSPACE='Documents/VV-Content-Workbench-Local'
NEED_FREE_BYTES=300*1024*1024
COLLECTION_NAMES={'consent_events':'授权变更记录','platform_profiles':'平台档案','saves':'收藏箱','flows':'创作流程','candidate_groups':'候选'}

def detect_hosts(profile):
    """Which AI hosts this profile already uses; neither found means both. Commands on PATH only count for the real home folder."""
    profile=Path(profile);real=profile==Path.home().resolve()
    found={k:any((profile/m).is_dir() for m in h['markers']) or (real and any(shutil.which(c) for c in h['commands'])) for k,h in HOSTS.items()}
    return found,[k for k,v in found.items() if v] or list(HOSTS)

def members(core=SOURCE):
    """The method skills a core copy registers (knowledge/family.json); an older core has none."""
    path=Path(core)/'knowledge/family.json'
    return sorted(read_json(path)['members']) if path.is_file() else []

def units():
    """Every skill folder this package installs: the core first, then its family."""
    return [NAME]+members()

def verified_files(source,name=None):
    source=no_links(source).resolve();manifest=read_json(child(source,'package-manifest.json'))
    require(manifest['name']==(name or NAME),'安装包名称不正确')
    entries=manifest['files'];listed=[r['path'] for r in entries]
    require(len(set(listed))==len(listed),'清单路径重复')
    actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    require(actual==set(listed)|{'package-manifest.json'},'目录含清单外文件或缺失文件；停止安装')
    for row in entries:
        p=child(source,row['path']);require(hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'文件校验失败：'+row['path'],5)
    return manifest

def writable(folder):
    """Can this folder be created and written? Probes the nearest folder that already exists, so a check creates nothing."""
    try:
        existing=next(p for p in (folder,*folder.parents) if p.exists())
        if not existing.is_dir():return False
        probe=existing/('.vv-write-test-'+uuid.uuid4().hex[:8]);probe.write_bytes(b'ok');probe.unlink();return True
    except (OSError,StopIteration):return False

def environment(profile,workspace,hosts):
    """Pre-install check: Python, package integrity, disk, path length, each host's skills folder, an AI app, and the workspace when there is one. The double-click script checks Python itself before this runs."""
    found,_=detect_hosts(profile);checks=[]
    def add(key,label,ok,detail,fix=None):checks.append(dict(key=key,label=label,ok=bool(ok),detail=detail,fix=fix))
    add('python','Python 3.10+',sys.version_info>=(3,10),sys.executable+' '+sys.version.split()[0])
    try:count=sum(len(verified_files(SKILLS/u,u)['files']) for u in units());add('package','安装包完整',True,f"{len(units())} 个 skill、{count} 个文件校验通过")
    except WorkbenchError as e:add('package','安装包完整',False,str(e),'重新完整解压安装包后再双击安装')
    existing=next(p for p in (profile,*profile.parents) if p.exists())
    free=shutil.disk_usage(existing).free
    add('disk','磁盘空间',free>=NEED_FREE_BYTES,f'可用 {free//1024//1024} MB，需要约 {NEED_FREE_BYTES//1024//1024} MB','清理磁盘后重试')
    longest=max((len(str(profile/HOSTS[h]['skills']/p.relative_to(SKILLS))) for h in hosts for u in units() for p in (SKILLS/u).rglob('*') if p.is_file()),default=0)
    add('path','安装路径长度',longest<250,f'最长 {longest} 字符（Windows 上限约 260）','把安装位置改到更短的路径')
    for key,h in HOSTS.items():
        state='已检测到' if found[key] else '未检测到'
        if key in hosts:
            folder=child(profile,h['skills']);ok=writable(folder)
            add('host_'+key,h['label'],ok,f"{state}；安装到 {folder}",None if ok else '关闭杀毒软件拦截或检查用户目录权限后重试')
        else:add('host_'+key,h['label'],True,state+'；本次不安装')
    if not any(found.values()):
        add('ai_app','AI 工具',False,'没有检测到 Codex 或 Claude Code；技能会同时放进两边的目录，装好任意一个就能用',
            '安装 Codex（'+HOSTS['codex']['download']+'）或 Claude Code（'+HOSTS['claude']['download']+'）并登录账号')
    if workspace is not None:
        workspace=Path(workspace)
        add('workspace','资料工作区',not workspace.is_relative_to(ROOT) and writable(workspace),str(workspace),'换一个普通文件夹作为资料工作区')
    return dict(ok=all(c['ok'] for c in checks if c['key']!='ai_app'),checks=checks,hosts_found=found)

def copy_verified(source,destination,name=None):
    manifest=verified_files(source,name);destination.mkdir(parents=True)
    for rel in [r['path'] for r in manifest['files']]+['package-manifest.json']:
        target=child(destination,rel);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(child(source,rel),target)
    verified_files(destination,name)

def move(src,dst,tries=3):
    """os.replace with a short retry: on Windows a virus scan or an open handle can hold a folder for a moment."""
    for i in range(tries):
        try:os.replace(src,dst);return
        except PermissionError:
            if i==tries-1:raise
            time.sleep(0.2)

def agent_state(target,old_core):
    """What to do with ~/.claude/agents/tianji.md: 'same', 'new' (none there), 'ours' (the one an earlier install wrote, unchanged), or refuse when it is someone else's or was edited."""
    if not AGENT.exists():return None
    if not target.exists():return 'new'
    data=target.read_bytes()
    if data==AGENT.read_bytes():return 'same'
    require(AGENT_MARK in data.decode('utf-8','replace'),f'{target} 已经有一个叫 tianji 的 Agent，不是天机装的。安装器没有动它；把它改名或移走后再装',6)
    manifest=Path(old_core)/'package-manifest.json'
    old=read_json(manifest).get('agent_sha256') if manifest.exists() else None
    require(old==hashlib.sha256(data).hexdigest(),f'{target} 是天机装的，但内容被改过。安装器没有覆盖它；要保留改动就先另存一份，再把它移走后重新安装',6)
    return 'ours'

def host_plan(profile,h,upgrade,switch_edition):
    """Everything one host will change, checked before anything is touched."""
    host=HOSTS[h];skills=child(profile,host['skills']);core=skills/NAME
    new={u:verified_files(SKILLS/u,u) for u in units()}
    registered=set()
    for edition in EDITIONS:
        if (skills/edition).exists():registered|=set(members(skills/edition))
    others=[e for e in EDITIONS if e!=NAME and (skills/e).exists()]
    require(not others or switch_edition,f"{host['label']} 里已经装了另一版天机（{'、'.join(others)}）。从 v0.5.0 起同一个宿主上原版和本地版不能并存；确认要换成这一版就加 --switch-edition（PowerShell 用 -SwitchEdition），另一版会整组移进备份",6)
    same={}
    for u in units():
        target=skills/u
        if not target.exists():same[u]=False;continue
        require(u==NAME or u in registered,f"{host['label']} 里已经有一个 {u} 文件夹，不是天机装的（{target}）。安装器没有动它；把它改名或移走后再装",6)
        try:same[u]=verified_files(target,u)==new[u]
        except WorkbenchError as e:
            raise WorkbenchError(f"{host['label']} 里已安装的 {u} 和它自己的清单对不上（{target}）：{e}。可能被手工改过，或多了 __pycache__ 之类的文件。安装器没有动它；确认里面没有要保留的改动后，把这个文件夹移走再重新安装",e.code) from None
    remove=sorted(m for m in registered-set(units()) if (skills/m).exists())+others
    agent_target=None;agent=None;agent_note=None
    if host['agents'] and AGENT.exists():
        # R-042: the agent file is an extra. A linked agents folder (symlink or junction, e.g. shared with another project) is never written through; the skills still install.
        try:agent_target=child(profile,host['agents']+'/tianji.md')
        except WorkbenchError:
            agent_note=f"{host['label']}：{profile/host['agents']} 是一个链接（符号链接或目录联接），安装器不往链接里写，天机 Agent 文件 tianji.md 这次没有装；技能照常装好。要用 claude --agent tianji，可以自己把安装包里的 agents/tianji.md 复制到你想放的 agents 文件夹"
        else:agent=agent_state(agent_target,core)
    unchanged=all(same.values()) and not remove and agent in (None,'same')
    require(unchanged or upgrade or not any((skills/u).exists() for u in units()),f"{host['label']} 里已有不同版本；使用--upgrade显式升级，个人资料独立保留",6)
    return dict(host=h,skills=skills,target=core,same=unchanged,remove=remove,agent=agent,agent_target=agent_target,agent_note=agent_note,stage=None,backup=None,moves=[])

def run_cli(source,args):
    r=subprocess.run([sys.executable,'-B','-X','utf8',str(source/'scripts/workbench.py'),*args],capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    if r.returncode!=0:
        detail=r.stderr.strip() or r.stdout.strip()
        try:detail=json.loads(detail)['error']
        except (ValueError,KeyError,TypeError):pass
        raise WorkbenchError('工作区操作失败；原资料保留。详情：'+detail,r.returncode if r.returncode in range(2,7) else 5)
    return json.loads(r.stdout)

def self_check(engine):
    """No workspace was named: prove the copy about to be installed runs here, in a throwaway synthetic workspace."""
    scratch=Path(tempfile.mkdtemp(prefix='vv-install-check-'))
    try:
        run_cli(engine,['init','--workspace',str(scratch/'ws'),'--synthetic'])
        require(run_cli(engine,['doctor','--workspace',str(scratch/'ws')])['local_ok'],'新版本本地doctor未通过',5)
    finally:shutil.rmtree(scratch,ignore_errors=True)

def make_dirs(path,made):
    """mkdir -p that remembers what it created, so a run that installs nothing leaves the profile as it found it."""
    missing=[];folder=Path(path)
    while not folder.exists():missing.append(folder);folder=folder.parent
    for folder in reversed(missing):folder.mkdir();made.append(folder)

def file_hashes(folder):
    folder=Path(folder)
    return {p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*')) if p.is_file()}

def records_state(root):
    """Everything the migration may touch among the person's records: every snapshot plus the workspace marker."""
    return dict(records=file_hashes(child(root,'records')),marker=hashlib.sha256(child(root,'.vv-workbench.json').read_bytes()).hexdigest())

def backup_records(workspace):
    """Timestamped copy of records and the marker under the workspace's own backups, next to (never inside) the engine's migration backups."""
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S');destination=child(workspace,'backups/pre-upgrade-'+stamp)
    if destination.exists():destination=child(workspace,'backups/pre-upgrade-'+stamp+'-'+uuid.uuid4().hex[:6])
    destination.mkdir(parents=True)
    shutil.copytree(child(workspace,'records'),destination/'records');shutil.copy2(child(workspace,'.vv-workbench.json'),destination/'.vv-workbench.json')
    require(records_state(destination)==records_state(workspace),'资料备份读回不一致；没有开始升级',5)
    return destination

def backup_time(path):
    """When a backup was made: from its name when the installer stamped it, else the folder time (older installers used random names)."""
    m=re.fullmatch(re.escape(PREVIOUS)+r'(\d{8}-\d{6})-[0-9a-f]+',path.name)
    if m:
        try:return datetime.strptime(m[1],'%Y%m%d-%H%M%S').timestamp()
        except ValueError:pass
    return path.stat().st_mtime

def prune_backups(folder,keep=KEEP_BACKUPS):
    """Keep the newest `keep` old-version copies the installer made in one host's backup folder. Anything else in that folder is left alone."""
    folder=Path(folder);report=dict(folder=str(folder),before=0,kept=[],removed=[],failed=[],others_untouched=0)
    if not folder.is_dir():return report
    entries=list(folder.iterdir())
    own=sorted((p for p in entries if p.name.startswith(PREVIOUS) and p.is_dir() and not p.is_symlink()),key=lambda p:(backup_time(p),p.name))
    report.update(before=len(own),others_untouched=len(entries)-len(own))
    for p in own[:-keep] if len(own)>keep else []:
        try:shutil.rmtree(child(folder,p.name));report['removed'].append(p.name)
        except (OSError,WorkbenchError):report['failed'].append(p.name)
    report['kept']=[p.name for p in own if p.name not in report['removed']]
    return report

def describe_cleanup(label,report):
    if not report['before']:return f"{label} 还没有旧版本备份，不用清理。"+(f"备份文件夹里有 {report['others_untouched']} 个不是安装器建的项目，没有动：{report['folder']}" if report['others_untouched'] else '')
    elif not report['removed'] and not report['failed']:text=f"{label} 的旧版本备份有 {report['before']} 份，不超过 {KEEP_BACKUPS} 份，没有删除。"
    else:
        text=f"{label} 的旧版本备份清理前有 {report['before']} 份，只保留最近 {KEEP_BACKUPS} 份：删掉了 {len(report['removed'])} 份较早的（{'、'.join(report['removed']) or '无'}），现在剩 {len(report['kept'])} 份。"
        if report['failed']:text+=f"有 {len(report['failed'])} 份没删掉（{'、'.join(report['failed'])}），不影响使用，可以手动删除。"
    if report['others_untouched']:text+=f"备份文件夹里另有 {report['others_untouched']} 个不是安装器建的项目，没有动。"
    return text+'备份位置：'+report['folder']

def describe_migration(preview,backup):
    old,new=preview.get('from_schema'),preview.get('to_schema')
    if old=='0.1':
        return (f"你的资料是最早的 {old} 格式，已经转成 {new} 格式：{preview.get('facts',0)} 条事实、{preview.get('preferences',0)} 条偏好、{preview.get('tasks',0)} 个任务带了过来，"
                f"旧资料原样保留在新档案的只读区和 {preview.get('backup')}；旧资料里没有的原话不会补编，公开和个性化授权需要你重新确认。升级前的 records 另存了一份在 {backup}。")
    added=preview.get('will_add',{}).get('collections',[])
    names='、'.join(COLLECTION_NAMES.get(k,k) for k in added) or '无'
    same='资料是早一点的 '+str(new)+' 格式，缺少后来新增的栏目，已经补齐' if old==new else f'你的资料是 {old} 格式，已经升级到 {new} 格式'
    return (f"{same}。升级前先把 records 备份到了 {backup}。升级只追加了一份新快照（第 {preview.get('new_revision')} 版）和 {len(added)} 个空的新栏目（{names}）；"
            "原有的原话、事实、偏好、稿件和授权一个字都没改。")

def install(profile,workspace=None,upgrade=False,apply_migration=True,fail_at=None,hosts=('codex',),switch_edition=False):
    """Install to every host or to none. The original touches a workspace only when the caller names one; the local edition uses the named one, else DEFAULT_WORKSPACE under the profile, creating it when missing and upgrading it (after a backup) when its format is older."""
    profile=no_links(Path(profile).expanduser()).resolve()
    if workspace is None and LOCAL:workspace=profile/DEFAULT_WORKSPACE
    hosts=list(dict.fromkeys(hosts));require(hosts and all(h in HOSTS for h in hosts),'安装目标只能是 codex 或 claude',4)
    if workspace is not None:
        workspace=no_links(Path(workspace).expanduser()).resolve()
        for h in HOSTS.values():
            for area in (h['skills'],h['backups']):
                require(not workspace.is_relative_to(child(profile,area)),'个人工作区不能放在技能目录或技能备份目录里面',4)
        for h in hosts:
            for u in units():
                require(not child(profile,HOSTS[h]['skills']+'/'+u).is_relative_to(workspace),'个人工作区与安装目录必须分开',4)
        require(not workspace.is_relative_to(ROOT),'不能将资料写入安装包',4)
    manifest=verified_files(SOURCE);plans=[host_plan(profile,h,upgrade,switch_edition) for h in hosts]
    notes=[];made=[];finished=False;migration=None;records_backup=None;before=None;migration_applied=False;init=connection=None;created_workspace=False;knowledge=None
    try:
        for p in plans:
            if not p['same']:
                # Staged next to (not inside) the skills folder, in a folder laid out like it, so the core finds its family while it is checked and a host never sees a half-copied group.
                p['stage']=child(profile,str(Path(HOSTS[p['host']]['skills']).parent/('.vv-stage-'+uuid.uuid4().hex[:10])))
                make_dirs(p['stage'].parent,made)
                for u in units():copy_verified(SKILLS/u,p['stage']/'skills'/u,u)
                if p['agent'] in ('new','ours'):(p['stage']/'agent').mkdir();shutil.copy2(AGENT,p['stage']/'agent/tianji.md')
        engine=next((p['stage']/'skills'/NAME for p in plans if p['stage']),plans[0]['target'])
        if workspace is None:
            if any(p['stage'] for p in plans):self_check(engine)
        else:
            if child(workspace,'.vv-workbench.json').exists():
                # The engine decides whether a migration is due (older format, or a current format missing newer collections), never a version string here.
                preview=run_cli(engine,['migrate','--workspace',str(workspace),'--dry-run'])
                if not preview.get('already_migrated'):
                    if not apply_migration:
                        return dict(installed=False,requires_migration=True,preview=preview,workspace=str(workspace),
                                    messages=[f"资料工作区 {workspace} 是旧格式（{preview.get('from_schema')}），新版本要先升级资料才能打开。这次关闭了自动升级，所以什么都没改：技能没有更换，资料没有动。",
                                              '上面的 preview 是升级会做的事（只预览，没有写入）。想升级：去掉 --no-migrate（PowerShell 去掉 -NoMigration）重新运行，安装器会先备份、再升级，失败自动还原。'],
                                    next_action='查看预览后去掉--no-migrate重新运行（需要时加--upgrade）')
                    before=records_state(workspace);had_backups=child(workspace,'backups').exists();records_backup=backup_records(workspace)
                    run_cli(engine,['migrate','--workspace',str(workspace),'--apply']);migration_applied=True
                    migration=dict(applied=True,from_schema=preview.get('from_schema'),to_schema=preview.get('to_schema'),preview=preview,records_backup=str(records_backup),engine_backup=preview.get('backup'))
            else:created_workspace=True
            init=run_cli(engine,['init','--workspace',str(workspace)])
            connection=run_cli(engine,['connection','setup','--workspace',str(workspace)])
            check=run_cli(engine,['doctor','--workspace',str(workspace)]);knowledge=check['knowledge']
            require(check['local_ok'],'新版本本地doctor未通过',5)
        for p in plans:
            if p['same']:continue
            h=HOSTS[p['host']];skills=p['skills']
            old=[u for u in units() if (skills/u).exists()]+p['remove']
            if old or p['agent']=='ours':
                # One backup per host holds the whole old group (skills/) and the old agent file (agent/); its name keeps the prefix prune_backups counts.
                p['backup']=child(profile,h['backups']+'/'+PREVIOUS+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
                make_dirs(p['backup']/'skills',made)
                for u in old:move(skills/u,p['backup']/'skills'/u);p['moves'].append((skills/u,p['backup']/'skills'/u,'old'))
                if p['agent']=='ours':
                    (p['backup']/'agent').mkdir();move(p['agent_target'],p['backup']/'agent/tianji.md');p['moves'].append((p['agent_target'],p['backup']/'agent/tianji.md','old'))
            if fail_at in ('switch','switch:'+p['host']):raise OSError('synthetic switch failure')
            make_dirs(skills,made)
            for i,u in enumerate(units()):
                if fail_at==f"switch:{p['host']}:{i}":raise OSError('synthetic partial switch failure')
                move(p['stage']/'skills'/u,skills/u);p['moves'].append((p['stage']/'skills'/u,skills/u,'new'))
            if p['agent'] in ('new','ours'):
                make_dirs(p['agent_target'].parent,made);move(p['stage']/'agent/tianji.md',p['agent_target']);p['moves'].append((p['stage']/'agent/tianji.md',p['agent_target'],'new'))
            for u in units():verified_files(skills/u,u)
        finished=True
    except Exception as error:
        # All or nothing: every host goes back to what it had, and a migration this run applied is undone.
        restored=True
        for p in reversed(plans):
            for src,dst,kind in reversed(p['moves']):
                try:
                    if kind=='new' and dst.exists():
                        if dst.is_dir():shutil.rmtree(no_links(dst))
                        else:dst.unlink()
                    elif kind=='old' and dst.exists():move(dst,src)
                except OSError:restored=False
            if restored and p['backup'] and p['backup'].exists():shutil.rmtree(p['backup'],ignore_errors=True)
        touched=[HOSTS[p['host']]['label'] for p in plans if p['moves']]
        if not restored:notes.append('技能文件夹没能完全恢复，请把这段输出发给提供安装包的人。旧版本的备份在：'+'、'.join(str(p['backup']) for p in plans if p['backup'] and p['backup'].exists()))
        elif touched:notes.append('技能已经恢复成安装前的样子（'+'、'.join(touched)+'），可以照旧使用原来的版本。')
        else:notes.append('技能没有更换，可以照旧使用原来的版本。' if any(p['target'].exists() for p in plans) else '技能没有安装。')
        if records_backup is not None:
            undone=True
            if migration_applied:
                try:run_cli(SOURCE,['migrate','--workspace',str(workspace),'--rollback','--confirm'])
                except WorkbenchError:undone=False
            try:identical=undone and records_state(workspace)==before
            except (OSError,WorkbenchError):identical=False
            if identical:
                shutil.rmtree(no_links(records_backup),ignore_errors=True)
                if not had_backups and not any(records_backup.parent.iterdir()):records_backup.parent.rmdir()
                notes.append('资料工作区的升级已经还原：records 和工作区标记与升级前逐个文件核对一致，原话、事实、稿件都没有丢，也没有被改。'+
                             ('升级时生成的新快照另存在工作区的 backups/pre-rollback-* 里。' if migration_applied else '')+'安装器做的临时备份和现有资料完全相同，已经清掉。')
            else:
                notes.append(f'资料工作区没能确认已还原到升级前的状态。升级前的 records 完整备份在 {records_backup}，没有被改动；请不要删除它，把这段输出发给提供安装包的人，或运行 repair 诊断。')
        elif workspace is not None:
            notes.append('资料工作区是这次新建的，里面还没有你的资料。' if created_workspace else '资料工作区里的记录（records）没有被改动。')
        notes.append('可以直接重新运行安装；还是不行，就把这段输出发给提供安装包的人。')
        error.install_notes=notes
        raise
    finally:
        for p in plans:
            if p['stage'] and p['stage'].exists():shutil.rmtree(no_links(p['stage']),ignore_errors=True)
        if not finished:
            for folder in reversed(made):
                try:folder.rmdir()
                except OSError:pass
    targets=[]
    for p in plans:
        h=HOSTS[p['host']];cleanup=prune_backups(child(profile,h['backups']))
        targets.append(dict(host=p['host'],label=h['label'],skill_path=str(p['target']),skills=[str(p['skills']/u) for u in units()],agent_path=str(p['agent_target']) if p['agent'] else None,agent_skipped=p['agent_note'],
                            removed=list(p['remove']),existing_preserved=p['same'],previous_install=str(p['backup']) if p['backup'] else None,backup_cleanup=cleanup))
        group=f"天机本体和 {len(units())-1} 个方法 skill" if len(units())>1 else '天机'
        agent=f"，以及 Agent 文件 {p['agent_target']}" if p['agent'] in ('new','ours') else ''
        if p['same']:notes.append(f"{h['label']}：已经是 {manifest['version']} 这一版，没有改动（{p['target']}）。")
        elif p['backup']:notes.append(f"{h['label']}：已升级到 {manifest['version']}：{group}{agent}（{p['target']}）。旧版本整组移到了 {p['backup']}"+(f"；不再需要的 {'、'.join(p['remove'])} 也一起移了进去" if p['remove'] else '')+'。')
        else:notes.append(f"{h['label']}：已安装 {manifest['version']}：{group}{agent}（{p['target']}）。")
        if p['agent_note']:notes.append(p['agent_note']+'。')
        notes.append(describe_cleanup(h['label'],cleanup))
    if workspace is None:
        notes.append('这次没有指定资料工作区，所以只装了技能，没有读也没有改任何资料。第一次用新版本打开旧资料时，天机会提示先升级：先给你看会改什么，你同意后再升级，失败自动还原。')
        legacy=profile/LEGACY_DEFAULT_WORKSPACE
        if (legacy/'.vv-workbench.json').exists():notes.append(f'发现旧版安装器默认建的资料工作区 {legacy}，这次没有动它。想让安装器现在就检查并升级它，重新运行时加上 --workspace "{legacy}"（PowerShell 用 -Workspace）。')
        else:notes.append('想让安装器现在就检查并升级资料，重新运行时加上 --workspace "你的资料文件夹"（PowerShell 用 -Workspace）。')
    elif migration:notes.append(describe_migration(migration['preview'],records_backup))
    elif created_workspace:notes.append(f'新建了资料工作区：{workspace}。')
    else:notes.append(f'资料工作区 {workspace} 已经是当前格式，不需要升级，记录没有改动。')
    invoke='；'.join(f"{HOSTS[t['host']]['restart']}，输入 {HOSTS[t['host']]['invoke']}" for t in targets)
    notes.append('下一步：'+invoke+'。打开的文件夹要是你的资料工作区，不是安装包。')
    first=targets[0]
    return dict(installed=True,version=manifest['version'],skill_path=first['skill_path'],existing_preserved=all(t['existing_preserved'] for t in targets),targets=targets,
                workspace=str(workspace) if workspace is not None else None,workspace_processed=workspace is not None,edition=PACKAGE.get('edition','original'),knowledge=knowledge,initialization=init,external_library=connection,
                previous_install=first['previous_install'],migration=migration,records_backup=str(records_backup) if records_backup else None,messages=notes,
                next_action=invoke+('。知识库已随包安装，无需飞书授权；先knowledge search/read，再bundle。使用说明见安装包里的《02_使用手册》。WorkBuddy请导入独立技能ZIP' if LOCAL else '。首次使用先完成固定飞书知识库授权和正文验证，也可明确暂缓。本地安装完成不代表远程已连接。WorkBuddy请导入独立技能ZIP'))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile-root',default=str(Path.home()),help='用户主目录；默认当前用户')
    p.add_argument('--workspace',help='资料工作区；不给就用 文档/VV-Content-Workbench-Local。不存在会新建，旧格式会先备份再升级，失败自动还原' if LOCAL else '资料工作区。只有明确给出时才检查、升级或新建；不给就只装技能，不碰任何资料')
    p.add_argument('--host',action='append',choices=['codex','claude','auto'],help='安装目标，可重复；默认auto：检测到哪个装哪个，都没检测到就两个都装' if LOCAL else '安装目标，可重复；默认 codex。auto：检测到哪个装哪个，两个都有就都装，都没检测到也两个都装')
    p.add_argument('--check-only',action='store_true',help='只做安装前环境自检，不安装')
    p.add_argument('--upgrade',action='store_true',help='已装有不同版本时替换它；旧版本移到备份目录，只保留最近 2 份')
    p.add_argument('--switch-edition',action='store_true',help='这个宿主上装着另一版天机（原版或本地版）时换成这一版；另一版整组移进备份')
    switch=p.add_mutually_exclusive_group()
    switch.add_argument('--no-migrate',action='store_true',help='关闭自动升级资料格式：需要升级时只给预览，什么都不改，退出码 6')
    switch.add_argument('--apply-migration',action='store_true',help='兼容旧写法；自动升级资料格式现在是默认行为')
    a=p.parse_args()
    profile=Path(a.profile_root).expanduser().resolve();requested=a.host or (['auto'] if LOCAL else ['codex']);found=None
    workspace=Path(a.workspace or profile/DEFAULT_WORKSPACE).expanduser().resolve() if (a.workspace or LOCAL) else None
    hosts=[h for h in requested if h!='auto']
    if 'auto' in requested:
        found,chosen=detect_hosts(profile);hosts+=[h for h in chosen if h not in hosts]
    try:
        env=environment(profile,workspace,hosts)
        if a.check_only or not env['ok']:
            print(json.dumps(dict(installed=False,environment=env),ensure_ascii=False,indent=2));return 0 if env['ok'] else 4
        result=install(profile,workspace,a.upgrade,not a.no_migrate,hosts=hosts,switch_edition=a.switch_edition);result['environment']=env
        if found is not None:
            result['hosts_detected']=found
            if result.get('installed') and not any(found.values()):result['messages'].insert(0,'没有检测到 Codex 或 Claude Code，所以两边的技能目录都放了一份，装好任意一个就能用。')
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result.get('installed') else 6
    except WorkbenchError as e:
        notes=getattr(e,'install_notes',None) or ['没有安装，也没有改动任何资料。']
        print(json.dumps(dict(installed=False,error=str(e),messages=notes),ensure_ascii=False,indent=2),file=sys.stderr);return e.code
    except OSError as e:
        notes=getattr(e,'install_notes',None) or ['安装中途出错，请把这段输出发给提供安装包的人。']
        print(json.dumps(dict(installed=False,error='安装文件切换失败，已尝试恢复原安装；运行repair核对工作区',messages=notes),ensure_ascii=False,indent=2),file=sys.stderr);return 5

if __name__=='__main__':sys.exit(main())

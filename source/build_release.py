"""Deterministic whitelist build; source edits require explicit allowlist review.

R-040: one package carries the core skill and its method family (the tianji-* skills listed in release-files.json "family"), plus the Claude Code
agent file. Inside the package the skills sit under skills/<name>/ (short paths, so a default Windows double extraction stays under the installer's limit);
only the Codex plugin source zip keeps the codex/<plugin>/skills/ layout."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
PLUGIN=ROOT/'codex/vv-content-workbench'
SKILLS=PLUGIN/'skills'
SKILL=SKILLS/'vv-content-workbench'
sys.path.insert(0,str(SKILL/'scripts'))
from common import child,read_json,write_json,require,no_links

# C1: the one non-text file the family ships. It must stay exactly this file: no script, no event handler, no link out.
HTML_EXCEPTION={'tianji-vlog':{'assets/storyboard-realistic.html'}}
TYPES=('.py','.md','.json','.yaml')

def sha(data):return hashlib.sha256(data).hexdigest()

def zip_bytes(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            item=zipfile.ZipInfo(name,(2026,9,26,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o100644<<16
            z.writestr(item,data)

def check_html(data):
    text=data.decode('utf-8')
    require(not re.search(r'<script|\son[a-z]+\s*=|javascript:',text,re.I),'HTML 样张不能带脚本或事件')
    require(not re.search(r'(?:href|src)\s*=\s*["\']?(?!data:|#)[a-z]+:',text,re.I),'HTML 样张不能带外部链接')

def check_files(folder,allow,extra_types=()):
    generated={'package-manifest.json'}
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}-generated
    require(actual==set(allow),f'{folder.name} 含清单外或缺失文件：'+str(sorted(actual^set(allow))))
    for name in allow:
        path=child(folder,name);no_links(path)
        require(not any(part in ('records','raw','outputs','__pycache__','.env') for part in Path(name).parts),'拒绝分发私人数据或缓存')
        if name in extra_types:check_html(path.read_bytes())
        else:require(path.suffix in TYPES,f'未知分发类型：{folder.name}/{name}')
        require(not re.search(rb'sk-[A-Za-z0-9_-]{20,}',path.read_bytes()),'疑似密钥不得分发')

def family_plan(release):
    """What family.json registers for each member: its module from the catalog, the task types that module runs, its display name and the method's version (metadata.version in its SKILL.md, R-044)."""
    catalog={m['skill']:m for m in read_json(SKILL/'assets/module-catalog.json')['modules'] if m.get('skill')}
    plan={}
    for name in sorted(release.get('family',{})):
        require(name in catalog,f'{name} 没有对应的方法目录模块（module-catalog.json 的 skill）')
        m=catalog[name];head=(SKILLS/name/'SKILL.md').read_text(encoding='utf-8')
        version=re.search(r'^\s*version:\s*([0-9][0-9.]*)',head,re.M)
        plan[name]=dict(module=m['id'],display_name=m['name'],task_types=list(m.get('uses_modules',[])),version=version.group(1) if version else 'unknown')
    return plan

def refresh_index(release=None):
    """Rewrite knowledge/index.json hashes and knowledge/family.json from the files on disk. build runs it; tests and the import tool may too."""
    import family
    release=release or read_json(ROOT/'release-files.json')
    index=read_json(SKILL/'knowledge/index.json')
    for method in index['methods']:
        data=child(SKILL,method['file']).read_bytes();digest=sha(data)
        if digest!=method['sha256']:
            method['sha256']=digest;method['version']='0.2.0-'+digest[:12]
    write_json(SKILL/'knowledge/index.json',index)
    write_json(SKILL/family.FAMILY_FILE,family.build_index(SKILLS,family_plan(release)))
    family._cache.clear()
    return index

def build(output):
    version=read_json(ROOT/'version.json')['version']
    release=read_json(ROOT/'release-files.json')
    allow=release['files'];members=release.get('family',{})
    actual_skills={p.name for p in SKILLS.iterdir() if p.is_dir()}
    require(actual_skills=={'vv-content-workbench'}|set(members),'技能目录里有清单外或缺失的 skill：'+str(sorted(actual_skills^({'vv-content-workbench'}|set(members)))))
    check_files(SKILL,allow)
    for name,files in members.items():check_files(SKILLS/name,files,HTML_EXCEPTION.get(name,set()))
    from schemas import SCHEMA,CURRENT_VERSION
    write_json(SKILL/'schemas/record.schema.json',{'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:vv:record:'+CURRENT_VERSION,**SCHEMA})
    for path in [SKILL/'SKILL.md',ROOT/'00_安装与开始使用.md']:
        content=path.read_text(encoding='utf-8')
        content=re.sub(r'(?m)^(# VV .*?) v\d+\.\d+\.\d+',lambda m:m[1]+' v'+version,content)
        path.write_text(content,encoding='utf-8',newline='')
    index=refresh_index(release)
    agent=ROOT/'agents/tianji.md'
    units={'vv-content-workbench':(SKILL,allow),**{name:(SKILLS/name,files) for name,files in members.items()}}
    for name,(folder,files) in units.items():
        manifest=dict(name=name,version=version,schema_version=CURRENT_VERSION,files=[dict(path=f,sha256=sha(child(folder,f).read_bytes())) for f in sorted(files)])
        if name=='vv-content-workbench':
            manifest['family']=sorted(members)
            if agent.exists():manifest['agent_sha256']=sha(agent.read_bytes())
        write_json(folder/'package-manifest.json',manifest)
    plugin_path=PLUGIN/'.codex-plugin/plugin.json'
    plugin=read_json(plugin_path);plugin['version']=version;write_json(plugin_path,plugin)
    output=no_links(output).resolve();output.mkdir(parents=True,exist_ok=True)
    package=child(output,'VV内容工作台_安装包_v'+version)
    require(not package.exists(),'输出目录已存在；请选择新的build输出目录')
    package.mkdir()
    business={name:{f:child(folder,f).read_bytes() for f in sorted(set(files)|{'package-manifest.json'})} for name,(folder,files) in units.items()}
    for name,files in business.items():
        for f,data in files.items():
            dest=child(package,'skills/'+name+'/'+f);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    root_files=release['root_files']
    allowed_root=set(root_files)|{'release-files.json'}
    generated_root={'Codex_插件源码.zip','WorkBuddy_导入技能.zip','SHA256SUMS.json','validation/build-verification.json'}
    actual_root={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and not p.is_relative_to(ROOT/'codex') and p.relative_to(ROOT).as_posix() not in generated_root}
    require(actual_root==allowed_root,'外层源目录含清单外或缺失文件：'+str(sorted(actual_root^allowed_root)))
    for name in sorted(allowed_root):
        dest=child(package,name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(child(ROOT,name),dest)
    codex={'vv-content-workbench/skills/'+name+'/'+f:data for name,files in business.items() for f,data in files.items()}
    codex['vv-content-workbench/.codex-plugin/plugin.json']=plugin_path.read_bytes()
    buddy={name+'/'+f:data for name,files in business.items() for f,data in files.items()}
    zip_bytes(package/'Codex_插件源码.zip',codex);zip_bytes(package/'WorkBuddy_导入技能.zip',buddy)
    verification=dict(package_version=version,method_count=len(index['methods']),family_members=sorted(members),business_files=sum(len(f) for f in business.values()),distributions={})
    for filename,prefix in [('Codex_插件源码.zip','vv-content-workbench/skills/'),('WorkBuddy_导入技能.zip','')]:
        with zipfile.ZipFile(package/filename) as z:
            require(all(z.read(prefix+name+'/'+f)==data for name,files in business.items() for f,data in files.items()),'分发内容与规范源不同')
        verification['distributions'][filename]=dict(business_identical=True,sha256=sha((package/filename).read_bytes()))
    longest=max(len(p.relative_to(package).as_posix()) for p in package.rglob('*') if p.is_file())
    verification['longest_relative_path']=longest
    write_json(package/'validation/build-verification.json',verification)
    files={p.relative_to(package).as_posix():p.read_bytes() for p in package.rglob('*') if p.is_file()}
    inventory={k:sha(v) for k,v in sorted(files.items())};write_json(package/'SHA256SUMS.json',inventory)
    files['SHA256SUMS.json']=(package/'SHA256SUMS.json').read_bytes()
    archive=output/(package.name+'.zip');zip_bytes(archive,{package.name+'/'+k:v for k,v in files.items()})
    result=dict(package=str(package),archive=str(archive),sha256=sha(archive.read_bytes()),verification=verification)
    print(json.dumps(result,ensure_ascii=False,indent=2));return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output');p.add_argument('--refresh-index',action='store_true',help='只按磁盘上的文件重写 knowledge/index.json 的哈希和 knowledge/family.json，不打包');a=p.parse_args()
    try:
        if a.refresh_index:refresh_index();print(json.dumps(dict(ok=True),ensure_ascii=False))
        else:
            require(a.output,'要写 --output <新的输出目录>');build(Path(a.output))
    except (ValueError,OSError) as e:print(str(e),file=sys.stderr);sys.exit(2)

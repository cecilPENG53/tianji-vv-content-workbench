"""Deterministic whitelist build; source edits require explicit allowlist review."""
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
SKILL=ROOT/'codex/vv-content-workbench/skills/vv-content-workbench'
sys.path.insert(0,str(SKILL/'scripts'))
from common import child,read_json,write_json,require,no_links

def sha(data):return hashlib.sha256(data).hexdigest()

def zip_bytes(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            item=zipfile.ZipInfo(name,(2026,9,26,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o100644<<16
            z.writestr(item,data)

def build(output):
    version=read_json(ROOT/'version.json')['version']
    allow=read_json(ROOT/'release-files.json')['files']
    generated={'package-manifest.json'}
    actual={p.relative_to(SKILL).as_posix() for p in SKILL.rglob('*') if p.is_file()}
    require(actual==set(allow)|generated,'Skill含清单外或缺失文件：'+str(sorted(actual^(set(allow)|generated))))
    for name in allow:
        path=child(SKILL,name);no_links(path)
        require(not any(part in ('records','raw','outputs','__pycache__','.env') for part in Path(name).parts),'拒绝分发私人数据或缓存')
        require(path.suffix in ('.py','.md','.json','.yaml'),'未知分发类型')
        require(not re.search(rb'sk-[A-Za-z0-9_-]{20,}',path.read_bytes()),'疑似密钥不得分发')
    from schemas import SCHEMA,CURRENT_VERSION
    write_json(SKILL/'schemas/record.schema.json',{'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:vv:record:'+CURRENT_VERSION,**SCHEMA})
    for path in [SKILL/'SKILL.md',ROOT/'00_安装与开始使用.md']:
        content=path.read_text(encoding='utf-8')
        content=re.sub(r'(?m)^(# VV .*?) v\d+\.\d+\.\d+',lambda m:m[1]+' v'+version,content)
        path.write_text(content,encoding='utf-8',newline='')
    # Index only existing stable method IDs. Edited text gets a new hash-suffixed version.
    index=read_json(SKILL/'knowledge/index.json')
    for method in index['methods']:
        data=child(SKILL,method['file']).read_bytes();digest=sha(data)
        if digest!=method['sha256']:
            method['sha256']=digest;method['version']='0.2.0-'+digest[:12]
    write_json(SKILL/'knowledge/index.json',index)
    manifest=dict(name='vv-content-workbench',version=version,schema_version=CURRENT_VERSION,files=[dict(path=name,sha256=sha(child(SKILL,name).read_bytes())) for name in sorted(allow)])
    write_json(SKILL/'package-manifest.json',manifest)
    plugin_path=ROOT/'codex/vv-content-workbench/.codex-plugin/plugin.json'
    plugin=read_json(plugin_path);plugin['version']=version;write_json(plugin_path,plugin)
    output=no_links(output).resolve();output.mkdir(parents=True,exist_ok=True)
    package=child(output,'VV内容工作台_安装包_v'+version)
    require(not package.exists(),'输出目录已存在；请选择新的build输出目录')
    package.mkdir()
    business={name:child(SKILL,name).read_bytes() for name in sorted(set(allow)|generated)}
    for name,data in business.items():
        dest=child(package,'codex/vv-content-workbench/skills/vv-content-workbench/'+name);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    dest=child(package,'codex/vv-content-workbench/.codex-plugin/plugin.json');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(plugin_path.read_bytes())
    root_files=read_json(ROOT/'release-files.json')['root_files']
    allowed_root=set(root_files)|{'release-files.json'}
    generated_root={'Codex_插件源码.zip','WorkBuddy_导入技能.zip','SHA256SUMS.json','validation/build-verification.json'}
    actual_root={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and not p.is_relative_to(ROOT/'codex') and p.relative_to(ROOT).as_posix() not in generated_root}
    require(actual_root==allowed_root,'外层源目录含清单外或缺失文件：'+str(sorted(actual_root^allowed_root)))
    for name in sorted(allowed_root):
        dest=child(package,name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(child(ROOT,name),dest)
    codex={'vv-content-workbench/skills/vv-content-workbench/'+k:v for k,v in business.items()}
    codex['vv-content-workbench/.codex-plugin/plugin.json']=plugin_path.read_bytes()
    buddy={'vv-content-workbench/'+k:v for k,v in business.items()}
    zip_bytes(package/'Codex_插件源码.zip',codex);zip_bytes(package/'WorkBuddy_导入技能.zip',buddy)
    verification=dict(package_version=version,method_count=len(index['methods']),business_files=len(business),distributions={})
    for filename,prefix in [('Codex_插件源码.zip','vv-content-workbench/skills/vv-content-workbench/'),('WorkBuddy_导入技能.zip','vv-content-workbench/')]:
        with zipfile.ZipFile(package/filename) as z:
            require(all(z.read(prefix+k)==v for k,v in business.items()),'分发内容与规范源不同')
        verification['distributions'][filename]=dict(business_identical=True,sha256=sha((package/filename).read_bytes()))
    write_json(package/'validation/build-verification.json',verification)
    files={p.relative_to(package).as_posix():p.read_bytes() for p in package.rglob('*') if p.is_file()}
    inventory={k:sha(v) for k,v in sorted(files.items())};write_json(package/'SHA256SUMS.json',inventory)
    files['SHA256SUMS.json']=(package/'SHA256SUMS.json').read_bytes()
    archive=output/(package.name+'.zip');zip_bytes(archive,{package.name+'/'+k:v for k,v in files.items()})
    result=dict(package=str(package),archive=str(archive),sha256=sha(archive.read_bytes()),verification=verification)
    print(json.dumps(result,ensure_ascii=False,indent=2));return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    try:build(Path(a.output))
    except (ValueError,OSError) as e:print(str(e),file=sys.stderr);sys.exit(2)

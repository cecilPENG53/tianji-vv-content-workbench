"""Build a self-contained local edition. No network; explicit, hashed file list."""
from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
NAME = 'vv-content-workbench-local'
SKILL = ROOT/'codex'/NAME/'skills'/NAME
sys.path.insert(0, str(SKILL/'scripts'))
from common import child, no_links, require, read_json, write_json
from local_library import compile_export, CORPUS, INDEX


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def zip_files(path, files):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, src in sorted(files.items()):
            item = zipfile.ZipInfo(name, (2026, 9, 27, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, src.read_bytes())


def make_manifest(skill, version):
    paths = sorted(p for p in skill.rglob('*') if p.is_file() and p.name != 'package-manifest.json')
    files = []
    for path in paths:
        no_links(path)
        rel = path.relative_to(skill).as_posix()
        require(not any(x in path.relative_to(skill).parts for x in ('__pycache__','records','.env','raw','outputs')), '拒绝打包运行资料')
        files.append(dict(path=rel, sha256=sha(path)))
    manifest = dict(name=NAME, version=version, base_version=read_json(ROOT/'version.json')['base_version'], edition='local', schema_version='0.3', files=files)
    write_json(skill/'package-manifest.json', manifest)
    return manifest


def build(output, knowledge_dir=None):
    version = read_json(ROOT/'version.json')['version']
    manifest = read_json(SKILL/'package-manifest.json')
    allow = {r['path']:r['sha256'] for r in manifest['files']}
    actual = {p.relative_to(SKILL).as_posix() for p in SKILL.rglob('*') if p.is_file()}
    require(actual == set(allow)|{'package-manifest.json'}, '源码有清单外或缺失文件')
    for name, checksum in allow.items():
        require(sha(child(SKILL,name)) == checksum, '源码已变化，请审核并刷新清单：'+name, 5)
    output = no_links(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    package = child(output, '天机_VV内容工作台_本地知识库版_v'+version)
    require(not package.exists(), '输出已存在，请指定新的输出目录')
    package.mkdir()
    target = package/'codex'/NAME/'skills'/NAME
    target.mkdir(parents=True)
    for name in sorted(allow):
        if knowledge_dir and (name.startswith(CORPUS+'/') or name == INDEX):
            continue
        dest = child(target,name);dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(child(SKILL,name), dest)
    if knowledge_dir:
        compile_export(knowledge_dir,target)
    made = make_manifest(target,version)
    root_files = read_json(ROOT/'distribution-files.json')['files']
    for name in root_files:
        src = child(ROOT,name);dest = child(package,name)
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    plugin_path = f'codex/{NAME}/.codex-plugin/plugin.json'
    plugin = child(package,plugin_path);plugin.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(child(ROOT,plugin_path),plugin)
    business = {p.relative_to(target).as_posix():p for p in target.rglob('*') if p.is_file()}
    codex = {NAME+'/skills/'+NAME+'/'+k:v for k,v in business.items()}
    codex[NAME+'/.codex-plugin/plugin.json'] = plugin
    zip_files(package/'Codex_本地版插件.zip',codex)
    zip_files(package/'WorkBuddy_本地版技能.zip',{NAME+'/'+k:v for k,v in business.items()})
    library=read_json(target/INDEX)
    verify = dict(version=version, files=len(made['files']), distributions={},
                  knowledge_snapshot={k:library[k] for k in ('corpus_sha256','markdown_files','content_documents','attachment_files','section_count','bytes')},
                  knowledge_replaced=bool(knowledge_dir),
                  test_report_scope='Bundled automated-tests.json covers the original tested snapshot; replacement exports receive import/hash/link checks, not a fresh semantic or business test run.')
    for filename,prefix in [('Codex_本地版插件.zip',NAME+'/skills/'+NAME+'/'),('WorkBuddy_本地版技能.zip',NAME+'/')]:
        with zipfile.ZipFile(package/filename) as archive:
            require(all(archive.read(prefix+k)==p.read_bytes() for k,p in business.items()),'分发内容不一致')
        verify['distributions'][filename] = dict(identical=True,sha256=sha(package/filename))
    write_json(package/'validation/build-verification.json',verify)
    files = {p.relative_to(package).as_posix():p for p in package.rglob('*') if p.is_file()}
    write_json(package/'SHA256SUMS.json',{k:sha(p) for k,p in sorted(files.items())})
    files['SHA256SUMS.json'] = package/'SHA256SUMS.json'
    archive = output/(package.name+'.zip')
    zip_files(archive,{package.name+'/'+k:p for k,p in files.items()})
    return dict(package=str(package),archive=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),verification=verify)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    parser.add_argument('--knowledge-dir',help='可选：用新导出的 Markdown/附件目录替换本次发布包资料快照，保留源码和旧发布包')
    args=parser.parse_args()
    print(json.dumps(build(args.output,args.knowledge_dir),ensure_ascii=False,indent=2))

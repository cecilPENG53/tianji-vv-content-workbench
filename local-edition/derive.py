"""Generate the local edition's source/ from the original's source/ (R-035).

    python -B -X utf8 local-edition/derive.py            # regenerate local-edition/source
    python -B -X utf8 local-edition/derive.py --check    # only report whether source/ is what derive would make

What goes in, in this order (derive.json says which files):
1. The original skill's files as listed in source/release-files.json, renamed into the local skill folder, minus exclude_from_skill (the Feishu connection and sync parts).
2. The original's installer files (root_files): one installer serves both editions; it reads the package's version.json.
3. overlay/patches.json: the local edition's wording in shared documents. Each patch must find its original text exactly once, otherwise derive stops: the original changed that passage and a person has to look at it.
4. overlay/source/: files only the local edition has (local_library.py, local-library.md, edition.json, the plugin manifest, the guides, build_release.py).
5. version.json: the original's version with the local name and edition.
Then prepare_source.py refreshes the manifest, the knowledge ownership note and distribution-files.json.

keep: the bundled knowledge snapshot (imported with prepare_source.py --knowledge-dir) and the local validation history stay as they are. Anything else in source/ that derive does not make is removed, so a file deleted from the original goes away here too.
"""
from __future__ import annotations
import argparse
import filecmp
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
REPO=HERE.parent
ORIGINAL=REPO/'source'
TARGET=HERE/'source'
OVERLAY=HERE/'overlay/source'
PATCHES=HERE/'overlay/patches.json'
CONFIG=json.loads((HERE/'derive.json').read_text(encoding='utf-8'))
NAME=CONFIG['name'];ORIGINAL_NAME=CONFIG['original_name']
SKILL_PREFIX=f'codex/{NAME}/skills/{NAME}/'
SKILLS_PREFIX=f'codex/{NAME}/skills/'
GENERATED_AFTER=('distribution-files.json',SKILL_PREFIX+'package-manifest.json')

def generated(rel):
    """prepare_source.py writes these: the distribution list and every skill's manifest (the core's and, since R-040, each method skill's)."""
    return rel in GENERATED_AFTER or (rel.startswith(SKILLS_PREFIX) and rel.endswith('/package-manifest.json') and rel.count('/')==4)
TEXT=('.md','.py','.json','.yaml','.ps1','.bat')


class DeriveError(Exception):pass


def fail(message):raise DeriveError('derive 停下：'+message)


def read_json(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def patch_text(name,text,patches,version):
    """Apply this file's patches to text with LF endings. {version} in a regex replacement is the original's version.json version."""
    for p in patches:
        if 'regex' in p:
            text,n=re.subn(p['regex'],p['replace'].replace('{version}',version),text,flags=re.MULTILINE)
            if n!=1:fail(f"{name}：规则 {p['regex']} 应命中 1 处，实际 {n} 处")
            continue
        old='\n'.join(p['old']);new='\n'.join(p['new'])
        n=text.count(old)
        if n!=1:fail(f"{name}：原版这段文字应出现 1 次，实际 {n} 次，原版可能改过这里，要人看过再改 overlay/patches.json：{p['old'][0][:60]}")
        text=text.replace(old,new)
    return text


def plan():
    """Every file derive makes, as {path relative to source/: bytes}."""
    release=read_json(ORIGINAL/'release-files.json');listed=set(release['files'])
    exclude=set(CONFIG['exclude_from_skill'])
    if exclude-listed:fail('排除清单里有原版已经没有的文件：'+'、'.join(sorted(exclude-listed)))
    skill=ORIGINAL/'codex'/ORIGINAL_NAME/'skills'/ORIGINAL_NAME
    out={SKILL_PREFIX+rel:(skill/rel).read_bytes() for rel in sorted(listed-exclude)}
    # R-040: the method skills come over unchanged; their names are the same in both editions, and their entries find either engine.
    for member,files in sorted(release.get('family',{}).items()):
        base=ORIGINAL/'codex'/ORIGINAL_NAME/'skills'/member
        for rel in files:out[SKILLS_PREFIX+member+'/'+rel]=(base/rel).read_bytes()
    for rel in CONFIG['root_files']:out[rel]=(ORIGINAL/rel).read_bytes()
    by_file={}
    for p in read_json(PATCHES)['patches']:by_file.setdefault(p['file'],[]).append(p)
    for rel,patches in by_file.items():
        key=SKILL_PREFIX+rel
        if key not in out:fail('补丁指向的文件不在原版里：'+rel)
        raw=out[key].decode('utf-8');crlf='\r\n' in raw
        text=patch_text(rel,raw.replace('\r\n','\n'),patches,read_json(ORIGINAL/'version.json')['version'])
        out[key]=(text.replace('\n','\r\n') if crlf else text).encode('utf-8')
    for p in sorted(OVERLAY.rglob('*')):
        if p.is_file():out[p.relative_to(OVERLAY).as_posix()]=p.read_bytes()
    version=read_json(ORIGINAL/'version.json')
    out['version.json']=json.dumps(dict(name=NAME,version=version['version'],base_version=version['version'],edition='local',schema_version=version['schema_version']),ensure_ascii=False).encode('utf-8')
    plugin=f'codex/{NAME}/.codex-plugin/plugin.json'
    value=json.loads(out[plugin].decode('utf-8-sig'));value['version']=version['version']
    out[plugin]=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    check(out)
    return out


def check(out):
    """What must hold in the generated tree: the right name, no Feishu modules left behind, no links to files that were left out."""
    skill_md=out[SKILL_PREFIX+'SKILL.md'].decode('utf-8')
    if not re.search(rf'(?m)^name: {re.escape(NAME)}$',skill_md):fail('SKILL.md 的 name 不是 '+NAME)
    edition=json.loads(out[SKILL_PREFIX+'assets/edition.json'])
    if edition.get('edition')!='local':fail('assets/edition.json 不是 local')
    gone=[Path(x).name for x in CONFIG['exclude_from_skill']]
    modules=[Path(x).stem for x in CONFIG['exclude_from_skill'] if x.endswith('.py')]
    for name,data in out.items():
        if not name.endswith(TEXT) or not name.startswith(SKILL_PREFIX):continue
        text=data.decode('utf-8-sig')
        if name.endswith('.md'):
            for link in re.findall(r'\]\(([^)#\s]+)',text):
                if Path(link).name in gone:fail(f'{name} 还链接着本地版没有的 {link}')
        if name.endswith('.py') and not name.endswith('/knowledge_source.py'):
            for m in modules:
                if re.search(rf'(?m)^\s*(from|import)\s+{m}\b',text):fail(f'{name} 还直接导入本地版没有的 {m}（要经过 knowledge_source）')


def kept(rel):return any(rel==k or (k.endswith('/') and rel.startswith(k)) for k in CONFIG['keep'])


def write(target,out):
    """Make target hold exactly the planned files plus the kept ones; return what changed."""
    changed=dict(written=[],removed=[])
    for rel,data in out.items():
        path=target/rel
        if path.is_file() and path.read_bytes()==data:continue
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);changed['written'].append(rel)
    for path in sorted(target.rglob('*'),reverse=True):
        rel=path.relative_to(target).as_posix()
        if path.is_file() and rel not in out and not kept(rel) and not generated(rel):
            path.unlink();changed['removed'].append(rel)
        elif path.is_dir() and not any(path.iterdir()):path.rmdir()
    for k in CONFIG['keep']:
        if not (target/k).exists():fail('要保留的东西不在：'+k)
    return changed


def prepare(target):
    r=subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'prepare_source.py'),'--source',str(target)],capture_output=True,text=True,encoding='utf-8')
    if r.returncode:fail('prepare_source.py 失败：'+(r.stderr or r.stdout)[-800:])


def differences(a,b):
    files=lambda root:{p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    left,right=files(a),files(b)
    return sorted((left^right)|{n for n in left&right if not filecmp.cmp(a/n,b/n,shallow=False)})


def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check',action='store_true',help='不改 source/，只报告它和重新生成的结果有没有不同；不同时退出码 1')
    a=ap.parse_args()
    try:
        out=plan()
        if a.check:
            with tempfile.TemporaryDirectory(prefix='vv-derive-') as folder:
                copy=Path(folder)/'source';shutil.copytree(TARGET,copy)
                write(copy,out);prepare(copy)
                diff=differences(TARGET,copy)
            print(json.dumps(dict(up_to_date=not diff,differences=diff[:50]),ensure_ascii=False,indent=2));return 1 if diff else 0
        changed=write(TARGET,out);prepare(TARGET)
        print(json.dumps(dict(version=json.loads(out['version.json'])['version'],files=len(out),**changed),ensure_ascii=False,indent=2));return 0
    except DeriveError as e:
        print(str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())

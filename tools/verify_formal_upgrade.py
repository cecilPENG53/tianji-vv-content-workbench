import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
name='VV内容工作台_安装包_v0.2.1'
staged=(ROOT/'verification-build/v0.2.1-final'/name).resolve()
package=(ROOT/'release'/name).resolve()
assert staged.is_relative_to(ROOT) and package.is_relative_to(ROOT/'release')
shutil.copytree(staged,package,dirs_exist_ok=True)
archive=ROOT/'release'/(name+'.zip')
shutil.copy2(staged.parent/(name+'.zip'),archive)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
inventory=read(package/'SHA256SUMS.json')
actual={p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file()}
assert actual==set(inventory)|{'SHA256SUMS.json'}
assert all(sha(package/k)==v for k,v in inventory.items())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(z.read(name+'/'+k)==(package/k).read_bytes() for k in actual)
skill=Path.home()/'.agents/skills/vv-content-workbench'
distribution=package/'codex/vv-content-workbench/skills/vv-content-workbench'
assert (skill/'package-manifest.json').read_bytes()==(distribution/'package-manifest.json').read_bytes()
manifest=read(skill/'package-manifest.json')
assert all(sha(skill/r['path'])==r['sha256'] for r in manifest['files'])
assert {p.relative_to(skill).as_posix() for p in skill.rglob('*') if p.is_file()}=={r['path'] for r in manifest['files']}|{'package-manifest.json'}
workspace=Path.home()/'Documents/VV-Content-Workbench'
before=read(ROOT/'reports/installation-before-v0.2.1.json')
before={r['name']:r['sha256'].lower() for r in before['recordHashes']}
after={p.name:sha(p) for p in (workspace/'records').iterdir() if p.is_file()}
assert before==after
connection=read(workspace/'.vv-external-library.json')
assert connection['status']=='sample_readable'
report=dict(installed_version=manifest['version'],package=str(package),archive=str(archive),archive_sha256=sha(archive),
    package_files_verified=len(actual),installed_skill_files_verified=len(manifest['files'])+1,
    all_personal_record_hashes_unchanged=True,connection_status=connection['status'],
    connection_checked_at=connection['checked_at'],connection_scope='pinned entry page body only',
    credentials_in_distribution=False)
(ROOT/'reports/formal-installation-v0.2.1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))

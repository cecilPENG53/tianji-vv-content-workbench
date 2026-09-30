import hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
skill=Path.home()/'.agents/skills/vv-content-workbench'
sys.path.insert(0,str(skill/'scripts'))
import state_service as st
import retrieval_service as rt
import connection_service as cs
import library_sync as ls
import workbench
from common import read_json,write_json
workspace=Path.home()/'Documents/VV-Content-Workbench'
assert cs.check(workspace)['connected']
status=ls.status(workspace);assert status['ready'] and status['available']==113
_,_,state=st.workspace(workspace)
query='圈定人群'
found=rt.search('writing','douyin',query,30,workspace)
reference=next(r for r in state['references'] if r['extensions'].get('remote_node_token')=='G5VxwM8E7iDmgIk8zgLcZez5npd')
assert reference['id'] in [c['source_id'] for c in found['candidates']]
receipt=rt.read(workspace,state['revision'],reference['id'],'全文','验证修复后远程钩子方法可用于工作台创作')
context=rt.bundle(workspace,'writing','douyin','trust',query=query)
assert any(e['source_id']==reference['id'] for e in context['method_evidence'])
assert len(json.dumps(context,ensure_ascii=False))<=8000
health=workbench.doctor(workspace);assert health['local_ok'] and health['remote']['library_sync']['ready']
before=read_json(ROOT/'reports/pre-sync-v0.2.2-record-hashes.json')
assert all(hashlib.sha256((workspace/'records'/name).read_bytes()).hexdigest()==value for name,value in before.items())
package=ROOT/'release/VV内容工作台_安装包_v0.2.2'
manifest=read_json(skill/'package-manifest.json')
assert manifest['version']=='0.2.2'
assert all(hashlib.sha256((skill/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in manifest['files'])
assert (skill/'package-manifest.json').read_bytes()==(package/'codex/vv-content-workbench/skills/vv-content-workbench/package-manifest.json').read_bytes()
inventory=read_json(package/'SHA256SUMS.json')
assert all(hashlib.sha256((package/name).read_bytes()).hexdigest()==value for name,value in inventory.items())
with zipfile.ZipFile(package.parent/(package.name+'.zip')) as z:
    assert z.testzip() is None
    assert not any('/knowledge-local/' in n or '/.vv-remote-catalog.json' in n for n in z.namelist())
result=dict(version='0.2.2',entry_body_read=True,library_documents=113,all_synced=True,
            query=query,matched_remote_method_title=reference['title'],remote_method_in_context=True,
            context_characters=len(json.dumps(context,ensure_ascii=False)),original_snapshots_unchanged=True,
            installed_files_verified=len(manifest['files']),package_checksums_verified=len(inventory),
            private_remote_cache_not_bundled=True)
write_json(ROOT/'reports/v0.2.2-installed-verification.json',result)
print(json.dumps(result,ensure_ascii=False,indent=2))

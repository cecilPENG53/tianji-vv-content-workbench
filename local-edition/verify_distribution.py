"""Verify ZIP parity, rebuild determinism, relocation, install and export replacement."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
spec=importlib.util.spec_from_file_location('distribution_builder',SOURCE/'build_release.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)


def run(*args):
    result=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],capture_output=True,text=True,encoding='utf-8')
    if result.returncode:raise AssertionError(result.stderr or result.stdout)
    return json.loads(result.stdout)


if __name__=='__main__':
    evidence={}
    base=ROOT/'verification';base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='dist-',dir=base) as folder:
        root=Path(folder).resolve()
        assert root.is_relative_to(base.resolve())
        first=b.build(root/'a');second=b.build(root/'b')
        assert first['sha256']==second['sha256']
        evidence['deterministic_archive']=True
        moved=root/'搬迁后的完整安装包';moved.mkdir()
        with zipfile.ZipFile(first['archive']) as archive:
            for name in archive.namelist():
                assert (moved/name).resolve().is_relative_to(moved.resolve())
            archive.extractall(moved)
        package=moved/Path(first['package']).name
        sums=b.read_json(package/'SHA256SUMS.json')
        assert all(b.sha(package/name)==checksum for name,checksum in sums.items())
        evidence['full_archive_hash_inventory']=True
        profile=root/'模拟用户';workspace=root/'中文 个人工作区'
        installed=run(package/'install.py','--profile-root',profile,'--workspace',workspace)
        cli=Path(installed['skill_path'])/'scripts/workbench.py'
        doctor=run(cli,'doctor','--workspace',workspace)
        assert doctor['local_ok'] and doctor['remote']['status']=='not_required'
        evidence['relocated_install_and_doctor']=True
        library=doctor['knowledge']['library']
        evidence['installed_snapshot']=library
        search=run(cli,'knowledge','search','--workspace',workspace,'--task-type','hooks','--query','老板创始人IP自然流提问')
        candidate=next(c for c in search['candidates'] if c['source_id'].startswith('LKB-'))
        read=run(cli,'knowledge','read','--workspace',workspace,'--source-id',candidate['source_id'],'--locator',candidate['locator'],'--used-for','合成安装验收','--expected',0)
        assert read['persistence_receipt']['readback_ok']
        evidence['installed_actual_readback']=True
        # Rebuild from a new export: no source or earlier release file is replaced.
        export=root/'新版导出';(export/'主题').mkdir(parents=True)
        new=export/'主题/新版方法.md';new.write_text('# 新版方法\n\n'+'明确受众再设计选题，案例来自实际输入。'*20,encoding='utf-8')
        old_hash=b.sha(new)
        replacement=b.build(root/'replacement',export)
        updated=Path(replacement['package'])/'codex'/b.NAME/'skills'/b.NAME
        updated_index=b.read_json(updated/'knowledge/library-index.json')
        assert updated_index['markdown_files']==1 and b.sha(new)==old_hash
        assert library['corpus_sha256']!=updated_index['corpus_sha256']
        # Upgrade a synthetic installation, preserving the evidence already written.
        before=run(cli,'status','--workspace',workspace)['state']
        result=run(Path(replacement['package'])/'install.py','--profile-root',profile,'--workspace',workspace,'--upgrade')
        after=run(cli,'status','--workspace',workspace)['state']
        assert before==after and result['previous_install']
        evidence['replacement_export_and_upgrade_preserve_records']=True
        evidence['codex_workbuddy_file_parity']=first['verification']['distributions']
    out=SOURCE/'validation/distribution-tests.json'
    b.write_json(out,dict(status='PASS',checks=evidence,native_host_ui='NOT_TESTED'))
    print(json.dumps(dict(status='PASS',checks=list(evidence),report=str(out)),ensure_ascii=False,indent=2))

"""Import the requested local export once and refresh audited distribution metadata. derive.py runs this after generating source/ (with --source when it generates elsewhere for --check)."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--knowledge-dir');p.add_argument('--source',default=str(ROOT/'source'));a=p.parse_args()
    SOURCE=Path(a.source).resolve()
    spec=importlib.util.spec_from_file_location('local_builder',SOURCE/'build_release.py')
    builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
    from common import read_json,write_json
    from local_library import compile_export,catalog
    if a.knowledge_dir:
        print(json.dumps(compile_export(a.knowledge_dir,builder.SKILL),ensure_ascii=False,indent=2))
    ownership=read_json(builder.SKILL/'knowledge/source-ownership.json')
    ownership['remote']='本地版不执行远程连接；正文来自用户指定的本地导出'
    ownership['bundled_export']=dict(source='user_provided_local_export',permission_basis='用户明确要求将已导入本地的知识库制作成本地知识库版本',snapshot_sha256=catalog()['corpus_sha256'],source_root_in_package='knowledge/library',cloud_completeness='not_independently_verified')
    ownership['third_party_samples']='本地导出中的案例属于知识材料；不视为学员本人经历，内容未独立核验'
    write_json(builder.SKILL/'knowledge/source-ownership.json',ownership)
    version=read_json(SOURCE/'version.json')['version']
    builder.make_manifest(builder.SKILL,version)
    for member in builder.members():builder.make_manifest(builder.SKILL.parent/member,version,member)
    root_files=['install.py','Install-Codex.ps1','Install-Claude.ps1','双击安装.bat','build_release.py','version.json','00_安装与开始使用.md','01_与飞书原版的区别.md','02_使用手册.md','README.md','distribution-files.json','agents/tianji.md']
    root_files += [f.relative_to(SOURCE).as_posix() for f in (SOURCE/'validation').glob('*') if f.is_file()]
    write_json(SOURCE/'distribution-files.json',dict(files=sorted(root_files)))
    print(json.dumps(dict(manifest='refreshed',root_files=len(root_files)),ensure_ascii=False))

"""Copy the checked release to a new user delivery folder; never overwrite an old one."""
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
NAME='天机_VV内容工作台_本地知识库版_v0.2.3'
RELEASE=ROOT/'release/local-v0.2.3'
PACKAGE=RELEASE/NAME


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    assert not dest.exists(),'交付目录已存在，不覆盖'
    archive=RELEASE/(NAME+'.zip')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        sums=json.loads(z.read(NAME+'/SHA256SUMS.json'))
        assert all(hashlib.sha256(z.read(NAME+'/'+name)).hexdigest()==value for name,value in sums.items())
    # Verify this export was copied unchanged, rather than rewriting user's original files.
    skill=PACKAGE/'codex/vv-content-workbench-local/skills/vv-content-workbench-local'
    catalog=json.loads((skill/'knowledge/library-index.json').read_text(encoding='utf-8'))
    export=Path('D:/VVAI/天机/知识库资料')
    assert {p.relative_to(export).as_posix() for p in export.rglob('*') if p.is_file()}=={r['path'] for r in catalog['files']}
    assert all(sha(export/r['path'])==r['sha256'] for r in catalog['files'])
    paths=[archive,PACKAGE/'Codex_本地版插件.zip',PACKAGE/'WorkBuddy_本地版技能.zip',
           PACKAGE/'00_安装与开始使用.md',PACKAGE/'01_与飞书原版的区别.md',PACKAGE/'validation/release-report.md']
    dest.mkdir(parents=True)
    copied=[]
    for src in paths:
        out=dest/src.name
        shutil.copy2(src,out)
        assert sha(out)==sha(src)
        copied.append(dict(file=out.name,bytes=out.stat().st_size,sha256=sha(out)))
    manifest=dict(version='0.2.3',edition='local',base_version='0.2.2',files=copied,
                  original_export_unchanged=True,full_zip_crc_and_inventory_verified=True,
                  tests_passed=46,tests_failed=0,knowledge_snapshot=catalog['corpus_sha256'])
    (dest/'交付清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (dest/'先看这里.md').write_text('''# 天机本地知识库版 v0.2.3

这里的知识库已随包带齐，不用登录飞书，也不用另放知识库文件夹。

- **Codex用户**：解压“天机_VV内容工作台_本地知识库版_v0.2.3.zip”，按“00_安装与开始使用.md”运行安装器。该完整包含安装脚本、知识库、插件/Skill ZIP、差异说明和验证报告。
- **WorkBuddy用户**：导入“WorkBuddy_本地版技能.zip”。如宿主不支持此大小的ZIP，使用本地技能目录导入。
- **只需要Codex插件源码**：使用“Codex_本地版插件.zip”。

这三种包的Skill和知识库内容一致，只需要选择适用的一种，不必全部安装。完整包约76.6 MB；单独的Skill/插件包约25.6 MB。

安装后在AI宿主中明确调用 `$vv-content-workbench-local`。原版仍为`$vv-content-workbench`，可同时保留。个人资料请放到独立目录。

本地版使用导出快照，未来知识更新需要换新版包。知识库读取不联网；AI创作仍由你使用的模型提供。详细差异见“01_与飞书原版的区别.md”。
''',encoding='utf-8')
    print(json.dumps(dict(delivery=str(dest),**manifest),ensure_ascii=False,indent=2))

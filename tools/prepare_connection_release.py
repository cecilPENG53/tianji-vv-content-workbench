"""Prepare the narrowly scoped 0.2.1 source inventory, retaining prior evidence."""
import json
import shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'source'
for name in ('test_distribution.py','test_connection.py'):
    shutil.copy2(ROOT/'tests'/name,source/'tests'/name)
old=source/'validation/v0.2.0-release-report.md'
if not old.exists():shutil.copy2(source/'validation/release-report.md',old)
old_tests=source/'validation/v0.2.0-automated-tests.json'
if not old_tests.exists():shutil.copy2(source/'validation/automated-tests.json',old_tests)
feature=source/'validation/connection-feature-tests.json'
if not feature.exists():feature.write_text(json.dumps({'package_version':'0.2.1','status':'NOT_TESTED'},indent=2),encoding='utf-8')
manifest=source/'release-files.json';allow=json.loads(manifest.read_text(encoding='utf-8'))
allow['files']=sorted(set(allow['files'])|{'scripts/connection_service.py'})
allow['root_files']=sorted(set(allow['root_files'])|{'tests/test_connection.py','validation/v0.2.0-release-report.md','validation/v0.2.0-automated-tests.json','validation/connection-feature-tests.json'})
manifest.write_text(json.dumps(allow,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Updated explicit release inventory and bundled tests.')

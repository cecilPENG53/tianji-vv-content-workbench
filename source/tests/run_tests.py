"""Run real tests and emit machine-readable per-test evidence and acceptance map."""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import traceback
import unittest
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
# Run from the package (source/tests) or through the repository's tests/run_tests.py, which sets VV_REPO_ROOT. VV_SOURCE picks another package to test (the derived local edition); otherwise the one this file sits in.
ROOT=Path(os.environ.get('VV_REPO_ROOT') or Path(__file__).resolve().parents[1])
SOURCE=Path(os.environ.get('VV_SOURCE') or (ROOT/'source' if (ROOT/'source').exists() else ROOT))
os.environ['VV_SOURCE']=str(SOURCE)
sys.path.insert(0,str(Path(__file__).parent))

class RecordedResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.records=[]
    def startTest(self,test):self.started=time.perf_counter();super().startTest(test)
    def record(self,test,status,detail=None):
        method=getattr(test,test._testMethodName)
        self.records.append(dict(test=test.id(),acceptance_ids=list(getattr(method,'acceptance_ids',[])),status=status,expected=test.shortDescription(),actual=detail or '所有行为断言通过',seconds=round(time.perf_counter()-self.started,6),input_fixture='temporary synthetic workspace',performance=getattr(test,'performance',None),retries=0))
    def addSuccess(self,test):super().addSuccess(test);self.record(test,'PASS')
    def addFailure(self,test,err):super().addFailure(test,err);self.record(test,'FAIL',self._exc_info_to_string(err,test))
    def addError(self,test,err):super().addError(test,err);self.record(test,'FAIL',self._exc_info_to_string(err,test))
    def addSkip(self,test,reason):super().addSkip(test,reason);self.record(test,'NOT_TESTED',reason)

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(SOURCE/'validation/automated-tests.json'));a=p.parse_args()
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
    result=unittest.TextTestRunner(verbosity=2,resultclass=RecordedResult).run(suite)
    shell=shutil.which('pwsh') or shutil.which('powershell');ps_version=None
    if os.name=='nt' and shell:
        proc=subprocess.run([shell,'-NoProfile','-Command','$PSVersionTable.PSVersion.ToString()'],capture_output=True,text=True);ps_version=proc.stdout.strip() if proc.returncode==0 else None
    payload=dict(package_version=json.loads((SOURCE/'version.json').read_text(encoding='utf-8'))['version'],environment=dict(os=platform.platform(),python=platform.python_version(),executable=sys.executable,processor=platform.processor(),powershell_version=ps_version),executed_at=datetime.now(timezone.utc).isoformat(),command='python -B tests/run_tests.py --output <report>',passed=len([x for x in result.records if x['status']=='PASS']),failed=len(result.failures)+len(result.errors),skipped=len(result.skipped),tests=result.records,scope='Offline deterministic tests; host output quality and real remote reads are separate',reviewer='unittest runner',retries=0)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':sys.exit(main())

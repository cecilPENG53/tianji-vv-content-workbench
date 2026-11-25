"""Record the local edition's business and corpus behavior test outcomes."""
import argparse
import json
import platform
import sys
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]


class Result(unittest.TextTestResult):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.records=[]
    def startTest(self,test):self.started=time.perf_counter();super().startTest(test)
    def record(self,test,status,detail=None):
        self.records.append(dict(test=test.id(),status=status,description=test.shortDescription(),seconds=round(time.perf_counter()-self.started,3),detail=detail))
    def addSuccess(self,t):super().addSuccess(t);self.record(t,'PASS')
    def addFailure(self,t,e):super().addFailure(t,e);self.record(t,'FAIL',self._exc_info_to_string(e,t))
    def addError(self,t,e):super().addError(t,e);self.record(t,'ERROR',self._exc_info_to_string(e,t))
    def addSkip(self,t,reason):super().addSkip(t,reason);self.record(t,'SKIP',reason)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',default=str(ROOT/'source/validation/automated-tests.json'));args=ap.parse_args()
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py')
    result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
    output=Path(args.output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    value=dict(version=json.loads((ROOT/'source/version.json').read_text(encoding='utf-8'))['version'],edition='local',base_version=json.loads((ROOT/'source/version.json').read_text(encoding='utf-8'))['base_version'],executed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),os=platform.platform(),passed=sum(r['status']=='PASS' for r in result.records),failed=len(result.errors)+len(result.failures),skipped=len(result.skipped),tests=result.records,scope='Offline synthetic business tests; native Codex/WorkBuddy UI import and live model output quality are not covered')
    output.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)

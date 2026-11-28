"""Run the local edition's tests: the original's tests in source/tests, unchanged, against the derived local-edition/source (minus derive.json's test_exclude: the Feishu connection and sync tests and the original's own packaging tests), plus the local edition's own tests in this folder.

    python -B -X utf8 local-edition/tests/run_tests.py --output <report.json>
"""
import argparse
import json
import os
import platform
import sys
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
REPO=ROOT.parent
ORIGINAL_TESTS=REPO/'source/tests'
CONFIG=json.loads((ROOT/'derive.json').read_text(encoding='utf-8'))
os.environ['VV_SOURCE']=str(ROOT/'source')
os.environ['VV_REPO_ROOT']=str(REPO)
for folder in (HERE,ORIGINAL_TESTS):sys.path.insert(0,str(folder))


class Result(unittest.TextTestResult):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.records=[]
    def startTest(self,test):self.started=time.perf_counter();super().startTest(test)
    def record(self,test,status,detail=None):
        method=getattr(test,test._testMethodName,None)
        self.records.append(dict(test=test.id(),origin='original' if test.id().split('.')[0] in ORIGINAL else 'local',acceptance_ids=list(getattr(method,'acceptance_ids',[])),status=status,description=test.shortDescription(),seconds=round(time.perf_counter()-self.started,3),detail=detail))
    def addSuccess(self,t):super().addSuccess(t);self.record(t,'PASS')
    def addFailure(self,t,e):super().addFailure(t,e);self.record(t,'FAIL',self._exc_info_to_string(e,t))
    def addError(self,t,e):super().addError(t,e);self.record(t,'ERROR',self._exc_info_to_string(e,t))
    def addSkip(self,t,reason):super().addSkip(t,reason);self.record(t,'SKIP',reason)


ORIGINAL={p.stem for p in ORIGINAL_TESTS.glob('test_*.py') if p.name not in CONFIG['test_exclude']}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',default=str(ROOT/'source/validation/automated-tests.json'));args=ap.parse_args()
    loader=unittest.defaultTestLoader;suite=unittest.TestSuite()
    for name in sorted(ORIGINAL):suite.addTests(loader.loadTestsFromName(name))
    for p in sorted(HERE.glob('test_*.py')):suite.addTests(loader.loadTestsFromName(p.stem))
    result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
    version=json.loads((ROOT/'source/version.json').read_text(encoding='utf-8'))
    value=dict(version=version['version'],edition='local',base_version=version['base_version'],executed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),os=platform.platform(),
               passed=sum(r['status']=='PASS' for r in result.records),failed=len(result.errors)+len(result.failures),skipped=len(result.skipped),
               original_tests=sum(r['origin']=='original' for r in result.records),local_tests=sum(r['origin']=='local' for r in result.records),original_excluded=sorted(CONFIG['test_exclude']),
               tests=result.records,scope='Original business tests run unchanged on the derived local edition, plus local knowledge-base, installer and relocation tests; offline synthetic workspaces; native Codex/WorkBuddy UI import and live model output quality are not covered')
    output=Path(args.output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)

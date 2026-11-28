"""Development-repository entry for the original edition's tests (R-036).

The tests live only in source/tests (they ship in the package). This wrapper points them at the repository root, so the v0.1.2 baseline under inputs/ is used, and runs source/tests/run_tests.py with the same arguments, --output included:

    python -B -X utf8 tests/run_tests.py --output reports/dev-tests.json
"""
import os
import runpy
import sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
os.environ['VV_REPO_ROOT']=str(ROOT)
os.environ.setdefault('VV_SOURCE',str(ROOT/'source'))
runner=ROOT/'source/tests/run_tests.py'
sys.argv=[str(runner),*sys.argv[1:]]
sys.path.insert(0,str(runner.parent))
runpy.run_path(str(runner),run_name='__main__')

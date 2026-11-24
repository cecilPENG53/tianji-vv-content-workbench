"""跑天机工作台的全部测试，输出逐条结果的 JSON。

用法：python -B -X utf8 tianji-workbench/tests/run_tests.py --output reports/<目录>/automated-tests.json
"""
import argparse
import json
import platform
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


class Recorded(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def startTest(self, test):
        self.started = time.perf_counter()
        super().startTest(test)

    def record(self, test, status, detail=None):
        self.records.append(dict(test=test.id(), status=status, expected=test.shortDescription(),
                                 actual=detail or '所有断言通过', seconds=round(time.perf_counter() - self.started, 3)))

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'PASS')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, 'NOT_TESTED', reason)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True)
    a = p.parse_args()
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_*.py')
    result = unittest.TextTestRunner(verbosity=2, resultclass=Recorded).run(suite)
    import support
    engine_version = json.loads((support.REAL_ENGINE.parents[1] / 'package-manifest.json').read_text(encoding='utf-8-sig'))['version']
    payload = dict(
        subject='天机工作台（tianji-workbench）· 你的档案页', engine_under_test=str(support.REAL_ENGINE), engine_version=engine_version,
        environment=dict(os=platform.platform(), python=platform.python_version(), executable=sys.executable),
        executed_at=datetime.now(timezone.utc).isoformat(),
        command='python -B -X utf8 tianji-workbench/tests/run_tests.py --output <report>',
        passed=sum(r['status'] == 'PASS' for r in result.records), failed=len(result.failures) + len(result.errors),
        skipped=len(result.skipped), tests=result.records,
        scope='离线测试，工作区全部是临时合成数据。FutureEngine 和 ShapeMismatch 两组用测试替身 fake_engine.py 模拟引擎尚未加入的命令，'
              '证明的是网页调用层的行为，不代表真引擎已有这些命令。浏览器里的点击和截图另见 shoot.py 的输出。')
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())

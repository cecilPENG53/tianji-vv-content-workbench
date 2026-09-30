"""Read-only compatibility surface. All writes go through state_service."""
from common import read_json, require
from schemas import validate

def latest(folder):
    from state_service import read_records
    return read_records(folder)

def commit(folder, incoming, expected_revision):
    from state_service import commit as save
    from pathlib import Path
    require(Path(folder).name == 'records', '必须指定工作区 records')
    return save(Path(folder).parent, incoming, expected_revision)

def context(state, platform, purpose, task_id=None):
    from retrieval_service import personal_context
    return personal_context(state, platform, purpose, task_id)

if __name__ == '__main__':
    import sys
    print('底层写入 CLI 已移除；使用 workbench.py commit 或业务命令。',file=sys.stderr)
    sys.exit(2)

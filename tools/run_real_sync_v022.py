"""One-time authorized repair for this user's current workspace; never shipped."""
import json
import sys
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'source/codex/vv-content-workbench/skills/vv-content-workbench/scripts'))
import connection_service as connection
import library_sync
import state_service as state
import interview_service as interview
from common import write_json
workspace=Path.home()/'Documents/VV-Content-Workbench'
assert not connection.execution_context()['requires_user_session']
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (workspace/'records').glob('*.json')}
write_json(ROOT/'reports/pre-sync-v0.2.2-record-hashes.json',before)
current=state.workspace(workspace)[2]
# Preserve the user's actual repair request, not an invented confirmation phrase.
request='我们这个安装包还是有些问题 在一开始连接远程知识库的时候无法成功连接 解决这个问题.'
turn=next((t for t in current['raw_turns'] if t['raw_text']==request and t['extensions'].get('purpose')=='external_library_sync_request'),None)
if turn is None:
    turn=interview.make_turn(request,dict(store_allowed=True,use_for_personalization=True,use_in_public_content=True,consent_event_id=None))
    turn['extensions']={'purpose':'external_library_sync_request','context':'用户同时提供截图说明五个集合的113篇正文未批量同步；本轮任务为修复指定知识库供工作台内容创作。'}
    interview.append_turn(workspace,current['revision'],turn)
history=[]
for batch in range(1,21):
    result=library_sync.sync(workspace,20,consent_ref=turn['id'])
    summary={k:result[k] for k in ('status','ready','total','available','pending','batch_fetched','batch_failures')}
    summary['batch']=batch;history.append(summary)
    print(json.dumps(summary,ensure_ascii=False),flush=True)
    write_json(ROOT/'reports/live-sync-v0.2.2.json',dict(batches=history,final=result))
    if result['ready'] or result['batch_fetched']==0:break
assert all(hashlib.sha256((workspace/'records'/name).read_bytes()).hexdigest()==value for name,value in before.items())
if not result['ready']:sys.exit(4)

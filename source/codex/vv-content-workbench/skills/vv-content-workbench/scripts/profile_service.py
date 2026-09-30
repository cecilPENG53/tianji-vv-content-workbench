"""Personal facts, explicit positioning and rebuildable profile views."""
from common import *
from state_service import mutate,workspace,active,event
from schemas import confirmation,DIMENSIONS

def append(path,expected,collection,row):
    require(collection in ('facts','preferences','positionings','profile_reports','conflicts'),'不支持的档案集合')
    def op(root,s):
        reject_secrets(row)
        s[collection].append(row)
        return dict(id=row['id'],collection=collection)
    return mutate(path,expected,op)

def confirm_positioning(path,expected,identifier,confirmation_event):
    def op(root,s):
        p=find(s['positionings'],identifier)
        confirmation(s,confirmation_event,'positioning',identifier)
        require(p['profile_revision']==s['profile_revision'],'档案已变化，请生成新定位版本后再确认',6)
        s['active_positioning_id']=identifier
        event(s,'positioning',identifier,'confirm',confirmation_ref=confirmation_event)
        return dict(active_positioning_id=identifier,affected_tasks=[t['id'] for t in s['tasks']])
    result=mutate(path,expected,op)
    try: result['profile_view']=build(path,expected+1)['path']
    except (OSError,ValueError): result['warning']='定位已提交；视图待重建，运行profile build'
    return result

def build(path,expected):
    root,_,s=workspace(path)
    require(s['revision']==expected,'资料已更新，请重新读取',3)
    lines=['# 个人内容档案',f"档案版本：{s['profile_revision']}；快照：{s['revision']}",'本文件是可重建视图；编辑本文件不会更改事实源。','']
    for section in DIMENSIONS:
        lines += ['## '+section]
        rows=[f for f in s['facts'] if f['section']==section and active(s,'facts',f)]
        lines += [f"- [{f['status']}/{f['kind']}] {f['text']}（{f['id']}；来源 {', '.join(f['source_refs'])}；公开 {'允许' if f['permissions']['use_in_public_content'] else '未授权'}）" for f in rows] or ['未知／待补充；不自动补编。']
    lines += ['## 当前生效定位',s['active_positioning_id'] or '尚未确认；候选不会自动生效。','## MBTI','可选本人自述。未自报时不生成确定类型，不推断商业资格。']
    for p in s['positionings']:
        lines += ['## '+p['id'],json.dumps(p['fields'],ensure_ascii=False,indent=2),'待验证：'+'；'.join(p['assumptions'])]
    dest=child(root,'profile/个人总档案.md')
    write_bytes(dest,('\n\n'.join(lines)+'\n').encode('utf-8'))
    for report in s['profile_reports']:
        write_bytes(child(root,'profile/reports/'+report['id']+'.md'),report['text'].encode('utf-8'))
    return dict(path=str(dest),rebuilt=True,profile_revision=s['profile_revision'],state_changed=False)

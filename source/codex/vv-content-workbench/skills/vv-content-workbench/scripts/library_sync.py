"""Resumable, subtree-only Feishu text cache. Personal records remain the source of truth."""
from __future__ import annotations
import re
from collections import deque
from common import *
import connection_service as connection
from state_service import workspace,mutate,active,event,effective_scope

CATALOG='.vv-remote-catalog.json'

def _token(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,200}',value),'远程节点标识不合法',4)
    return value

def _data(response):
    require(response.get('ok') is True,'远程目录或正文读取失败',4)
    require(response.get('identity')=='user','远程读取必须使用当前用户身份',4)
    require(isinstance(response.get('data'),dict),'远程响应结构不正确',5)
    return response['data']

def catalog(path,refresh=False):
    root,config,_=workspace(path);target=child(root,CATALOG);source=connection.library()
    roots=source.get('sync_roots',[]);selection=digest([source['url'],roots])
    if target.exists() and not refresh:
        result=read_json(target)
        require(result['url']==source['url'] and result['learner_id']==config['learner_id'],'目录缓存身份不符',4)
        if result['complete'] and result.get('selection_hash')==selection:return result
    entry=_data(connection._run(['wiki','+node-get','--node-token',source['url'],'--as','user','--format','json']))
    token=_token(entry['node_token']);require(token==source['url'].split('/')[-1],'入口节点不匹配',4)
    space=str(entry['space_id']);require(re.fullmatch(r'[0-9]+',space),'空间标识不合法',4)
    nodes={token:entry};pending=deque([token] if entry.get('has_child') else []);seen=set();errors=[]
    # The public landing page is a sibling of the five collections, not their parent.
    # Traverse only explicitly configured roots, each verified inside the entry's space.
    for root_token in roots:
        _token(root_token)
        response=connection._run(['wiki','+node-get','--node-token',root_token,'--as','user','--format','json'])
        if response.get('ok') is not True:
            errors.append(dict(node_token=root_token,reason='collection_unreadable'));continue
        collection=_data(response)
        require(str(collection['space_id'])==space and collection['node_token']==root_token,'集合不属于固定知识空间',4)
        nodes[root_token]=collection
        if collection.get('has_child'):pending.append(root_token)
    while pending:
        parent=pending.popleft()
        if parent in seen:continue
        seen.add(parent)
        response=connection._run(['wiki','+node-list','--space-id',space,'--parent-node-token',parent,
                                  '--page-all','--page-limit','100','--as','user','--format','json'])
        if response.get('ok') is not True:
            errors.append(dict(node_token=parent,reason='children_unreadable'));continue
        data=_data(response)
        if data.get('has_more'):errors.append(dict(node_token=parent,reason='pagination_incomplete'))
        require(isinstance(data.get('nodes'),list),'目录节点列表不正确',5)
        for row in data['nodes']:
            child_token=_token(row['node_token']);_token(row['obj_token'])
            require(row.get('parent_node_token')==parent,'拒绝超出所选子树的目录项',4)
            if child_token in nodes:continue
            nodes[child_token]=row
            require(len(nodes)<=5000,'目录超过5000节点；停止并缩小同步范围',4)
            if row.get('has_child'):pending.append(child_token)
    result=dict(url=source['url'],learner_id=config['learner_id'],selection_hash=selection,checked_at=now(),complete=not errors,
                nodes=[{k:r.get(k) for k in ('node_token','obj_token','obj_type','title','parent_node_token')} for r in nodes.values()],errors=errors,
                refresh_pending=list(nodes) if refresh else [])
    reject_secrets(result)
    with locked(root):write_json(target,result)
    return result

def _sources(state):
    return {r['extensions']['remote_node_token']:r for r in state['references']
            if r['extensions'].get('remote_library_id')==connection.library()['id'] and active(state,'references',r)}

def status(path):
    root,_,state=workspace(path);target=child(root,CATALOG)
    if not target.exists():return dict(status='not_synced',catalog_complete=False,total=0,available=0,pending=0,failed=[],ready=False)
    data=read_json(target)
    require(data['url']==connection.library()['url'] and data['learner_id']==state['learner_id'],'目录缓存身份不符',4)
    refs=_sources(state);available=0;pending=[]
    for node in data['nodes']:
        r=refs.get(node['node_token'])
        if r and r['enabled'] and r['permissions']['store_allowed'] and child(root,r['path']).exists() and digest(child(root,r['path']).read_text(encoding='utf-8'))==r['source_version']:
            available+=1
        else:pending.append(node['node_token'])
    pending=sorted(set(pending)|set(data.get('refresh_pending',[])))
    ready=data['complete'] and not pending
    return dict(status='synced' if ready else 'partial',catalog_complete=data['complete'],total=len(data['nodes']),
                available=available,pending=len(pending),pending_node_tokens=pending,failed=data.get('errors',[]),ready=ready,
                scope='cached text in selected subtree; images, attachments and embedded resources are not downloaded')

def sync(path,max_documents=20,refresh=False,consent_ref=None):
    require(type(max_documents) is int and 1<=max_documents<=50,'单批同步数量须在1—50之间')
    if connection.execution_context()['requires_user_session']:return connection.diagnose(path)
    root,_,state=workspace(path);existing=_sources(state)
    inherited=next((r['permissions'] for r in existing.values()),None)
    if consent_ref:
        consent=find(state['raw_turns'],consent_ref)
        require(consent['kind']!='assistant_question','助手问题不构成同步授权',4)
        permissions={**effective_scope(state,consent),'consent_event_id':consent_ref}
    else:permissions=inherited
    require(permissions and permissions['store_allowed'],'首次同步需引用用户实际同步请求的原话ID（--consent-ref），不可编造授权',6)
    data=catalog(path,refresh)
    pending=[n for n in data['nodes'] if n['node_token'] in data.get('refresh_pending',[]) or n['node_token'] not in existing
             or not child(root,existing[n['node_token']]['path']).exists()
             or digest(child(root,existing[n['node_token']]['path']).read_text(encoding='utf-8'))!=existing[n['node_token']]['source_version']]
    fetched=[];failed=[]
    for node in pending[:max_documents]:
        if node['obj_type'] not in ('doc','docx'):
            failed.append(dict(node_token=node['node_token'],reason='unsupported_type'));continue
        url='https://my.feishu.cn/wiki/'+_token(node['node_token'])
        response=connection._run(['docs','+fetch','--doc',url,'--as','user','--doc-format','markdown'])
        if response.get('ok') is not True:
            failure=connection._failure({},response)['error']
            failed.append(dict(node_token=node['node_token'],**failure))
            if failure['category'] in ('needs_authorization','needs_reauth','tool_unavailable'):break
            continue
        document=_data(response).get('document',{});body=document.get('content')
        if not isinstance(body,str) or not body.strip() or document.get('document_id')!=node['obj_token']:
            failed.append(dict(node_token=node['node_token'],reason='empty_or_mismatched_body'));continue
        try:reject_secrets(response)
        except WorkbenchError:
            failed.append(dict(node_token=node['node_token'],reason='possible_secret_requires_review'));continue
        fetched.append((node,url,body,response))
    receipt=None;saved_tokens=[]
    if fetched:
        def save(root,state):
            current=_sources(state);saved=[]
            for node,url,body,response in fetched:
                token=node['node_token'];hash_value=digest(body)
                identifier='REF-FEISHU-'+digest(token+hash_value)[:32]
                previous=current.get(token)
                # A user's disabled reference is not silently re-enabled by sync.
                historical=[r for r in state['references'] if r['extensions'].get('remote_node_token')==token]
                if historical and previous is None:
                    failed.append(dict(node_token=token,reason='disabled_by_user'));continue
                relative='knowledge-local/vv-feishu/'+token+'/'+hash_value
                target=child(root,relative+'.md')
                if target.exists() and digest(target.read_bytes())!=digest(body.encode('utf-8')):
                    write_bytes(target,body.encode('utf-8'))
                else:write_bytes(target,body.encode('utf-8'),True)
                # Preserve full document response/sidecar locally; never include it in release files.
                write_json(child(root,relative+'.json'),response)
                if previous and previous['id']==identifier:
                    saved.append(identifier);saved_tokens.append(token);continue
                if any(r['id']==identifier for r in state['references']):identifier+='-'+uid('R')
                row=dict(id=identifier,title=node['title'] or token,path=relative+'.md',origin=url,
                         author_or_owner='远程知识库来源，未独立核验作者',permission_basis='用户指定知识库用于本地内容创作；不包含整库公开转载授权',
                         platform='*',topic_tags=['VV-FEISHU'],source_version=hash_value,created_at=now(),enabled=True,
                         permissions=previous['permissions'] if previous else permissions,
                         extensions=dict(remote_library_id=connection.library()['id'],remote_node_token=token,
                                         remote_document_id=node['obj_token'],remote_read_at=now(),provenance='lark_cli_user'))
                state['references'].append(row)
                if previous:event(state,'reference',previous['id'],'supersede',related_id=identifier)
                current[token]=row;saved.append(identifier);saved_tokens.append(token)
            return dict(saved_reference_ids=saved)
        # Snapshot only metadata, once per batch; bodies stay in immutable content-addressed files.
        receipt=mutate(path,workspace(path)[2]['revision'],save)['persistence_receipt']
        with locked(root):
            latest=read_json(child(root,CATALOG))
            if latest['checked_at']==data['checked_at']:
                latest['refresh_pending']=[t for t in latest.get('refresh_pending',[]) if t not in saved_tokens]
                write_json(child(root,CATALOG),latest)
    from retrieval_service import index
    index(path)
    result=status(path)
    result.update(batch_fetched=len(fetched),batch_failures=failed,persistence_receipt=receipt,
                  next_action='本地正文索引可用' if result['ready'] else '继续 knowledge sync；失败项按实际权限或错误修复，不宣称全库完成')
    return result

"""Immutable interview turns, question limits and resumable sessions."""
from common import *
from schemas import DIMENSIONS, confirmation

def question_count(state,session):
    return sum(len(t['question_ids']) for t in state['raw_turns'] if t['id'] in session['turn_refs'] and t['kind']=='assistant_question')

def validate_sessions(state):
    require(sum(s['session_type']=='initial' for s in state['interview_sessions'])<=1,'首次采访只能有一个会话')
    for s in state['interview_sessions']:
        turns=[find(state['raw_turns'],i) for i in s['turn_refs']]
        require(all(t['session_id']==s['id'] for t in turns),'采访事件会话不一致')
        # Strictly rising, from 0. Gaps are allowed: purging one turn takes it out without renumbering the person's other words.
        sequence=[t['sequence'] for t in turns]
        require(all(type(n) is int and n>=0 for n in sequence) and all(a<b for a,b in zip(sequence,sequence[1:])),'采访事件序号必须从0起递增')
        questions=[]
        for t in turns:
            if t['kind']=='assistant_question':
                n=len(t['question_ids']); require(n>0,'提问缺少question_ids')
                if s['session_type']=='initial':
                    require(len(questions)+n<=30,'首次采访最多30问')
                    if len(questions)+n>29: require(t['is_review'] and n==1,'第30问保留给最终核对')
                require(not set(t['question_ids']) & set(questions),'问题ID不能重复')
                questions += t['question_ids']
            elif t['kind']=='user_answer': require(set(t['question_ids'])<=set(questions),'回答引用未提过的问题')
        if s['state']=='completed':
            require(any(t['kind'] in ('user_answer','user_volunteered') for t in turns),'空采访不能完成')
            require(all(v!='unknown' for v in s['dimension_coverage'].values()),'完成前需披露每个维度状态')
            require(s['confirmed_report_id'],'完成采访需人物报告')
            find(state['profile_reports'],s['confirmed_report_id'])
            require(any(t['kind']=='review_confirmation' and t['confirmation']==dict(action='interview_report',target_id=s['confirmed_report_id']) for t in turns),'缺少本人报告核对事件')

def start(path,expected,session_type='initial'):
    from state_service import mutate
    def op(root,s):
        session=dict(id=uid('INT'),session_type=session_type,state='interviewing',turn_refs=[],dimension_coverage={k:'unknown' for k in DIMENSIONS},confirmed_report_id=None,extensions={})
        s['interview_sessions'].append(session)
        return session
    return mutate(path,expected,op)

def make_turn(raw_text,permissions,session_id=None,kind='user_volunteered',question_ids=None,confirmation_value=None,is_review=False,input_channel='text',via=None):
    turn=dict(id=uid('TURN'),session_id=session_id,kind=kind,sequence=0,created_at=now(),raw_text=raw_text,input_channel=input_channel,question_ids=question_ids or [],consent_scope=permissions,sha256=digest(raw_text),is_review=is_review,transcript_reviewed=input_channel!='transcript',confirmation=confirmation_value,extensions={})
    # The confirmation source (chat or workbench button) is written only when the caller states it.
    if via is not None:turn['via']=via
    return turn

def append_turn(path,expected,data,via=None):
    from state_service import mutate
    def op(root,s):
        turn=dict(data)
        if via is not None:
            from schemas import check_via
            require(turn.get('kind')=='review_confirmation' and turn.get('confirmation'),'--via 只用于确认原话（kind=review_confirmation 且带 confirmation）；采访问答不标确认来源')
            turn['via']=check_via(via)
        require('via' not in turn or (turn.get('kind')=='review_confirmation' and turn.get('confirmation')),'确认来源（via）只能记在确认原话上')
        if 'via' in turn:
            from schemas import check_via
            check_via(turn['via'])
        reject_secrets(turn)
        if turn['session_id']:
            session=find(s['interview_sessions'],turn['session_id'])
            require(session['state'] in ('interviewing','review_pending'),'请恢复采访或创建补充会话')
            turn['sequence']=max((find(s['raw_turns'],i)['sequence'] for i in session['turn_refs']),default=-1)+1
            session['turn_refs'].append(turn['id'])
        s['raw_turns'].append(turn)
        from schemas import check,TURN
        check(turn,TURN); validate_sessions(s)
        write_json(child(root,'raw/'+turn['id']+'.json'),turn,True)
        result=dict(turn_id=turn['id'],asked_count=question_count(s,session) if turn['session_id'] else 0)
        if turn.get('confirmation'):
            from schemas import confirmed_via
            result['confirmed_via']=confirmed_via(turn)
        return result
    return mutate(path,expected,op)

def transition(path,expected,session_id,state,coverage=None,report_id=None):
    from state_service import mutate,event
    def op(root,s):
        session=find(s['interview_sessions'],session_id)
        session['state']=state
        if coverage is not None: session['dimension_coverage']=coverage
        if report_id: session['confirmed_report_id']=report_id
        event(s,'session',session_id,'transition',details=dict(state=state))
        return session
    return mutate(path,expected,op)

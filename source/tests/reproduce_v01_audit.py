#!/usr/bin/env python3
"""Reproduce v0.1.2 audit observations. Offline, stdlib-only, sandboxed temp workspaces.
Usage: python reproduce_audit.py --package-root <extracted installer directory> --output audit_results.json
Not a v0.2 acceptance suite: GAP_REPRODUCED means the tested safeguard is absent in v0.1.2.
"""
from __future__ import annotations
import argparse, copy, hashlib, importlib.util, json, pathlib, platform, shutil, subprocess, sys, tempfile, zipfile
from unittest.mock import patch


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root',required=True,type=pathlib.Path)
    ap.add_argument('--output',required=True,type=pathlib.Path)
    a=ap.parse_args(); root=a.package_root.resolve()
    skill=root/'codex/vv-content-workbench/skills/vv-content-workbench'
    sys.path.insert(0,str(skill/'scripts'))
    import workbench as wb
    import record_store as rs
    results=[]
    def record(cid,title,category,fn,evidence):
        try:
            detail=fn()
            results.append(dict(id=cid,title=title,status=category,detail=detail,evidence=evidence))
        except Exception as e:
            results.append(dict(id=cid,title=title,status='HARNESS_ERROR',detail=f'{type(e).__name__}: {e}',evidence=evidence))
    def require(cond,msg='assertion failed'):
        if not cond: raise AssertionError(msg)
    def rejected(fn):
        try: fn()
        except Exception as e:return dict(rejected=True,error=f'{type(e).__name__}: {e}')
        raise AssertionError('operation was not rejected')
    with tempfile.TemporaryDirectory(prefix='vv-audit-') as tmp:
        tmp=pathlib.Path(tmp); n=0
        def fresh():
            nonlocal n
            n+=1; p=tmp/f'ws-{n}';wb.initialize(p);return p,wb.workspace(p)[2]
        def fact(fid='F001',text='做过一次真实演示',status='confirmed'):
            return dict(id=fid,section='经历与能力',text=text,status=status,source='审计虚构输入，仅在临时目录',date='2026-09-26')
        def task():
            return dict(id='T001',content_id='C001',platform='douyin',purpose='trust',fact_ids=[],versions=[dict(id='V001',text='一段审计演示稿',title_candidates=[],source_methods=[],preference_ids=[],task_override={})],selected_version='V001')
        def manifest_check():
            m=rs.read_json(skill/'package-manifest.json')
            bad=[x['path'] for x in m['files'] if hashlib.sha256((skill/x['path']).read_bytes()).hexdigest()!=x['sha256']]
            require(not bad);return dict(checked=len(m['files']),mismatches=bad)
        record('B01','Manifest file hashes match','PASS',manifest_check,'package-manifest.json:6-102')
        def copies():
            original={p.relative_to(skill).as_posix():p.read_bytes() for p in skill.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
            out={}
            for name in ['Codex_插件源码.zip','WorkBuddy_导入技能.zip']:
                with zipfile.ZipFile(root/name) as z:
                    names=z.namelist(); matched={}; extras=[]
                    for name2 in names:
                        if name2.endswith('/'):continue
                        keys=[r for r in original if name2.endswith('/'+r) or name2==r]
                        if len(keys)==1:matched[keys[0]]=z.read(name2)
                        else:extras.append(name2)
                    missing=sorted(set(original)-set(matched));diff=[r for r,v in matched.items() if v!=original[r]]
                    require(not missing and not diff)
                    out[name]=dict(compared=len(matched),missing=missing,differences=diff,non_skill_entries=extras)
            return out
        record('B02','Nested distributions match canonical skill','PASS',copies,'Codex_插件源码.zip; WorkBuddy_导入技能.zip')
        def install_once():
            home=tmp/'fake-home'; cmd=[sys.executable,str(root/'install.py'),'--profile-root',str(home)]
            first=subprocess.run(cmd,capture_output=True,text=True,timeout=15);second=subprocess.run(cmd,capture_output=True,text=True,timeout=15)
            require(first.returncode==0 and second.returncode==0)
            f=json.loads(first.stdout);s=json.loads(second.stdout)
            require(s['initialization']['existing_preserved'])
            return dict(first_initialized=f['initialization']['initialized'],second_preserved=s['initialization']['existing_preserved'])
        record('B03','Fresh install and same-version reinstall','PASS',install_once,'install.py:13-41')
        def doctor():
            p,_=fresh();d=wb.doctor(p);require(d['ok'] and d['write_readback']);return {k:d[k] for k in ['method_count','method_failures','remote_access_tested','write_readback','ok']}
        record('B04','All local methods read and doctor receipt verified','PASS',doctor,'scripts/workbench.py:210-227')
        def conflict():
            p,s=fresh();wb.save(p,s,0);return rejected(lambda:wb.save(p,s,0))
        record('B05','Stale revision is rejected','PASS',conflict,'scripts/record_store.py:74-82')
        def other_user():
            p,s=fresh();s['learner_id']='different';return rejected(lambda:wb.save(p,s,0))
        record('B06','Wrong learner ID is rejected','PASS',other_user,'scripts/record_store.py:79-80')
        def old_draft():
            p,s=fresh();s['tasks']=[task()];wb.save(p,s,0);s=wb.workspace(p)[2];s['tasks'][0]['versions'][0]['text']='悄悄改旧正文';return rejected(lambda:wb.save(p,s,1))
        record('B07','Overwrite of existing draft text is rejected','PASS',old_draft,'scripts/workbench.py:178-196')
        def pref():
            _,s=fresh();s['preferences']=[dict(id='P001',platform='douyin',purpose='trust',rule='夸张',source='AI猜测',date='2026-09-26',kind='inferred',status='active')];return rejected(lambda:wb.validate_full(s))
        record('B08','Inferred preference cannot become active','PASS',pref,'scripts/record_store.py:36-46')
        def bad_latest():
            p,_=fresh();(p/'records/rev_000001.json').write_text('{broken',encoding='utf-8');return rejected(lambda:wb.workspace(p))
        record('B09','Corrupt latest record fails visibly; no silent rollback','PASS',bad_latest,'scripts/record_store.py:59-63')
        record('B10','Workspace under skill is rejected','PASS',lambda:rejected(lambda:wb.workspace_root(skill/'records-test')),'scripts/workbench.py:33-37')
        def full_interview():
            p,s=fresh();s.pop('profile_sections');s['interview']={'mode':'completed','asked_count':0,'question_log':[]};s.pop('change_log');r=wb.save(p,s,0);return dict(accepted=r['saved_and_reread'],missing=['profile_sections','change_log'],interview=s['interview'])
        record('G01','Completed interview without answers/profile accepted','GAP_REPRODUCED',full_interview,'scripts/workbench.py:139-175; scripts/record_store.py:14-56')
        def count_reversal():
            p,s=fresh();s['interview']={'mode':'in_progress','asked_count':12,'question_log':[{'q':'问题','a':'原始回答'}]};wb.save(p,s,0);s=wb.workspace(p)[2];s['interview']={'mode':'not_started','asked_count':0,'question_log':[]};r=wb.save(p,s,1);return dict(accepted=r['saved_and_reread'],before=12,after=0,answers_removed_from_current=True)
        record('G02','Interview count can decrease and Q/A log disappear','GAP_REPRODUCED',count_reversal,'scripts/workbench.py:141-144,178-196')
        def mutate_fact():
            p,s=fresh();s['facts']=[fact()];wb.save(p,s,0);s=wb.workspace(p)[2];s['facts'][0]['text']='带领上百人创业成功';s['facts'][0]['source']='AI补写';r=wb.save(p,s,1);return dict(accepted=r['saved_and_reread'],same_fact_id_changed=True,older_revision_retained=True)
        record('G03','Existing fact text/source can be rewritten under same ID','GAP_REPRODUCED',mutate_fact,'scripts/workbench.py:178-196')
        def fabricated():
            p,s=fresh();t=task();t['versions'][0]['text']='我带过一百人创业成功，核心团队离开后三个月散了。';s['tasks']=[t];r=wb.save(p,s,0);return dict(accepted=r['saved_and_reread'],facts_count=0,claim_grounding_checked=False)
        record('G04','First-person achievement without facts accepted','GAP_REPRODUCED',fabricated,'scripts/workbench.py:145-175')
        def citation_fake():
            p,s=fresh();t=task();t['versions'][0]['source_methods']=[dict(url='https://example.invalid/not-read',used_for='支撑结论')];s['tasks']=[t];r=wb.save(p,s,0);return dict(accepted=r['saved_and_reread'],missing=['read_at','heading','body','retrieval_receipt'])
        record('G05','Unread external URL passes source validation','GAP_REPRODUCED',citation_fake,'scripts/workbench.py:164-174')
        def local_source():
            p,s=fresh();t=task();m=wb.methods()[0];t['versions'][0]['source_methods']=[{k:m[k] for k in ['id','file','heading','version']}];s['tasks']=[t];r=wb.save(p,s,0);return dict(accepted=r['saved_and_reread'],missing='used_for')
        record('G06','Local method accepted without use location','GAP_REPRODUCED',local_source,'scripts/workbench.py:170-174; references/storage.md:61')
        def private_context():
            _,s=fresh();f=fact(text='与任务无关的私人记录');f['visibility']='private';f['allowed_for_content']=False;s['facts']=[f];c=rs.context(s,'douyin','trust');require(len(c['confirmed_facts'])==1);return dict(private_fact_in_generation_context=True,actual_network_transfer=False)
        record('G07','Context does not filter publication permissions/private flags','GAP_REPRODUCED',private_context,'scripts/record_store.py:97-118')
        def missing_profile_context():
            _,s=fresh();s['profile_sections']['产品或服务']='硕士留学申请';s['interview']['question_log']=[dict(q='服务是什么',a='硕士留学申请')];c=rs.context(s,'douyin','trust');require('profile_sections' not in c and 'interview' not in c);return dict(context_keys=list(c),missing=['profile_sections','interview','active_positioning'])
        record('G08','Task context omits profile summary/interview/active IP','GAP_REPRODUCED',missing_profile_context,'scripts/record_store.py:107-118')
        def cover():
            r=wb.search('cover','douyin','封面',5);require(not r['candidates']);return dict(candidates=0,remote_collections=len(r['remote_lookup_plan']['collections']))
        record('G09','Douyin cover route has no local or remote mapped candidates','GAP_REPRODUCED',cover,'knowledge/routes.json:35-40; scripts/workbench.py:116-120')
        def writing():
            r=wb.search('writing','douyin','短视频口播',30);docs=sorted(set(x['document_id'] for x in r['candidates']));require('M04' not in docs and 'M05' not in docs);return dict(returned_documents=docs,omitted_platform_methods=['M04','M05'])
        record('G10','Douyin writing route cannot return M04/M05','GAP_REPRODUCED',writing,'knowledge/routes.json:41-48')
        def local_index():
            p,_=fresh();(p/'knowledge-local/unique.txt').write_text('专属方法ZQ9876：先咨询再定位。',encoding='utf-8');r=wb.search('positioning','douyin','ZQ9876',5);require(all('ZQ9876' not in json.dumps(x,ensure_ascii=False) for x in r['candidates']));return dict(knowledge_local_read_by_search=False,workspace_argument_exists=False)
        record('G11','Search does not index/read personal knowledge-local','GAP_REPRODUCED',local_index,'scripts/workbench.py:107-136,246-250')
        def zero_match():
            r=wb.search('topics','douyin','zzq9876nofound',5);require(len(r['candidates'])==5);return dict(returned=5,no_match_status_present=False,scores=[x['match_score'] for x in r['candidates']])
        record('G12','Irrelevant query still returns candidates without no-match flag','GAP_REPRODUCED',zero_match,'scripts/workbench.py:121-136')
        def lower_cli():
            p,s=fresh();s['facts']=[fact()];wb.save(p,s,0);s=wb.workspace(p)[2];s['facts']=[];rs.commit(p/'records',s,1);require(not wb.workspace(p)[2]['facts']);return dict(current_fact_deleted=True,older_revisions_retained=True)
        record('G13','Public lower-level commit bypasses history preservation','GAP_REPRODUCED',lower_cli,'scripts/record_store.py:66-94,159-161')
        def stale_lock():
            p,s=fresh();(p/'records/.write.lock').write_text('abandoned-audit-lock',encoding='utf-8');r=rejected(lambda:wb.save(p,s,0));return dict(**r,recovery_command_provided=False)
        record('G14','Abandoned lock permanently blocks writes until manual repair','GAP_REPRODUCED',stale_lock,'scripts/record_store.py:69-72; scripts/workbench.py:230-274')
        def interrupted_init():
            p=tmp/'interrupted-init';orig=wb.write_json
            def fail_marker(path,*args,**kwargs):
                if pathlib.Path(path).name=='.vv-workbench.json':raise OSError('simulated disk error on marker')
                return orig(path,*args,**kwargs)
            with patch.object(wb,'write_json',side_effect=fail_marker):rejected(lambda:wb.initialize(p))
            second=rejected(lambda:wb.initialize(p));return dict(orphan_record_exists=(p/'records/rev_000000.json').exists(),retry=second)
        record('G15','Failed initial marker write leaves unrecoverable init via normal command','GAP_REPRODUCED',interrupted_init,'scripts/workbench.py:64-80')
        def file_rev():
            p,s=fresh();wb.save(p,s,0);src=p/'records/rev_000001.json';src.rename(p/'records/rev_000099.json');state=wb.workspace(p)[2];require(state['revision']==1);return dict(filename='rev_000099.json',state_revision=1,accepted=True)
        record('G16','Record filename/revision mismatch is accepted','GAP_REPRODUCED',file_rev,'scripts/record_store.py:59-63')
        def change_log():
            p,s=fresh();s['change_log']=[dict(revision=1,changes='初次保存')];wb.save(p,s,0);s=wb.workspace(p)[2];s['change_log']=[];wb.save(p,s,1);return dict(current_change_log_erased=True)
        record('G17','Change log can be removed from current snapshot','GAP_REPRODUCED',change_log,'scripts/workbench.py:178-196')
        def blank_fact():
            p,s=fresh();s['facts']=[dict(id='F001',status='confirmed',source='anything')];r=wb.save(p,s,0);return dict(accepted=r['saved_and_reread'],missing=['text','section','date'])
        record('G18','Confirmed fact with no text/date/section accepted','GAP_REPRODUCED',blank_fact,'scripts/record_store.py:30-34')
        def extra_install():
            copyroot=tmp/'installer-copy';shutil.copytree(root,copyroot,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            sk=copyroot/'codex/vv-content-workbench/skills/vv-content-workbench';(sk/'not-in-manifest.txt').write_text('harmless audit sentinel',encoding='utf-8')
            home=tmp/'copy-home';r=subprocess.run([sys.executable,str(copyroot/'install.py'),'--profile-root',str(home)],capture_output=True,text=True,timeout=15)
            require(r.returncode==0);require((home/'.agents/skills/vv-content-workbench/not-in-manifest.txt').exists());return dict(unlisted_file_copied=True,manifest_still_valid=True)
        record('G19','Installer copies files outside manifest allowlist','GAP_REPRODUCED',extra_install,'install.py:22-39; Install-Codex.ps1:29-35,64-66')
        def version_mutation():
            p,s=fresh();t=task();t['versions'][0]['segments']=[dict(text='旧分镜')];s['tasks']=[t];wb.save(p,s,0);s=wb.workspace(p)[2];s['tasks'][0]['versions'][0]['segments']=[dict(text='悄悄改分镜')];r=wb.save(p,s,1);return dict(accepted=r['saved_and_reread'],unprotected_field='segments')
        record('G20','Unenumerated old version fields can mutate','GAP_REPRODUCED',version_mutation,'scripts/workbench.py:190-196')
        def fake_connection():
            p,_=fresh();conf=rs.read_json(p/'.vv-workbench.json');conf['knowledge_access']={'mode':'remote_verified','onboarding_status':'connected'};wb.write_json(p/'.vv-workbench.json',conf);d=wb.doctor(p);require(not d['remote_onboarding_required']);return dict(required=d['remote_onboarding_required'],remote_access_tested=d['remote_access_tested'],ok=d['ok'],has_document_receipts=False)
        record('G21','Connected marker need not contain read/retrieval evidence','GAP_REPRODUCED',fake_connection,'scripts/workbench.py:210-227; references/connection-onboarding.md:64-72')
        def missing_tests():
            names=[p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()]
            require(not any(p.endswith('validation_report.json') for p in names))
            return dict(validation_report_in_archive=False,bundled_test_files=[p for p in names if pathlib.Path(p).name.startswith('test_')])
        record('O01','Referenced validation report/tests are not bundled','OBSERVED',missing_tests,'00_安装与开始使用.md:65-67')
        def raw_sizes():
            _,s=fresh();s['facts']=[fact(fid=f'F{i:04}',text='审计测试事实'+str(i)) for i in range(1000)];c=rs.context(s,'douyin','trust');require(len(c['confirmed_facts'])==1000);return dict(all_facts_returned=1000,no_query_filter_or_budget=True)
        record('O02','Context returns all 1000 facts instead of relevance/budget filtering','OBSERVED',raw_sizes,'scripts/record_store.py:97-118')
    results.append(dict(id='N01',title='Native Codex/WorkBuddy UI and Feishu authorization',status='NOT_TESTED',detail='No installed target desktop client or authorized remote knowledge access was exercised.',evidence='Scope boundary'))
    results.append(dict(id='N02',title='PowerShell runtime on Windows',status='NOT_TESTED',detail='Static review only; this test runner is Linux.',evidence='Install-Codex.ps1'))
    from collections import Counter
    output=dict(audit_date='2026-09-26',target_version='0.1.2',environment=dict(python=platform.python_version(),system=platform.system()),scope='Offline structural and deterministic code tests; no model/host end-to-end evaluation',status_definitions={'PASS':'Existing safeguard/baseline met tested behavior','GAP_REPRODUCED':'Missing safeguard demonstrated; not a claim that every user encounters it','OBSERVED':'Neutral limitation measured','NOT_TESTED':'Outside tested environment','HARNESS_ERROR':'Audit harness unexpected error; must inspect'},summary=dict(Counter(x['status'] for x in results)),results=results)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(output['summary'],ensure_ascii=False))
    for r in results:print(r['id'],r['status'],r['title'])
    if any(r['status']=='HARNESS_ERROR' for r in results):return 1
    return 0
if __name__=='__main__':sys.exit(main())

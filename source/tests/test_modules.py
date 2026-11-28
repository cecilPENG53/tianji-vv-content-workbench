"""R-028 (engine part): method catalog. modules list returns what Tianji can do as names and one-line structure, credited to VVAI, mapped onto the existing workflow modules; no method body is in it."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_acceptance import SKILL,Fixture,covers,sc,WorkbenchError
from common import read_json
import modules_service as ms

FIELDS=['id','name','group','use','shape','gives','gets','stops','reads','prompt','prompt_once','stops_once','placeholder','stations','uses_modules','uses_note','credit','skill','skill_dir']
IDS=['positioning','style','topics','ip','marketing','opening','prop','situation','uplift','vlog','analysis']

class ModuleCatalog(unittest.TestCase):
    def rejected(self,call,code=None):
        with self.assertRaises(WorkbenchError) as cm:call()
        if code:self.assertEqual(cm.exception.code,code)
        return str(cm.exception)
    def by_id(self):return {m['id']:m for m in ms.listing()['modules']}

    @covers('MOD01','R028')
    def test_list_returns_the_eleven_capabilities(self):
        """modules list returns eleven entries in the agreed shape: id, name, group, one-line use, deliverable, what you give and get, where it waits, what it reads and the sentence to copy; the two main lines also carry the one-go sentence."""
        out=ms.listing()
        self.assertEqual(([m['id'] for m in out['modules']],out['count'],out['credit']),(IDS,11,'VVAI 调整整理'))
        self.assertEqual([g['id'] for g in out['groups']],['base','topic','route','shared','addon','other'])
        for m in out['modules']:
            self.assertEqual(list(m),FIELDS,m['id']);self.assertEqual(m['credit'],'VVAI 调整整理')
            for key in ('name','use','shape','gives','gets','stops','reads','prompt','placeholder'):self.assertTrue(m[key].strip(),(m['id'],key))
        mods=self.by_id()
        self.assertEqual({m['group'] for m in mods.values()},set(sc.MODULE_GROUPS))
        self.assertEqual([i for i in IDS if mods[i]['prompt_once']],['ip','marketing'])
        for i in ('ip','marketing'):self.assertTrue(mods[i]['stops_once'] and mods[i]['group']=='route')
        self.assertEqual((mods['ip']['name'],mods['marketing']['name'],mods['opening']['name'],mods['vlog']['name']),('IP人设视频全流程','引流获客视频全流程','开头处理','Vlog设计'))
        for needle,module in (('十六法','opening'),('三池','topics'),('十九法','ip'),('十二法','marketing')):self.assertIn(needle,json.dumps(mods[module],ensure_ascii=False))

    @covers('MOD02','R028')
    def test_stations_only_for_the_main_lines_and_vlog(self):
        """Only the two main lines and Vlog list stations: seven, eight and four, numbered from 1, each with a name, what it hands over, what the person does and a stop kind."""
        mods=self.by_id()
        self.assertEqual({i:len(m['stations']) for i,m in mods.items() if m['stations']},dict(ip=7,marketing=8,vlog=4))
        self.assertEqual([s['name'] for s in mods['ip']['stations']],['材料与证据保真','需求与兴趣','内容供给与原选题','选题强化','最终选题','原子生成、全量增补、信息分层与完整初稿','开头处理与最终整合'])
        self.assertEqual([s['name'] for s in mods['marketing']['stations']],['产品与用户理解','获客方向','选题探索','确定本条选题','正文信息','讲述大纲','完整初稿','开头处理与最终整合'])
        for i in ('ip','marketing','vlog'):
            stations=mods[i]['stations'];self.assertEqual([s['n'] for s in stations],list(range(1,len(stations)+1)))
            for s in stations:
                self.assertEqual(list(s),['n','name','gives','you','stop']);self.assertIn(s['stop'],('none','pick','maybe'));self.assertTrue(s['gives'].strip() and s['you'].strip())
        self.assertEqual([s['n'] for s in mods['ip']['stations'] if s['stop']=='pick'],[5,7]);self.assertEqual(mods['ip']['stations'][2]['stop'],'maybe')
        self.assertEqual(mods['marketing']['stations'][-1]['stop'],'pick')

    @covers('MOD03','R028')
    def test_catalog_maps_onto_existing_modules_without_changing_them(self):
        """Every capability says which workflow module it corresponds to or calls; the names resolve in the registry. R-027 batch 1 added four task types to the registry for the four new modules, and the catalog maps each new module onto its own task type."""
        registry=read_json(SKILL/'assets/workflow-registry.json');known={r['task_type']:r['display_name'] for r in reversed(registry['modules'])}
        self.assertEqual((len(registry['modules']),registry['schema_version'],registry['status']),(27,'0.2','IMPLEMENTED_WITH_HOST_SEMANTIC_CONTRACTS'))
        mods=self.by_id()
        for m in mods.values():
            for used in m['uses_modules']:self.assertEqual(used['name'],known[used['task_type']],m['id'])
        self.assertEqual(mods['opening']['uses_modules'],[dict(task_type='hooks',name='钩子')])
        self.assertIn('topics',[u['task_type'] for u in mods['topics']['uses_modules']]);self.assertIn('writing',[u['task_type'] for u in mods['ip']['uses_modules']])
        self.assertEqual([u['task_type'] for u in mods['analysis']['uses_modules']],['benchmark'])
        for new,task in (('prop','prop_design'),('situation','situation_design'),('uplift','content_uplift'),('vlog','vlog_design')):self.assertEqual([u['task_type'] for u in mods[new]['uses_modules']],[task],new)

    @covers('MOD04','R028')
    def test_catalog_holds_structure_only_and_is_checked(self):
        """The packaged catalog has no method body and no source name other than the VVAI credit; a wrong credit, duplicate id, unknown module, over-long text, broken station numbering or a main line without stations is refused, and a damaged file is reported instead of half-used."""
        raw=(SKILL/ms.CATALOG).read_text(encoding='utf-8');data=json.loads(raw);types={r['task_type'] for r in ms.registry()}
        self.assertEqual(data['credit'],'VVAI 调整整理')
        for banned in ('安'+'先生','an'+'-opening','an'+'-personal','老'+'师'):self.assertNotIn(banned,raw)
        def texts(value):
            if isinstance(value,str):yield value
            elif isinstance(value,dict):
                for v in value.values():yield from texts(v)
            elif isinstance(value,list):
                for v in value:yield from texts(v)
        self.assertLessEqual(max(len(t) for t in texts(data)),400)
        sc.validate_catalog(copy.deepcopy(data),types)
        def broken(change):
            bad=copy.deepcopy(data);change(bad);return self.rejected(lambda:sc.validate_catalog(bad,types))
        ip=next(i for i,m in enumerate(data['modules']) if m['id']=='ip');prop=next(i for i,m in enumerate(data['modules']) if m['id']=='prop')
        broken(lambda c:c.update(credit='别的署名'))
        broken(lambda c:c['modules'][prop].update(id='ip'))
        broken(lambda c:c['modules'][prop].update(id='Prop Design'))
        broken(lambda c:c['modules'][prop].update(group='nowhere'))
        self.assertIn('uses_modules',broken(lambda c:c['modules'][prop].update(uses_modules=['not_registered'])))
        self.assertIn('use',broken(lambda c:c['modules'][prop].update(use='长'*121)))
        broken(lambda c:c['modules'][prop].update(prompt=''))
        broken(lambda c:c['modules'][prop].update(body='整段方法正文'))
        broken(lambda c:c['modules'][prop].update(prompt_once='一口气'))
        broken(lambda c:c['modules'][ip].pop('prompt_once'))
        broken(lambda c:c['modules'][ip].update(stations=[]))
        broken(lambda c:c['modules'][ip]['stations'][3].update(n=9))
        broken(lambda c:c['modules'][ip]['stations'][0].update(stop='always'))
        broken(lambda c:c['groups'].pop())
        bad=copy.deepcopy(data);bad['credit']='别的署名'
        with patch.object(ms,'read_json',lambda path:copy.deepcopy(bad) if str(path).endswith('module-catalog.json') else read_json(path)):
            self.assertIn('module-catalog.json',self.rejected(lambda:ms.listing(),5))

    @covers('MOD05','R028')
    def test_command_line(self):
        """modules list from the command line prints the catalog as JSON, with or without --workspace, and answers --help so a shell can probe for it."""
        cli=[sys.executable,'-B','-X','utf8',str(SKILL/'scripts/workbench.py')]
        def run(*args):
            proc=subprocess.run(cli+list(args),capture_output=True,text=True,encoding='utf-8')
            return proc.returncode,proc.stdout or proc.stderr
        code,out=run('modules','list');self.assertEqual(code,0,out);plain=json.loads(out)
        self.assertEqual(([m['id'] for m in plain['modules']],plain['credit']),(IDS,'VVAI 调整整理'))
        with tempfile.TemporaryDirectory(prefix='vv-modules-') as tmp:
            f=Fixture(Path(tmp)/'方法目录 合成工作区');revision=f.rev
            code,out=run('modules','list','--workspace',str(f.path));self.assertEqual((code,json.loads(out)),(0,plain));self.assertEqual(f.rev,revision)
        code,out=run('modules','list','--help');self.assertEqual(code,0);self.assertIn('--workspace',out)

if __name__=='__main__':unittest.main(verbosity=2)

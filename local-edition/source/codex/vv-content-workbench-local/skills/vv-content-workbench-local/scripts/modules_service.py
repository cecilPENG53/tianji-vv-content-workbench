"""Method catalog (R-028): what Tianji can do, one entry per capability, read from assets/module-catalog.json. Names and one-line structure only; no method body is stored or returned here."""
from __future__ import annotations
from common import *
from schemas import validate_catalog

CATALOG='assets/module-catalog.json'
NOTE='目录只有名称和一句话的结构信息，不含方法正文。uses_modules 是这样本事对应或调用的天机现有模块（workflow-registry 里的 task_type），空表示天机原来没有这个模块。'

def registry():
    return read_json(SKILL/'assets/workflow-registry.json')['modules']

def catalog():
    """The packaged catalog, checked on every read; a damaged file is reported, not half-used."""
    data=read_json(SKILL/CATALOG)
    try:validate_catalog(data,{r['task_type'] for r in registry()})
    except WorkbenchError as error:
        raise WorkbenchError(f'方法目录 {CATALOG} 不符合格式（{error}）；这是安装包里的文件，请重新安装',5) from None
    return data

def find_module(identifier):
    row=next((m for m in catalog()['modules'] if m['id']==identifier),None)
    require(row is not None,f'方法目录里没有“{identifier}”；用 modules list 查看有哪些本事（id 例如 ip、marketing、opening）')
    return row

def listing():
    data=catalog();names={}
    for r in registry():names.setdefault(r['task_type'],r['display_name'])
    modules=[]
    for m in data['modules']:
        row={k:m[k] for k in ('id','name','group','use','shape','gives','gets','stops','reads','prompt')}
        row['prompt_once']=m.get('prompt_once');row['stops_once']=m.get('stops_once');row['placeholder']=m['placeholder']
        row['stations']=[dict(s) for s in m.get('stations',[])]
        row['uses_modules']=[dict(task_type=t,name=names[t]) for t in m['uses_modules']];row['uses_note']=m['uses_note']
        row['credit']=data['credit']
        # R-040: the method skill that carries the original package, and where it is installed (None when it is missing).
        row['skill']=m.get('skill');folder=SKILL.parent/m['skill'] if m.get('skill') else None
        row['skill_dir']=str(folder) if folder and (folder/'SKILL.md').is_file() else None
        modules.append(row)
    return dict(modules=modules,groups=data['groups'],credit=data['credit'],catalog_version=data['catalog_version'],count=len(modules),note=NOTE)

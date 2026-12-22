import json,subprocess
from pathlib import Path
plan=json.load(open('plan.json'))
for i,order in enumerate([['rg','cg'],['cg','rg'],['rg','cg']]):
    for repo,p in plan.items():
        queries=[[t[k] for k in ('symbol','file','depth')] for t in p['tasks']]
        for mode in order:
            name=f'{repo}-{mode}-{i}'
            result=subprocess.check_output(['unshare','-Urn','python','run.py',repo,mode],input=json.dumps(queries),text=True,timeout=120)
            Path(name+'.json').write_text(result)
            print(name,json.loads(result)['seconds'],flush=True)

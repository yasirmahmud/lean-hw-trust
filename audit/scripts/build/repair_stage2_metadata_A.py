"""Resolve source metadata in smaller groups, retaining all failed query evidence."""
import json,subprocess
from pathlib import Path
from stage2_A import ROOT,ENV
D=ROOT/'audit/stage2';plans=json.loads((D/'plans.json').read_text())
def repair(name):
 p=next(p for p in plans if p['name']==name);scope=ROOT/p['scope'];file=D/(name+'.modules.json');data=json.loads(file.read_text());mods=set(p.get('explicit_modules',[])+p.get('query_modules',[]))
 for q in data['queries']:mods.update(q['modules'])
 unresolved=[]
 with (D/(name+'.modules-repair.log')).open('w',buffering=1) as log:
  def resolve(ms):
   if not ms:return
   cmd=['lake','query']+[(m.replace('.','/')+'.lean' if '-' in m else '+'+m)+':lean' for m in ms]
   q=subprocess.run(['taskset','-c','0-3']+cmd,cwd=scope,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True)
   log.write('$ '+' '.join(cmd)+'\n'+q.stdout+q.stderr+'\n[AUDIT] exit='+str(q.returncode)+'\n')
   paths=q.stdout.strip().splitlines()
   if q.returncode==0 and len(paths)==len(ms):
    for m,f in zip(ms,paths):data['modules'][m]=dict(path=f,bv_decide='bv_decide' in (scope/f).read_text(errors='replace'))
   elif len(ms)>1:
    k=len(ms)//2;resolve(ms[:k]);resolve(ms[k:])
   else:unresolved.extend(ms)
  resolve(sorted(mods));data['unresolved_module_targets']=unresolved;file.write_text(json.dumps(data,indent=2)+'\n')
 print(name,len(data['modules']),unresolved,flush=True)
repair('lean-mlir')

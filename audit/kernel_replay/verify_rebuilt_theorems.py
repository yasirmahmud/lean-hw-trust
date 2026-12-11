"""Verify counted audit declarations are present as theorems in rebuilt outputs."""
import json,os,sys
sys.dont_write_bytecode=True
from run import O,quote_module
from validate import run
records=[]
for c in json.loads((O/'config.json').read_text()):
 modules=[m for m in c['modules'] if '/isolated/' in (c['oleans'][m] or '')]
 if not modules:continue
 names=[t['theorem'] for t in c['theorems'] if t['module'].replace('«','').replace('»','') in modules]
 d=O/'rebuilt-theorem-validation';d.mkdir(exist_ok=True)
 src=d/(c['scope']+'.lean');log=d/(c['scope']+'.log')
 text='import Lean\n'+''.join('import '+quote_module(m)+'\n' for m in modules)
 text+='open Lean Elab Command\nrun_elab do\n  let env ← getEnv\n'
 for name in names:
  text+='  match env.find? '+json.dumps(name,ensure_ascii=False)+'.toName with\n'
  text+='  | some (.thmInfo _) => pure ()\n  | _ => throwError '+json.dumps('Missing audit theorem: '+name,ensure_ascii=False)+'\n'
 text+='  logInfo '+json.dumps('PASS '+str(len(names))+' counted audit theorems in rebuilt outputs')+'\n'
 src.write_text(text)
 env=dict(os.environ,LEAN_PATH=c['lean_path'],LEAN_NUM_THREADS='1')
 rc=run([c['compiler'],'-j1',str(src)],log,O,env)
 record=dict(scope=c['scope'],modules=modules,audit_theorems=len(names),exit_code=rc,log=str(log.relative_to(O)))
 records.append(record);print(json.dumps(record),flush=True)
 if rc:raise RuntimeError(str(log))
(O/'rebuilt-theorem-validation.json').write_text(json.dumps(records,indent=2)+'\n')

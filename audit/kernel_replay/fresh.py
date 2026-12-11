import sys,json,concurrent.futures,collections
sys.dont_write_bytecode=True
from run import O,execute
cs=json.loads((O/'config.json').read_text())
preferred={'graphiti':'Graphiti','HDLean':'HDLean','LNSym':'Proofs','lambda-hdl':'LambdaHDL','ruby-lean':'Ruby','sail-riscv-lean':'LeanRV64D','kaufmann_saccomani':'PacSat','sparkle':'IP.RV32','sparkle-sidecar':'SparkleProofs','lean-mlir':'SSA.Projects.CIRCT.CIRCT','wavelet':'Wavelet.Thm','LeanHardware':'LeanRTL','systolic-abft-checker':'AbftChecker'}
tasks=[];decisions=[]
for c in cs:
 n=c['scope']
 if n=='sparkle-ip':continue
 if n=='systolic-abft-checker':
  decisions.append(dict(scope=n,status='pending',reason='Awaiting permitted build-output access / absent olean resolution.'));continue
 if c['checker']=='core-replay':
  decisions.append(dict(scope=n,status='skipped',reason='Optional fresh replay is not cheap on the legacy API: full closure replay additionally needs recursor/IR compatibility for dependencies. Default own-module replay is separately completed.'));continue
 m=preferred.get(n)
 if m not in c['modules']:
  hits=[x for x in c['modules'] if x.startswith(m+'.')] if m else []
  m=max(hits,key=lambda x:sum(t['module'].replace('«','').replace('»','')==x for t in c['theorems'])) if hits else min(c['modules'],key=lambda x:(x.count('.'),len(x)))
 if not c['oleans'][m]:decisions.append(dict(scope=n,status='skipped',reason='No compiled olean: '+m));continue
 tasks.append((c,m));decisions.append(dict(scope=n,module=m,status='attempted',timeout_s=1790))
(O/'fresh-plan.json').write_text(json.dumps(decisions,indent=2)+'\n')
tasks.sort(key=lambda t:('mathlib' in t[0]['lean_path'],t[0]['scope']))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for r in ex.map(lambda t:execute(t[0],t[1],'fresh'),tasks):print(json.dumps(r),flush=True)

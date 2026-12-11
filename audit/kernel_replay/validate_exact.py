import sys,os,json,concurrent.futures
sys.dont_write_bytecode=True
from validate import O,configs,run

def validate(c):
 v=c['toolchain'].split(':')[-1];d=O/'validation-exact'/v;d.mkdir(parents=True,exist_ok=True)
 fixture=O/'validation-v2'/v;env=dict(os.environ,LEAN_PATH=str(fixture),LEAN_NUM_THREADS='1');rs=[]
 for m in ['Good','Bad']:
  src=d/(m+'.lean');src.write_text('import LeanChecker\n#eval do\n  replayFromImports '+json.dumps(m)+'.toName\n  IO.println '+json.dumps('PASS exact '+m)+'\n')
  log=d/(m+'.log');rc=run([c['compiler'],'-j1','--tstack=1000000',str(src)],log,O,env);text=log.read_text()
  r=dict(toolchain=c['toolchain'],module=m,exit_code=rc,valid=(rc==0 if m=='Good' else rc!=0 and '(kernel) declaration type mismatch' in text),log=str(log.relative_to(O)));rs.append(r);print(json.dumps(r),flush=True)
 (d/'result.json').write_text(json.dumps(rs,indent=2)+'\n');return rs
cs=[next(c for c in configs if c['toolchain']==tc) for tc in sorted({c['toolchain'] for c in configs if c['checker']!='core-replay'})]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:rs=[r for part in ex.map(validate,cs) for r in part]
(O/'validation-exact.json').write_text(json.dumps(rs,indent=2)+'\n')
assert all(r['valid'] for r in rs)

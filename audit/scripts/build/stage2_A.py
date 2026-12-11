"""Task A3 bounded, logged build runner; reuses resume_A environment conventions."""
import csv,json,os,shlex,subprocess,time,concurrent.futures,threading
from pathlib import Path
ROOT=Path(__import__('os').environ.get('LHW_ROOT', '.'))
ENV=dict(os.environ,PATH=str(Path.home()/'.elan/bin')+':'+os.environ['PATH'],LEAN_CC=str(ROOT/'tools/bin/lean-cc-wrap'),LEAN_AR='/usr/bin/ar',LEAN_NUM_THREADS='4',MAKEFLAGS='-j4',CMAKE_BUILD_PARALLEL_LEVEL='4',CARGO_BUILD_JOBS='4',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',SSL_CERT_FILE='/etc/pki/tls/certs/ca-bundle.crt')
def run(name,scope,commands,slot=0,limit=7200,extra_env=None):
 env=dict(ENV,**(extra_env or {}))
 path=ROOT/'audit/stage2'/ (name+'.log'); records=[];start=time.monotonic()
 with path.open('a',buffering=1) as log:
  log.write('\n=== A3 START '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+' ===\ncwd='+scope+'\nLEAN_NUM_THREADS=4; LEAN_CC='+ENV['LEAN_CC']+'; LEAN_AR=/usr/bin/ar\n')
  for cmd in commands:
   log.write('\n$ '+ ' '.join(shlex.quote(c) for c in cmd)+'\n');t=time.monotonic()
   try:
    p=subprocess.Popen(['taskset','-c',str(slot*4)+'-'+str(slot*4+3)]+cmd,cwd=ROOT/scope,env=env,stdout=log,stderr=log,start_new_session=True)
    try:rc=p.wait(timeout=max(1,limit-(time.monotonic()-start)))
    except subprocess.TimeoutExpired:
     import signal
     os.killpg(p.pid,signal.SIGTERM);time.sleep(2)
     if p.poll() is None:os.killpg(p.pid,signal.SIGKILL)
     p.wait();rc=124
   except OSError as e:log.write(str(e)+'\n');rc=127
   rec=dict(command=cmd,exit=rc,wall_time_s=round(time.monotonic()-t,3));records.append(rec)
   log.write('\n[AUDIT] exit=%s wall_time_s=%s\n'%(rc,rec['wall_time_s']))
   (ROOT/'audit/stage2'/ (name+'.progress.json')).write_text(json.dumps(records,indent=2)+'\n')
   # Continue independent proof files/targets after failures.
   if rc==124 or (rc and cmd[:4]==['lake','exe','cache','get']):break
 data=dict(name=name,scope=scope,commands=records,wall_time_s=round(time.monotonic()-start,3),complete=len(records)==len(commands),log_path=str(path.relative_to(ROOT)))
 (ROOT/'audit/stage2'/(name+'.result.json')).write_text(json.dumps(data,indent=2)+'\n')
 return data

def metadata(plan):
 name=plan['name'];scope=ROOT/plan['scope'];modules={};queries=[]
 with (ROOT/'audit/stage2'/(name+'.modules.log')).open('w') as log:
  for target in ([] if plan.get('query_modules') else plan['targets']):
   cmd=['lake','query',target+':modules'];q=subprocess.run(cmd,cwd=scope,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True)
   log.write('$ '+' '.join(cmd)+'\n'+q.stdout+q.stderr+'\n[AUDIT] exit='+str(q.returncode)+'\n')
   queries.append(dict(target=target,exit=q.returncode,modules=q.stdout.strip().splitlines() if q.returncode==0 else []))
  allmods=set(plan.get('explicit_modules',[])+plan.get('query_modules',[]))
  for q in queries:allmods.update(q['modules'])
  if allmods:
   cmd=['lake','query']+['+'+m+':lean' for m in sorted(allmods)]
   q=subprocess.run(cmd,cwd=scope,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True)
   log.write('$ '+' '.join(cmd)+'\n'+q.stdout+q.stderr+'\n[AUDIT] exit='+str(q.returncode)+'\n')
   if q.returncode==0:
    for m,f in zip(sorted(allmods),q.stdout.strip().splitlines()):modules[m]=dict(path=f,bv_decide='bv_decide' in (scope/f).read_text(errors='replace'))
  for f in plan.get('files',[]):
   # Direct Lean invocation uses this explicit module identity and source path.
   key=Path(f).stem;modules[key]=dict(path=f,bv_decide='bv_decide' in (scope/f).read_text(errors='replace'),direct=True)
 (ROOT/'audit/stage2'/(name+'.modules.json')).write_text(json.dumps(dict(queries=queries,modules=modules),indent=2)+'\n')

if __name__=='__main__':
 import sys
 if sys.argv[1]=='mlir':
  d=run('lean-mlir-rebuild','artifacts/lean-mlir',[['lake','build','SSA']],0)
  rows=list(csv.DictReader((ROOT/'audit/build_log.csv').open()));r=next(r for r in rows if r['name']=='lean-mlir')
  rc=d['commands'][-1]['exit'];r.update(attempt='3',jobs='4',wall_time_s=d['wall_time_s'],env_workaround=r['env_workaround']+';bundled_cadical->3.1.0',result='success' if rc==0 else 'fail',failure_class='none' if rc==0 else ('resource' if rc==124 else 'lean_or_lake'),failure_summary='lake build SSA exited '+str(rc)+' with CC/AR and bundled_cadical->3.1.0; incremental rebuild',log_path=d['log_path'])
  with (ROOT/'audit/build_log.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
  with (ROOT/'audit/build_attempts.csv').open('a',newline='') as f:csv.DictWriter(f,rows[0].keys()).writerow(r)
 else:
  plans=json.loads((ROOT/'audit/stage2/plans.json').read_text())
  def worker(slot):
   for plan in plans[slot::3]:
    metadata(plan)
    run(plan['name'],plan['scope'],plan['commands'],slot+1,plan.get('limit',7200),plan.get('env'))
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(worker,range(3)))

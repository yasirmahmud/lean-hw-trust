"""Resume Task A using the original audit_build.py plans and logging conventions."""
import concurrent.futures,csv,hashlib,json,os,queue,shlex,shutil,subprocess,threading,time
from pathlib import Path
ROOT=Path(__import__('os').environ.get('LHW_ROOT', '.'));os.chdir(ROOT)
FIELDS='name,url,commit_sha,commit_date,lean_toolchain,uses_mathlib,jobs,wall_time_s,result,failure_class,failure_summary,log_path,env_workaround,attempt'.split(',')
rows=list(csv.DictReader(open('audit/build_log.csv')));byname={r['name']:r for r in rows}
lock=threading.Lock();active={}
WORKAROUND='LEAN_CC=lean-cc-wrap;LEAN_AR=/usr/bin/ar;SSL_CERT_FILE=/etc/pki/tls/certs/ca-bundle.crt'
plans={
 'lean-mlir':('',[['lake','exe','cache','get'],['lake','build','SSA']]),
 'graphiti':('',[['lake','exe','cache','get'],['lake','build']]),
 'ruby-lean':('',[['lake','exe','cache','get'],['lake','build']]),
 'sparkle':('',[['lake','build']]),
 'LNSym':('',[['make','-j1','all'],['lake','build','Specs']]),
 'wavelet':('wavelet-core/lean',[['lake','exe','cache','get'],['lake','build','Thm']]),
 'sail-riscv-lean':('',[['lake','build']]),
 'systolic-abft-checker':('',[['bash','lean/check.sh']]),
 'LeanHardware':('',[['lake','build']]),
 'kaufmann_saccomani':('tacas27-pac-sat-lean/src/pac_sat_lean', [['bash','../../scripts/fetch-lean-deps.sh'],['bash','../../scripts/build-lean.sh']]),
}
def save():
 p=Path('audit/build_log.csv.tmp')
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,FIELDS);w.writeheader();w.writerows(rows)
 p.replace('audit/build_log.csv')
 s='# Task A build status\n\nUpdated '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n\n'
 s+='Host host-a; builds in place, initially three four-core scopes (12 total); sole remaining lean-mlir continuation uses 12 threads/cores. Attempt 2 uses `LEAN_CC=tools/bin/lean-cc-wrap` and `LEAN_AR=/usr/bin/ar`. Native outcomes and logs retained in `build_attempts.csv` and `builds/attempt1/`.\n\n'
 s+='Active: '+('; '.join(n+': '+c for n,c in active.items()) or 'none')+'\n\n| Artifact | Attempt | Result | Details |\n|---|---|---|---|\n'
 for r in rows:s+='| '+r['name']+' | '+str(r['attempt'])+' | '+r['result']+' | '+r['failure_summary'].replace('|','/')+' |\n'
 s+='\nOpen doubts and scope limits:\n\n- Zenodo archive contains modified/uncommitted source: no exact source Git SHA exists. Identity is DOI plus verified MD5, not the upstream base commit.\n- LNSym Makefile omits the `specs:` rule; a supplemental `lake build Specs` is recorded separately. AArch64 conformance is skipped by the executable on this x86_64 host.\n- Success means the scoped documented build exited 0; it does not establish theorem soundness, absence of sorry, or benchmark reproducibility. Sparkle optional Mathlib sidecar and full benchmark campaigns are outside the root build scope.\n'
 Path('audit/STATUS_A.md.tmp').write_text(s);Path('audit/STATUS_A.md.tmp').replace('audit/STATUS_A.md')
def init():
 if Path('audit/build_attempts.csv').exists():return
 Path('audit/builds/attempt1').mkdir(exist_ok=True)
 for r in rows:
  r.update(env_workaround='none',attempt='1')
  if r['name'] in ['sparkle','graphiti','LNSym']:
   r.update(failure_class='host_env',failure_summary='Bundled C compiler/archiver requires newer glibc than host 2.28; Lean elaboration runs')
  p=Path(r['log_path']);dest=Path('audit/builds/attempt1')/p.name
  if p.exists():shutil.copy2(p,dest)
  for q in Path('audit/builds').glob(r['name']+'.*json'):
   if '.github.' not in q.name:shutil.copy2(q,Path('audit/builds/attempt1')/q.name)
  old=dict(r);old['log_path']=str(dest)
  if old['failure_summary'].startswith('Pending'):
   txt=p.read_text(errors='replace') if p.exists() else ''
   old.update(result='skipped',failure_class='resource' if 'AUDIT BUILD START' in txt else 'none',failure_summary='Prior run interrupted before command exit was recorded' if 'AUDIT BUILD START' in txt else 'Not attempted before prior run stopped')
  with open('audit/build_attempts.csv','a',newline='') as f:
   w=csv.DictWriter(f,FIELDS)
   if f.tell()==0:w.writeheader()
   w.writerow(old)
 for name in plans:
  byname[name].update(attempt='2',env_workaround=WORKAROUND,result='skipped',failure_class='none',jobs=0,wall_time_s='',failure_summary='Pending: workaround build queued')
 byname['kaufmann_saccomani'].update(lean_toolchain='leanprover/lean4:v4.31.0',uses_mathlib='yes')
 save()
def classify(txt):
 t=txt.lower()
 if 'glibc_' in t or 'unregistered scheme' in t:return 'host_env','Host glibc incompatibility remains; inspect attempt-2 log'
 if any(x in t for x in ['could not resolve host','failed to connect','unable to access','curl: (','download failed','failed to fetch','rpc failed']):return 'network','Dependency/cache download failed; inspect attempt-2 log'
 if any(x in t for x in ['out of memory','bad_alloc','killed','exit code 137']):return 'resource','Process killed or memory allocation failed'
 if any(x in t for x in ['command not found','cannot find -l']):return 'missing_system_dep','External build dependency unavailable'
 return 'lean_or_lake','Build command exited nonzero; inspect attempt-2 log'
def build(name,slot):
 r=byname[name];sub,cmds=plans[name];scope=ROOT/'artifacts'/name/sub
 jobs=12 if name=='lean-mlir' else 4
 if name=='lean-mlir':cmds=[['lake','build','SSA']] # cache already attempted, exit 0, prior attempt-2 segment
 env=dict(os.environ,PATH=os.path.expanduser('~/.elan/bin')+':'+os.environ['PATH'],ELAN_TOOLCHAIN=r['lean_toolchain'],LEAN_CC=str(ROOT/'tools/bin/lean-cc-wrap'),LEAN_AR='/usr/bin/ar',LEAN_NUM_THREADS=str(jobs),MAKEFLAGS='-j'+str(jobs),CMAKE_BUILD_PARALLEL_LEVEL='4',CARGO_BUILD_JOBS='4',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',ZSTD_NBTHREADS='4',GIT_TERMINAL_PROMPT='0',SSL_CERT_FILE='/etc/pki/tls/certs/ca-bundle.crt')
 cpus='0-11' if jobs==12 else f'{slot*4}-{slot*4+3}';start=time.monotonic();results=[]
 with open(r['log_path'],'a',buffering=1) as log:
  log.write('\n=== AUDIT ATTEMPT 2 START '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+' ===\nWorking directory: '+str(scope)+'\nToolchain: '+r['lean_toolchain']+'\nLEAN_CC='+env['LEAN_CC']+'; LEAN_AR=/usr/bin/ar; LEAN_NUM_THREADS='+str(jobs)+'; CPU affinity='+cpus+'; SSL_CERT_FILE='+env['SSL_CERT_FILE']+'\n')
  with lock:r.update(jobs=jobs,failure_summary='Pending: workaround build running');active[name]='starting';save()
  for cmd in [['lean','--version'],['lake','--version']]+cmds:
   label=' '.join(shlex.quote(x) for x in cmd);log.write('\n$ '+label+'\n');t=time.monotonic()
   with lock:active[name]=label;save()
   rc=subprocess.call(['taskset','-c',cpus]+cmd,cwd=scope,env=env,stdout=log,stderr=log)
   log.write('\n[AUDIT] exit=%d wall_time_s=%.3f command=%s\n'%(rc,time.monotonic()-t,label));results.append(dict(command=label,exit=rc,wall_time_s=round(time.monotonic()-t,3)))
   # Cache failure is evidence: do not silently launch a source Mathlib rebuild.
   if rc and name!='LNSym':break
  elapsed=round(time.monotonic()-start,3)
  text=Path(r['log_path']).read_text(errors='replace').split('=== AUDIT ATTEMPT 2 START')[-1]
  ok=all(x['exit']==0 for x in results) and len(results)==len(cmds)+2
  cls,summary=('none','Documented build command exited 0 with LEAN_CC/LEAN_AR workaround') if ok else classify(text)
  if name=='kaufmann_saccomani':summary+='; verified Zenodo archive; no exact Git commit'
  log.write('\n=== AUDIT ATTEMPT 2 END result=%s elapsed=%.3fs ===\n'%('success' if ok else 'fail',elapsed))
  # Bring project-owned nested logs into the audit log as evidence.
  if name=='systolic-abft-checker':
   for p in sorted((scope/'logs').glob('*_lean/*')):
    if p.is_file():log.write('\n=== '+str(p)+' ===\n'+p.read_text(errors='replace'))
  result=dict(name=name,result='success' if ok else 'fail',wall_time_s=elapsed,commands=results,attempt=2,env_workaround=WORKAROUND)
  Path('audit/builds/'+name+'.result.json').write_text(json.dumps(result,indent=2)+'\n')
  with lock:
   r.update(result=result['result'],failure_class=cls,failure_summary=summary,wall_time_s=elapsed);active.pop(name);save()
   with open('audit/build_attempts.csv','a',newline='') as f:csv.DictWriter(f,FIELDS).writerow(r)
 print(name+' '+result['result'],flush=True)
def main():
 init();q=queue.Queue()
 for name in plans:
  if byname[name]['result']!='success':q.put(name)
 def worker(slot):
  while True:
   try:name=q.get_nowait()
   except queue.Empty:return
   build(name,slot)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:list(p.map(worker,range(3)))
 Path('audit/RESUME_A_COMPLETE').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n')
if __name__=='__main__':main()

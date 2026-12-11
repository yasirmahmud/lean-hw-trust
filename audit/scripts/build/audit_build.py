import os,time,json,csv,subprocess,threading,concurrent.futures,queue
from pathlib import Path
ROOT=Path(__import__('os').environ.get('LHW_ROOT', '.'));os.chdir(str(ROOT))
FIELDS='name,url,commit_sha,commit_date,lean_toolchain,uses_mathlib,jobs,wall_time_s,result,failure_class,failure_summary,log_path'.split(',')
rows=list(csv.DictReader(open('audit/build_log.csv')))
byname={r['name']:r for r in rows};byname['sparkle']['uses_mathlib']='no'
lock=threading.Lock();active={};finished=[]
plans={
 'lean-mlir':('',[['lake','exe','cache','get'],['lake','build','SSA']]),
 'LNSym':('',[['make','-j1','all']]),
 'graphiti':('',[['lake','exe','cache','get'],['lake','build']]),
 'sparkle':('',[['lake','build']]),
 'lambda-hdl':('',[['lake','build']]),
 'HDLean':('',[['lake','build']]),
 'ruby-lean':('',[['lake','exe','cache','get'],['lake','build']]),
 'wavelet':('wavelet-core/lean',[['lake','exec','cache','get'],['lake','build','Thm']]),
 'sail-riscv-lean':('',[['lake','build']]),
 'systolic-abft-checker':('',[['bash','lean/check.sh']]),
 'LeanHardware':('',[['lake','build']]),
}
def save():
 with open('audit/build_log.csv.tmp','w') as f:
  w=csv.DictWriter(f,FIELDS);w.writeheader();w.writerows(rows)
 os.replace('audit/build_log.csv.tmp','audit/build_log.csv')
 with open('audit/STATUS_A.md.tmp','w') as f:
  f.write('# Task A running status\n\nUpdated '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n\n')
  f.write('Elan installed; all 11 GitHub repositories verified and cloned. Zenodo download/checksum/extraction is tracked separately. Toolchain installation logs: `audit/toolchain-install.log`, `audit/toolchain-nightly-install.log`.\n\n')
  f.write('Active scopes (4 CPU cores and LEAN_NUM_THREADS=4 each, maximum 3):\n\n')
  for name,status in active.items():f.write('- '+name+': '+status+'\n')
  if not active:f.write('- None\n')
  f.write('\n| Artifact | Result | Details |\n|---|---|---|\n')
  for r in rows:f.write('| '+r['name']+' | '+r['result']+' | '+r['failure_summary'].replace('|','/')+' |\n')
  f.write('\nPending/skipped rows labeled Pending are provisional. A success requires a documented build command exiting 0. No upstream code edits, benchmark campaigns, or commercial EDA runs. See `audit/methodology_A.md` for scope and provenance.\n\nNext: monitor active logs, then complete Zenodo Lean development and review all outcomes.\n')
 os.replace('audit/STATUS_A.md.tmp','audit/STATUS_A.md')
def classify(txt):
 t=txt.lower()
 if any(x in t for x in ['glibc_', 'glibcxx_', 'error while loading shared libraries']):return 'lean_or_lake','Pinned toolchain cannot start on host (runtime/ABI incompatibility)'
 if any(x in t for x in ['could not resolve host','failed to connect','unable to access','curl: (','http error','download failed','failed to fetch','network is unreachable','rpc failed']):return 'network','Dependency/cache download or network failure; inspect full log'
 if any(x in t for x in ['out of memory','bad_alloc','killed','exit code 137']):return 'resource','Process killed or memory allocation failed; inspect full log'
 if any(x in t for x in ['command not found','no such file or directory: cargo','no such file or directory: cmake','cannot find -l']):return 'missing_system_dep','Required external build dependency unavailable; inspect full log'
 return 'lean_or_lake','Lean/Lake/build command exited nonzero; inspect full log'
def build(name,slot):
 r=byname[name];sub,commands=plans[name];scope=ROOT/'artifacts'/name/sub
 pin=r['lean_toolchain'];key=pin.replace('/','--').replace(':','---')
 if ':nightly-' in pin:key=key.replace('--lean4---','--lean4-nightly---')
 tc=Path(os.path.expanduser('~/.elan/toolchains'))/key
 with lock:active[name]='Waiting for pinned toolchain '+pin;save()
 while not tc.is_dir():time.sleep(5)
 env=dict(os.environ,PATH=os.path.expanduser('~/.elan/bin')+':'+os.environ['PATH'],LEAN_NUM_THREADS='4',MAKEFLAGS='-j4',CMAKE_BUILD_PARALLEL_LEVEL='4',CARGO_BUILD_JOBS='4',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',ZSTD_NBTHREADS='4',ELAN_TOOLCHAIN=pin,GIT_TERMINAL_PROMPT='0')
 cpus='%d-%d'%(slot*4,slot*4+3);start=time.monotonic();had_success=False;bad=False
 with open(r['log_path'],'a',buffering=1) as log:
  log.write('\n=== AUDIT BUILD START '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+' ===\n')
  log.write('Working directory: '+str(scope)+'\nToolchain: '+pin+'\nCPU affinity: '+cpus+'; LEAN_NUM_THREADS=4; make -j1 for LNSym recipe sequencing.\n')
  with lock:r.update(jobs=4,wall_time_s='',failure_summary='Pending: build running');active[name]='Building';save()
  for cmd in [['lean','--version'],['lake','--version']]+commands:
   label=' '.join(cmd);log.write('\n$ '+label+'\n');t=time.monotonic()
   with lock:active[name]=label;save()
   rc=subprocess.call(['taskset','-c',cpus]+cmd,cwd=str(scope),env=env,stdout=log,stderr=log)
   log.write('\n[AUDIT] exit=%d wall_time_s=%.3f command=%s\n'%(rc,time.monotonic()-t,label))
   if cmd in commands:
    if rc:
     bad=True
     # A cache failure is retained, but still attempt the requested actual build.
     if cmd[0]=='lake' and cmd[1] in ['exe','exec'] and 'cache' in cmd:continue
     break
    had_success=True
  elapsed=round(time.monotonic()-start,3)
  if bad:
   cls,summary=classify(Path(r['log_path']).read_text(errors='replace'))
   result='partial' if had_success else 'fail'
  else:cls,summary,result='none','Documented build command exited 0','success'
  log.write('\n=== AUDIT BUILD END result=%s elapsed=%.3fs ===\n'%(result,elapsed))
  with lock:r.update(result=result,failure_class=cls,failure_summary=summary,wall_time_s=elapsed);active.pop(name);finished.append(name);save()
  json.dump({'name':name,'result':result,'wall_time_s':elapsed},open('audit/builds/'+name+'.result.json','w'),indent=2)
 print(name+' '+result,flush=True)
work=queue.Queue()
for name in ['lean-mlir','LNSym','graphiti','sparkle','lambda-hdl','HDLean','ruby-lean','wavelet','sail-riscv-lean','systolic-abft-checker','LeanHardware']:work.put(name)
def worker(slot):
 while True:
  try:name=work.get_nowait()
  except queue.Empty:return
  build(name,slot);work.task_done()
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(worker,range(3)))
with lock:save()

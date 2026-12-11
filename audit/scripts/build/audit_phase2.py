import os,time,json,csv,subprocess,threading,concurrent.futures,re
from pathlib import Path
ROOT=Path(__import__('os').environ.get('LHW_ROOT', '.'));os.chdir(str(ROOT))
names=['sparkle','lambda-hdl','HDLean','ruby-lean','graphiti','wavelet','lean-mlir','LNSym','sail-riscv-lean','systolic-abft-checker','LeanHardware']
while not all(Path('audit/builds/'+n+'.result.json').exists() for n in names):time.sleep(5)
# Let the first supervisor finish its final atomic CSV/status write.
time.sleep(5)
rows=list(csv.DictReader(open('audit/build_log.csv')));byname={r['name']:r for r in rows};lock=threading.Lock();active={}
def save():
 with open('audit/build_log.csv.tmp','w') as f:
  w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
 os.replace('audit/build_log.csv.tmp','audit/build_log.csv')
 with open('audit/STATUS_A.md.tmp','w') as f:
  f.write('# Task A running status\n\nUpdated '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n\nInitial GitHub build attempts completed. Phase 2: Zenodo Lean development and direct check of LNSym Specs (missing Makefile recipe).\n\n')
  f.write('Active (four cores each): '+('; '.join(n+': '+s for n,s in active.items()) or 'none')+'\n\n| Artifact | Result | Details |\n|---|---|---|\n')
  for r in rows:f.write('| '+r['name']+' | '+r['result']+' | '+r['failure_summary'].replace('|','/')+' |\n')
  f.write('\nZenodo archive verified: 1730807972 bytes, MD5 8d58272ce3b8cf2fa9a20c6fdce87385. Its modified/uncommitted source has no exact Git commit; CSV commit fields are blank. See methodology_A.md.\n\nNext: finish phase 2, consolidate nested logs, verify source state and review classifications.\n')
 os.replace('audit/STATUS_A.md.tmp','audit/STATUS_A.md')
def run(name,scope,cmds,cpus):
 r=byname[name];pin=r['lean_toolchain'];env=dict(os.environ,PATH=os.path.expanduser('~/.elan/bin')+':'+os.environ['PATH'],ELAN_TOOLCHAIN=pin,LEAN_NUM_THREADS='4',MAKEFLAGS='-j4',CMAKE_BUILD_PARALLEL_LEVEL='4',CARGO_BUILD_JOBS='4',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',ZSTD_NBTHREADS='4',GIT_TERMINAL_PROMPT='0')
 start=time.monotonic();results=[]
 with open(r['log_path'],'a',buffering=1) as log:
  log.write('\n=== AUDIT PHASE 2 START '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+' ===\nWorking directory: '+str(scope)+'\nToolchain: '+pin+'; LEAN_NUM_THREADS=4; CPU affinity '+cpus+'\n')
  with lock:r.update(jobs=4,failure_summary='Pending: phase 2 running');active[name]='starting';save()
  for cmd in cmds:
   label=' '.join(cmd);log.write('\n$ '+label+'\n');t=time.monotonic()
   with lock:active[name]=label;save()
   rc=subprocess.call(['taskset','-c',cpus]+cmd,cwd=str(scope),env=env,stdout=log,stderr=log)
   elapsed=time.monotonic()-t;log.write('\n[AUDIT] exit=%d wall_time_s=%.3f command=%s\n'%(rc,elapsed,label));results.append((label,rc))
  elapsed=time.monotonic()-start
  log.write('\n=== AUDIT PHASE 2 END elapsed=%.3fs ===\n'%elapsed)
 return results,elapsed
r=byname['kaufmann_saccomani'];r.update(lean_toolchain='leanprover/lean4:v4.31.0',uses_mathlib='yes',failure_summary='Pending Lean build; verified Zenodo archive; no exact Git commit')
with lock:save()
def zenodo():
 name='kaufmann_saccomani';r=byname[name];scope=ROOT/'artifacts'/name/'tacas27-pac-sat-lean/src/pac_sat_lean'
 results,elapsed=run(name,scope,[['lean','--version'],['lake','--version'],['bash','../../scripts/fetch-lean-deps.sh'],['bash','../../scripts/build-lean.sh']],'0-3')
 ok=results[-1][1]==0;s=Path(r['log_path']).read_text(errors='replace')
 with lock:
  r.update(wall_time_s=round(elapsed,3),result='success' if ok else 'fail',failure_class='none' if ok else ('lean_or_lake' if 'GLIBC_' in s else 'network' if any(x in s for x in ['Could not resolve','unable to access','curl: (']) else 'lean_or_lake'),failure_summary='Lean-only build script exited 0; verified archive has no exact Git commit' if ok else 'Lean-only build failed; inspect log; verified archive has no exact Git commit')
  active.pop(name);save()
 json.dump({'name':name,'result':r['result'],'commands':results},open('audit/builds/'+name+'.result.json','w'),indent=2)
def lnsym():
 name='LNSym';r=byname[name];initial=r.copy();scope=ROOT/'artifacts'/name
 results,elapsed=run(name,scope,[['lake','build','Specs']],'4-7')
 with lock:
  r.update(wall_time_s=round(float(initial['wall_time_s'])+elapsed,3),failure_summary=initial['failure_summary']+'; supplemental Specs '+('exited 0' if results[-1][1]==0 else 'failed'))
  if initial['result']=='success' and results[-1][1]!=0:r.update(result='partial',failure_class='lean_or_lake')
  active.pop(name);save()
 json.dump({'commands':results,'wall_time_s':elapsed},open('audit/builds/LNSym.supplement.json','w'),indent=2)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 futures=[pool.submit(zenodo),pool.submit(lnsym)]
 for f in futures:f.result()
Path('audit/PHASE2_COMPLETE').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n')

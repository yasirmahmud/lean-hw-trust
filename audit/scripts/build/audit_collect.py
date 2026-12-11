import os, json, csv, subprocess, time, concurrent.futures, urllib.request, urllib.error
ROOT=__import__('os').environ.get('LHW_ROOT', '.')
os.chdir(ROOT)
repos=[('sparkle','Verilean/sparkle'),('lambda-hdl','lambdaclass/lambda-hdl'),('HDLean','nathsou/HDLean'),('ruby-lean','satnam6502/rebase-2026'),('graphiti','VCA-EPFL/graphiti'),('wavelet','plum-umd/wavelet'),('lean-mlir','opencompl/lean-mlir'),('LNSym','leanprover/LNSym'),('sail-riscv-lean','opencompl/sail-riscv-lean'),('systolic-abft-checker','amarelyy/systolic-abft-checker'),('LeanHardware','hkust-zhiyao/LeanHardware')]
fields='name,url,commit_sha,commit_date,lean_toolchain,uses_mathlib,jobs,wall_time_s,result,failure_class,failure_summary,log_path'.split(',')
rows=[dict.fromkeys(fields,'') for x in range(12)]
for row,(name,repo) in zip(rows,repos+[('kaufmann_saccomani','')]):
 row.update(name=name,url='https://github.com/'+repo if repo else 'https://doi.org/10.5281/zenodo.24584511',result='skipped',failure_class='none',failure_summary='Pending source verification; no build attempted',jobs=0,log_path='audit/builds/'+name+'.log')
def save():
 with open('audit/build_log.csv.tmp','w') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
 os.replace('audit/build_log.csv.tmp','audit/build_log.csv')
 with open('audit/collection_state.json','w') as f: json.dump(rows,f,indent=2)
save()
open('audit/STATUS_A.md','w').write('# Task A running status\n\nElan installation in progress (explicit PATH; profile is read-only). Verifying canonical repository URLs and cloning sources, with three concurrent clones. CSV `skipped` rows whose summary says Pending are provisional, not completed audit outcomes. Builds have not started. Build concurrency will be capped at 16 jobs.\n')
def clone(item):
 idx,(name,repo)=item;row=rows[idx];start=time.monotonic()
 with open(row['log_path'],'w') as log:
  log.write('Source verification and clone started '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n');log.flush()
  try:
   req=urllib.request.Request('https://api.github.com/repos/'+repo,headers={'User-Agent':'Lean-audit-build'})
   with urllib.request.urlopen(req,timeout=90) as response: data=json.load(response)
   with open('audit/builds/'+name+'.github.json','w') as f: json.dump(data,f,indent=2)
   row['url']=data['html_url'];log.write('Canonical GitHub URL: '+row['url']+'\n');log.flush()
   rc=subprocess.call(['git','clone',row['url']+'.git','artifacts/'+name],stdout=log,stderr=log,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
   if rc: row.update(result='fail',failure_class='network',failure_summary='git clone exited '+str(rc))
   else:
    path='artifacts/'+name
    row['commit_sha']=subprocess.check_output(['git','-C',path,'rev-parse','HEAD']).decode().strip()
    row['commit_date']=subprocess.check_output(['git','-C',path,'show','-s','--format=%cI','HEAD']).decode().strip()
    row['failure_summary']='Pending build-plan review; clone succeeded'
    log.write('Commit: '+row['commit_sha']+'\nCommit date: '+row['commit_date']+'\n')
  except Exception as e:
   log.write(repr(e)+'\n');row.update(result='fail',failure_class='network',failure_summary='Source verification failed: '+str(e))
  row['wall_time_s']=round(time.monotonic()-start,2)
 return name
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for name in pool.map(clone,enumerate(repos)):
  save(); print('Collected '+name,flush=True)
save()

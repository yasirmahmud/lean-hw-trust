#!/usr/bin/env python3
"""Regenerate the 20 EPFL miters; commands and results retained in JSON."""
import os,pathlib,subprocess,json,shutil,time
root=pathlib.Path(__file__).resolve().parent.parent
abc=os.environ.get('YOSYS_ABC') or shutil.which('yosys-abc') or 'yosys-abc'
records=[]
shutil.copyfile(str(root/'tools/src/epfl/LICENSE'),str(root/'benchmarks/epfl/LICENSE'))
for src in sorted((root/'tools/src/epfl/arithmetic').glob('*.aig'))+sorted((root/'tools/src/epfl/random_control').glob('*.aig')):
 name=src.stem; rel='benchmarks/epfl/'
 original=rel+'original/'+name+'.aig'; opt=rel+'optimized/'+name+'.aig'; miter=rel+'miters/'+name+'.aig'; cnf=rel+'cnf/'+name+'.cnf'
 shutil.copyfile(str(src),str(root/original))
 cmds=['read_aiger '+original+'; strash; balance; rewrite; refactor; balance; rewrite; rewrite -z; balance; refactor -z; rewrite -z; balance; write_aiger -s '+opt,
       'miter -n '+original+' '+opt+'; strash; write_aiger '+miter+'; write_cnf '+cnf]
 for idx,cmd in enumerate(cmds):
  start=time.time()
  try:
   p=subprocess.run([abc,'-c',cmd],cwd=str(root),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,universal_newlines=True,timeout=180)
   (root/('tools/logs/epfl-'+name+'-'+str(idx)+'.log')).write_text(p.stdout)
   records.append({'name':name,'command':cmd,'exit':p.returncode,'seconds':time.time()-start,'source':str(src.relative_to(root))})
  except subprocess.TimeoutExpired:
   records.append({'name':name,'command':cmd,'exit':'timeout','seconds':180}); break
 (root/'benchmarks/epfl/generation.json').write_text(json.dumps(records,indent=2))
 if (root/cnf).exists():
  q=root/cnf; q.write_text('\n'.join(x for x in q.read_text().splitlines() if x.strip())+'\n')
 print(name,flush=True)

import csv,json,re,os,importlib.util,subprocess
from pathlib import Path
R=Path(__import__('os').environ.get('LHW_ROOT', '.')); O=R/'audit/leanchecker_full'
spec=importlib.util.spec_from_file_location('hw',R/'tools/lean-hw-audit/lean_hw_audit.py'); hw=importlib.util.module_from_spec(spec);spec.loader.exec_module(hw)
plans=json.loads((R/'audit/stage2/plans.json').read_text())
build={r['name']:r for r in csv.DictReader((R/'audit/build_log.csv').open())}
classified=list(csv.DictReader((R/'audit/trust/theorems_classified.tsv').open(),delimiter='\t'))
summary=list(csv.DictReader((R/'audit/trust/summary.csv').open()))
config=[]
for p in plans:
 n=p['name'];scope=R/p['scope'];project='sparkle' if n.startswith('sparkle') else n
 # This mirrors the audit's search paths without calling Lake or writing its caches.
 extra=[scope/d for d in ({'LeanHardware':['case_cpu/memory/lean','case_cpu/bridge','case_cpu/lean']}).get(n,[])]
 if n=='systolic-abft-checker':
  pin=build[n]['lean_toolchain']; compiler=str(Path.home()/'.elan/toolchains'/pin.replace('/','--').replace(':','---')/'bin/lean')
  env=dict(os.environ,LEAN_PATH=str(scope/'.lake/build/lib/lean'),LEAN_NUM_THREADS='1')
 else: compiler,env=hw.lean_environment(scope,extra,1);pin=(scope/'lean-toolchain').read_text().strip()
 mods=set()
 for f in (R/'audit/trust').glob(n+'*.lean'):
  # Do not absorb sparkle-ip/sidecar into root scope.
  if f.stem != n and not f.stem.startswith(n+'.b'):continue
  for m in re.findall(r'^import (\S+)',f.read_text(),re.M):
   if m!='Lean':mods.add(m.replace('«','').replace('»',''))
 tsv=R/'audit/trust'/f'{n}.tsv'
 if tsv.exists():
  for row in csv.reader(tsv.open(),delimiter='\t'):
   if len(row)>1: mods.add(row[1].replace('«','').replace('»',''))
 counted=[r for r in classified if r['project']==n]
 mods.update(r['module'].replace('«','').replace('»','') for r in counted)
 paths=env['LEAN_PATH'].split(':');files={}
 for m in sorted(mods):
  rel=m.replace('.','/')+'.olean';files[m]=next((str(Path(d)/rel) for d in paths if (Path(d)/rel).is_file()),None)
 tc=Path(compiler).parent; checker=tc/'leanchecker'
 c=dict(scope=n,project=project,cwd=str(scope),toolchain=pin,compiler=compiler,checker=str(checker) if checker.exists() else 'core-replay',lean_path=env['LEAN_PATH'],modules=sorted(mods),oleans=files,theorems=counted,total=sum(int(r['theorems']) for r in summary if r['project']==n))
 
 if n=='wavelet': c['replay_source']='ReplayKernelV424.lean'
 if n=='lean-mlir': c['replay_source']='ReplayIRNightly.lean'
 config.append(c)
 (O/f'modules.{n}.txt').write_text('\n'.join(sorted(mods))+'\n')
 print(n,pin,len(mods),'theorems',len(counted),c['total'],'missing',','.join(m for m,f in files.items() if not f))
for proj in sorted({c['project'] for c in config}):
 cs=[c for c in config if c['project']==proj]
 (O/f'modules.{proj}.txt').write_text('\n'.join(sorted({m for c in cs for m in c['modules']}))+'\n')
(O/'config.json').write_text(json.dumps(config,indent=2)+'\n')
(O/'host.txt').write_text(subprocess.check_output(['hostname'],universal_newlines=True)+subprocess.check_output(['free','-g'],universal_newlines=True))
# v4.24 has the same replay API but finalizeImport predates explicit isModule.
src=(O/'replay/Replay.lean').read_text()
(O/'replay/ReplayV424.lean').write_text(src.replace('(isModule := true)','(level := .server)'))

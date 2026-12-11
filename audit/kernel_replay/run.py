import os,sys,json,time,subprocess,concurrent.futures,csv,re,shlex,resource
from pathlib import Path
sys.dont_write_bytecode=True
from validate import replay_cmd,stack
O=Path(__file__).resolve().parent

def quote_module(m):
 return '.'.join(p if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_']*",p) else '«'+p+'»' for p in m.split('.'))

def execute_once(c,m,mode='default'):
 env=dict(os.environ,LEAN_PATH=c['lean_path'],LEAN_NUM_THREADS='1',PATH=str(Path.home()/'.elan/bin')+':'+os.environ['PATH'],LEAN_CC='$ROOT/tools/bin/lean-cc-wrap',LEAN_AR='/usr/bin/ar')
 env['LEAN_SYSROOT']=str(Path(c['compiler']).parent.parent)
 env['PATH']=str(Path(c['compiler']).parent)+':'+env['PATH']
 d=O/('logs' if mode=='default' else 'fresh')/c['scope'];d.mkdir(parents=True,exist_ok=True)
 log=d/(m+'.log');cmd=replay_cmd(c)+(['--fresh'] if mode=='fresh' else [])+[quote_module(m)]
 if mode=='fresh' and c['checker']=='core-replay':cmd=[c['compiler'],'-j1','--run',str(O/'replay/Fresh.lean'),quote_module(m)]
 if c.get('exact') or (mode=='default' and c['checker']!='core-replay' and os.environ.get('REPLAY_EXACT')=='1'):
  src=O/'replay'/('exact-fresh' if mode=='fresh' else 'exact')/c['toolchain'].split(':')[-1]/(m+'.lean');src.parent.mkdir(parents=True,exist_ok=True)
  entry='replayFromFresh' if mode=='fresh' else 'replayFromImports'
  src.write_text('import LeanChecker\n#eval do\n  '+entry+' '+json.dumps(quote_module(m),ensure_ascii=False)+'.toName\n  IO.println '+json.dumps('PASS exact '+m)+'\n')
  cmd=[c['compiler'],'-j1','--tstack=1000000',str(src)]
 actual=['/usr/bin/time','-v','nice','-n','10']+cmd
 if mode=='fresh':actual=['/usr/bin/timeout','--signal=TERM','--kill-after=10s','1790s']+actual
 start=time.monotonic()
 with log.open('w') as f:
  f.write('AUDIT_PACKAGE '+c['cwd']+'\nCWD '+str(O)+'\nLEAN_PATH='+c['lean_path']+'\nLEAN_NUM_THREADS=1\nCOMMAND '+' '.join(shlex.quote(x) for x in actual)+'\n');f.flush()
  rc=subprocess.call(actual,cwd=str(O),env=env,stdout=f,stderr=subprocess.STDOUT,preexec_fn=stack)
 elapsed=time.monotonic()-start
 text=log.read_text(errors='replace')
 def number(pattern):
  hit=re.search(pattern,text);return float(hit.group(1)) if hit else None
 r=dict(scope=c['scope'],project=c['project'],module=m,mode=mode,exit_code=rc,wall_s=round(elapsed,3),user_s=number(r'User time \(seconds\): ([\d.]+)'),system_s=number(r'System time \(seconds\): ([\d.]+)'),peak_rss_kib=number(r'Maximum resident set size \(kbytes\): (\d+)'),log=str(log.relative_to(O)),command=actual,lean_path=c['lean_path'])
 (d/(m+'.json')).write_text(json.dumps(r,indent=2)+'\n')
 return r

def preserve_attempt(r):
 d=O/'attempts'/r['scope'];d.mkdir(parents=True,exist_ok=True)
 src=O/r['log'];base=d/(r['module']+'.'+str(time.time_ns() if hasattr(time,'time_ns') else int(time.time()*1000000)))
 dest=base.with_suffix(base.suffix+'.log');dest.write_text(src.read_text())
 prior=dict(r,log=str(dest.relative_to(O)));base.with_suffix(base.suffix+'.json').write_text(json.dumps(prior,indent=2)+'\n')

def execute(c,m,mode='default'):
 prior=O/'logs'/c['scope']/(m+'.json')
 if mode=='default' and prior.exists():preserve_attempt(json.loads(prior.read_text()))
 r=execute_once(c,m,mode)
 if mode=='default' and r['exit_code']==139 and c['checker']!='core-replay':
  preserve_attempt(r)
  r=execute_once(dict(c,exact=True),m,mode)
 return r

if __name__=='__main__':
 cs=json.loads((O/'config.json').read_text())
 valid=[r for f in (O/'validation-v2').glob('*/result.json') for r in json.loads(f.read_text())]
 only=set(sys.argv[1:])
 for c in cs:
  if only and c['scope'] not in only:continue
  rs=[r for r in valid if r['toolchain']==c['toolchain']]
  assert len(rs)==2 and all(r['valid'] for r in rs),'Validation failed: '+c['toolchain']
 # 12 concurrent checker processes, each single worker; time wrappers add 12
 # processes, keeping the orchestrator and checks below the cap of 32.
 tasks=[(c,m) for c in cs for m in c['modules'] if c['oleans'][m]]
 only=set(sys.argv[1:]);tasks=[(c,m) for c,m in tasks if not only or c['scope'] in only]
 if os.environ.get('REPLAY_ALLOW_DIRECT_OUTPUTS')!='1':tasks=[(c,m) for c,m in tasks if '/.lake/' in c['oleans'][m]]
 if os.environ.get('REPLAY_FORCE')!='1':tasks=[(c,m) for c,m in tasks if not (O/'logs'/c['scope']/(m+'.json')).exists() or json.loads((O/'logs'/c['scope']/(m+'.json')).read_text())['exit_code']!=0]
 subprocess.call(['free','-g'])
 failed_commands=0
 with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get('REPLAY_JOBS','8'))) as ex:
  fs={ex.submit(execute,c,m):(c,m) for c,m in tasks}
  for i,f in enumerate(concurrent.futures.as_completed(fs),1):
   r=f.result();failed_commands+=int(r['exit_code']!=0);print(json.dumps(dict(done=i,total=len(tasks),**r)),flush=True)
 raise SystemExit(1 if failed_commands else 0)

"""Add project-local imported module identities observed in verbose Lake output."""
import json,re,subprocess
from pathlib import Path
from stage2_A import ROOT,ENV
D=ROOT/'audit/stage2'
PREFIXES={'sparkle':['Sparkle','SparkleProof','IP','Tools','Examples','Tests'],'sparkle-ip':['Sparkle','SparkleProof','IP','Tools','Examples','Tests'],'sparkle-sidecar':['SparkleProofs'],'lean-mlir':['SSA','LeanMLIR','Blase','BlaseTest','Blasewuzla','BlasewuzlaMain','TacBench','SexprPBV'],'graphiti':['Graphiti','GraphitiTest'],'LNSym':['Arm','Correctness','Specs','Proofs','Tactics'],'wavelet':['Wavelet'],'ruby-lean':['Ruby','SquareOfSum','SquareofSumAristotle','BirdMeertens','KadaneBench','KadaneDiagrams','AdderDiagrams','CrcDiagrams','AdderNetlist','LawDiagrams'],'lambda-hdl':['LambdaHDL'],'HDLean':['HDLean','Designs','Tests'],'sail-riscv-lean':['LeanRV64D'],'kaufmann_saccomani':['PacSat'],'LeanHardware':['LeanRTL','LeanSpec','SpecIR']}
def expand(p):
 name=p['name'];dest=D/(name+'.modules.json')
 if not dest.exists() or not (D/(name+'.result.json')).exists():return
 data=json.loads(dest.read_text())
 if data.get('observed_expanded'):return
 scope=ROOT/p['scope'];txt=(D/(name+'.log')).read_text(errors='replace')
 obs=set(m for m in re.findall(r'^.*?\[\d+/\d+\] (?:Built|Replayed) ([^\s():]+)(?: \([^\n]*\))?$',txt,re.M) if m.split('.')[0] in PREFIXES.get(name,[]))
 missing=sorted(obs-set(data['modules']));unresolved=[]
 with (D/(name+'.modules-observed.log')).open('w',buffering=1) as log:
  def resolve(ms):
   if not ms:return
   cmd=['lake','query']+[(m.replace('.','/')+'.lean' if '-' in m else '+'+m)+':lean' for m in ms]
   q=subprocess.run(['taskset','-c','0-3']+cmd,cwd=scope,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True)
   log.write('$ '+' '.join(cmd)+'\n'+q.stdout+q.stderr+'\n[AUDIT] exit='+str(q.returncode)+'\n');paths=q.stdout.strip().splitlines()
   if q.returncode==0 and len(paths)==len(ms):
    for m,f in zip(ms,paths):data['modules'][m]=dict(path=f,bv_decide='bv_decide' in (scope/f).read_text(errors='replace'),origin='imported module observed in build log')
   elif len(ms)>1:
    k=len(ms)//2;resolve(ms[:k]);resolve(ms[k:])
   else:unresolved.extend(ms)
  for i in range(0,len(missing),100):resolve(missing[i:i+100])
 data['observed_expanded']=True;data['observed_unresolved']=unresolved;dest.write_text(json.dumps(data,indent=2)+'\n')
 print(name,'project modules',len(data['modules']),'bv_decide files',sum(v['bv_decide'] for v in data['modules'].values()),'unresolved',unresolved,flush=True)
if __name__=='__main__':
 for p in json.loads((D/'plans.json').read_text()):expand(p)

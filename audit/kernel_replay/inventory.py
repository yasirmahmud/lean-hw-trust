import json,csv,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;cs=json.loads((O/'config.json').read_text())
with (O/'scopes.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['scope','project','toolchain','compiler','checker','audit_cwd','LEAN_PATH'])
 for c in cs:w.writerow([c[k] for k in ['scope','project','toolchain','compiler','checker','cwd','lean_path']])
with (O/'olean_inventory.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['scope','module','olean','bytes','mtime_ns','counted_theorems'])
 for c in cs:
  for m in c['modules']:
   p=Path(c['oleans'][m]) if c['oleans'][m] else None;s=p.stat() if p else None
   w.writerow([c['scope'],m,str(p) if p else '',s.st_size if s else '',s.st_mtime_ns if s else '',sum(t['module'].replace('«','').replace('»','')==m for t in c['theorems'])])
for p in sorted({c['project'] for c in cs}):
 mods={t['module'].replace('«','').replace('»','') for c in cs if c['project']==p for t in c['theorems']}
 (O/f'modules.with-theorems.{p}.txt').write_text('\n'.join(sorted(mods))+'\n')
# Inputs are recorded without rewriting any pre-existing audit file.
paths=[O.parent/'trust/summary.csv',O.parent/'trust/theorems_classified.tsv',O.parent/'stage2/plans.json',O.parent.parent/'tools/trust_audit.py',O.parent.parent/'tools/lean-hw-audit/lean_hw_audit.py']
paths += list((O.parent/'trust').glob('*.lean'))+list((O.parent/'trust').glob('*.tsv'))
(O/'audit_inputs.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p)+'\n' for p in sorted(set(paths))))

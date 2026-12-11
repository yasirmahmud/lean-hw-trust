import csv,json,collections,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent
cs=json.loads((O/'config.json').read_text())
results=[]
for f in sorted((O/'logs').glob('*/*.json')):
 results.append(json.loads(f.read_text()))
by={(r['scope'],r['module']):r for r in results}
attempts=[json.loads(f.read_text()) for folder in ['attempts','attempts-interrupted'] for f in (O/folder).glob('*/*.json')]
fields=['project','toolchain','checker_used','modules_checked','modules_passed','failed','modules_total','theorems_covered','theorems_total','theorems_in_passed_modules','theorems_attempted','total_cpu_s']
rows=[]
for p in sorted({c['project'] for c in cs}):
 scopes=[c for c in cs if c['project']==p]
 # IP scopes can repeat a root scope module: count module/toolchain once.
 module_keys={(c['toolchain'],m) for c in scopes for m in c['modules']}
 status={}
 for c in scopes:
  for m in c['modules']:
   r=by.get((c['scope'],m))
   if r:
    key=(c['toolchain'],m)
    status[key]=min(status.get(key,r['exit_code']),r['exit_code'])
 covered=passed_thm=0
 for c in scopes:
  for t in c['theorems']:
   m=t['module'].replace('«','').replace('»','');r=by.get((c['scope'],m))
   if r:covered+=1;passed_thm+=int(r['exit_code']==0)
 cpu=sum((r['user_s'] or 0)+(r['system_s'] or 0) for r in results+attempts if r['project']==p)
 rows.append(dict(project=p,toolchain=';'.join(sorted({c['toolchain'].split(':')[-1] for c in scopes})),checker_used=('core replay / pinned kernel API' if all(c['checker']=='core-replay' for c in scopes) else 'leanchecker (CLI / replayFromImports API)'),modules_checked=len(status),modules_passed=sum(v==0 for v in status.values()),failed=sum(v!=0 for v in status.values()),modules_total=len(module_keys),theorems_covered=passed_thm,theorems_total=sum(c['total'] for c in scopes),theorems_in_passed_modules=passed_thm,theorems_attempted=covered,total_cpu_s=round(cpu,2)))
with (O/'summary.tsv').open('w') as f:
 w=csv.DictWriter(f,fields,delimiter='\t');w.writeheader();w.writerows(rows)
with (O/'results.tsv').open('w') as f:
 fields2=['scope','project','module','mode','exit_code','wall_s','user_s','system_s','peak_rss_kib','log'];w=csv.DictWriter(f,fields2,delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(results)
with (O/'theorem_coverage.tsv').open('w') as f:
 fields3=['scope','module','theorem','attempted','checked','passed','log'];w=csv.DictWriter(f,fields3,delimiter='\t');w.writeheader()
 for c in cs:
  for t in c['theorems']:
   m=t['module'].replace('«','').replace('»','');r=by.get((c['scope'],m))
   w.writerow(dict(scope=c['scope'],module=m,theorem=t['theorem'],attempted=int(r is not None),checked=int(r is not None and r['exit_code']==0),passed=int(r is not None and r['exit_code']==0),log=r['log'] if r else ''))
for r in rows:print('\t'.join(str(r[k]) for k in fields))

# Supplementary replay has separate accounting from default corpus replay.
fresh=[json.loads(f.read_text()) for f in sorted((O/'fresh').glob('*/*.json'))]
with (O/'fresh-results.tsv').open('w') as f:
 fields4=['scope','project','module','exit_code','wall_s','user_s','system_s','peak_rss_kib','log'];w=csv.DictWriter(f,fields4,delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(fresh)

"""Verify accounting and evidence; --complete requires every inventory entry."""
import sys,json,csv,hashlib,collections
from pathlib import Path
O=Path(__file__).resolve().parent
cs=json.loads((O/'config.json').read_text());rs=[json.loads(p.read_text()) for p in (O/'logs').glob('*/*.json')];by={(r['scope'],r['module']):r for r in rs}
assert len(by)==len(rs)
issues=[]
for c in cs:
 assert len(c['theorems'])==c['total'],c['scope']
 for t in c['theorems']:assert t['module'].replace('«','').replace('»','') in c['modules']
 for m in c['modules']:
  r=by.get((c['scope'],m))
  if not r:issues.append((c['scope'],m,'unchecked'));continue
  expected=c['lean_path'] if '/isolated/' in (c['oleans'][m] or '') else c.get('audit_lean_path',c['lean_path'])
  assert r['lean_path']==expected,(c['scope'],m,'path mismatch')
  log=(O/r['log']).read_text()
  assert r['command'][0]=='/usr/bin/time' and r['command'][2:5]==['nice','-n','10']
  if r['exit_code']==0:
   assert 'Command terminated by signal' not in log,(c['scope'],m)
   assert all(r[k] is not None for k in ['user_s','system_s','peak_rss_kib']),r
   assert 'PASS' in log or 'replaying' in log,(c['scope'],m,'missing replay evidence')
  else:issues.append((c['scope'],m,'failed: '+str(r['exit_code'])))
for line in (O/'audit_inputs.sha256').read_text().splitlines():
 digest,path=line.split('  ',1);assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
v=json.loads((O/'validation.json').read_text());assert len(v)==16 and all(r['valid'] for r in v)
e=json.loads((O/'validation-exact.json').read_text());assert len(e)==12 and all(r['valid'] for r in e)
for r in v+e:
 assert (O/r['log']).is_file()
 if r['module']=='Bad':assert '(kernel) declaration type mismatch' in (O/r['log']).read_text()
a=json.loads((O/'adapter-validation.json').read_text());assert len(a)==4 and all(r['valid'] for r in a)
for r in a:
 assert hashlib.sha256((O/r['source']).read_bytes()).hexdigest()==r['source_sha256']
 assert (O/r['log']).is_file()
 if r['module']=='Bad':assert '(kernel) declaration type mismatch' in (O/r['log']).read_text()
coverage=list(csv.DictReader((O/'theorem_coverage.tsv').open(),delimiter='\t'));assert len(coverage)==sum(c['total'] for c in cs)
summary=list(csv.DictReader((O/'summary.tsv').open(),delimiter='\t'));assert len(summary)==12
assert sum(int(r['theorems_total']) for r in summary)==len(coverage)
for b in json.loads((O/'isolated-builds.json').read_text()):
 assert hashlib.sha256(Path(b['original']).read_bytes()).hexdigest()==b['sha256'],b['original']
 assert hashlib.sha256(Path(b['copy']).read_bytes()).hexdigest()==b['sha256'],b['copy']
 assert Path(b['output']).is_relative_to(O) if hasattr(Path,'is_relative_to') else str(b['output']).startswith(str(O)+'/')
 if b['exit_code']==0:assert Path(b['output']).exists(),b['output']
rebuilt=json.loads((O/'rebuilt-theorem-validation.json').read_text())
assert len(rebuilt)==3 and all(r['exit_code']==0 for r in rebuilt)
assert sum(r['audit_theorems'] for r in rebuilt)==21
for r in rebuilt:assert (O/r['log']).exists()
print('Verified input hashes, pinned search paths, validations, resource records, module-to-theorem coverage, and 12-project accounting.')
print('Results:',len(rs),'scope-module records;',sum(r['exit_code']==0 for r in rs),'passing;',len(issues),'unresolved inventory entries')
(O/'verification.json').write_text(json.dumps(dict(complete=not issues,scope_module_results=len(rs),passed=sum(r['exit_code']==0 for r in rs),unresolved=issues,audit_theorems=len(coverage),covered=sum(int(r['checked']) for r in coverage),covered_in_passed_modules=sum(int(r['passed']) for r in coverage)),indent=2)+'\n')
if '--complete' in sys.argv and issues:
 print('Whole-corpus completion gate FAILED: '+str(len(issues))+' unresolved scope-module entries.')
 for item in issues:print('\t'.join(item))
 raise SystemExit(1)

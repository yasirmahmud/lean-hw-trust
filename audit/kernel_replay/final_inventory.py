"""Resolved post-continuation outputs; preserve original metadata baseline."""
import csv,json,hashlib,re
from pathlib import Path
O=Path(__file__).resolve().parent
cs=json.loads((O/'config.json').read_text())
with (O/'olean_inventory.final.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t')
 w.writerow(['scope','module','olean','bytes','mtime_ns','provenance'])
 for c in cs:
  for m in c['modules']:
   p=Path(c['oleans'][m]);s=p.stat()
   w.writerow([c['scope'],m,str(p),s.st_size,s.st_mtime_ns,'isolated source-copy build' if '/isolated/' in str(p) else 'original artifact output'])
with (O/'scopes.final.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['scope','toolchain','original_audit_LEAN_PATH','isolated_rebuild_LEAN_PATH'])
 for c in cs:w.writerow([c['scope'],c['toolchain'],c.get('audit_lean_path',c['lean_path']),c['lean_path'] if c.get('audit_lean_path') else ''])
with (O/'isolated-build-resources.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['scope','module','exit_code','user_s','system_s','peak_rss_kib','log'])
 for b in json.loads((O/'isolated-builds.json').read_text()):
  text=(O/b['log']).read_text()
  def value(pattern):
   match=re.search(pattern,text)
   return match.group(1) if match else ''
  w.writerow([b['scope'],b['module'],b['exit_code'],value(r'User time \(seconds\): ([\d.]+)'),value(r'System time \(seconds\): ([\d.]+)'),value(r'Maximum resident set size \(kbytes\): (\d+)'),b['log']])

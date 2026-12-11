#!/usr/bin/env python3
import pathlib,csv,hashlib,json,subprocess
root=pathlib.Path(__file__).resolve().parent.parent
bench=root/'benchmarks'; rows=[]; hashes=[]
sha=subprocess.check_output(['git','-C',str(root/'tools/src/epfl'),'rev-parse','HEAD']).decode().strip()
for p in sorted(bench.rglob('*')):
 if not p.is_file() or p.name in ['manifest.csv','SHA256SUMS','README.md','update_manifest_B.py']:continue
 rel=p.relative_to(bench).as_posix();parts=p.relative_to(bench).parts
 if parts[0]=='sources':continue
 data=p.read_bytes(); digest=hashlib.sha256(data).hexdigest();size='';note='sha256='+digest
 if parts[0] in ['aoki','aoki-4']:
  family='AOKI'; source='https://zenodo.org/records/24584511/files/pac-sat-lean.zip#tacas27-pac-sat-lean/benchmarks/'+rel
  if p.suffix=='.aig':
   header=data.split(b'\n',1)[0].decode(); fields=header.split();assert fields[0]=='aig' and fields[3]=='0'; size=str(int(fields[2])//2);assert size==('64' if parts[0]=='aoki' else '4');note+='; '+header+'; original artifact bytes'
  else:note+='; upstream provenance text'
 elif parts[0]=='epfl':
  family='EPFL-'+(parts[1] if len(parts)>2 else 'generation-metadata'); source='https://github.com/lsils/benchmarks/tree/'+sha
  if p.suffix=='.aig':size=data.split(b'\n',1)[0].decode();note+='; source circuit='+p.stem
  elif p.suffix=='.cnf':size=next(x for x in data.decode().splitlines() if x.startswith('p cnf '));note+='; blank lines removed; same clauses and IDs as ABC output'
  else:note+='; exact ABC commands and timing'
 else:family='generation-script';source='locally authored for Task B';note+='; reproduction script'
 rows.append([rel,family,source,size,note]);hashes.append(digest+'  '+rel)
with (bench/'manifest.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['file','family','source','bits_or_size','notes']);w.writerows(rows)
(bench/'SHA256SUMS').write_text('\n'.join(hashes)+'\n')
print('Manifest entries:',len(rows))

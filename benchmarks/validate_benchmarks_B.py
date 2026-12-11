import pathlib,json,hashlib,collections
r=pathlib.Path('benchmarks'); records=json.load(open(r/'epfl/generation.json')); assert len(records)==40 and all(x['exit']==0 for x in records)
for kind,count in [('aoki',192),('aoki-4',2),('epfl/miters',20),('epfl/original',20),('epfl/optimized',20)]:
 files=list((r/kind).glob('*.aig'));assert len(files)==count,(kind,len(files))
 for p in files:
  header=p.open('rb').readline().decode().strip().split();assert header[0]=='aig' and header[3]=='0',p
  if kind=='epfl/miters':assert header[4]=='1',p
  if kind=='aoki':assert header[2]=='128' and header[4]=='128',p
  if kind.startswith('aoki'):
   src=pathlib.Path('artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/benchmarks')/kind/p.name;assert src.read_bytes()==p.read_bytes()
for p in (r/'epfl/cnf').glob('*.cnf'):
 lines=p.read_text().splitlines();h=next(x for x in lines if x.startswith('p ')).split();vars,clauses=map(int,h[2:]);data=[x for x in lines if not x.startswith(('c','p'))];assert len(data)==clauses,p
 assert all(x and x.split()[-1]=='0' for x in data),p
 assert all(abs(int(x))<=vars for line in data for x in line.split()),p
rows=list(__import__('csv').DictReader(open(r/'manifest.csv')));assert len(rows)==279
print('PASS: 192 64-bit + 2 4-bit AOKI originals; 20 EPFL triples and valid CNFs; 40 successful ABC commands; 279 manifest entries.')

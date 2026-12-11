from pathlib import Path
import time,zipfile,json
root=Path('artifacts/kaufmann_saccomani')
while not (root/'DOWNLOAD_VERIFIED').exists():time.sleep(5)
z=zipfile.ZipFile(str(root/'pac-sat-lean.zip'))
info=z.infolist()
with open('audit/zenodo-contents.tsv','w') as f:
 for x in info:f.write(str(x.file_size)+'\t'+x.filename+'\n')
with open('audit/zenodo-build-docs.txt','w') as f:
 f.write('Entries: %d; uncompressed size: %d\n'%(len(info),sum(x.file_size for x in info)))
 for x in info:
  n=x.filename
  if n.count('/')<4 and (n.lower().endswith(('readme.md','readme.txt','/readme','makefile','lean-toolchain','lakefile.lean','lakefile.toml'))):
   f.write('\n### '+n+'\n'+z.read(x).decode(errors='replace')[:40000]+'\n')
print('Zenodo verified; contents and build docs inventoried',flush=True)

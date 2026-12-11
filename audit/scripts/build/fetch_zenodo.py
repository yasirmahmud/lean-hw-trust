import os, json, subprocess, concurrent.futures, time, hashlib
root='artifacts/kaufmann_saccomani/'
x=json.load(open('audit/zenodo-record.json'))['files'][0]
path=root+x['key'];prefix=os.path.getsize(path)
log=open('audit/builds/kaufmann_saccomani.log','a',buffering=1)
log.write('\nSwitching to eight HTTP byte-range transfers; retaining downloaded prefix (%d bytes).\n'%prefix)
span=(x['size']-prefix+7)//8
jobs=[]
for i in range(8):
 start=prefix+i*span;end=min(x['size']-1,start+span-1)
 if start<=end:jobs.append((i,start,end))
def fetch(job):
 i,start,end=job;part=path+'.part%d'%i;headers=part+'.headers'
 with open(part+'.log','w') as out:
  cmd=['curl','-fL','--retry','3','--connect-timeout','30','--range',str(start)+'-'+str(end),'-D',headers,x['links']['self'],'-o',part]
  rc=subprocess.call(cmd,stdout=out,stderr=out)
 h=open(headers).read();expected='content-range: bytes %d-%d/%d'%(start,end,x['size'])
 if rc or os.path.getsize(part)!=end-start+1 or expected not in h.lower():raise RuntimeError('Range validation failed '+str(job)+' exit='+str(rc)+' headers='+h)
 log.write('Validated part %d bytes %d-%d\n'%(i,start,end))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(fetch,jobs))
with open(path,'ab') as out:
 for i,start,end in jobs:
  with open(path+'.part%d'%i,'rb') as inp:
   while True:
    b=inp.read(8*1024*1024)
    if not b:break
    out.write(b)
md5=hashlib.md5()
with open(path,'rb') as inp:
 while True:
  b=inp.read(8*1024*1024)
  if not b:break
  md5.update(b)
actual='md5:'+md5.hexdigest()
log.write('Archive checksum '+actual+'; expected '+x['checksum']+'\n')
if actual!=x['checksum']:raise RuntimeError('Archive checksum mismatch')
open(root+'DOWNLOAD_VERIFIED','w').write(actual+'\n')
log.write('Archive download and verification complete.\n')

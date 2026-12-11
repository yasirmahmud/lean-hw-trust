import hashlib,json,os,time
root='artifacts/kaufmann_saccomani/';name=root+'pac-sat-lean.zip';prefix=root+'prefix.part'
while not os.path.exists(prefix) or os.path.getsize(prefix)!=86917120:time.sleep(3)
log=open('audit/builds/kaufmann_saccomani.log','a',buffering=1)
log.write('\n[AUDIT] Initial assembled archive lacked retained prefix: size 1643890852 vs expected 1730807972. Integrity check failed; no extraction/build performed. Re-downloaded first 86917120 bytes. Reassembling explicitly from all nine segments.\n')
meta=json.load(open('audit/zenodo-record.json'))['files'][0]
h=hashlib.md5();size=0
with open(name+'.complete','wb') as out:
 for part in [prefix]+[name+'.part%d'%i for i in range(8)]:
  with open(part,'rb') as inp:
   while True:
    data=inp.read(8*1024*1024)
    if not data:break
    out.write(data);h.update(data);size+=len(data)
actual='md5:'+h.hexdigest();log.write('Reassembled bytes=%d checksum=%s expected=%s\n'%(size,actual,meta['checksum']))
if size!=meta['size'] or actual!=meta['checksum']:raise RuntimeError('Archive length/checksum mismatch')
os.replace(name+'.complete',name)
open(root+'DOWNLOAD_VERIFIED','w').write(actual+'\n')
log.write('Archive download and verification complete.\n')

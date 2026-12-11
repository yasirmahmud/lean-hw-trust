import urllib.request,json,subprocess,concurrent.futures,pathlib
repos={'cadical':'arminbiere/cadical','kissat':'arminbiere/kissat','amulet2':'d-kfmnn/amulet2','pacheck':'d-kfmnn/pacheck','pacheck2':'d-kfmnn/pacheck2','certifaiger':'Froleyks/certifaiger','cake_lpr':'tanyongkiam/cake_lpr','drat-trim':'marijnheule/drat-trim','epfl':'lsils/benchmarks','talisman':'d-kfmnn/talisman'}
def get(n,r):
 p=pathlib.Path('tools/src')/n
 try:
  ref=None
  if n in ['cadical','kissat','cake_lpr']:
   try:
    d=json.load(urllib.request.urlopen('https://api.github.com/repos/'+r+'/releases/latest')); pathlib.Path('tools/logs/'+n+'-release.json').write_text(json.dumps(d,indent=2)); ref=d['tag_name']
   except Exception as e: print(n,'release lookup',str(e),flush=True)
  cmd=['git','clone','--depth','1']+(['--branch',ref] if ref else [])+['https://github.com/'+r,str(p)]
  z=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,universal_newlines=True); pathlib.Path('tools/logs/'+n+'-fetch.log').write_text(z.stdout)
  print(n,z.returncode,ref,flush=True)
 except Exception as e: print(n,e,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:list(ex.map(lambda x:get(*x),repos.items()))

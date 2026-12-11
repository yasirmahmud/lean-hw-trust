"""Resume only missing/failed results; build byte-identical source copies locally."""
import os, sys, json, hashlib, re, shutil, subprocess
from pathlib import Path
sys.dont_write_bytecode = True
from run import O, execute
from validate import run

cs = json.loads((O/'config.json').read_text())
original = O/'config.before-continuation.json'
if not original.exists():
    shutil.copyfile(O/'config.json', original)
records = json.loads((O/'isolated-builds.json').read_text()) if (O/'isolated-builds.json').exists() else []

def save():
    (O/'isolated-builds.json').write_text(json.dumps(records, indent=2)+'\n')
    (O/'config.json').write_text(json.dumps(cs, indent=2)+'\n')

def build(c, module, source, dest, path):
    src = dest/'src'/(module.replace('.', '/')+'.lean')
    out = dest/'lib'/(module.replace('.', '/')+'.olean')
    src.parent.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if out.exists() and any(r['output']==str(out) and r['exit_code']==0 and r['sha256']==digest for r in records):
        return
    shutil.copyfile(source, src)
    log = dest/'build-logs'/(module+'.log'); log.parent.mkdir(parents=True, exist_ok=True)
    if log.exists():
        archive=dest/'build-attempts';archive.mkdir(parents=True,exist_ok=True)
        archived=archive/(module+'.'+str(len(records))+'.log')
        shutil.copyfile(log,archived)
        for record in records:
            if record['log']==str(log.relative_to(O)):
                record['log']=str(archived.relative_to(O))
    env = dict(os.environ, LEAN_PATH=path, LEAN_NUM_THREADS='1',
               LEAN_CC='$ROOT/tools/bin/lean-cc-wrap', LEAN_AR='/usr/bin/ar')
    cmd = [c['compiler'], '-j1', '--tstack=1000000', '-R', str(dest/'src'), '-o', str(out), str(src)]
    rc = run(cmd, log, dest/'src', env)
    records.append(dict(scope=c['scope'], module=module, original=str(source), copy=str(src), sha256=digest,
                        output=str(out), command=cmd, lean_path=path, log=str(log.relative_to(O)), exit_code=rc))
    save()
    print('BUILD', c['scope'], module, rc, flush=True)
    if rc: raise RuntimeError('Build failed: '+str(log))

def replay(c, m):
    prior = O/'logs'/c['scope']/(m+'.json')
    if prior.exists() and json.loads(prior.read_text())['exit_code']==0: return
    r = execute(dict(c, exact=True), m)
    print('REPLAY', c['scope'], m, r['exit_code'], flush=True)
    if r['exit_code']: raise RuntimeError('Replay failed: '+r['log'])

for scope, m in [('systolic-abft-checker','AbftChecker'), ('kaufmann_saccomani','examples.sp_ar_cl_4')]:
    c = next(c for c in cs if c['scope']==scope)
    dest = O/'isolated'/scope
    c.setdefault('audit_lean_path', c['lean_path'])
    c['lean_path'] = str(dest/'lib')+':'+c['audit_lean_path']
    build(c, m, Path(c['cwd'])/(m.replace('.','/')+'.lean'), dest, c['lean_path'])
    c['oleans'][m] = str(dest/'lib'/(m.replace('.','/')+'.olean'))
    save(); replay(c,m)

c = next(c for c in cs if c['scope']=='sparkle-sidecar')
dest = O/'isolated'/'sparkle-sidecar'
c.setdefault('audit_lean_path', c['lean_path'])
c['lean_path'] = str(dest/'lib')+':'+c['audit_lean_path']
root = Path(c['cwd']).parent
seen = set()
def visit(m):
    if m in seen:return
    seen.add(m)
    source = root/(m.replace('.','/')+'.lean')
    if not source.exists():return
    # Read import commands only, including any multiple imports on one line.
    txt = source.read_text()
    txt = re.sub(r'/\-.*?\-/', '', txt, flags=re.S)
    for line in txt.splitlines():
        match = re.match(r'\s*(?:public\s+|private\s+)?import\s+(.*)',line)
        if match:
            for dep in match.group(1).split('--')[0].split():visit(dep)
    build(c,m,source,dest,c['lean_path'])
visit('IP.Net.HFTQuote')
# Lean resolves a module prefix to one search-path root. Populate the isolated
# SparkleProofs prefix with copies of its existing compatible build outputs;
# then replace only the two failed targets with newly compiled outputs.
cached=Path(c['cwd'])/'.lake/build/lib/lean/SparkleProofs'
overlay=dest/'lib/SparkleProofs'
for f in cached.rglob('*'):
    if f.is_file():
        target=overlay/f.relative_to(cached)
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,target)
for m in ['SparkleProofs.Retype.HftTransport','SparkleProofs']:
    build(c,m,Path(c['cwd'])/(m.replace('.','/')+'.lean'),dest,c['lean_path'])
    c['oleans'][m] = str(dest/'lib'/(m.replace('.','/')+'.olean'))
save()
for m in ['SparkleProofs.Retype.HftTransport','SparkleProofs']: replay(c,m)

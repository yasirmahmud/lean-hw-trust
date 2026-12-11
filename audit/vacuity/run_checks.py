from pathlib import Path
import subprocess, os, concurrent.futures, json, sys
ROOT = Path(__import__('os').environ.get('LHW_ROOT', '.'))
OUT = ROOT/'audit/vacuity'
PROJECTS = {
'HDLean':'HDLean', 'lambda-hdl':'lambda-hdl', 'ruby-lean':'ruby-lean',
'wavelet':'wavelet/wavelet-core/lean', 'graphiti':'graphiti', 'lean-mlir':'lean-mlir',
'LNSym':'LNSym', 'sparkle':'sparkle', 'systolic-abft-checker':'systolic-abft-checker/lean',
'LeanHardware':'LeanHardware',
'kaufmann_saccomani':'kaufmann_saccomani/tacas27-pac-sat-lean/src/pac_sat_lean'}
def run(p):
    p,_,fname=p.partition(':')
    fname=fname or 'Check.lean'
    dest=OUT/'lean'/p
    env=os.environ.copy()
    env.update(PATH=str(Path.home()/'.elan/bin')+':'+env['PATH'], LEAN_NUM_THREADS='2',
      LEAN_CC=str(ROOT/'tools/bin/lean-cc-wrap'), LEAN_AR='/usr/bin/ar')
    cmd=['bwrap','--ro-bind','/','/','--bind',str(OUT),str(OUT),'--proc','/proc','--dev','/dev',
      '--chdir',str(ROOT/'artifacts'/PROJECTS[p]),'--','timeout','540']
    if p=='LeanHardware':
        # case_cpu oleans sit next to their sources (built by case_cpu/scripts/bridge.py); plain lean, no lake
        repo=ROOT/'artifacts/LeanHardware'
        env['LEAN_PATH']=f"{repo}/case_cpu/bridge:{repo}/case_cpu/lean:{repo}/.lake/build/lib/lean"
        cmd += ['lean',str(dest/fname)]
    else:
        cmd += ['lean',str(dest/fname)] if p=='systolic-abft-checker' else ['lake','env','lean',str(dest/fname)]
    result=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,universal_newlines=True)
    (dest/(fname[:-5]+'.log')).write_text(result.stdout)
    print(json.dumps({'project':p,'exit':result.returncode,'log':str(dest.relative_to(ROOT)/(fname[:-5]+'.log'))}),flush=True)
    return result.returncode
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,sys.argv[1:] or PROJECTS))

import csv,json,subprocess,re,time
from pathlib import Path
root=Path(__import__('os').environ.get('LHW_ROOT', '.'))
rows=list(csv.DictReader((root/'audit/build_log.csv').open()))
commands={};provenance={}
for r in rows:
 name=r['name'];log=root/r['log_path'];s=log.read_text(errors='replace') if log.exists() else ''
 commands[name]=[{'exit':int(m[0]),'wall_time_s':float(m[1]),'command':m[2]} for m in re.findall(r'\[AUDIT\] exit=(-?\d+) wall_time_s=([\d.]+) command=([^\n]+)',s)]
 repo=root/'artifacts'/name
 if (repo/'.git').exists():
  def git(*args):return subprocess.check_output(['git','-C',str(repo)]+list(args)).decode().strip()
  provenance[name]={'head':git('rev-parse','HEAD'),'committer_date':git('show','-s','--format=%cI','HEAD'),'tracked_changes':git('diff','--name-status','HEAD'),'untracked_files':git('ls-files','--others','--exclude-standard')}
  try:provenance[name]['manifest_sha256']=__import__('hashlib').sha256((repo/'lake-manifest.json').read_bytes()).hexdigest()
  except OSError:pass
(root/'audit/command_results.json').write_text(json.dumps(commands,indent=2)+'\n')
(root/'audit/source_verification.json').write_text(json.dumps(provenance,indent=2)+'\n')
print(json.dumps({r['name']:{'result':r['result'],'summary':r['failure_summary'],'commands':commands[r['name']]} for r in rows},indent=2))

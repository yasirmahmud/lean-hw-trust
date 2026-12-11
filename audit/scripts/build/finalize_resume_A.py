"""Validate completed Task A evidence and write the final summary."""
import csv,hashlib,json,re,subprocess,time,zipfile
from pathlib import Path
root=Path(__import__('os').environ.get('LHW_ROOT', '.'))
rows=list(csv.DictReader((root/'audit/build_log.csv').open()))
assert len(rows)==12 and len({r['name'] for r in rows})==12
assert all(not r['failure_summary'].startswith('Pending') for r in rows)
results={}
for r in rows:
 if r['attempt']=='2':
  data=json.loads((root/'audit/builds'/ (r['name']+'.result.json')).read_text())
  assert data['attempt']==2
  r['env_workaround']=data['env_workaround']
  if r['result']=='success':assert all(c['exit']==0 for c in data['commands'])
  results[r['name']]=data
 if r['name']=='LNSym' and r['result']=='success':r['failure_summary']+='; supplemental Specs exited 0; AArch64 conformance skipped on x86_64'
 if r['name']=='lean-mlir':
  r.update(failure_class='host_env',failure_summary='lake build SSA exited 1: bundled cadical requires GLIBC_2.29/2.33/2.34/2.38; Blase.Fast.BitStream failed despite CC/AR workaround; nightly Mathlib cache missing, source compilation attempted')
 if r['name']=='sail-riscv-lean' and r['result']=='success':r['failure_summary']+='; checked-in Lean model only; generation/executability not tested'
 if r['name']=='systolic-abft-checker' and r['result']=='success':r['failure_summary']+='; Lean-only check.sh'
with (root/'audit/build_log.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
# Each append is a final adjudication, never an overwrite of prior history.
history=list(csv.DictReader((root/'audit/build_attempts.csv').open()))
latest={(h['name'],h['attempt']):h for h in history}
with (root/'audit/build_attempts.csv').open('a',newline='') as f:
 w=csv.DictWriter(f,rows[0].keys())
 for r in rows:
  if r['attempt']=='2' and r!=latest.get((r['name'],r['attempt'])):w.writerow(r)
provenance={}
for r in rows:
 repo=root/'artifacts'/r['name']
 if not (repo/'.git').exists():continue
 def git(*args):return subprocess.check_output(['git','-C',str(repo)]+list(args)).decode().strip()
 head=git('rev-parse','HEAD');changes=git('diff','--name-status','HEAD')
 assert head==r['commit_sha'],(r['name'],'HEAD changed')
 assert not changes,(r['name'],changes)
 provenance[r['name']]={'head':head,'tracked_changes':changes,'untracked_files':git('ls-files','--others','--exclude-standard')}
(root/'audit/source_verification_final_A.json').write_text(json.dumps(provenance,indent=2)+'\n')
archive=root/'artifacts/kaufmann_saccomani/pac-sat-lean.zip'
base=root/'artifacts/kaufmann_saccomani'
checked=[];mismatches=[]
with zipfile.ZipFile(str(archive)) as z:
 for item in z.infolist():
  if '/src/pac_sat_lean/' not in item.filename or item.is_dir():continue
  p=base/item.filename
  if not p.is_file():continue
  if '.lake/' in item.filename:continue
  h=hashlib.sha256(z.read(item)).hexdigest();actual=hashlib.sha256(p.read_bytes()).hexdigest()
  checked.append(item.filename)
  if h!=actual:mismatches.append(item.filename)
assert not mismatches,mismatches
(root/'audit/zenodo_source_verification_A.json').write_text(json.dumps({'checked_files':checked,'mismatches':mismatches},indent=2)+'\n')
state=json.loads((root/'audit/zenodo_A_state.json').read_text());state['state']='Lean development build completed: '+next(r['result'] for r in rows if r['name']=='kaufmann_saccomani');state['resume_md5_check']='audit/zenodo-resume-md5.txt';(root/'audit/zenodo_A_state.json').write_text(json.dumps(state,indent=2)+'\n')
(root/'audit/resume_A_results.json').write_text(json.dumps(results,indent=2)+'\n')
s='# Task A final build audit\n\nUpdated '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n\n'
s+='All requested build scopes have completed attempts. Host: host-a, RHEL 8.10, glibc 2.28. Initial builds used up to three four-core scopes; the sole remaining lean-mlir continuation used 12 threads/cores (maximum aggregate allocation 12). No upstream source patches. All Git HEADs match the recorded commits and tracked diffs are empty; archived Lean sources match the verified ZIP.\n\n'
s+='Attempt 2 uses `LEAN_CC=tools/bin/lean-cc-wrap`, `LEAN_AR=/usr/bin/ar`, and `SSL_CERT_FILE=/etc/pki/tls/certs/ca-bundle.crt`. Native glibc failures are classified `host_env`. lambda-hdl and HDLean retain their native successes after log review. Prior outcomes, interrupted subattempts and final adjudications remain in append-only `build_attempts.csv`; original logs are in `builds/attempt1/`. Timings in `build_log.csv` describe each latest completed attempt, including cache/setup, excluding earlier interrupted retries. In particular, lean-mlir’s 929.954 seconds cover only the final 12-core continuation; its interrupted four-core source-build segment is retained in history. These are incremental/resumed-build timings, not cold-build measurements.\n\n'
s+='| Artifact | Attempt | Result | Seconds | Details |\n|---|---|---|---:|---|\n'
for r in rows:s+='| '+r['name']+' | '+r['attempt']+' | '+r['result']+' | '+r['wall_time_s']+' | '+r['failure_summary'].replace('|','/')+' |\n'
s+='\nOpen doubts and scope limits:\n\n- The Zenodo distribution explicitly contains modified/uncommitted source, so its exact Git SHA and commit date are unknown. Those fields remain blank; DOI and verified MD5 `8d58272ce3b8cf2fa9a20c6fdce87385` identify the archive. Lean sources were checked against the archive; no benchmark campaign or Docker image was run.\n- LNSym Makefile omits `specs:`. The separate Specs command covers that omission; AArch64 conformance could not be exercised on x86_64.\n- Lean-mlir’s pinned nightly cache was unavailable (zero files, despite cache command exit 0). Its build result reflects the subsequent SSA library command, not cache availability. The manifest warning about Cli was retained without updating pins. Its final failure is a separate host incompatibility: the bundled CaDiCaL solver requires GLIBC_2.29/2.33/2.34/2.38 and fails in Blase.Fast.BitStream. The requested CC/AR workaround does not replace this solver. Lean checks the solver beside its executable before PATH; no solver-binary replacement or sat.solver option override was attempted.\n- Sail model generation, optional Sparkle Mathlib sidecar proofs, full benchmark campaigns, and commercial EDA integrations were outside the audited build scopes.\n- A successful build establishes the recorded command exited 0; it does not establish absence of sorry/axioms or independent proof soundness.\n'
(root/'audit/STATUS_A.md').write_text(s)
print('Validated',len(rows),'artifacts;',len(checked),'archived files match;',sum(r['result']=='success' for r in rows),'successes')

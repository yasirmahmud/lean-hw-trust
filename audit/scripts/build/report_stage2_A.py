"""Refresh A3 research outputs from completed command evidence (never infer success)."""
import csv,json,re,time,shlex
from pathlib import Path
ROOT=Path(__import__('os').environ.get('LHW_ROOT', '.'));D=ROOT/'audit/stage2'
FIELDS='name,target_description,source_of_command,command,files_or_modules_in_target,bv_decide_files_in_target,result,failure_class,wall_time_s,log_path,notes'.split(',')
plans=json.loads((D/'plans.json').read_text());rows=[];manifest={};states={}
for p in plans:
 name=p['name'];meta_path=D/(name+'.modules.json');meta=json.loads(meta_path.read_text()) if meta_path.exists() else {'queries':[],'modules':{}}
 log_path=D/(name+'.log');txt=log_path.read_text(errors='replace') if log_path.exists() else ''
 observed={}
 for match in re.finditer(r'^.*?\[\d+/\d+\] (Built|Replayed) ([^\s():]+)(?: \([^\n]*\))?$',txt,re.M):
  status,m=match.groups();observed.setdefault(m,set()).add(status)
 resolved_membership=[]
 for q in meta['queries']:
  entry=dict(q)
  if q['exit'] and q['target'] in meta['modules']:
   entry.update(resolved_module_target=[q['target']],resolution='modules facet unavailable on a module; identity and source verified by successful +module:lean query')
  resolved_membership.append(entry)
 manifest[name]=dict(scope=p['scope'],explicit_module_targets=p.get('explicit_modules',p.get('query_modules',[])),target_membership=resolved_membership,selected_module_sources=meta['modules'],observed_build_modules={m:sorted(v) for m,v in sorted(observed.items())},direct_lean_commands=[],notes='Lake modules facet lists target-local module closure; observed log list includes imported dependencies. Build exit is separate from module enumeration.')
 chunks=re.split(r'^\$ (.+)\n',txt,flags=re.M);per_command=[]
 for i in range(1,len(chunks),2):
  label,body=chunks[i:i+2];by_module={}
  for status,m in re.findall(r'^.*?\[\d+/\d+\] (Built|Replayed) ([^\s():]+)(?: \([^\n]*\))?$',body,re.M):by_module.setdefault(m,set()).add(status)
  per_command.append(dict(command=label,observed_modules={m:sorted(v) for m,v in sorted(by_module.items())}))
 manifest[name]['per_command_module_output']=per_command
 result_path=D/(name+'.result.json');progress_path=D/(name+'.progress.json')
 if not result_path.exists():
  count=len(json.loads(progress_path.read_text())) if progress_path.exists() else 0
  states[name]='running/queued ('+str(count)+'/'+str(len(p['commands']))+' commands finished)';continue
 data=json.loads(result_path.read_text());cmds=data['commands'];exits=[c['exit'] for c in cmds]
 for c in cmds:
  if 'lean' in c['command'] and any(x.endswith('.lean') for x in c['command']):manifest[name]['direct_lean_commands'].append(c)
 success=data['complete'] and all(x==0 for x in exits)
 result='success' if success else ('partial' if 0 in exits or set(observed).intersection(meta['modules']) else 'fail')
 failure='none' if success else 'other'
 if not success:
  if 124 in exits:failure='timeout'
  elif any(x in txt for x in ['GLIBC_','GLIBCXX_','error while loading shared libraries']):failure='host_env'
  elif any(x in txt.lower() for x in ['out of memory','bad_alloc','signal: 9','exit code 137']):failure='resource'
  elif (name=='sparkle' and 'Unknown constant `BitVec.toNat_lt`' in txt):failure='proof_error'
  elif 'command not found' in txt:failure='missing_system_dep'
  elif 'cannot find -l:sparkle_' in txt:failure='other'
  elif 'cannot find -l' in txt:failure='missing_system_dep'
  elif any(x in txt for x in ['unsolved goals','Tactic `','tactic \'','failed to prove','(kernel)']):failure='proof_error'
 notes=p.get('notes','')+' Incremental build; metadata: audit/stage2/'+name+'.modules.json; full observed module manifest: audit/stage2/modules_built.json.'
 notes+=' Completed '+str(len(cmds))+'/'+str(len(p['commands']))+' commands; nonzero exits: '+str([(i+1,c['exit']) for i,c in enumerate(cmds) if c['exit']])+'.'
 warnings=list(dict.fromkeys(line for line in txt.splitlines() if 'warning:' in line and 'sorry' in line))
 if warnings:notes+=' Verbatim build warnings: '+' | '.join(warnings)
 if name=='kaufmann_saccomani':
  for c in cmds:
   if any('examples/' in a for a in c['command']):notes+=' One multiplier check wall_time_s='+str(c['wall_time_s'])+', exit='+str(c['exit'])+'.'
 row=dict(name=name,target_description=p['description'],source_of_command=p['source'],command='cd '+p['scope']+'; '+'; '.join(' '.join(shlex.quote(a) for a in c) for c in p['commands']),files_or_modules_in_target=len(meta['modules']),bv_decide_files_in_target=sum(bool(v['bv_decide']) for v in meta['modules'].values()),result=result,failure_class=failure,wall_time_s=data['wall_time_s'],log_path=data['log_path'],notes=notes)
 rows.append(row);states[name]=result
(D/'modules_built.json').write_text(json.dumps(manifest,indent=2)+'\n')
with (ROOT/'audit/proof_targets.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,FIELDS);w.writeheader();w.writerows(rows)
baseline=list(csv.DictReader((ROOT/'audit/build_log.csv').open()))
s='# Task A3 build and proof-target audit\n\nUpdated '+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())+'\n\n'
s+='Host host-a, glibc 2.28. Exactly three toolchain solver wrappers installed; all three version and bv_decide smoke tests passed using CaDiCaL 3.1.0. CC/AR workaround retained for every Lake command. At most four four-core build scopes (16 cores). No upstream source patches, commercial EDA or new trust audit. Existing source output is retained.\n\n'
s+='Baseline/latest build outcomes: '+str(sum(r['result']=='success' for r in baseline))+'/12 success. Lean-MLIR: '+next(r['failure_summary'] for r in baseline if r['name']=='lean-mlir')+'.\n\n'
s+='| Artifact/scope | Stage-2 result | Selected modules | bv_decide files | Seconds |\n|---|---|---:|---:|---:|\n'
byname={r['name']:r for r in rows}
for p in plans:
 r=byname.get(p['name']);s+='| '+p['name']+' | '+states[p['name']]+' | '+str(r['files_or_modules_in_target'] if r else '')+' | '+str(r['bv_decide_files_in_target'] if r else '')+' | '+str(r['wall_time_s'] if r else '')+' |\n'
s+='\nExact commands and adjudications: `proof_targets.csv`. Exact per-target module lists, resolved source paths and observed built/replayed modules: `stage2/modules_built.json`, backed by `stage2/*.modules.log` and full build logs. Query counts cover selected project modules, not transitive third-party dependencies; observed imported modules are listed separately. Timings are incremental, exclude selection/module-query overhead and include any replayed warning output. Success requires every selected build command to exit 0.\n\n'
s+='Open doubts and scope limits:\n\n- Build success is scoped compilation evidence, not a trust/axiom audit or evidence of end-to-end RTL/physical correctness. No new #print axioms or sorry tracing performed.\n- Zenodo source identity remains DOI plus verified archive MD5; modified distribution has no exact Git commit. Exactly one 4-bit multiplier selected; no 192-multiplier campaign.\n- LNSym proof libraries exclude AArch64 conformance and external AWS-LC ELF ingestion. Specs built directly because Makefile lacks a specs rule.\n- Sail claim checked is model type-checking only; no separate headline correctness suite documented, generation/execution excluded.\n- Lean-MLIR uses a representative SSA/CIRCT/bv_decide module scope; separate Medusa package and large autogenerated SLLVM evaluation campaign are omitted. Original Cli manifest warning is preserved without pin changes.\n- LeanHardware replay is Lean-only; audit-only modules, generation, simulation, mutations and PDR are omitted.\n'
for r in rows:
 if r['result']!='success':s+='- '+r['name']+': '+r['result']+' ('+r['failure_class']+'); inspect '+r['log_path']+' and per-command result JSON for unchecked targets.\n'
(ROOT/'audit/STATUS_A.md').write_text(s)
print([(r['name'],r['result'],r['failure_class']) for r in rows]);print('Pending:',[n for n in states if n not in byname])

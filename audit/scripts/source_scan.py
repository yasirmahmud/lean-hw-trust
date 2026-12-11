"""Source-level trust scan of each artifact's OWN Lean files (no .lake, no dependencies).
Counts constructs that #print axioms cannot fully reveal, and tactic usage relevant to trust levels.
Comment-aware: strips -- line comments and /- -/ block comments (incl. doc comments) before matching."""
import csv, os, re
from pathlib import Path

BASE = Path(os.environ.get('LHW_ROOT') or Path(__file__).resolve().parents[2])
ROOT = BASE / 'artifacts'
PATTERNS = {
    'axiom_decl':      r'(?m)^\s*(?:private\s+|protected\s+|noncomputable\s+)*axiom\s+\S+',
    'extern_attr':     r'@\[\s*(?:[^\]]*,\s*)?extern\b',
    'implemented_by':  r'\bimplemented_by\b',
    'unsafe_decl':     r'(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)*unsafe\s+(?:def|instance|axiom|opaque)\b',
    'sorry':           r'\bsorry\b',
    'admit':           r'\badmit\b',
    'native_decide':   r'\bnative_decide\b',
    'decide_native':   r'decide\s*\+\s*native|\bdecide\s+\(\s*config\s*:=\s*\{\s*native\s*:=\s*true',
    'bv_decide':       r'\bbv_decide\b',
    'ofReduceBool':    r'\bofReduceBool\b',
    'maxHeartbeats_0': r'maxHeartbeats\s+0\b',
    'debug_skipKernelTC': r'debug\.skipKernelTC',
}

def strip_comments(s):
    out, i, depth, n = [], 0, 0, len(s)
    while i < n:
        if s.startswith('/-', i):
            depth += 1; i += 2; continue
        if depth and s.startswith('-/', i):
            depth -= 1; i += 2; continue
        if depth:
            i += 1; continue
        if s.startswith('--', i):
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s[i] == '"':  # skip string literals
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == '\\' else 1
            out.append('""'); i = j + 1; continue
        out.append(s[i]); i += 1
    return ''.join(out)

rows = []
for proj in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    files = [f for f in proj.rglob('*.lean') if '/.lake/' not in str(f)]
    counts = {k: 0 for k in PATTERNS}; files_with = {k: 0 for k in PATTERNS}
    for f in files:
        txt = strip_comments(f.read_text(errors='replace'))
        for k, pat in PATTERNS.items():
            c = len(re.findall(pat, txt))
            counts[k] += c; files_with[k] += 1 if c else 0
    row = {'project': proj.name, 'lean_files': len(files)}
    for k in PATTERNS:
        row[k] = counts[k]; row[k + '_files'] = files_with[k]
    rows.append(row)

out = BASE / 'audit/trust/source_scan.csv'
with out.open('w', newline='') as fh:
    w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['project']:<22} files={r['lean_files']:<5} " + ' '.join(f"{k}={r[k]}" for k in PATTERNS if r[k]))

"""Measured pipelines shared by the multiplier experiments.

cec(a, b, work)      equivalence of two AIGs: raw (ABC cec, CaDiCaL, Kissat), external (CaDiCaL LRAT +
                     cake_lpr + lrat-check), in-Lean (PacSat circuits_agree, same LRAT). Same as epfl_cec.py.
amulet(aig, work)    multiplier correctness against the specification (algebraic):
  raw       amulet_verify         artifact AMulet2 `-verify -substitute` (no certificate)
  in-Lean   amulet_certify_lean   artifact AMulet2 `-certify ... -substitute -lean-reflect` (writes the Lean file)
            amulet_lean           `lake env lean` on that file (PacSat; theorem `is_multiplier` about the file's bytes)
  external  sub_aig               AMulet2 v2.3 `-substitute` (adder-substitution miter CNF + rewritten AIG)
            sub_lrat, sub_cake    CaDiCaL LRAT on that miter, cake_lpr
            pac_certify, pacheck2 AMulet2 v2.3 `-certify` on the rewritten AIG, Pacheck2 on the PAC proof
            (the external chain trusts AMulet2's AIG-to-polynomial and miter encodings; the Lean chain does not)
"""
import re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aig
from measure import ROOT, BIN, ABC, PACSAT, run
from epfl_cec import LEAN as CEC_LEAN, step_ok as cec_ok

AMULET_LEAN = BIN / 'amulet2-lean'   # artifact AMulet2 with the Lean back end (CaDiCaL 3.0.1)
AMULET = BIN / 'amulet2'             # AMulet2 v2.3 (GitHub), PAC output for Pacheck2


def _go(steps, w, name, cmd, ok, cwd=None, to=3600):
    rec = run(cmd, w / f'{name}.log', cwd=cwd, timeout=to)
    rec['ok'] = ok(rec, (w / f'{name}.log').read_text(errors='replace'))
    steps[name] = rec
    return rec['ok']


def cec(tag, a_path, b_path, w, timeout=3600, lean_timeout=7200, lean=True, keep_proof=False, raw_cutoff=False):
    """raw_cutoff: skip proof generation (and everything after) when raw CaDiCaL already timed out."""
    w.mkdir(parents=True, exist_ok=True)
    res = dict(tag=tag, a=str(a_path), b=str(b_path))
    a, b = aig.read_aiger(a_path), aig.read_aiger(b_path)
    res.update(inputs=a.ninputs, outputs=len(a.outputs), ands_a=len(a.ands), ands_b=len(b.ands))
    nv, cls = aig.composed_clauses(a, b)
    cnf = w / 'miter.cnf'; aig.write_dimacs(cnf, nv, cls)
    res['cnf'] = dict(vars=nv, clauses=len(cls), bytes=cnf.stat().st_size)
    steps = {}
    ok = lambda n: (lambda r, t: cec_ok(n, r, t))
    _go(steps, w, 'abc_cec', [ABC, '-c', f'cec {a_path} {b_path}'], ok('abc_cec'), to=timeout)
    _go(steps, w, 'cadical_raw', [BIN / 'cadical', '-q', cnf], ok('cadical_raw'), to=timeout)
    _go(steps, w, 'kissat_raw', [BIN / 'kissat', '-q', cnf], ok('kissat_raw'), to=timeout)
    proof = w / 'proof.lrat'
    if raw_cutoff and steps['cadical_raw']['timeout']:
        res['steps'] = steps; res['skipped'] = 'cadical_raw timed out'
        return res
    if _go(steps, w, 'cadical_lrat', [BIN / 'cadical', '-q', '--lrat', '--no-binary', cnf, proof],
           ok('cadical_lrat'), to=timeout):
        res['proof_bytes'] = proof.stat().st_size
        _go(steps, w, 'cake_lpr', [BIN / 'cake_lpr', cnf, proof], ok('cake_lpr'), to=timeout)
        _go(steps, w, 'lrat_check', [BIN / 'lrat-check', cnf, proof], ok('lrat_check'), to=timeout)
        if lean:
            (w / 'orig.hex').write_text(Path(a_path).read_bytes().hex())
            (w / 'opt.hex').write_text(Path(b_path).read_bytes().hex())
            ident = re.sub(r'\W', '_', tag)
            lf = w / f'CEC_{ident}.lean'
            lf.write_text(CEC_LEAN.format(n=tag, ident=ident, ni=a.ninputs, no=len(a.outputs),
                                          na=len(a.ands), nb=len(b.ands)))
            if _go(steps, w, 'lean', ['lake', 'env', 'lean', lf], ok('lean'), cwd=PACSAT, to=lean_timeout):
                m = re.search(r"depends on axioms: \[([^\]]*)\]", (w / 'lean.log').read_text(), re.S)
                res['lean_axioms'] = ' '.join(m.group(1).split()) if m else None
        if not keep_proof:
            proof.unlink()
    res['steps'] = steps
    return res


def amulet(tag, aig_path, w, timeout=3600, lean_timeout=7200, external=True, keep=False):
    w.mkdir(parents=True, exist_ok=True)
    res = dict(tag=tag, aig=str(aig_path))
    hdr = open(aig_path, 'rb').readline().split()
    res.update(inputs=int(hdr[2]), outputs=int(hdr[4]), ands=int(hdr[5]))
    steps = {}
    # as in the artifact's run scripts: AMulet2's verdict is its output line (its exit status is not
    # a verdict; the artifact build returns 1 after a correct run)
    correct = lambda r, t: not r['timeout'] and re.search(r'^\[amulet2\] CORRECT MULTIPLIER', t, re.M) is not None
    _go(steps, w, 'amulet_verify', [AMULET_LEAN, '-verify', aig_path, '-substitute'], correct, to=timeout)
    lean_name = Path(aig_path).stem.replace('-', '_') + '.lean'
    lf = w / lean_name
    if _go(steps, w, 'amulet_certify_lean',
           [AMULET_LEAN, '-certify', aig_path, w / 'out.polys', lf, w / 'out.spec', '-substitute', '-lean-reflect'],
           correct, to=timeout) and lf.exists():
        res['lean_file_bytes'] = lf.stat().st_size
        lean_ok = lambda r, t: r['exit'] == 0 and 'depends on axioms' in t and 'error' not in t
        if _go(steps, w, 'amulet_lean', ['lake', 'env', 'lean', lf], lean_ok, cwd=PACSAT, to=lean_timeout):
            m = re.search(r"depends on axioms: \[([^\]]*)\]", (w / 'amulet_lean.log').read_text(), re.S)
            res['lean_axioms'] = ' '.join(m.group(1).split()) if m else None
        if not keep:
            for f in (lf, w / 'out.polys', w / 'out.spec'):
                f.unlink(missing_ok=True) if sys.version_info >= (3, 8) else (f.exists() and f.unlink())
    if external:
        sub_cnf, sub_aig = w / 'sub.cnf', w / 'sub.aig'
        if _go(steps, w, 'sub_aig', [AMULET, '-substitute', aig_path, sub_cnf, sub_aig],
               lambda r, t: r['exit'] == 0 and sub_aig.exists(), to=timeout):
            if sub_cnf.exists() and sub_cnf.stat().st_size > 0:
                pr = w / 'sub.lrat'
                if _go(steps, w, 'sub_lrat', [BIN / 'cadical', '-q', '--lrat', '--no-binary', sub_cnf, pr],
                       lambda r, t: r['exit'] == 20, to=timeout):
                    res['sub_proof_bytes'] = pr.stat().st_size
                    _go(steps, w, 'sub_cake', [BIN / 'cake_lpr', sub_cnf, pr],
                        lambda r, t: 's VERIFIED UNSAT' in t, to=timeout)
                    pr.unlink()
            pac = w / 'out.pac'
            if _go(steps, w, 'pac_certify', [AMULET, '-certify', sub_aig, w / 'out.polys', pac, w / 'out.spec'],
                   correct, to=timeout):
                res['pac_bytes'] = pac.stat().st_size
                _go(steps, w, 'pacheck2', [BIN / 'pacheck2', w / 'out.polys', pac, w / 'out.spec'],
                    lambda r, t: 'TARGET CHECKED' in t and r['exit'] == 0, to=timeout)
            if not keep:
                for f in (pac, w / 'out.polys', w / 'out.spec', sub_cnf):
                    if f.exists():
                        f.unlink()
    res['steps'] = steps
    return res

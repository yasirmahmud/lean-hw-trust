"""Aggregate audit/trust/<name>.tsv into per-project trust classes.

Each theorem is put in one class, checked in this order (weakest guarantee first):
  sorry          closure contains sorryAx                                          -> L0
  custom_axiom   closure contains a user-declared axiom (not std, not native aux)  -> L0/assumption
  native_decide  `*._native.native_decide.ax_*`, or Lean.ofReduceBool without the bv_decide marker -> L1b
  bv_decide      `*._native.bv_decide.ax_*`, or Lean.ofReduceBool with MARK.bv_decide             -> L1a
  kernel         only propext / Classical.choice / Quot.sound (or none)            -> kernel-checked
Compiler-generated lemmas (equation lemmas, injectivity, sizeOf, induct, ...) are excluded.
Extra row: the Kaufmann-Saccomani example run via `lake env lean` (systolic-abft-checker now has its own TSV).
"""
import collections, csv, os, re, sys
from pathlib import Path

ROOT = Path(os.environ.get('LHW_ROOT') or Path(__file__).resolve().parents[2])
T = ROOT / 'audit/trust'
STD = {'propext', 'Classical.choice', 'Quot.sound'}
GEN = re.compile(r'\.(sizeOf_spec|inj|injEq|eq_[0-9]+|eq_def|eq_unfold|induct|mutual_induct|ext_iff|'
                 r'brecOn_eq|binductionOn_eq|fun_cases|induct_unfolding|noConfusion\w*|ctorIdx\w*|_simp_\w+)$')
CLASSES = ['kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'kernel_skipped', 'sorry']
# `set_option debug.skipKernelTC true` adds a declaration without kernel type checking: invisible to #print axioms.
SKIP_IN = re.compile(r'set_option\s+debug\.skipKernelTC\s+true\s+in\s+(?:/--.*?-/\s*)?(?:@\[[^\]]*\]\s*)?'
                     r'(?:private\s+|protected\s+)*(?:theorem|lemma)\s+(\S+)', re.S)
SKIP_FILE = re.compile(r'(?m)^\s*set_option\s+debug\.skipKernelTC\s+true\s*$')
SCOPES = {}  # project -> scope dir, from plans.json

def skipped_theorems(proj, mod, _cache={}):
    """(file_level, {short theorem names}) for the module's source file."""
    key = (proj, mod)
    if key in _cache:
        return _cache[key]
    import json
    if not SCOPES:
        for p in json.loads((ROOT / 'audit/stage2/plans.json').read_text()):
            SCOPES[p['name']] = ROOT / p['scope']
    res = (False, set())
    scope = SCOPES.get(proj)
    if scope:
        rel = mod.replace('«', '').replace('»', '').replace('.', '/') + '.lean'
        cands = [scope / rel] + [scope / d / rel for d in ('case_cpu/memory/lean', 'case_cpu/bridge', 'case_cpu/lean')]
        for f in cands:
            if f.exists():
                txt = re.sub(r'--[^\n]*', '', re.sub(r'/-(?!-).*?-/', '', f.read_text(errors='replace'), flags=re.S))
                res = (bool(SKIP_FILE.search(txt)), set(SKIP_IN.findall(txt)))
                break
    _cache[key] = res
    return res

def classify(axs):
    s = set(a for a in axs if a)
    nat = any('._native.native_decide.ax' in a for a in s)
    bv = any('._native.bv_decide.ax' in a for a in s)
    orb = 'Lean.ofReduceBool' in s
    mark = 'MARK.bv_decide' in s
    if orb:
        if mark: bv = True
        else: nat = True
    custom = sorted(a for a in s if a not in STD and a not in ('sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler')
                    and '._native.' not in a and not a.startswith('MARK.'))
    if 'sorryAx' in s: return 'sorry', custom, nat and bv
    if custom: return 'custom_axiom', custom, nat and bv
    if nat: return 'native_decide', custom, bv
    if bv: return 'bv_decide', custom, False
    return 'kernel', custom, False

def rows():
    for f in sorted(T.glob('*.tsv')):
        if '.b' in f.stem or f.stem == 'theorems_classified':  # batch parts are merged into <name>.tsv
            continue
        for line in f.read_text().splitlines():
            thm, mod, kind, axs = (line.split('\t') + [''])[:4]
            yield f.stem, thm, mod, kind, axs.split(',') if axs else []
    # systolic-abft-checker: since 2026-12-07 its closures come from audit/trust/systolic-abft-checker.tsv,
    # computed by lean-hw-audit on AbftChecker.olean compiled with the pinned v4.35.0 (advisor round 2: count
    # all theorems, as for every other project; previously the 7 theorems check.sh reports were entered here).
    yield ('kaufmann_saccomani', 'Amulet.is_multiplier', 'examples.sp_ar_cl_4', 'documented',
           sorted(STD) + ['is_multiplier._native.native_decide.ax_1_1'])

def main():
    cnt = collections.defaultdict(collections.Counter)
    gen = collections.Counter()
    customs = collections.defaultdict(collections.Counter)
    sorry_mods = collections.defaultdict(collections.Counter)
    mixed = collections.Counter()
    native_impl = collections.Counter()  # native-evaluated theorems whose closure reaches project @[implemented_by]/@[extern]
    impl_consts = collections.defaultdict(collections.Counter)
    detail = []
    for proj, thm, mod, kind, axs in rows():
        if GEN.search(thm):
            gen[proj] += 1; continue
        c, cust, mix = classify(axs)
        whole, names = skipped_theorems(proj, mod)
        if c != 'sorry' and (whole or thm.split('.')[-1] in names):
            c = 'kernel_skipped'
        cnt[(proj, kind)][c] += 1
        if mix: mixed[(proj, kind)] += 1
        for a in cust: customs[(proj, kind)][a] += 1
        if c == 'sorry': sorry_mods[(proj, kind)][mod] += 1
        impl = [a[len('MARK.impl.'):] for a in axs if a.startswith('MARK.impl.')]
        if impl and c in ('native_decide', 'bv_decide'):
            native_impl[(proj, kind)] += 1
            for a in impl: impl_consts[(proj, kind)][a] += 1
        detail.append((proj, kind, mod, thm, c, ','.join(sorted(a for a in axs if a))))
    with (T / 'summary.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['project', 'kind', 'theorems'] + CLASSES + ['bv_and_native_mixed', 'native_via_project_impl', 'impl_constants', 'custom_axioms', 'sorry_modules',
                                                             'generated_excluded'])
        for (proj, kind) in sorted(cnt):
            c = cnt[(proj, kind)]
            w.writerow([proj, kind, sum(c.values())] + [c[k] for k in CLASSES] + [mixed[(proj, kind)], native_impl[(proj, kind)],
                       ';'.join(f'{a}:{n}' for a, n in impl_consts[(proj, kind)].most_common()),
                       ';'.join(f'{a}:{n}' for a, n in customs[(proj, kind)].most_common()),
                       ';'.join(f'{m}:{n}' for m, n in sorry_mods[(proj, kind)].most_common()),
                       gen[proj] if kind == 'documented' else ''])
    with (T / 'theorems_classified.tsv').open('w') as fh:
        fh.write('project\tkind\tmodule\ttheorem\tclass\taxioms\n')
        for r in detail: fh.write('\t'.join(r) + '\n')
    print(f"{'project':<22}{'kind':<13}{'thms':>6} " + ' '.join(f'{k:>13}' for k in CLASSES))
    for (proj, kind) in sorted(cnt):
        c = cnt[(proj, kind)]
        print(f"{proj:<22}{kind:<13}{sum(c.values()):>6} " + ' '.join(f'{c[k]:>13}' for k in CLASSES))
    tot = collections.Counter()
    for k in cnt: tot.update(cnt[k])
    print('TOTAL', sum(tot.values()), dict(tot), 'generated excluded', sum(gen.values()))
    for k, v in customs.items(): print('CUSTOM', k, dict(v))
    for k, v in sorry_mods.items(): print('SORRY', k, dict(v))
    for k, v in mixed.items(): print('MIXED', k, v)
    for k, v in native_impl.items(): print('NATIVE_VIA_IMPL', k, v, dict(impl_consts[k].most_common(8)))

if __name__ == '__main__':
    main()

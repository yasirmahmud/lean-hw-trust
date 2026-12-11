"""Generate every number, table and figure of the paper from the measured data.

Inputs:  ../audit/trust/{summary.csv,project_levels.csv,*.tsv,*.log}, ../taxonomy/taxonomy.csv,
         ../audit/build_log.csv, ../cost/results/*.csv (after cost/analyze.py)
Outputs: gen/numbers.tex (\\newcommand macros), tables/*.tex, fig/*.pdf
Run:     python3 gen/make_all.py   (from paper/; figures need matplotlib)
"""
import csv, glob, json, os, re, statistics, subprocess, sys
from collections import defaultdict
from pathlib import Path

P = Path(__file__).resolve().parents[1]
ROOT = P.parent
T = ROOT / 'audit/trust'
macros = {}


def num(x):
    if isinstance(x, float):
        return f'{x:,.1f}'.replace(',', '{,}')
    return f'{x:,}'.replace(',', '{,}')


def M(name, val):
    assert re.fullmatch(r'[A-Za-z]+', name), name
    macros[name] = val if isinstance(val, str) else num(val)


def tex_escape(s):
    return (s.replace('\\', r'\textbackslash{}').replace('_', r'\_').replace('&', r'\&').replace('%', r'\%')
             .replace('#', r'\#').replace('$', r'\$').replace('~', r'\textasciitilde{}')
             .replace('\u2013', '--').replace('\u2014', '---').replace('\u2122', r'\texttrademark{}'))


# ---------------------------------------------------------------- Experiment 1
PRETTY = {'HDLean': 'HDLean', 'LNSym': 'LNSym', 'LeanHardware': 'LeanHardware', 'graphiti': 'Graphiti',
          'kaufmann_saccomani': 'PacSat (K--S)', 'lambda-hdl': 'LambdaHDL', 'lean-mlir': 'Lean-MLIR',
          'ruby-lean': 'ruby-lean', 'sail-riscv-lean': 'sail-riscv-lean', 'sparkle': 'Sparkle',
          'sparkle-ip': 'Sparkle', 'sparkle-sidecar': 'Sparkle', 'systolic-abft-checker': 'systolic-abft',
          'wavelet': 'Wavelet'}
LEVEL_KEY = {'HDLean': 'HDLean', 'LambdaHDL': 'LambdaHDL', 'ruby-lean': 'ruby-lean', 'Wavelet': 'Wavelet',
             'Graphiti': 'Graphiti', 'Lean-MLIR': 'Lean-MLIR', 'LNSym': 'LNSym', 'Sparkle': 'Sparkle',
             'sail-riscv-lean': 'sail-riscv-lean', 'systolic-abft': 'systolic-abft-checker',
             'PacSat (K--S)': 'PacSat (Kaufmann-Saccomani)', 'LeanHardware': 'LeanHardware'}
CLS = ['kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'kernel_skipped', 'sorry']


def exp1():
    rows = list(csv.DictReader((T / 'summary.csv').open()))
    agg = defaultdict(lambda: defaultdict(int))
    tot = defaultdict(int)
    for r in rows:
        p = PRETTY[r['project']]
        for k in CLS + ['theorems']:
            v = int(r[k])
            agg[(p, r['kind'])][k] += v
            agg[(p, 'all')][k] += v
            tot[k] += v
        if r['kind'] == 'documented' and r['generated_excluded']:
            tot['generated'] += int(r['generated_excluded'])
    # audited theorems = all rows of the merged per-scope TSVs (batch parts are merged) + 1 manual row
    audited = sum(1 for f in T.glob('*.tsv') if '.b' not in f.stem and f.stem != 'theorems_classified'
                  for _ in f.open())
    checks = mism = 0
    for f in T.glob('*.log'):
        for m in re.finditer(r'crosschecked (\d+) vs collectAxioms; mismatches (\d+)', f.read_text(errors='replace')):
            checks += int(m.group(1)); mism += int(m.group(2))
    M('nProjects', 12)
    M('nAudited', audited + 1)   # + 1 manually audited row (PacSat example), as in nGenerated
    M('nUser', tot['theorems'])
    M('nGenerated', audited + 1 - tot['theorems'])
    M('nCrossChecks', checks); M('nMismatch', mism)
    for k, name in [('kernel', 'nKernel'), ('bv_decide', 'nBvd'), ('native_decide', 'nNative'),
                    ('custom_axiom', 'nCustom'), ('kernel_skipped', 'nSkipped'), ('sorry', 'nSorry')]:
        M(name, tot[k])
    M('pctKernel', f"{100 * tot['kernel'] / tot['theorems']:.1f}")
    kernel_only = sorted({p for (p, kind), c in agg.items() if kind == 'all' and c['theorems'] and
                          c['kernel'] == c['theorems'] and p != 'sail-riscv-lean'})
    M('nKernelOnlyProjects', len(kernel_only))
    # table: per project
    levels = {r['project']: r for r in csv.DictReader((T / 'project_levels.csv').open())}
    out = [r'\begin{tabular}{@{}l r r r r r r r l l@{}}', r'\toprule',
           r'Project & Thms & Kernel & \bvd & \nd & Axiom & \sorry & Doc.\ \% & Profile & All theorems\\', r'\midrule']
    order = sorted({p for p, _ in agg}, key=lambda p: -agg[(p, 'all')]['theorems'])
    for p in order:
        c = agg[(p, 'all')]; d = agg[(p, 'documented')]
        level = levels[LEVEL_KEY.get(p, p)]
        lv = tex_escape(level['level']).replace('C0-C3/T', r'C0--C3/T$^\ast$') if p == 'Sparkle' else tex_escape(level['level'])
        lv = lv.replace('C2-C3', 'C2--C3')
        all_lv = tex_escape(level['all_theorems']).replace('-C', '--C')
        docpct = 100 * d['theorems'] / c['theorems'] if c['theorems'] else 0
        out.append(f"{tex_escape(p)} & {num(c['theorems'])} & {num(c['kernel'])} & {num(c['bv_decide'])} & "
                   f"{num(c['native_decide'])} & {num(c['custom_axiom'])} & {num(c['sorry'])} & {docpct:.0f} & "
                   f"{lv} & {all_lv}\\\\")
    out += [r'\midrule',
            f"Total & {num(tot['theorems'])} & {num(tot['kernel'])} & {num(tot['bv_decide'])} & {num(tot['native_decide'])}"
            f" & {num(tot['custom_axiom'])} & {num(tot['sorry'])} & & & \\\\", r'\bottomrule', r'\end{tabular}']
    (P / 'tables/audit_summary.tex').write_text('\n'.join(out) + '\n')
    # figure data for stacked bars
    json.dump({p: {k: agg[(p, 'all')][k] for k in CLS + ['theorems']} for p in order},
              (P / 'gen/exp1_bars.json').open('w'), indent=1)
    # builds
    b = list(csv.DictReader((ROOT / 'audit/build_log.csv').open()))
    M('nBuildOk', sum(r['result'] == 'success' for r in b))
    toolchains = sorted({r['lean_toolchain'].split(':')[-1] for r in b})
    M('nToolchains', len(toolchains))
    return order, agg


def fig_exp1(order, agg):
    try:
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        print('matplotlib missing: skip fig'); return
    colors = {'kernel': '#4c78a8', 'bv_decide': '#72b7b2', 'native_decide': '#f58518',
              'custom_axiom': '#b279a2', 'kernel_skipped': '#9d755d', 'sorry': '#e45756'}
    labels = {'kernel': 'kernel only', 'bv_decide': 'bv_decide (verified checker, native)',
              'native_decide': 'native_decide', 'custom_axiom': 'proposition axiom',
              'kernel_skipped': 'kernel check skipped', 'sorry': 'sorry'}
    order = [p for p in order if p != 'sail-riscv-lean']
    fig, ax = plt.subplots(figsize=(6.8, 3.0))
    y = range(len(order))
    left = [0.0] * len(order)
    for k in CLS:
        vals = [100 * agg[(p, 'all')][k] / max(agg[(p, 'all')]['theorems'], 1) for p in order]
        if not any(vals):
            continue
        ax.barh(list(y), vals, left=left, color=colors[k], label=labels[k], height=0.7)
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(list(y)); ax.set_yticklabels([f"{p} ({agg[(p, 'all')]['theorems']:,})" for p in order], fontsize=7)
    ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel('% of counted theorems', fontsize=8)
    ax.tick_params(axis='x', labelsize=7)
    ax.legend(fontsize=6.5, ncol=3, loc='upper center', bbox_to_anchor=(0.45, -0.2), frameon=False)
    fig.tight_layout()
    fig.savefig(P / 'fig/trust_bars.pdf'); plt.close(fig)



# ---------------------------------------------------------------- taxonomy
LAYERS = [('gate-arith', 'Gate \\& arithmetic'), ('rtl-hdl', 'RTL \\& HDLs'), ('compiler-ir', 'Compilers \\& IRs'),
          ('isa-memory', 'ISA \\& memory'), ('security-zk', 'Security \\& ZK')]
SURF = [('kernel-only', 'Kernel-only'), ('verified-checker', 'Verified checker'),
        ('unverified-frontend', 'Unverified front end'), ('native-eval-axiomatic', 'Native eval / axioms')]


def taxonomy():
    rows = list(csv.DictReader((ROOT / 'taxonomy/taxonomy.csv').open()))
    M('nTaxonomy', len(rows))
    M('nTaxLLM', sum(r['llm_assisted'] == 'yes' for r in rows))
    for key, label in [('kernel-only', 'Kernel'), ('unverified-frontend', 'Front')]:
        group = [r for r in rows if r['trust_surface'] == key]
        M('nTax' + label, len(group)); M('nTax' + label + 'LLM', sum(r['llm_assisted'] == 'yes' for r in group))
    M('nTaxRepoOnly', sum(r['kind'] == 'repo' for r in rows))
    used = [s for s in SURF if any(r['trust_surface'] == s[0] for r in rows)]
    grid_labels = {'kernel-only': r'Kernel-only ($\approx$ C3/M--T)',
                   'verified-checker': r'Verified checker ($\approx$ C2)',
                   'unverified-frontend': r'Unverified front end (/T on import)'}
    col = r'>{\raggedright\arraybackslash}p{' + f'{13.2 / len(used):.1f}' + 'cm}'
    out = [r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{2.2cm}' + col * len(used) + '@{}}', r'\toprule',
           ' & '.join(['Layer'] + [grid_labels.get(key, lbl) for key, lbl in used]) + r'\\', r'\midrule']
    for lk, ll in LAYERS:
        cells = []
        for sk, _ in used:
            items = [r for r in rows if r['layer'] == lk and r['trust_surface'] == sk]
            cells.append(', '.join(tex_escape(r['short_name'].replace('Kaufmann–Saccomani ', '')) +
                                   (r'$^\dagger$' if r['audited'] == 'yes' else '') +
                                   (r'$^\ast$' if r['llm_assisted'] == 'yes' else '') +
                                   r'~\citep{' + r['key'] + '}' for r in sorted(items, key=lambda r: r['short_name'])) or '--')
        out.append(ll + ' & ' + ' & '.join(cells) + r'\\')
    out += [r'\bottomrule', r'\end{tabular}']
    (P / 'tables/taxonomy_grid.tex').write_text('\n'.join(out) + '\n')
    lay = dict(LAYERS); sur = dict(SURF)
    full = [r'\begin{longtable}{@{}>{\raggedright\arraybackslash}p{3.4cm}>{\raggedright\arraybackslash}p{2.1cm}>{\raggedright\arraybackslash}p{1.8cm}>{\raggedright\arraybackslash}p{2.0cm}>{\raggedright\arraybackslash}p{4.8cm}@{}}',
            r'\caption{All works of the landscape (\cref{sec:landscape}). $^\dagger$ audited; $^\ast$ LLM/agent workflow documented.}\label{tab:taxfull}\\',
            r'\toprule Work & Venue / status & Layer & Trust surface & Summary\\ \midrule\endfirsthead',
            r'\toprule Work & Venue / status & Layer & Trust surface & Summary\\ \midrule\endhead', r'\bottomrule\endfoot']
    for r in sorted(rows, key=lambda r: ([k for k, _ in LAYERS].index(r['layer']), r['trust_surface'], r['short_name'].lower())):
        venue = r['venue_or_status'].split(';')[0]
        full.append(tex_escape(r['short_name']).replace('/', r'/\allowbreak ') + (r'$^\dagger$' if r['audited'] == 'yes' else '') +
                    (r'$^\ast$' if r['llm_assisted'] == 'yes' else '') + r'\newline\citep{' + r['key'] + '} & ' +
                    tex_escape(venue) + ' & ' + lay[r['layer']] + ' & ' + sur[r['trust_surface']] + ' & ' +
                    tex_escape(r['one_line_summary']) + r'\\')
    full.append(r'\end{longtable}')
    (P / 'tables/taxonomy_full.tex').write_text('\n'.join(full) + '\n')


def appendix_tables():
    b = list(csv.DictReader((ROOT / 'audit/build_log.csv').open()))
    out = [r'\begin{tabular}{@{}l l l l r@{}}', r'\toprule',
           r'Project & Commit & Date & Toolchain & Build (s)\\', r'\midrule']
    for r in sorted(b, key=lambda r: PRETTY.get(r['name'], r['name']).lower()):
        sha = r['commit_sha'][:12] if r['commit_sha'] and not r['commit_sha'].startswith('zenodo') else (r['commit_sha'] or 'Zenodo 24584511')
        out.append(f"{tex_escape(PRETTY.get(r['name'], r['name']))} & \\texttt{{{tex_escape(sha)}}} & {r['commit_date'][:10] or '--'} & "
                   f"{tex_escape(r['lean_toolchain'].split(':')[-1])} & {float(r['wall_time_s'] or 0):,.0f}\\\\")
    out += [r'\bottomrule', r'\end{tabular}']
    (P / 'tables/corpus.tex').write_text('\n'.join(out) + '\n')
    lv = list(csv.DictReader((T / 'project_levels.csv').open()))
    out = [r'\begin{longtable}{@{}p{2.2cm}p{4.4cm}p{4.6cm}p{1.6cm}@{}}',
           r'\caption{Model connection and trust profile of each audited project (\cref{sec:levels}).}\label{tab:levels}\\',
           r'\toprule Project & Model connection & Unverified boundary & Profile\\ \midrule\endfirsthead',
           r'\toprule Project & Model connection & Unverified boundary & Profile\\ \midrule\endhead', r'\bottomrule\endfoot']
    for r in lv:
        out.append(' & '.join(tex_escape(r[k]).replace('-C', '--C') for k in ['project', 'model_connection', 'unverified_boundary', 'level']) + r'\\')
    out.append(r'\end{longtable}')
    (P / 'tables/levels.tex').write_text('\n'.join(out) + '\n')


    manifest = list(csv.DictReader((P / 'headline_manifest.csv').open()))
    out = [r'\begin{longtable}{@{}p{2.5cm}>{\raggedright\arraybackslash}p{8.0cm}l l@{}}',
           r'\caption{Headline manifest. Only results presented as complete contribute to Profile; the Sparkle assertion that an example advertises as proved is included although it is admitted with \sorry. The in-progress LNSym result is shown for scope and excluded. Boundary suffixes follow project context.}\label{tab:headlines}\\',
           r'\toprule Project & Selected theorem or result & Status & Class\\ \midrule\endfirsthead',
           r'\toprule Project & Selected theorem or result & Status & Class\\ \midrule\endhead', r'\bottomrule\endfoot']
    for r in sorted(manifest, key=lambda r: r['project'].lower()):
        name = tex_escape(r['theorem']).replace('.', r'.\allowbreak ').replace(r'\_', r'\_\allowbreak ').replace("'", r'\textquotesingle{}')
        out.append(' & '.join([tex_escape(r['project']), name, r['status'], r['checking']]) + r'\\')
    out.append(r'\end{longtable}')
    (P / 'tables/headline_manifest.tex').write_text('\n'.join(out) + '\n')


def replay_numbers():
    rows = list(csv.DictReader((ROOT / 'audit/leanchecker_full/summary.tsv').open(), delimiter='\t'))
    M('nReplayModules', sum(int(r['modules_passed']) for r in rows))
    covered = sum(int(r['theorems_covered']) for r in rows)
    total = sum(int(r['theorems_total']) for r in rows)
    M('nReplayTheorems', covered)
    M('pctReplayTheorems', f'{100 * covered / total:.1f}')
    M('nReplayFail', sum(int(r['failed']) for r in rows))

# ---------------------------------------------------------------- Experiment 2
def exp2():
    R = ROOT / 'cost/results'
    if not (R / 'epfl.csv').exists():
        return
    try:
        sys.path.insert(0, str(P / 'gen'))
        import make_cost
        make_cost.run(P, R, M, num, tex_escape)
    except ImportError:
        pass


def main():
    (P / 'tables').mkdir(exist_ok=True); (P / 'fig').mkdir(exist_ok=True)
    order, agg = exp1()
    fig_exp1(order, agg)
    taxonomy()
    appendix_tables()
    replay_numbers()
    exp2()
    (P / 'gen/numbers.tex').write_text('% generated by gen/make_all.py -- do not edit\n' +
                                       ''.join(f'\\newcommand{{\\{k}}}{{{v}\\xspace}}\n' for k, v in sorted(macros.items())))
    print(f'{len(macros)} macros;', ', '.join(f'{k}={v}' for k, v in sorted(macros.items())))


if __name__ == '__main__':
    main()

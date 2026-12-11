"""Experiment 2 tables, figures and macros, from ../cost/results/*.csv (written by cost/analyze.py).

Called by make_all.py as make_cost.run(P, R, M, num, tex_escape). Works on partial data: every number in the
text is a macro, so the paper updates when the runs finish.
Metric (DECISIONS 2026-12-07, E9): GROSS Lean CPU time (what a user pays per standalone check); the per-host
import baseline is context; ratios with a denominator under 1 s are suppressed by analyze.py.
"""
import csv, statistics

C_RAW, C_EXT, C_LEAN = '#257de0', '#f47230', '#00b894'   # dataviz reference palette, slots 1-3, fixed order


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load(R, name):
    p = R / name
    return list(csv.DictReader(p.open())) if p.exists() else []


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def fmt(x, d=1):
    return '--' if x is None else (f'{x:,.{d}f}'.replace(',', '{,}'))


def rng(xs, d=1):
    xs = [x for x in xs if x is not None]
    return (fmt(min(xs), d) + '--' + fmt(max(xs), d)) if xs else '--'


def run(P, R, M, num, tex_escape):
    epfl = load(R, 'epfl.csv'); aoki = load(R, 'aoki.csv')
    scec = load(R, 'sweep_cec.csv'); salg = load(R, 'sweep_alg.csv'); probes = load(R, 'sweep_probes.csv')
    ok = lambda r, k: r.get(k) == 'ok'
    _HN = {'host-a': 'host A', 'host-b': 'host B'}
    host = lambda h: _HN.get((h or '').replace('ece-', ''), (h or '').replace('ece-', ''))

    # ------------------------------------------------------------ EPFL
    solved = [r for r in epfl if ok(r, 'lrat_status') and ok(r, 'lean_status')]
    M('nEpflTotal', 20); M('nEpflDone', len(epfl)); M('nEpflCertified', len(solved))
    big = [r for r in solved if (f(r['cadical']) or 0) >= 1.0]       # non-trivial: >= 1 s raw solving
    small = [r for r in solved if r not in big]
    M('nEpflNontrivial', len(big)); M('nEpflSmall', len(small))
    M('epflExtOverRaw', fmt(med([f(r['ext_over_raw']) for r in big]), 2))
    M('epflLeanOverRaw', fmt(med([f(r['lean_over_raw']) for r in big]), 2))
    M('epflLeanOverExt', fmt(med([f(r['lean_over_ext']) for r in big]), 2))
    M('epflLeanOverCake', fmt(med([f(r['lean_check']) / f(r['cake_lpr']) for r in big if f(r['cake_lpr'])]), 1))
    M('epflExtOverRawRange', rng([f(r['ext_over_raw']) for r in big], 2))
    M('epflLeanOverExtRange', rng([f(r['lean_over_ext']) for r in big], 2))
    M('epflLeanOverCakeRange', rng([f(r['lean_check']) / f(r['cake_lpr']) for r in big if f(r['cake_lpr'])], 1))
    M('epflSmallLean', rng([f(r['lean_check']) for r in small]))
    M('epflSmallExtMax', fmt(max([f(r['ext_total']) or 0 for r in small] or [0]), 2))
    bases = sorted({(host(r.get('host')), f(r['lean_base'])) for r in solved + load(R, 'sweep_cec.csv') if r.get('lean_base')})
    M('baseLnxSeven', fmt(dict(bases).get('host A'), 1)); M('baseLnxTen', fmt(dict(bases).get('host B'), 1))
    if solved:
        L = max(solved, key=lambda r: f(r['proof_mb']) or 0)
        M('epflLargestDesign', tex_escape(L['design'])); M('epflLargestProof', fmt((f(L['proof_mb']) or 0) / 1024, 1))
        M('epflLargestLean', fmt(f(L['lean_check']), 0)); M('epflLargestCake', fmt(f(L['cake_lpr']), 0))
        M('epflLargestLratCheck', fmt(f(L['lrat_check']), 0)); M('epflLargestCadical', fmt(f(L['cadical']), 0))
        M('epflLargestCadicalLrat', fmt(f(L['cadical_lrat']), 0))
        M('epflLargestLeanOverCake', fmt(f(L['lean_check']) / f(L['cake_lpr']), 1))
        M('epflLargestLeanRSS', fmt((f(L['lean_rss_mb']) or 0) / 1024, 0))
        M('epflLargestCakeRSS', fmt((f(L['cake_rss_mb']) or 0) / 1024, 1))
        M('epflLargestHost', host(L.get('host')))
    ov = [100 * (f(r['cadical_lrat']) / f(r['cadical']) - 1) for r in big if f(r['cadical']) and f(r['cadical_lrat'])]
    M('epflLratOverhead', fmt(med(ov), 0)); M('epflLratOverheadRange', (f'${min(ov):.0f}$ to ${max(ov):.0f}$' if ov else '--'))
    M('epflSmallLeanRSS', rng([(f(r['lean_rss_mb']) or 0) / 1024 for r in small]))
    unsolved = [r for r in epfl if r not in solved]
    M('nEpflUnsolved', len(unsolved))
    names = lambda rs: ', '.join(r'\lean{' + tex_escape(r['design']) + '}' for r in rs) or '--'
    M('epflUnsolvedList', names(unsolved))
    M('epflUnsolvedAbc', rng([f(r['abc']) for r in unsolved if ok(r, 'abc_status')], 0))
    kis = [r for r in unsolved if ok(r, 'kissat_status')]
    M('epflUnsolvedKissat', '; '.join(r'\lean{' + tex_escape(r['design']) + '} in ' + fmt(f(r['kissat']), 0) + r'\,s' for r in kis) or 'none')
    M('nEpflUnsolvedKissat', len(kis))

    out = [r'\begin{longtable}{@{}l r r r r r r r r r l@{}}',
           r'\caption{EPFL equivalence checks (original versus ABC-optimized), CPU seconds. \emph{Raw}: no certificate. \emph{+LRAT}: CaDiCaL writing the LRAT proof. \emph{cake\_lpr}, \emph{lrat-check}: external checking of that proof. \emph{Lean}: the theorem about both AIGER files, checked with the same proof (gross, including the import). \emph{L/ext}: (+LRAT + Lean)/(+LRAT + cake\_lpr), omitted when the denominator is below 1\,s. Per-instance ratios include designs with raw time below the 1\,s threshold (e.g.\ arbiter), so they differ from Finding~6\textquotesingle s $n=5$ median set. Last column: host, and the number of repetitions whose median is shown.}\label{tab:epfl}\\',
           r'\toprule Design & ANDs & Proof & ABC & CaDiCaL & +LRAT & cake & lrat- & Lean & L/ext & Host\\',
           r' & & (MiB) & \multicolumn{2}{c}{raw} & & \_lpr & check & & & \\ \midrule\endfirsthead',
           r'\toprule Design & ANDs & Proof & ABC & CaDiCaL & +LRAT & cake & lrat- & Lean & L/ext & Host\\ \midrule\endhead',
           r'\bottomrule\endfoot']
    for r in sorted(epfl, key=lambda r: int(r['ands_a'])):
        hr = host(r.get('host')) + (r'\,$\times$' + r['reps'] if r.get('reps') and r['reps'] != '1' else '')
        if r in solved:
            cells = [fmt(f(r['proof_mb'])), fmt(f(r['abc']), 2), fmt(f(r['cadical']), 2), fmt(f(r['cadical_lrat']), 2),
                     fmt(f(r['cake_lpr']), 2), fmt(f(r['lrat_check']), 2), fmt(f(r['lean_check']), 1),
                     fmt(f(r['lean_over_ext']), 2)]
        else:
            st = 'timeout' if 'TO' in (r.get('cadical_status'), r.get('lrat_status')) else (r.get('lrat_status') or '?')
            cells = ['--', fmt(f(r['abc']), 2) if ok(r, 'abc_status') else tex_escape(r.get('abc_status') or '?'),
                     fmt(f(r['cadical']), 2) if ok(r, 'cadical_status') else tex_escape(r.get('cadical_status') or '?'),
                     r'\multicolumn{5}{c}{' + tex_escape(st) + '}']
        out.append(tex_escape(r['design']) + ' & ' + num(int(r['ands_a'])) + ' & ' + ' & '.join(cells) + ' & ' + hr + r'\\')
    out.append(r'\end{longtable}')
    (P / 'tables/cost_epfl.tex').write_text('\n'.join(out) + '\n')

    # ------------------------------------------------------------ AOKI
    a64 = [r for r in aoki if r['width'] == '64' and ok(r, 'lean_status')]
    M('nAoki', len([r for r in aoki if r['width'] == '64'])); M('nAokiCertified', len(a64))
    for k, name in [('ext_over_raw', 'aokiExtOverRaw'), ('lean_over_ext', 'aokiLeanOverExt')]:
        vals = [f(r[k]) for r in a64 if f(r[k]) is not None]
        M(name, fmt(med(vals), 1)); M(name + 'N', len(vals))
        M(name + 'Min', fmt(min(vals) if vals else None, 1)); M(name + 'Max', fmt(max(vals) if vals else None, 1))
    M('aokiLean', rng([f(r['lean_check']) for r in a64], 0))
    M('aokiLeanMedian', fmt(med([f(r['lean_check']) for r in a64]), 1))
    M('aokiLeanMax', fmt(max([f(r['lean_check']) or 0 for r in a64] or [0]), 0))
    M('aokiLeanFileMax', fmt(max([f(r['lean_file_mb']) or 0 for r in a64] or [0]), 0))
    M('aokiVerifyMedian', fmt(med([f(r['amulet_verify']) for r in a64]), 2))
    M('aokiExtMedian', fmt(med([f(r['ext_total']) for r in a64]), 2))
    # review 2, issue 1: separate checker speed from certificate size (same 64-bit designs)
    extchk = lambda r: f(r['pacheck2']) + f(r['sub_cake'])
    # review 3, issue 2: median over the designs with a typical-size certificate (Lean file <= 4x PAC), Lean net of library load
    cr = [f(r['lean_check_net']) / extchk(r) for r in a64
          if f(r['pac_mb']) and f(r['lean_file_mb']) / f(r['pac_mb']) <= 4 and extchk(r) > 0]
    M('aokiChkRatio', fmt(med(cr), 0)); M('aokiChkRatioN', len(cr))
    sz = [f(r['lean_file_mb']) / f(r['pac_mb']) for r in a64 if f(r['pac_mb'])]
    M('aokiSizeRatio', fmt(med(sz), 1))
    _bigc = [r for r in a64 if f(r['pac_mb']) and f(r['lean_file_mb']) / f(r['pac_mb']) > 4]
    _typ = [x for r, x in zip([r for r in a64 if f(r['pac_mb'])], sz) if x <= 4]
    M('aokiSizeRatioTypical', rng(_typ, 1)); M('aokiSizeRatioTypicalN', len(_typ))
    M('aokiBigCert', ' and '.join(r'\lean{' + tex_escape(r['design']) + '}' for r in sorted(_bigc, key=lambda r: r['design'])))
    M('aokiBigCertRatio', rng([f(r['lean_file_mb']) / f(r['pac_mb']) for r in _bigc], 0))
    M('aokiBigCertLE', rng([f(r['lean_over_ext']) for r in _bigc if f(r['lean_over_ext'])], 1))
    M('aokiLeanRate', fmt(med([f(r['lean_file_mb']) / f(r['lean_check_net']) for r in a64]), 1))
    M('aokiPacRate', fmt(med([f(r['pac_mb']) / f(r['pacheck2']) for r in a64 if f(r['pacheck2']) >= 0.1]), 0))
    cg = [f(r['lean_check_net']) / f(r['certify_lean']) for r in a64 if f(r['certify_lean']) >= 0.5]
    M('aokiChkOverGen', fmt(med(cg), 0)); M('aokiChkOverGenRange', rng(cg, 1))
    M('aokiChkOverGenGross', fmt(med([f(r['lean_check']) / f(r['certify_lean']) for r in a64 if f(r['certify_lean']) >= 0.5]), 0))
    slow = sorted(a64, key=lambda r: -(f(r['lean_check']) or 0))[:2]
    M('aokiSlowest', ' and '.join(r'\lean{' + tex_escape(r['design']) + '}' for r in slow))
    M('aokiSlowestPac', ' and '.join(fmt(f(r['pac_mb']), 0) for r in slow))
    M('aokiPacMaxOthers', fmt(max([f(r['pac_mb']) or 0 for r in a64 if r not in slow] or [0]), 0))
    out = [r'\begin{longtable}{@{}l r r r r r r r r r@{}}',
           r'\caption{The 64-bit AOKI multipliers of the PacSat selection, CPU seconds, host A. \emph{ext.}: AMulet2 adder substitution with its LRAT checked by \lean{cake\_lpr}, plus PAC proof generation and Pacheck2; \emph{ext.\ chk.}: the checking part of it (Pacheck2 + \lean{cake\_lpr}). \emph{gen.}: AMulet2 writing the Lean file. \emph{Lean}: checking that file (gross, including the library load of about 3.5\,s). \emph{L/ext}: (gen.\ + Lean)/ext., omitted when the denominator is below 1\,s.}\label{tab:aoki}\\',
           r'\toprule Design & ANDs & AMulet2 & ext. & ext. & PAC & gen. & Lean file & Lean & L/ext\\',
           r' & & verify & total & chk. & (MiB) & & (MiB) & & \\ \midrule\endfirsthead',
           r'\toprule Design & ANDs & AMulet2 & ext. & ext. chk. & PAC & gen. & Lean file & Lean & L/ext\\ \midrule\endhead',
           r'\bottomrule\endfoot']
    for r in sorted(a64, key=lambda r: r['design']):
        out.append(' & '.join([tex_escape(r['design']), num(int(r['ands'])), fmt(f(r['amulet_verify']), 2),
                               fmt(f(r['ext_total']), 2), fmt(extchk(r), 2), fmt(f(r['pac_mb']), 1), fmt(f(r['certify_lean']), 2),
                               fmt(f(r['lean_file_mb']), 1), fmt(f(r['lean_check']), 1),
                               fmt(f(r['lean_over_ext']), 1)]) + r'\\')
    out.append(r'\end{longtable}')
    (P / 'tables/cost_aoki.tex').write_text('\n'.join(out) + '\n')

    # ------------------------------------------------------------ width sweep (sp-ar-rc) and probes
    alg_ok = sorted([r for r in salg if ok(r, 'lean_status')], key=lambda r: int(r['width']))
    M('sweepAlgMaxWidth', alg_ok[-1]['width'] if alg_ok else 0)
    M('sweepAlgRawMax', fmt(max([f(r['amulet_verify']) or 0 for r in salg if ok(r, 'verify_status')] or [0]), 2))
    if alg_ok:
        top = alg_ok[-1]
        M('sweepAlgTopLean', fmt(f(top['lean_check']), 1)); M('sweepAlgTopFile', fmt(f(top['lean_file_mb']), 1))
        M('sweepAlgTopAnds', num(int(top['ands'])) if top.get('ands') else '--')
        M('sweepAlgTopExt', fmt(f(top['ext_total']), 2)); M('sweepAlgTopRaw', fmt(f(top['amulet_verify']), 2))
        M('sweepAlgLean', rng([f(r['lean_check']) for r in alg_ok]))
        M('sweepAlgHost', host(top.get('host')))
    cec_ok = [r for r in scec if ok(r, 'lean_status')]
    M('sweepCecMaxWidth', max([int(r['width']) for r in cec_ok]) if cec_ok else 0)
    if cec_ok:
        T = max(cec_ok, key=lambda r: int(r['width']))
        M('sweepCecTopProof', fmt((f(T['proof_mb']) or 0) / 1024, 1)); M('sweepCecTopLean', fmt(f(T['lean_check']), 0))
        M('sweepCecTopCadical', fmt(f(T['cadical']), 0)); M('sweepCecTopRSS', fmt((f(T['lean_rss_mb']) or 0) / 1024, 0))
    cut = [int(r['width']) for r in scec if r.get('cadical_status') == 'not attempted']
    M('sweepCecCutoff', min(cut) if cut else '--')
    to = [int(r['width']) for r in scec if r.get('cadical_status') == 'TO']
    M('sweepCecFirstTO', min(to) if to else '--')
    abc_ok = [int(r['width']) for r in scec if r.get('abc_status') == 'ok']
    M('sweepAbcMaxWidth', max(abc_ok) if abc_ok else 0)
    abc_to = [int(r['width']) for r in scec if r.get('abc_status') == 'TO']
    M('sweepAbcTORange', (f'{min(abc_to)} to {max(abc_to)}' if abc_to else '--'))
    if abc_ok:
        A = max((r for r in scec if r.get('abc_status') == 'ok'), key=lambda r: int(r['width']))
        M('sweepAbcTop', fmt(f(A['abc']), 0)); M('sweepCecTopKissat', fmt(f(A['kissat']), 0))
    pr = {r['item']: r for r in probes}
    for item, name in [('10:probe-array', 'probeAbcTen'), ('6:probe-booth', 'probeBoothSix'),
                       ('8:probe-noabc-lean', 'probeNoabcEight')]:
        r = pr.get(item)
        M(name, 'pending' if not r else ('finished' if r['status'] == 'ok' else
                                         ('did not finish within 1\\,h' if r['status'] == 'TO' else 'failed')))
    for n, w in ((4, 'Four'), (6, 'Six'), (8, 'Eight')):
        r = pr.get(f'{n}:probe-noabc-lean')
        M('probeNoabcSize' + w, fmt((f(r['lean_file_bytes']) or 0) / 2**20, 2) if r and r.get('lean_file_bytes') else '--')

    # ------------------------------------------------------------ compact summary table for the main text
    def row(name, rows, n_total, ratios=True):
        if not rows:
            return name + r' & 0 & -- & -- & -- & --\\'
        return ' & '.join([name, f'{len(rows)}/{n_total}',
                           fmt(med([f(r['ext_over_raw']) for r in rows]), 2) if ratios else '--',
                           fmt(med([f(r['lean_over_ext']) for r in rows]), 2) if ratios else '--',
                           rng([f(r['lean_check']) for r in rows]),
                           rng([(f(r['lean_rss_mb']) or 0) / 1024 for r in rows])]) + r'\\'
    # review 3, issue 1: the EPFL rows must be built from EPFL designs only (a reused name once broke this)
    assert all(r in solved for r in big) and all(r in solved for r in small) and len(big) + len(small) == len(solved)
    out = [r'\begin{tabular}{@{}l r r r r r@{}}', r'\toprule',
           r'Workload & Certified & ext/raw & Lean/ext & Lean check & Lean RSS\\',
           r' & in Lean & median & median & (s, range) & (GiB, range)\\', r'\midrule',
           row(r'EPFL, raw $<$ 1\,s', small, len(small), ratios=False),
           row(r'EPFL, raw $\geq$ 1\,s', big, len(epfl) - len(small)),
           row('AOKI, 64-bit', a64, len([r for r in aoki if r['width'] == '64'])),
           row(r'Sweep, algebraic', alg_ok, len(salg)),
           row(r'Sweep, SAT CEC', cec_ok, len(scec)),
           r'\bottomrule', r'\end{tabular}']
    (P / 'tables/cost_summary.tex').write_text('\n'.join(out) + '\n')

    var = [r for r in load(R, 'variance.csv') if (f(r['mean']) or 0) >= 1.0]
    cvs = [100 * f(r['cv']) for r in var if f(r['cv']) is not None]
    M('varCVmedian', fmt(med(cvs), 1)); M('varCVmax', fmt(max(cvs) if cvs else None, 0))
    fig(P, solved, cec_ok, a64, salg, scec, bases)


def fig(P, epfl, cec_ok, a64, salg, scec, bases):
    try:
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return
    plt.rcParams.update({'font.size': 7, 'axes.edgecolor': '#888888', 'axes.linewidth': 0.6,
                         'xtick.color': '#555555', 'ytick.color': '#555555', 'axes.labelcolor': '#333333'})

    def style(ax):
        ax.grid(True, which='major', color='#e6e6e6', linewidth=0.5); ax.set_axisbelow(True)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)

    # Figure: checker CPU time vs LRAT proof size (EPFL + multiplier CEC sweep); Lean gross, import baselines dotted
    pts = [r for r in epfl + cec_ok if (f(r['proof_mb']) or 0) > 0]
    fig_, ax = plt.subplots(figsize=(3.6, 2.6))
    for key, lbl, col, mk in [('lrat_check', 'lrat-check (unverified, C)', C_RAW, 'o'),
                              ('cake_lpr', 'cake_lpr (verified, CakeML)', C_EXT, 's'),
                              ('lean_check', 'Lean theorem', C_LEAN, '^')]:
        xy = [(f(r['proof_mb']), max(f(r[key]), 0.01)) for r in pts if f(r[key]) is not None]
        ax.scatter([x for x, _ in xy], [y for _, y in xy], s=16, marker=mk, color=col, edgecolor='white',
                   linewidth=0.6, label=lbl, zorder=3)
    ax.set_xscale('log'); ax.set_yscale('log')
    x0 = min([f(r['proof_mb']) for r in pts] or [0.01])
    bs = sorted(b for _, b in bases if b)
    for b in bs:
        ax.axhline(b, color='#999999', lw=0.7, ls=':', zorder=1)
    if bs:
        ax.text(x0, bs[-1] * 1.15, 'median import-only reference', fontsize=5.5, color='#777777')
    style(ax)
    ax.set_xlabel('LRAT proof size (MiB)'); ax.set_ylabel('checking CPU time (s)')
    ax.legend(frameon=False, fontsize=6, loc='upper left')
    fig_.tight_layout(); fig_.savefig(P / 'fig/cost_checkers.pdf'); plt.close(fig_)

    # Figure: multipliers. Left: AOKI 64-bit per design; right: sp-ar-rc width sweep.
    fig_, (a1, a2) = plt.subplots(1, 2, figsize=(6.8, 2.6), gridspec_kw={'width_ratios': [1.15, 1]})
    rows = sorted(a64, key=lambda r: f(r['lean_total']) or 0)
    y = list(range(len(rows)))
    for key, lbl, col, mk in [('amulet_verify', 'AMulet2 (no certificate)', C_RAW, 'o'),
                              ('ext_total', 'certified, external checkers', C_EXT, 's'),
                              ('lean_total', 'certified, checked in Lean', C_LEAN, '^')]:
        a1.scatter([max(f(r[key]) or 0, 0.01) for r in rows], y, s=16, marker=mk, color=col,
                   edgecolor='white', linewidth=0.6, label=lbl, zorder=3)
    a1.set_yticks(y); a1.set_yticklabels([r['design'] for r in rows], fontsize=5.5)
    a1.set_xscale('log'); style(a1); a1.set_xlabel('CPU time (s), 64-bit AOKI multipliers')
    a1.legend(frameon=False, fontsize=5.5, loc='lower right')
    alg = sorted(salg, key=lambda r: int(r['width']))
    cec = sorted(scec, key=lambda r: int(r['width']))
    for xs_rows, key, st_key, lbl, col, mk, ls in [
            (cec, 'cadical', 'cadical_status', 'SAT CEC vs. Yosys netlist, raw (CaDiCaL)', C_RAW, 'o', '--'),
            (cec, 'lean_total', 'lean_status', 'SAT CEC vs. Yosys netlist, checked in Lean', C_LEAN, '^', '--'),
            (alg, 'amulet_verify', 'verify_status', 'algebraic, raw (AMulet2)', C_RAW, 'o', '-'),
            (alg, 'lean_total', 'lean_status', 'algebraic, checked in Lean', C_LEAN, '^', '-')]:
        okr = [r for r in xs_rows if f(r.get(key)) is not None and r.get(st_key) == 'ok']
        if not okr:
            continue
        a2.plot([int(r['width']) for r in okr], [max(f(r[key]), 0.01) for r in okr], ls, marker=mk, ms=4, lw=1.4,
                color=col, label=lbl, markeredgecolor='white', markeredgewidth=0.6)
    to_w = [int(r['width']) for r in cec if r.get('cadical_status') == 'TO']
    if to_w:                                   # first width where CDCL times out: mark the 1 h limit
        a2.axhline(3600, color='0.6', lw=0.6, ls=':')
        a2.plot([min(to_w)], [3600], 'x', color=C_RAW, ms=5, mew=1.4, label='SAT CEC: CaDiCaL, Kissat, ABC time out (1 h)')
        a2.set_xticks([4, 8, 16, 32, 64]); a2.set_xticklabels(['4', '8', '16', '32', '64'])
    if a2.lines:
        a2.set_yscale('log'); a2.set_xscale('log', base=2)
        if to_w:
            a2.set_xticks([4, 8, 16, 32, 64]); a2.set_xticklabels(['4', '8', '16', '32', '64'])
            a2.set_ylim(top=3e7)                       # headroom so the legend clears the 1 h marker
        a2.legend(frameon=False, fontsize=5.5, loc='upper left')
    style(a2)
    a2.set_xlabel('multiplier width $n$ (sp-ar-rc)'); a2.set_ylabel('CPU time (s)')
    fig_.tight_layout(); fig_.savefig(P / 'fig/cost_mult.pdf'); plt.close(fig_)

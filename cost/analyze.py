"""Tables for the cost-of-certification study (CPU seconds = user+sys; ratios vs the raw tier).

EPFL / sweep-cec (equivalence of two AIGs, same composed miter CNF for every SAT tier):
  raw_sat      CaDiCaL without proof
  raw_abc      ABC `cec` (SAT sweeping; no certificate) -- the practical uncertified baseline
  ext_cert     CaDiCaL --lrat + cake_lpr (verified checker)
  lean_cert    CaDiCaL --lrat + Lean check minus the Lean import baseline (PacSat theorem)
Multipliers (correctness against the specification):
  raw_alg      AMulet2 -verify -substitute
  ext_cert     AMulet2 -substitute + CaDiCaL LRAT + cake_lpr + AMulet2 -certify (PAC) + Pacheck2
  lean_cert    AMulet2 -certify -lean-reflect + Lean check minus baseline
Writes cost/results/{epfl,aoki,sweep}.csv and prints medians.
"""
import csv, json, os, statistics, sys
from pathlib import Path

ROOT = Path(os.environ.get('LHW_ROOT') or Path(__file__).resolve().parents[1])
C = ROOT / 'cost'
R = C / 'results'; R.mkdir(exist_ok=True)
ctl = json.loads((C / 'epfl/controls/controls.json').read_text())
BASE = statistics.median(r['cpu'] for r in ctl['baseline'])  # Lean + PacSat/Mathlib import only
_bl = [json.loads(l) for l in (C / 'epfl/controls/baselines.jsonl').read_text().splitlines()] \
    if (C / 'epfl/controls/baselines.jsonl').exists() else []
BASES = {h: statistics.median(b['cpu'] for b in _bl if b['host'] == h and b['exit'] == 0) for h in {b['host'] for b in _bl}}


def base(r):
    """Import baseline of the host the record ran on (per-host medians; DECISIONS 2026-12-07 variance)."""
    h = str(r.get('host', '')).split('.')[0]
    return BASES.get(h, BASE)


def latest(path, key):
    d = {}
    if path.exists():
        for l in path.read_text().splitlines():
            r = json.loads(l); d[r.get(key)] = r
    return d


def cpu(s, *names):
    tot = 0.0
    for n in names:
        r = s.get(n)
        if not r or not r.get('ok') or r.get('cpu') is None:
            return None
        tot += r['cpu']
    return round(tot, 3)


def stat(s, n):
    r = s.get(n)
    if not r:
        return '-'
    if r.get('timeout'):
        return 'TO'
    return 'ok' if r.get('ok') else 'fail'


def ratio(a, b):
    """Ratios with a denominator under 1 s CPU are suppressed (DECISIONS 2026-12-07 E9)."""
    return round(a / b, 2) if a is not None and b and b >= 1.0 else None


def cec_rows(recs, name_key):
    rows = []
    for k, r in sorted(recs.items(), key=lambda kv: kv[1].get('ands_orig', kv[1].get('ands_a', 0))):
        s = r.get('steps', {})
        lean_net = None
        if cpu(s, 'lean') is not None:
            lean_net = max(cpu(s, 'lean') - base(r), 0.0)
        raw = cpu(s, 'cadical_raw')
        ext = cpu(s, 'cadical_lrat', 'cake_lpr')
        gross = cpu(s, 'lean')
        lean = round(cpu(s, 'cadical_lrat') + gross, 3) if gross is not None and cpu(s, 'cadical_lrat') is not None else None
        rows.append(dict(
            design=k, ands_a=r.get('ands_orig', r.get('ands_a')), ands_b=r.get('ands_opt', r.get('ands_b')),
            cnf_clauses=r.get('cnf', {}).get('clauses'), proof_mb=round(r['proof_bytes'] / 2**20, 2) if r.get('proof_bytes') else None,
            abc=cpu(s, 'abc_cec'), abc_status=stat(s, 'abc_cec'),
            cadical=raw, cadical_status=stat(s, 'cadical_raw'), kissat=cpu(s, 'kissat_raw'), kissat_status=stat(s, 'kissat_raw'),
            cadical_lrat=cpu(s, 'cadical_lrat'), lrat_status=stat(s, 'cadical_lrat'),
            cake_lpr=cpu(s, 'cake_lpr'), cake_status=stat(s, 'cake_lpr'), lrat_check=cpu(s, 'lrat_check'),
            lean_check=gross, lean_base=round(base(r), 2),
            lean_check_net=round(lean_net, 3) if lean_net is not None else None, lean_status=stat(s, 'lean'),
            lean_rss_mb=s.get('lean', {}).get('rss_mb'), cake_rss_mb=s.get('cake_lpr', {}).get('rss_mb'),
            ext_total=ext, lean_total=lean,
            ext_over_raw=ratio(ext, raw), lean_over_raw=ratio(lean, raw), lean_over_ext=ratio(lean, ext),
            lean_over_abc=ratio(lean, cpu(s, 'abc_cec')), lean_axioms=r.get('lean_axioms')))
    return rows


def mult_rows(recs):
    rows = []
    for k, r in sorted(recs.items()):
        s = r.get('steps', {})
        raw = cpu(s, 'amulet_verify')
        lean_net = max(cpu(s, 'amulet_lean') - base(r), 0.0) if cpu(s, 'amulet_lean') is not None else None
        gross = cpu(s, 'amulet_lean')
        lean = round(cpu(s, 'amulet_certify_lean') + gross, 3) if gross is not None and cpu(s, 'amulet_certify_lean') is not None else None
        sub = s.get('sub_lrat') is not None
        ext = cpu(s, *(['sub_aig', 'sub_lrat', 'sub_cake'] if sub else ['sub_aig']), 'pac_certify', 'pacheck2')
        rows.append(dict(
            design=k, width=r.get('width', 64 if not str(k).endswith('-4') else 4), kind=r.get('kind', 'aoki'),
            ands=r.get('ands'), amulet_verify=raw, verify_status=stat(s, 'amulet_verify'),
            certify_lean=cpu(s, 'amulet_certify_lean'), lean_file_mb=round(r['lean_file_bytes'] / 2**20, 2) if r.get('lean_file_bytes') else None,
            lean_check=gross, lean_base=round(base(r), 2), host=str(r.get('host', '')).split('.')[0],
            lean_check_net=round(lean_net, 3) if lean_net is not None else None, lean_status=stat(s, 'amulet_lean'),
            lean_rss_mb=s.get('amulet_lean', {}).get('rss_mb'),
            substituted=sub, sub_lrat=cpu(s, 'sub_lrat'), sub_cake=cpu(s, 'sub_cake'),
            pac_certify=cpu(s, 'pac_certify'), pacheck2=cpu(s, 'pacheck2'), pacheck_status=stat(s, 'pacheck2'),
            pac_mb=round(r['pac_bytes'] / 2**20, 2) if r.get('pac_bytes') else None,
            ext_total=ext, lean_total=lean, ext_over_raw=ratio(ext, raw), lean_over_raw=ratio(lean, raw),
            lean_over_ext=ratio(lean, ext), lean_axioms=r.get('lean_axioms')))
    return rows


def write(name, rows):
    if not rows:
        return
    with (R / f'{name}.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)


def med(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return (round(statistics.median(v), 2), round(min(v), 2), round(max(v), 2), len(v)) if v else None


def main():
    print(f'Lean import baseline (median CPU s): {BASE}; per host: {BASES}')
    l10 = latest(C / 'epfl/results.jsonl', 'design')
    write('epfl_host_b', cec_rows(l10, 'design'))
    reps = [json.loads(l) for p in [C / 'epfl_l07/results.jsonl'] if p.exists() for l in p.read_text().splitlines()]
    merged = dict(l10)
    for d in {r['item'] for r in reps}:
        R = [r for r in reps if r['item'] == d and 'steps' in r]
        if len(R) < 3:
            continue
        steps = {}
        for k in R[0]['steps']:
            v = [r['steps'][k] for r in R if k in r['steps']]
            ok = all(x.get('ok') for x in v) and len(v) == len(R)
            steps[k] = dict(ok=ok, timeout=any(x.get('timeout') for x in v),
                            cpu=statistics.median(x['cpu'] for x in v) if ok else None,
                            rss_mb=max(x.get('rss_mb') or 0 for x in v))
        m = dict(R[0]); m.update(design=d, steps=steps, reps=len(R),
                                 proof_bytes=statistics.median(r.get('proof_bytes', 0) for r in R))
        m['ands_orig'], m['ands_opt'] = m.get('ands_a'), m.get('ands_b')
        merged[d] = m
    epfl = cec_rows(merged, 'design')
    for r in epfl:
        r['host'] = str(merged[r['design']].get('host', '')).split('.')[0]
        r['reps'] = merged[r['design']].get('reps', 1)
    write('epfl', epfl)
    # variance: per item/step CV over repeats (host-a)
    var = [json.loads(l) for p in [C / 'variance/results.jsonl', C / 'epfl_l07/results.jsonl'] if p.exists()
           for l in p.read_text().splitlines()]
    vrows = []
    for it in sorted({r['item'] for r in var}):
        R = [r for r in var if r['item'] == it and 'steps' in r]
        for k in R[0]['steps']:
            v = [r['steps'][k]['cpu'] for r in R if r['steps'].get(k, {}).get('ok') and r['steps'][k].get('cpu') is not None]
            if len(v) >= 3:
                mu = statistics.mean(v)
                vrows.append(dict(item=it, step=k, n=len(v), mean=round(mu, 3), sd=round(statistics.pstdev(v), 3),
                                  cv=round(statistics.pstdev(v) / mu, 4) if mu else None))
    write('variance', vrows)
    def with_width(rows, recs):
        for r in rows:
            r['width'] = recs[r['design']].get('width')
        return rows
    # first sweep (stopped; DECISIONS 2026-12-07): Yosys array (ABC) vs Booth, n<=8, kept as a contrast
    sweep = latest(C / 'mult/sweep.jsonl', 'item')
    v1 = {k: v for k, v in sweep.items() if v.get('kind') == 'cec'}
    write('sweep_v1_cec', with_width(cec_rows(v1, 'item'), v1))
    write('sweep_v1_alg', mult_rows({k: v for k, v in sweep.items() if v.get('kind') in ('array', 'booth')}))
    # redesigned sweep: generated sp-ar-rc multipliers; CEC against Yosys `synth`; brittleness probes
    s2 = latest(C / 'mult/sweep2.jsonl', 'item')
    c2 = latest(C / 'mult/sweep2.cec2.jsonl', 'item')
    sw_cec = with_width(cec_rows({k: v for k, v in c2.items() if 'skipped' not in v or v.get('cnf')}, 'item'), c2)
    for k, v in sorted(c2.items(), key=lambda kv: kv[1]['width']):
        if v.get('skipped', '').startswith('CDCL cutoff'):
            sw_cec.append(dict(design=k, width=v['width'], ands_a=v.get('ands_a'), ands_b=v.get('ands_b'),
                               abc=cpu(v['steps'], 'abc_cec'), abc_status=stat(v['steps'], 'abc_cec'),
                               cadical_status='not attempted', lean_status='not attempted'))
    sw_cec.sort(key=lambda r: r['width'])
    write('sweep_cec', sw_cec)
    alg = {k: v for k, v in s2.items() if v.get('kind') == 'alg'}
    # single-host repeats on host-a (cost/mult_l07/sweep2.rep{1,2,3}.jsonl) replace host-b values when complete
    reps = [latest(C / f'mult_l07/sweep2.rep{i}.jsonl', 'item') for i in (1, 2, 3)]
    for k in list(alg):
        R = [rp[k] for rp in reps if k in rp and 'steps' in rp[k]]
        if len(R) < 3:
            continue
        steps = {}
        for st in R[0]['steps']:
            v = [r['steps'].get(st, {}) for r in R]
            okk = all(x.get('ok') for x in v)
            steps[st] = dict(ok=okk, timeout=any(x.get('timeout') for x in v),
                             cpu=statistics.median(x['cpu'] for x in v) if okk else None,
                             rss_mb=max(x.get('rss_mb') or 0 for x in v))
        m = dict(R[0]); m['steps'] = steps; m['reps'] = 3
        alg[k] = m
    write('sweep_alg', sorted(mult_rows(alg), key=lambda r: r['width']))
    probes = []
    for k, v in sorted(s2.items()):
        if str(v.get('kind', '')).startswith('probe'):
            st = v.get('steps', {}); name = next(iter(st), None)
            rec = st.get(name, {})
            probes.append(dict(item=k, width=v.get('width'), kind=v['kind'], step=name, status=stat(st, name),
                               exit=rec.get('exit'), cpu=rec.get('cpu'), lean_file_bytes=v.get('lean_file_bytes'),
                               substitution_discarded=v.get('substitution_discarded')))
    write('sweep_probes', probes)
    aoki = mult_rows(latest(C / 'mult/aoki.jsonl', 'item'))
    write('aoki', aoki)
    for nm, rows in [('EPFL', epfl), ('sweep-cec', sw_cec), ('AOKI', aoki)]:
        print(f'== {nm}: {len(rows)} rows')
        for k in ('ext_over_raw', 'lean_over_raw', 'lean_over_ext', 'lean_over_abc'):
            if rows and k in rows[0]:
                print(f'   {k:<14} median/min/max/n = {med(rows, k)}')


if __name__ == '__main__':
    main()

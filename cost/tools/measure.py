"""Run one measured step: wall/user/sys seconds and peak RSS via GNU time, with a timeout.

CPU time (user+sys) is the primary metric because the shared servers are loaded; wall time is
recorded too. Every step writes its full output to a log file next to its results.
"""
import os, shutil, subprocess, time
from pathlib import Path

ROOT = Path(os.environ.get('LHW_ROOT') or Path(__file__).resolve().parents[2])
BIN = Path(os.environ.get('LHW_BIN') or ROOT / 'tools/bin')
ABC = os.environ.get('YOSYS_ABC') or shutil.which('yosys-abc') or 'yosys-abc'
PACSAT = Path(os.environ.get('PACSAT_DIR') or ROOT / 'artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/src/pac_sat_lean')
ENV = dict(os.environ, PATH=str(Path.home() / '.elan/bin') + ':' + os.environ['PATH'],
           LEAN_NUM_THREADS='1')
_cc = os.environ.get('LHW_LEAN_CC')  # optional host workaround, see audit/host/lean-cc-wrap
if _cc:
    ENV.update(LEAN_CC=_cc, LEAN_AR=os.environ.get('LHW_LEAN_AR', 'ar'))



def run(cmd, log, cwd=None, timeout=3600, mem_kb=None, stdin=None):
    """cmd: list or shell string. Returns dict(exit, timeout, wall, user, sys, cpu, rss_mb, log)."""
    log = Path(log); log.parent.mkdir(parents=True, exist_ok=True)
    tf = log.with_suffix(log.suffix + '.time')
    shell = cmd if isinstance(cmd, str) else ' '.join(_q(c) for c in cmd)
    lim = f'ulimit -v {mem_kb}; ' if mem_kb else ''
    full = (f'{lim}ulimit -s unlimited; exec timeout --signal=KILL {timeout} '
            f'/usr/bin/time -f "%e %U %S %M" -o {_q(str(tf))} bash -c {_q(shell)}')
    t0 = time.monotonic()
    with log.open('w') as fh:
        fh.write(f'$ {shell}\n'); fh.flush()
        p = subprocess.run(['bash', '-c', full], cwd=cwd, env=ENV, stdout=fh, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL if stdin is None else stdin)
    wall_outer = time.monotonic() - t0
    rec = dict(exit=p.returncode, timeout=False, wall=round(wall_outer, 3), user=None, sys=None, cpu=None,
               rss_mb=None, log=str(log.relative_to(ROOT)) if str(log).startswith(str(ROOT)) else str(log))
    try:
        txt = tf.read_text().strip().splitlines()
        # GNU time prefixes "Command exited with non-zero status N" on failure
        e, u, s, m = txt[-1].split()
        rec.update(wall=float(e), user=float(u), sys=float(s), cpu=round(float(u) + float(s), 3),
                   rss_mb=round(int(m) / 1024, 1))
    except Exception:
        pass
    if p.returncode in (137, -9) and wall_outer >= timeout - 1:
        rec['timeout'] = True
    return rec


def _q(s):
    return "'" + str(s).replace("'", "'\\''") + "'"

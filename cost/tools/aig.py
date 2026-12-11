"""Binary AIGER reader and the composed equivalence CNF of PacSat (Kaufmann-Saccomani).

`composed_clauses(a, b)` mirrors `PacSat.composedInts` (PacSat/AmuletSat.lean) for the
alignment `al = [0] * len(b.ands)`, i.e. no node of `b` is identified with a node of `a`:
a plain two-copy miter that shares only the primary inputs. Tautologies are filtered as in
`PacSat.composedCnf`, so clause ids match what Lean's `verifyCert` numbers. A mismatch
with the Lean definition cannot produce a wrong theorem: the LRAT hints would index the
wrong clauses and the Lean check would fail.
"""
from dataclasses import dataclass


@dataclass
class Aig:
    maxvar: int
    ninputs: int
    outputs: list
    ands: list  # (rhs0, rhs1) for variable ninputs + 1 + k


def read_aiger(path):
    data = open(path, 'rb').read()
    nl = data.index(b'\n')
    hdr = data[:nl].split()
    assert hdr[0] == b'aig', 'binary AIGER expected'
    m, i, l, o, a = map(int, hdr[1:6])
    assert l == 0, 'combinational AIG expected'
    pos = nl + 1
    outs = []
    for _ in range(o):
        e = data.index(b'\n', pos)
        outs.append(int(data[pos:e])); pos = e + 1

    def delta():
        nonlocal pos
        x, s = 0, 0
        while True:
            c = data[pos]; pos += 1
            x |= (c & 0x7f) << s
            if not c & 0x80:
                return x
            s += 7

    ands = []
    lhs = 2 * (i + l)
    for _ in range(a):
        lhs += 2
        d0 = delta(); r0 = lhs - d0
        d1 = delta(); r1 = r0 - d1
        ands.append((r0, r1))
    return Aig(m, i, outs, ands)


def alit(l):
    return l // 2 + 1 if l % 2 == 0 else -(l // 2 + 1)


def composed_clauses(a, b):
    assert a.ninputs == b.ninputs
    aM = a.ninputs + len(a.ands) + 1

    def blit(l):
        v = l // 2
        if v <= b.ninputs:
            return alit(l)
        x = aM + (v - b.ninputs - 1) + 1
        return x if l % 2 == 0 else -x

    def and_ints(x, r0, r1):
        return [[-x, r0], [-x, r1], [x, -r0, -r1]]

    cls = [[alit(1)]]
    for k, (r0, r1) in enumerate(a.ands):
        cls += and_ints(alit(2 * (a.ninputs + 1 + k)), alit(r0), alit(r1))
    for k, (r0, r1) in enumerate(b.ands):
        cls += and_ints(blit(2 * (b.ninputs + 1 + k)), blit(r0), blit(r1))
    flags = []
    for j, ol in enumerate(a.outputs):
        o = alit(ol)
        p = blit(b.outputs[j] if j < len(b.outputs) else 0)
        d = aM + len(b.ands) + j + 1
        flags.append(d)
        cls += [[-d, o, p], [-d, -o, -p]]
    cls.append(flags)
    cls = [c for c in cls if not any(-x in c for x in c)]
    nvars = aM + len(b.ands) + len(a.outputs)
    return nvars, cls


def write_dimacs(path, nvars, cls):
    with open(path, 'w') as f:
        f.write(f'p cnf {nvars} {len(cls)}\n')
        for c in cls:
            f.write(' '.join(map(str, c)) + ' 0\n')

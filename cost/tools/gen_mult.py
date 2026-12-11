"""Generate an n x n unsigned multiplier as binary AIGER, in the AOKI "sp-ar-rc" architecture:
simple (AND) partial products, carry-save array accumulation, ripple-carry final adder.

Inputs a[0..n-1], b[0..n-1] (LSB first), outputs s[0..2n-1], the order AMulet2 expects.
Usage: python3 gen_mult.py N out.aig
"""
import sys


class B:
    def __init__(self, ninputs):
        self.ni = ninputs
        self.ands = []                     # (lhs, rhs0, rhs1)
        self.next = ninputs + 1

    def inp(self, k):
        return 2 * (k + 1)

    def AND(self, x, y):
        if x == 0 or y == 0:
            return 0
        if x == 1:
            return y
        if y == 1:
            return x
        lhs = 2 * self.next; self.next += 1
        self.ands.append((lhs, max(x, y), min(x, y)))
        return lhs

    def OR(self, x, y):
        return self.AND(x ^ 1, y ^ 1) ^ 1

    def XOR(self, x, y):
        return self.OR(self.AND(x, y ^ 1), self.AND(x ^ 1, y))

    def HA(self, x, y):
        return self.XOR(x, y), self.AND(x, y)

    def FA(self, x, y, z):
        t = self.XOR(x, y)
        return self.XOR(t, z), self.OR(self.AND(x, y), self.AND(t, z))


def multiplier(n):
    g = B(2 * n)
    a = [g.inp(i) for i in range(n)]
    b = [g.inp(n + j) for j in range(n)]
    pp = [[g.AND(a[i], b[j]) for j in range(n)] for i in range(n)]
    S = [0] * (2 * n); C = [0] * (2 * n)
    for j in range(n):                      # row 0
        S[j] = pp[j][0]
    for i in range(1, n):                   # rows 1..n-1: carry-save accumulation of b[i]'s row
        newC = [0] * (2 * n)
        for j in range(n):
            col = i + j
            x, y, z = S[col], pp[j][i], C[col]
            if z == 0:
                s, c = g.HA(x, y) if x else (y, 0)
            else:
                s, c = g.FA(x, y, z)
            S[col] = s; newC[col + 1] = c
        C = newC
    out = S[:]                              # final ripple-carry adder over the remaining carries
    carry = 0
    for col in range(2 * n):
        if C[col] == 0 and carry == 0:
            continue
        x, y = S[col], C[col]
        if carry == 0:
            out[col], carry = g.HA(x, y)
        else:
            out[col], carry = g.FA(x, y, carry)
    return g, out


def write_aig(g, outs, path):
    M = g.next - 1
    buf = bytearray(f'aig {M} {g.ni} 0 {len(outs)} {len(g.ands)}\n'.encode())
    for o in outs:
        buf += f'{o}\n'.encode()
    for lhs, r0, r1 in g.ands:
        for d in (lhs - r0, r0 - r1):
            while d >= 0x80:
                buf.append((d & 0x7f) | 0x80); d >>= 7
            buf.append(d)
    open(path, 'wb').write(bytes(buf))


if __name__ == '__main__':
    n = int(sys.argv[1])
    g, outs = multiplier(n)
    write_aig(g, outs, sys.argv[2])

"""Sum the sleeve's asymmetric squared errors in hundredths of a stitch.

The generator anchors one row at the half stitch H = 50. With spacing
g = gcd(rate, 100), each period of P = 100/g rows visits that residue
class exactly once, in some order. The tie costs 4H². For 0 < jg < H,
the residues H-jg and H+jg together cost 12(H-jg)². A remaining zero
residue in an even period costs nothing.

Summing the squares for j from 1 through (P-1)//2, then adding the tie,
gives 2H²(P-1) + 2Hg for either parity. The partial period can be taken
from either end, so at most 50 individual errors enter the calculation.
"""

from math import gcd


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    rate, offset, unit = left
    half = right[1] - offset
    if n == 1:
        # At x = 0 both polynomials use y = 0.
        return yes[0] if offset < half else no[0]

    if n < 5:
        # Even the shortest cycle has four rows.
        count = n
        base = 0
        subtract = False
    else:
        spacing = gcd(rate, unit)
        period = unit // spacing
        cycles, count = divmod(n, period)
        subtract = count + count > period
        if subtract:
            # Exclude the rows immediately preceding the next period.
            cycles += 1
            count = period - count
            offset = (offset - rate*count) % unit
        base = cycles * unit * (half*(period-1) + spacing)
        if not count:
            return base

    # The signed error belongs to [-50, 49]. An exact tie goes upward.
    # Factor out the four from squaring the full width of the sleeve.
    if offset >= half:
        offset -= unit
    part = 0
    for _ in range(count):
        part += offset*offset if offset < 0 else 2*offset*offset
        offset += rate
        if offset >= half:
            offset -= unit
    return base - 4*part if subtract else base + 4*part

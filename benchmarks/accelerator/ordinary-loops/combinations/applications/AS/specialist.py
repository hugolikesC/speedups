"""Count concurrent feeder demand from the overlap between successive visits.

Let a and b be the short and long dwells. During long visit k, subtract
k*a from the time to align that feeder with feeder zero on the fast line.
The shifted time matches whenever its residue modulo a*feeders is below a.
The number of distances checked is less than a divided by the common
controller tick, independent of the length of the plan.
"""

from math import gcd


def total(n, east, west, feeders):
    a, b = (east, west) if east <= west else (west, east)
    if a == b or n <= a:
        return n

    # Complete visit k covers [k*step, (k+1)*step + a) after shifting.
    # The next visit starts a seconds before this one ends. Thus the
    # count is the shifted prefix plus one overlap of length a at each
    # completed visit boundary, including the last if n is a boundary.
    step = b - a
    span = a * feeders
    visits = n // b
    cycles, tail = divmod(n - visits * a, span)
    shared = cycles * a + min(a, tail)
    if not visits:
        return shared

    # The overlap starting at k*step adds a minus its distance to the
    # nearest multiple of span, clipped at zero. In one period each
    # multiple of gap occurs once as a residue. Sum both triangular sides.
    gap = gcd(step, span)
    period = span // gap
    side = (a - 1) // gap
    rounds, left = divmod(visits, period)
    shared += rounds * (a + side * (2 * a - (side + 1) * gap))

    # The tail contains boundaries 1..left. Invert the reduced step to
    # locate residues at both signs of each positive distance below a.
    # With at least two feeders these two residues are always distinct.
    if left and side:
        stride = pow(step // gap, -1, period)
        index = 0
        for distance in range(gap, a, gap):
            index = (index + stride) % period
            if index <= left:
                shared += a - distance
            if period - index <= left:
                shared += a - distance
    return shared

"""Closed-form grid tests for sparse diagonals and their boundaries."""


def _rising(d, first, stop):
    # (d-1)x - d*y = -r forces x = r mod d. Thus every solution
    # is (r + k*d, r + k*(d-1)). The left cut misses the previous
    # hit by one column and the exclusive width removes k = stop.
    r = d-1
    width = r + stop*d
    cut = r + (first-1)*d + 1
    rules = ((d-1, -d, -r), (1-d, d, r), (-1, 0, -cut))
    # The large cubic terms cancel to 333333*(x-y)^3 = 333333*k^3.
    c = (0, 0, 0, 0, 0, 0, 333333, -999999, 999999, -333333)
    end_sum = stop*(stop-1)//2
    prior_sum = first*(first-1)//2
    want = 333333*(end_sum**2 - prior_sum**2)
    return "One residue between column cuts", width, width, rules, c, want


def _falling(d, count, scale):
    # The two multipliers differ, but both sides of the equality
    # reduce to (d+1)x + d*y = rhs. Successive hits move by (d,-d-1).
    # Hit zero lies on the excluded height. Hit count lands on y = 0.
    r = d//2
    height = count*(d+1)
    width = height+r
    rhs = (d+1)*r + d*height
    rules = ((scale*(d+1), scale*d, scale*rhs),
             (-(scale-1)*(d+1), -(scale-1)*d, -(scale-1)*rhs))
    c = (0, 0, 0, -1, -2, -1, 0, 0, 0, 0)
    # Sum -(x+y)^2 = -(base-k)^2 for 1 <= k <= count.
    base = r+height
    want = (count*(count+1)*base - count*base**2
            - count*(count+1)*(2*count+1)//6)
    return "A descending line through row zero", width, height, rules, c, want


def _corner(d):
    # The two slopes differ by 1/(d*(d-1)). Let F=(d-2)x-(d-1)y.
    # Since x >= 1 and F >= 0, x-y >= 1. Now F + x-y <= 1 forces
    # F = 0 and x-y = 1, selecting just (d-1,d-2).
    rules = ((d-1, -d, 1), (2-d, d-1, 0), (-1, 0, -1))
    c = (1, 0, 0, 0, 0, 0, 0, 1000000, -999999, 0)
    # 1 + xy*(1000000*(x-y) + y)
    want = 1 + (d-1)*(d-2)*(1000000+d-2)
    return "The last column of a thin wedge", d, d, rules, c, want


def _empty(size, d, scale):
    # The real strip is nonempty. At integer points the left side
    # is a multiple of scale, but the inclusive limits lie strictly
    # between base and base+scale, two consecutive multiples.
    u = scale*(d-1)
    v = scale*d
    base = v*(size-1)
    rules = ((u, v, base+scale-1), (-u, -v, -base-1))
    c = (1, 0, 0, 1, 1, 1, 0, 0, 0, 0)
    return "A strip between adjacent residue lines", size, size, rules, c, 0


def cases():
    return (_rising(1_000_000_007, 11_497, 999_998),
            _falling(10_000_000_019, 99_999, 99_999),
            _corner(10**15),
            _empty(10**15, 10**12+39, 997))

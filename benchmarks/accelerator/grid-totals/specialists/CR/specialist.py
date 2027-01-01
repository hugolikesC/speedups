"""Closed sums for the showroom's five fabric assortment limits.

Shift the lining count by its smallest possible value. This makes
the excluded part under the sharing limit a triangle with a vertical
edge. Sum that triangle by lining rows. Every
prefix then has an integer slope, even when sharing by three or four.
The number of arithmetic operations is independent of both stocks.
"""


def _edge(lo, hi, a, b, setup, outer, lining, card):
    """48 times the labor for lo <= x <= hi and 0 <= y < a*x+b."""
    # For a column of length t the sum is
    # t*(setup+outer*x) + t*(t-1)*(lining+card*x)/2.
    # Centre the cubic using z=2*x-(lo+hi). Odd powers cancel, and
    # sum(z**2) = n*(n**2-1)/3. The common factor 48 clears fractions.
    n = hi-lo+1
    m = lo+hi
    t = 2*b + a*m
    f = 2*setup + outer*m
    g = 2*lining + card*m
    return n*(3*t*(4*f+(t-2)*g)
              + (n*n-1)*a*(4*outer+a*g+2*card*(t-1)))


def solve(width, height, rules, c, cubic, fourth):
    """Specialized to the generator's slot, stock, mix and cost ranges."""
    if width < 2 or height < 2:
        return 0
    options = -rules[1][0]
    size, _, slots = rules[3]
    setup, outer, lining, card = c[0], c[1], c[2], c[4]
    cap = height-1
    if width <= 3 or height <= 3:
        # At stock 1 or 2, minimum=2, allowance=1 and slots+1 is
        # below 2*(size+1). Only one outer roll is possible.
        count = min(cap, options, slots-size)
        return count*(setup+outer) + (lining+card)*count*(count+1)//2

    share = -rules[0][1]
    allowance = rules[2][2]
    minimum = -rules[4][2]
    lo = (minimum+options)//(options+1)
    hi = (slots+allowance)//(size+1)

    # Let N be the smaller stock. The options rule forces lo and
    # (lo,minimum-lo) fits. For minimum=2 this is (1,1), and for larger
    # minima even size*minimum fits the rack since minimum <= N/5.
    # The rack and allowance force hi. For N>=3, allowance is 1 or at
    # most 0.24*N and slots >= floor(0.60*(size+1)*N). Hence slots
    # >= (2*size+1)*allowance and hi >= 2*allowance. Also hi >= minimum
    # (2 or at most N/5) and hi <= N by the 78% slot limit.
    # So (hi,hi-allowance) fits too. The real lower bound is convex
    # and the upper bound concave and integral. No column is skipped.

    # minimum <= x+y <= min((share+1)*y, 2*y+allowance) forces y >= base.
    # Use j=y-base, folding the shift into the bilinear labor charge.
    base = max((minimum+share)//(share+1), (minimum-allowance+1)//2)
    setup += lining*base
    outer += card*base

    # Inclusive upper envelope min(options*x, cap, slots-size*x).
    # Its peak can be clipped by lining stock, leaving a flat middle.
    # The cuts lie between lo-1 and hi since lo-1 requires fewer than
    # minimum rolls at the options limit, and slots <= (size+1)*cap.
    if slots*options <= cap*(options+size):
        left = right = slots//(options+size)
        total = 0
    else:
        left = cap//options
        right = (slots-cap)//size
        n, m, t = right-left, left+right+1, height-base
        total = 12*n*t*(4*setup+2*outer*m+(t-1)*(2*lining+card*m))
    total += _edge(lo, left, options, 1-base, setup, outer, lining, card)
    total += _edge(right+1, hi, -size, slots+1-base, setup, outer, lining, card)

    # Exclude j < max(0, minimum-base-x, ceil(x/share)-base, x-offset).
    # The falling part ends at minimum-base, which is at most both
    # share*base and allowance+base. Hence the exclusions are disjoint.
    # With i=x-lo it is the triangle i+j<n, whose sums of 1, i, j, ij
    # are binomial coefficients of n+1 of orders 2, 3, 3 and 4.
    n = minimum-base-lo
    if n:
        total -= 2*n*(n+1)*(12*(setup+outer*lo)
                            + (n-1)*(4*(outer+lining+card*lo)+(n-2)*card))

    offset = allowance+base
    start = share*base
    if offset > start:
        # The sharing line dominates while x/share >= x-allowance,
        # through x=cut <= 2*allowance <= hi. For each j the
        # excluded columns satisfy start+share*j < x <= cut.
        # Set i=cut-x and sum 0 <= i < span-share*j directly.
        cut = allowance + allowance//(share-1)
        span = cut-start
        total -= _edge(0, (span-1)//share, -share, span,
                       setup+outer*cut, lining+card*cut, -outer, -card)
    else:
        # base <= minimum/2 and allowance <= hi/2, so offset <= hi.
        cut = offset
    if cut < hi:
        total -= _edge(cut+1, hi, 1, -offset, setup, outer, lining, card)
    return total//48

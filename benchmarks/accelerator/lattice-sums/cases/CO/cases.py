"""Charges selected by unequal readings on negative integer plateaus."""


def _sum(n):
    """Sum the levels from 1 through n."""
    return n*(n+1)//2


def _squares(n):
    return n*(n+1)*(2*n+1)//6


def _rows(m):
    # m is positive and even. At x=10*j+r the first reading is -j-1.
    # The second reaches that same negative integer exactly at r=6,
    # then falls below it at r=7,8,9. Each plateau pays seven squares
    # and three signed cubes. Cubes of 1 through m sum to _sum(m)**2.
    trailing = (
        "Three trailing differences", 10*m,
        (-1, -1, 10), "!=", (-1, -4, 10),
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
        (0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
        7*_squares(m) - 3*_sum(m)**2,
    )

    # A one-tick delay leaves z one higher only at x=m*j, j=0..9.
    # Then y=-j-2, so x*y²=m*(j³+4j²+4j). The tenth plateau has just
    # its opening sample. The first nine each have m-1 agreements.
    delayed = (
        "Delayed drop at the last sample", 9*m+1,
        (-1, -m-1, m), "!=", (-1, -m, m),
        (0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
        (2, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        m*(_sum(9)**2 + 4*_squares(9) + 4*_sum(9)) + 18*(m-1),
    )

    # The unrounded offset x/n - 1/2 changes sign. At x=4*j+r the
    # first line has fractional part (3-r)/4. Thus r=3 differs in
    # the first half, r=2 in the first quarter and r=0 in the last
    # quarter, including x=3*n/4. The r=1 positions always agree.
    # Charge y everywhere. A difference adds (x+4*y)*y²=(r-4)*(j+1)².
    h = m//2
    n = 16*h
    reversal = (
        "Drift reverses the offset", n,
        (-1, -1, 4), "!=", (1-4*h, -12*h, n),
        (0, 0, 1, 0, 0, 0, 0, 0, 1, 4),
        (0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
        -4*_sum(4*h) - _squares(2*h) - 2*_squares(h)
        - 4*(_squares(4*h) - _squares(3*h)),
    )

    # At x=5*j+r the lines are j-25+r/5 and j-25+(r+2)/5.
    # On each of 16 complete plateaus the last two samples pay j-25.
    # Three agreements per plateau plus the three final samples pay 1.
    rising = (
        "Ascending below zero", 83,
        (1, -125, 5), "!=", (3, -369, 15),
        (0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        2*(_sum(15) - 16*25) + 3*17,
    )
    return trailing, delayed, reversal, rising


def cases():
    return _rows(10**14)

"""Compare two integer tick counters at sample x.

The two raw readings start just under or just over one tick apart.
Each test totals a score in points using the sample number and, where
needed, the left tick. A negative tick denotes a reading before zero.
"""


def _tri(k):
    return k * (k + 1) // 2


def _squares(k):
    return k * (k + 1) * (2 * k + 1) // 6


def cases():
    # At separation (d-1)/d only a multiple of d in the left
    # numerator produces a tie. The two samples are 8 and d+8.
    d = 10**15 - 11
    sparse = (
        "Two exact ties",
        "sum((x + 1) * (((x - 8)//period) + 3)**2 for x in range(n) "
        "if ((x - 8)//period) == ((x + lead)//period))",
        dict(n=10**15, period=d, lead=d-9),
        9 * 9 + 16 * (d + 9),
    )

    # A reverse counter ties at x = 2 + 11j, including the final
    # sample. Replace (4+11j)^2 with (-1-7j)^3 at every such j.
    m = 81_234_567_891_111
    n = 11 * m + 3
    t = _tri(m)
    debit = 17 * (m + 1) + 109 * t + 268 * _squares(m) + 343 * t**2
    reverse = (
        "Reverse tick debits",
        "sum((x + 2)**2 if ((3 - 7*x)//11) != ((13 - 7*x)//11) "
        "else ((3 - 7*x)//11)**3 for x in range(n))",
        dict(n=n),
        _squares(n + 1) - 1 - debit,
    )

    # The left tick advances at x=1 and the right at x=n-2.
    # The scored cubes therefore have bases 2 through n-2.
    n = 10**15
    lead = (
        "Last two samples tie",
        "sum((x + ((x + span)//n))**3 for x in range(n) "
        "if ((x + span)//n) > ((x + 1)//span))",
        dict(n=n, span=n-1),
        _tri(n - 2)**2 - 1,
    )

    # The left counter trails at 0..5 and 10..12 only. Its readings
    # there are -1 and 0. The raw lines have crossed by sample 18.
    n = 67
    catchup = (
        "Catch up from below",
        "sum((x + 3)**2 if ((5*x - 30)//31) >= ((2*x)//19) "
        "else ((5*x - 30)//31) for x in range(n))",
        dict(n=n),
        _squares(n + 2) - _squares(8) - _squares(15) + _squares(12) - 6,
    )

    # The initial gap is 4031/4032. Opposing counters first tie at
    # x=2 and stay ordered. For tick -k the 64 samples start at
    # 64(k-1)+2, so their x+3 values sum to 4096k-1760.
    m = 14_000_000_000_000
    t = _tri(m)
    opposed = (
        "Opposite directions",
        "sum((x + 3) * (1 + ((1 - x)//64)**2) for x in range(n) "
        "if ((1 - x)//64) <= ((x - 62)//63))",
        dict(n=64*m+2),
        4096 * (t + t**2) - 1760 * (m + _squares(m)),
    )

    # The gap starts just above one at 57/56. Strict comparison
    # requires ceil(x/7) = ceil(x/8). Besides x=0, each common tick
    # j=1..7 covers 8j-7..7j. Its score is (8-j)(j^2+15j-6).
    falling = (
        "Vanishing lead",
        "sum(((x + 6)//7)**2 + 2*x + 1 for x in range(n) "
        "if ((x + 6)//7) < ((x + 15)//8))",
        dict(n=73),
        1 - _tri(7)**2 - 7 * _squares(7) + 126 * _tri(7) - 48 * 7,
    )
    return sparse, reverse, lead, catchup, opposed, falling

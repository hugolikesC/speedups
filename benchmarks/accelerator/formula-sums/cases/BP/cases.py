"""Integer tick scores for paired countdown displays with very slow rates.

Each display shows the floor of its signed reading in whole units. Tick
numbers start at zero. Several examples differ by just one tick out of
an entire run, even when both displays have crossed below zero.
"""


def _endpoints(n):
    # Only tick 1 sees -1 on the left and 0 on the right. Replace the
    # ordinary score of 5 by -2 in the sum of the first n odd numbers
    # starting at 3.
    early = (
        "One tick of grace",
        "sum((x + 1) * ((-x)//n) if (-x)//n < (1 - x)//lag "
        "else 2*x + 3 for x in range(n))",
        {"n": n, "lag": n - 1},
        n * (n + 2) - 7,
    )
    # The right display first reaches -2 at the final tick. The left
    # still reads exactly -1, making the cubed quantity n.
    late = (
        "Final tick falls behind",
        "sum((x - ((-x)//slow))**3 for x in range(n) "
        "if (-x)//slow > (-x)//fast)",
        {"n": n, "slow": n - 1, "fast": n - 2},
        n**3,
    )
    return early, late


def _drift(d, m):
    # At x=k*d+j, 0 <= j < d, the two displays disagree precisely
    # for 1 <= j <= k because 0 <= k < m <= d. The left then reads
    # -k-1. The tick scores in that block sum to
    # (k+1)^2 * (d*k^2 + k*(k+1)/2). Use power sums over 0 <= k < m.
    s1 = m * (m - 1) // 2
    s2 = s1 * (2*m - 1) // 3
    s3 = s1 * s1
    s4 = s2 * (6*s1 - 1) // 5
    want = ((2*d + 1)*s4 + (4*d + 3)*s3 + (2*d + 3)*s2 + s1) // 2
    return (
        "Widening disagreement",
        "sum(x * ((-x)//stride)**2 for x in range(n) "
        "if (-x)//stride != (-x)//delay)",
        {"n": m*d, "stride": d, "delay": d + 1},
        want,
    )


def _ties(d, m, r):
    # In a d-tick block k the readings agree at offset 0 (both -k)
    # and offsets r through d-1 (both -k-1). The final r ticks add
    # only the offset-zero tie for block m. Thus each reading -1..-m
    # contributes its cube d-r+1 times. Offset zero of block 0 scores 0.
    return (
        "One third tick before a tie",
        "sum(((phase - 3*x)//divisor)**3 for x in range(n) "
        "if (phase - 3*x)//divisor == (-x)//stride)",
        {"n": m*d + r, "phase": 3*r - 1, "divisor": 3*d, "stride": d},
        -(d - r + 1) * (m * (m + 1) // 2)**2,
    )


def _crossing(d):
    # The comparison holds through tick d+q. Tick 0 contributes 1,
    # ticks 1..d score zero and the next q contribute -(x+1).
    # The remaining d-q and d ticks score -1 and -4 respectively.
    q = d // 2
    return (
        "Double speed past zero",
        "sum((x + 1) * ((pace - x)//pace) "
        "if (pace - x)//pace <= (2*pace - 2*x)//pace "
        "else -(((pace - x)//pace)**2) for x in range(n))",
        {"n": 3*d + 1, "pace": d},
        1 - q * (2*d + q + 1) // 2 - 5*d,
    )


def _negative():
    # Both start just above -1. The exact -1 ticks are 23 and 33.
    # Scores are x-2 through tick 23, -x^2 for ticks 24..33 and
    # x-4 for the last 39 ticks.
    squares = (33*34*67 - 23*24*47) // 6
    return (
        "Two negative boundaries",
        "sum(x + 2*((bias - x)//999999999999983) "
        "if (bias - x)//999999999999983 >= (offset - 3*x)//999999999999999 "
        "else -(x**2) for x in range(n))",
        {"n": 73, "bias": 23 - 999999999999983, "offset": 99 - 999999999999999},
        24*23//2 - 48 - squares + 39*(34+72)//2 - 156,
    )


def cases():
    early, late = _endpoints(10**15)
    return (
        early, late,
        _drift(31_621_337, 31_621_300),
        _ties(1_000_000_007, 999_991, 333_333_337),
        _crossing(333_333_333_333_333),
        _negative(),
    )

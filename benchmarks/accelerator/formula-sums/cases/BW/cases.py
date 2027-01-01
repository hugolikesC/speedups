"""Six comparisons of rounded counters with exactly one change of order."""


def _handover(blocks, span, pause):
    # Two displays count signed time blocks in opposite directions.
    # At tick x there are x+1 samples, each scored by the squared
    # distance of the rising display from the target reading of one.
    pivot = blocks*span
    period = span+2
    params = dict(n=2*pivot+pause+1, pivot=pivot, pause=pause,
                  span=span, period=period)
    left = "((x - pivot) // span)"
    right = "((pivot + pause - x) // period)"
    start = f"sum((x + 1) * (1 - {left})**2 for x in range(n) if {left}"

    # With 0 <= pause < span the two readings are both zero from
    # pivot through pivot+pause. Before that interval the left is
    # negative and the right nonnegative. Afterwards the signs reverse.
    # For left = -k, sum the span consecutive sample counts beginning
    # at pivot-span*k+1, then multiply by (k+1)^2.
    s1 = blocks*(blocks+1)//2
    s2 = s1*(2*blocks+1)//3
    s3 = s1*s1
    before = span*((2*pivot+span+1)*(s2+2*s1+blocks)
                   - 2*span*(s3+2*s2+s1))//2
    tie = (pause+1)*(2*pivot+pause+2)//2
    return (("Before a long tie", f"{start} < {right})", params, before),
            ("Through a long tie", f"{start} <= {right})", params.copy(), before+tie))


def _clocks(n, pivot):
    # Two clocks run just below and above one count per tick. Credit
    # a cube of side left+1 in a voxel preview when the first clock
    # leads, or debit one voxel per left count otherwise.
    params = dict(n=n, slow=n-1, span=n, fast=n, period=n-1, pivot=pivot)
    left = "((slow * x + pivot) // span)"
    right = "((fast * x - pivot) // period)"
    start = f"sum((1 + {left})**3 if {left}"
    end = f"{right} else -{left} for x in range(n))"

    # Subtract x from both floors. For 0 < pivot < n-1 the residuals
    # are (0,-1), (0,0), (-1,0) before, at and after the crossing.
    # At either neighbouring tick the unrounded left clock is only
    # 1/n away from an integer.
    cubes = (pivot*(pivot+1)//2)**2
    debit = (n-1-pivot)*(pivot+n-2)//2
    return (("One clock strictly ahead", f"{start} > {end}",
             params, cubes-pivot-debit),
            ("One clock at least level", f"{start} >= {end}",
             params.copy(), cubes+(pivot+1)**3-debit))


def cases():
    # Exactly a billion tied ticks. Only the comparison operator changes.
    first, second = _handover(499_999, 1_000_000_007, 999_999_999)
    third, fourth = _clocks(10**15, 500_000_000_000_091)

    # Log x+1 squared-error samples while the first signed balance is
    # at least the second. Tick pairs begin (-1,-3), (-2,-3), (-4,-4),
    # (-5,-5), (-6,-5). The left drops by at least one per tick, the
    # right by at most one. Only the first four ticks contribute.
    balance = "((-7 * x - 2) // 5)"
    fifth = ("Two ties below zero",
             f"sum((x + 1) * {balance}**2 for x in range(n) "
             f"if {balance} >= ((-2 * x - 7) // 3))",
             {"n": 17}, 1 + 2*4 + 3*16 + 4*25)

    # A handover between adjacent ticks leaves no equality. The left
    # counter is nonnegative and the right negative up to the pivot.
    # At the final tick they read -1 and 0, giving a single square debit.
    n = 10**12 + 39
    left = "((pivot - x) // block)"
    sixth = ("Crossover just before the last tick",
             f"sum(x**2 * {left} for x in range(n) "
             f"if {left} < ((x - pivot - 1) // stride))",
             dict(n=n, pivot=n-2, block=1_000_003, stride=1_000_033),
             -(n-1)**2)
    return first, second, third, fourth, fifth, sixth

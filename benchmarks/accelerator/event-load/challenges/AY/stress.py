"""Eight exact histograms with many levels occupied for just one tick."""


def _parade():
    # Enter in order with weights 1, 2, 2, ... and leave in the same order.
    # The increasing run visits the odds. The decreasing run visits the evens.
    n = 1025
    events = tuple((i, i + n, 1 if i == 0 else 2) for i in reversed(range(n)))
    return "parade", 2*n, events, tuple((v, 1) for v in range(2*n))


def _exchange():
    # Alternating debits and credits fill the last 256 ticks without a gap.
    h = 10**15
    n = 128
    base = h - 2*n
    debits = tuple((base + 2*i, base + 2*i + 1, -i-1) for i in range(n))
    credits = tuple((base + 2*i + 1, base + 2*i + 2, i+1) for i in range(n))
    events = credits + ((h, h, -1000000),) + debits
    answer = tuple((v, 1 if v else base) for v in range(-n, n+1))
    return "exchange", h, events, answer


def _reversals():
    # Repeated identical reservations exceed the magnitude of a 32-bit word.
    # The last 65 ticks return successively smaller amounts.
    h = 10**15
    copies = 4295
    base = -copies * 1000000
    refunds = tuple((h-65+i, h, 1000000 - 7*i) for i in range(65))
    events = ((0, h, -1000000),) * copies + refunds
    answer = ((base, h-65),) + tuple(
        (base + 1000000*k - 7*k*(k-1)//2, 1) for k in range(1, 66)
    )
    return "reversals", h, events, answer


def _pulses():
    # A widening gap separates each pair of one-tick pulses. Every level
    # has the same low thirteen bits, even though the loads are distinct.
    n = 97
    h = 10**15 - 1
    starts = tuple(i * (i+1) // 2 for i in range(1, n+1))
    events = tuple((a, a+1, 8192*i) for i, a in enumerate(starts, 1))
    answer = ((0, h-n),) + tuple((8192*i, 1) for i in range(1, n+1))
    return "pulses", h, events, answer


def _nesting():
    # Negative odd increments sum to the negative square of the depth.
    # The two arms give each depth two ticks except at the single centre.
    n = 91
    h = 2*n - 1
    events = tuple((i, h-i, -2*i-1) for i in range(n)) + ((n-1, n-1, 1000000),)
    answer = tuple((-d*d, 1 if d == n else 2) for d in range(n, 0, -1))
    return "nesting", h, events, answer


def _crossing():
    # Each tied pair adds exactly one, including when the net load is zero.
    n = 129
    h = 2*n + 1
    plus = tuple((i, h, 1000000) for i in range(1, h))
    minus = tuple((i, h, -999999) for i in range(h-1, 0, -1))
    events = minus + ((0, h, -n),) + plus
    return "crossing", h, events, tuple((v, 1) for v in range(-n, n+1))


def cases():
    # The two short traces are hand calculations. At tick four in handoff,
    # a five-unit job ends and a seven-unit job begins.
    handoff = (
        "handoff", 7,
        ((0, 7, 11), (1, 6, -9), (2, 5, -4), (3, 4, 5), (4, 6, 7)),
        ((-2, 1), (2, 1), (3, 1), (5, 1), (9, 1), (11, 2)),
    )
    # The zero from exact cancellation at tick one joins two idle ticks.
    gaps = (
        "gaps", 9,
        ((0, 4, 7), (1, 3, -7), (2, 4, 6), (3, 4, -2),
         (6, 8, -2), (7, 9, 5), (8, 9, 2)),
        ((-2, 1), (0, 3), (3, 1), (6, 1), (7, 2), (11, 1)),
    )
    return (_parade(), _exchange(), _reversals(), _pulses(),
            _nesting(), _crossing(), handoff, gaps)

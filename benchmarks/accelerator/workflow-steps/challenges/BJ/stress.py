"""Signed walk totals starting at, or just before, a negative fixed point."""


def _limit(h):
    # One debit of 2**14 per step reaches the signed minimum at 2**49.
    # State 4 discounts just the first positive charge by one.
    k = 1 << 49
    amount = 1 << 63
    return (
        "signed limits",
        (0, 1, 2, 3, 3),
        (-16384, -1000000, 0, 16384, 16383),
        ((0, k), (0, k + 1), (4, k), (3, k), (0, k - 1), (2, h),
         (1, h), (4, 0), (4, k + 1), (0, 1), (0, k)),
        ((0, -amount), (0, -amount - 16384), (3, amount - 1), (3, amount),
         (0, 16384 - amount), (2, 0), (1, -1000000 * h), (4, 0),
         (3, amount + 16383), (0, -16384), (0, -amount)),
    )


def _arrival(h):
    # Entering state zero incurs no debit until the following departure.
    # Both 2 and 4 bring 17 credits to zero over paths of different lengths.
    return (
        "first charged departure",
        (0, 0, 1, 1, 3),
        (-17, 0, 17, -6, 23),
        ((0, 2), (1, 1), (2, 1), (0, 0), (4, 2), (4, 3), (4, 4),
         (3, 2), (2, 3), (2, h), (1, 1), (0, 1)),
        ((0, -34), (0, 0), (1, 17), (0, 0), (1, 17), (0, 17), (0, 0),
         (0, -6), (0, 0), (0, -17 * (h - 3)), (0, 0), (0, -17)),
    )


def _countdown(h):
    top = 5000
    nxt = (0,) + tuple(range(top))
    cost = (-1,) + tuple(2 * i - 1 for i in range(1, top + 1))
    # Odd credits telescope to start squared. Only subsequent steps cost one.
    break_even = top + top * top
    queries = (
        (0, h), (top, top - 1), (top, top), (top, top + 1),
        (top, break_even - 1), (top, break_even), (top, break_even + 1),
        (0, 1), (top, h), (4097, 4096), (1, 2), (top, top), (0, 0),
    )
    answers = []
    for start, count in queries:
        end = max(0, start - count)
        answers.append((end, start * start - end * end - max(0, count - start)))
    return "credit countdown", nxt, cost, queries, tuple(answers)


def _braids(h):
    # Three interleaved trees converge on different negative fixed points.
    # A step halves the quotient and adds a fixed rate plus a square difference.
    rates = (-3, -1024, -987654)
    nxt = []
    cost = []
    for x in range(256):
        parent = x // 2
        for r, rate in enumerate(rates):
            nxt.append(3 * parent + r)
            cost.append(rate + x * x - parent * parent)
    queries = [(2, h)]
    for x in (0, 1, 2, 7, 32, 128, 255):
        depth = x.bit_length()
        for count in (h, depth, max(0, depth - 1)):
            queries.extend((3 * x + r, count) for r in (1, 0, 2))
    answers = []
    for start, count in queries:
        x, r = divmod(start, 3)
        end = 0 if count >= 8 else x >> count
        answers.append((3 * end + r, count * rates[r] + x * x - end * end))
    return "interleaved debits", tuple(nxt), tuple(cost), tuple(queries), tuple(answers)


def _zero_lap(h):
    # Identical first charges do not imply identical routes. Positions 1,2,3
    # have costs equal to consecutive differences of the potentials below.
    nxt = (0, 2, 3, 1)
    cost = (-1000000, -1000000, 999999, 1)
    potential = (0, 0, -1000000, -1)
    queries = tuple((s, k) for k in (1, 0, 3, 4, h - 1, h, 1) for s in (0, 1, 3, 2))
    answers = []
    for s, k in queries:
        if s == 0:
            answers.append((0, -1000000 * k))
        else:
            end = 1 + (s - 1 + k) % 3
            answers.append((end, potential[end] - potential[s]))
    return "equal first charges", nxt, cost, queries, tuple(answers)


def _opposite_laps(h):
    nxt = (0, 2, 1, 4, 3, 5)
    cost = (-1, -1000000, 999999, 1000000, -999999, -1000000)
    queries = tuple((s, k) for s in (5, 1, 3, 0, 4, 2, 5) for k in (h, 1, h - 1, 2, 0))
    answers = []
    for s, k in queries:
        if s in (0, 5):
            answers.append((s, k * cost[s]))
        else:
            # The pair 1,2 costs -1 per lap. The pair 3,4 costs +1.
            pairs, odd = divmod(k, 2)
            net = -pairs if s < 3 else pairs
            other = 3 - s if s < 3 else 7 - s
            answers.append((other if odd else s, net + odd * cost[s]))
    return "opposite lap signs", nxt, cost, queries, tuple(answers)


def cases():
    h = 10**15
    tiny = (
        "one debit",
        (0,),
        (-1000000,),
        ((0, 1), (0, 0), (0, 1)),
        ((0, -1000000), (0, 0), (0, -1000000)),
    )
    # One multiplication answers the request. The other 5999 states form
    # a separate ring and need no preprocessing for this start.
    sparse = (
        "one isolated request",
        tuple(range(1, 5999)) + (0, 5999),
        tuple(2 * i - 5998 for i in range(5999)) + (-37,),
        ((5999, h),),
        ((5999, -37 * h),),
    )
    return (tiny, _limit(h), _arrival(h), _countdown(h), _braids(h),
            _zero_lap(h), _opposite_laps(h), sparse)

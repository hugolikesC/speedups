"""Exact controls for shifts, postings and the order of a repeated schedule."""


def _shift(amount):
    return ((1, 0, amount), (0, 1, 0))


def _post(rate, fee=0):
    return ((1, 0, 0), (rate, 1, fee))


def _lagged(ticks):
    # Odd length. The last shift has no corresponding posting.
    step = ((1, 0, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0))
    post = ((1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 1, 0))
    q = ticks // 2
    # Posting i adds i to the second field and the preceding triangular
    # number to the third, since every row reads the previous state.
    expected = (q + 1, q * (q + 1) // 2, (q - 1) * q * (q + 1) // 6)
    return "lagged", (0, 0, 0), (step, post), ticks, expected


def _settlement(ticks):
    # One leftover shift. Each full settlement clears the pending balance
    # and adds its previous value to the ledger.
    step = ((1, 0, 0, -4), (0, 1, 0, 0), (0, 0, 1, 0))
    post = ((1, 0, 0, 0), (3, 1, 0, 0), (0, 0, 1, 0))
    settle = ((1, 0, 0, 0), (0, 0, 0, 0), (0, 1, 1, 0))
    q = ticks // 3
    ledger = -7 + 11 + 15 * q - 6 * q * (q + 1)
    expected = (5 - 4 * (q + 1), 0, ledger)
    return "settlement", (5, 11, -7), (step, post, settle), ticks, expected


def _carousel(ticks):
    # Rotate sixteen bins left, then deliver to bin zero. An unmatched
    # final rotation leaves the most recent delivery at index fifteen.
    initial = tuple(range(-8, 8))
    left = tuple(tuple(int(j == (i + 1) % 16) for j in range(16)) + (0,)
                 for i in range(16))
    add = tuple(tuple(int(j == i) for j in range(16)) + (1_000_000 if i == 0 else 0,)
                for i in range(16))
    pairs = ticks // 2
    turns, extra = divmod(pairs, 16)
    expected = tuple(initial[(i + pairs + 1) % 16] +
                     1_000_000 * (turns + int(i >= 16 - extra)) for i in range(16))
    return "carousel", initial, (left, add), ticks, expected


def _reconciled(ticks):
    # Each four-step block restores x and leaves amount * rate in y.
    # The four increments 60, -72, -28 and 40 sum to zero. Only the
    # very last subtraction of 4 * 13 is missing.
    schedule = tuple(
        step
        for amount, rate in ((12, 5), (-9, 8), (7, -4), (10, 4))
        for step in (_shift(amount), _post(rate), _shift(-amount), _post(-rate))
    )
    return "reconciled", (13, -21), schedule, ticks, (13, 31)


def cases():
    horizon = 10**15
    shift, post = _shift(3), _post(1)
    # At k complete pairs the two balances are 2*(k+1)^2-1 and
    # -2*(k+1)^2. Select k so that k+1 is exactly 2^31.
    pairs = 2**31 - 1
    charge = _post(2, -2)
    return (
        ("shiftfirst", (7, -4), (shift, post), 4, (13, 19)),
        ("postfirst", (7, -4), (post, shift), 4, (13, 13)),
        ("positiveedge", (2, 1), (_shift(2), charge), 2 * pairs, (2**32, 2**63 - 1)),
        ("negativeedge", (-2, -2), (charge, _shift(-2)), 2 * pairs, (-(2**32), -(2**63))),
        _lagged(horizon - 1),
        _settlement(horizon),
        _carousel(horizon - 13),
        _reconciled(horizon - 1),
    )

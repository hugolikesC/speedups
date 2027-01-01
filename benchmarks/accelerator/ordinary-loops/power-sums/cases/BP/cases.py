"""Subtract net charges from negative balances.

Nearly equal signed fees and credits test cancellation both within one
charge and across a whole schedule. The ranges straddle 384 visits. The
last two functions challenge a degree cap and a changing balance.
"""


def fixed(periods, fee, credit):
    balance = -1_000_000_000_000_000
    for period in range(periods):
        balance -= fee - credit
    return balance


def metered(first, stop, stride, rate, fee):
    balance = -41
    for tick in range(first, stop, stride):
        balance -= fee + tick * rate
    return balance


def signed_adjustment(first, stop, fee, credit, rate):
    balance = -999_999_999_999_999
    for tick in range(first, stop):
        cube = tick**3
        balance -= fee - (credit - rate * cube**3)
    return balance


def pair_rebate(a, b, c, d, fee, credit, rate):
    balance = -17
    for left in range(a, b):
        for right in range(c, d):
            gap = left - right
            sixth = (gap**3)**2
            balance -= (fee - credit) - rate * sixth**2
    return balance


def beyond_twelve(first, stop, fee, credit):
    balance = -73
    for tick in range(first, stop):
        sixth = (tick**3)**2
        balance -= fee - (credit - tick * sixth**2)
    return balance


def balance_dependent(periods, fee):
    balance = -1_000_000_000_000_000
    for period in range(periods):
        charge = fee - balance
        balance -= charge
    return balance


def cases():
    high = 10**15
    rebate = high // 400
    adjustment = high // 625
    return [
        (fixed, (0, high, -high), {}),
        (fixed, (383, high, high - 1), {}),
        (fixed, (385, -high, high), {}),
        (fixed, (400, high - rebate, high), {}),
        (fixed, (400, -high), {"credit": -high + rebate - 1}),

        (metered, (-high, -high + 384, 1, 1, high), {}),
        (metered, (high, high - 770, -2, -1, high), {}),
        (metered, (-193, 192, 1, -high, -high), {}),
        (metered, (3, 3, 0, 1, high), {}),

        # The odd powers cancel over -312 through 312, leaving one unit.
        (signed_adjustment, (-312, 313, high - adjustment, high, high), {}),
        (signed_adjustment, (-312, 313, -high, -high + adjustment, -high), {}),
        (signed_adjustment, (-312, 314, -high, -high + adjustment, -high), {}),

        # Compare nearby large indices with large indices of opposite sign.
        (pair_rebate, (high - 16, high, high - 24, high, high, high - 1, 1), {}),
        (pair_rebate, (-high, -high + 11, -high + 1, -high + 36, -high, -high + 1, -1), {}),
        (pair_rebate, (-high, -high + 20, high - 20, high, high - 2, high, high), {}),
        (pair_rebate, (0, 400, 8, 8, high, -high, 3), {}),

        (beyond_twelve, (-312, 313, high, high), {}),
        (beyond_twelve, (high - 386, high, -high, -high + 1), {}),
        (balance_dependent, (385, -high), {}),
        (balance_dependent, (385, -high + 1), {}),
    ]

"""Price camera offloads with one floor sum and a few short corrections.

Charge the final number of passes on every shoot, then subtract the passes
that the early shoots did not need. Only the full history can involve more
than 14 cards per shoot. Before either policy change the footage lasts at
most 210 minutes at 2,000 MB/minute and the smallest card holds 30,000 MB.
"""

_CARDS = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _missing(levels, a, gap, d):
    # For card number j+1, there are (j*d + gap)//a earlier shoots
    # still fitting j cards. Only the first cutoff can fall below zero.
    if not levels:
        return 0
    count = (d + gap) // a
    if count < 0:
        count = 0
    if levels >= 2:
        count += (2*d + gap) // a
    if levels >= 3:
        count += (3*d + gap) // a
    if levels > 3:
        for j in range(4, levels + 1):  # at most ten more cutoffs
            count += (j*d + gap) // a
    return count


def _early(k, a, opening, d, charge):
    # Sum one pass on the first k shoots by counting absent cards.
    extra = (opening + (k - 1)*a - 1) // d
    cards = (extra + 1)*k - _missing(extra, a, a - opening, d)
    return k*(2*opening + (k - 1)*a) // 200 + charge*cards


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, transfers, changes = expr
    _, passes, per_pass = transfers
    charge = per_pass[2][1]
    opening = b - d + 1
    # The first two shoots last at most 28 minutes. Even 56,000 MB
    # fits the initial slots, and the first copy limit is 60 minutes.
    if n <= 2:
        seconds = opening // 100 + charge*(b // d)
        if n == 2:
            seconds += (opening + a) // 100 + charge*((b + a) // d)
        return seconds

    last = opening + (n - 1)*a
    extra = (last - 1) // d
    if extra <= 3:  # All required card cutoffs are unrolled.
        cards = (extra + 1)*n - _missing(extra, a, a - opening, d)
    else:
        cards = total(n, a, b, d, _CARDS)
    # At 100 MB/s the arithmetic series has denominator 2*100.
    one = n*(opening + last) // 200 + charge*cards
    seconds = one

    take = passes[4]
    copy = (-passes[5]) // take + 1  # strictly above the limit
    if copy < n:
        seconds += one - _early(copy, a, opening, d, charge)
        policy = passes[6]
        if isinstance(policy, tuple):
            readback = -(policy[5] // take)  # inclusive
            if readback < n:
                seconds += one - _early(readback, a, opening, d, charge)

    slots = -changes[5]
    if extra >= slots:
        # Each initial slot is free once per shoot in which it is used.
        free = slots*n - _missing(slots - 1, a, a - opening, d)
        seconds += changes[6][1]*(cards - free)
    return seconds

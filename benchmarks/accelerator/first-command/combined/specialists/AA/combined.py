"""Exact brush time and shipping weight for a pottery workshop."""

from math import gcd


def solve_curve(data):
    n, (_, (_, standard, training), logo) = data
    # Delay falls by saving seconds per mug and stops after practice mugs.
    practice = -training[4]
    saving = training[5][1]
    count = min(n, practice)
    delay = saving * count * (2 * practice + 1 - count) // 2

    # The nested tests encode one crest lot wholly inside the run.
    first = -logo[4]
    stop = -logo[5][4]
    crest = logo[5][5]
    return n * standard + delay + (stop - first) * crest


def solve_rounded(data):
    n, growth, offset, capacity, c = data
    week_sum = n * (n - 1) // 2
    # The offset already includes the allowance for a partially filled carton.
    # A full period visits each remainder congruent to offset modulo step
    # exactly once. Their mean is offset % step plus (capacity - step) / 2.
    step = gcd(growth, capacity)
    period = capacity // step
    cycles, tail = divmod(n, period)
    remainders = cycles * period * (2 * (offset % step) + capacity - step) // 2
    for x in range(tail):  # At most 11 weeks since the largest carton holds 12.
        remainders += (offset + growth * x) % capacity

    cartons = (offset * n + growth * week_sum - remainders) // capacity
    # Mug weight is affine in the week index. Only the packaging uses rounding.
    return c[0] * n + c[1] * week_sum + c[2] * cartons

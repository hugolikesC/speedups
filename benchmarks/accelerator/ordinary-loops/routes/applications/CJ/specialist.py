"""Price the whole contract at its initial tariff, then credit later discounts.

Both booking factors increase strictly in these scenarios, so at most one
tariff change is possible. Centering the annual cubic at the middle year
leaves only its constant and quadratic terms in the sum.
"""

from math import isqrt


def total(n, stands, openings, demand, growth, quota, rent, regular, bulk, increase):
    if not n:
        return 0

    initial = stands * demand
    rate = bulk if initial >= quota else regular
    last = n - 1
    active = 2 * stands + openings * last
    volume = 2 * demand + growth * last
    fee = 2 * rate + increase * last

    # With t = 2*i - last, eight times the annual bill is
    # (active + openings*t) * (4*rent + (volume + growth*t)*(fee + increase*t)).
    # Odd powers cancel. The mean of t**2 is (n**2 - 1)/3.
    middle = active * (4 * rent + volume * fee)
    quadratic = active * growth * increase + openings * (volume * increase + fee * growth)
    scaled = n * (3 * middle + (n * n - 1) * quadratic)

    if initial < quota:
        # The last regular year satisfies a*i**2 + b*i <= quota-1-initial.
        # Using quota-1 puts an exact tie in the bulk period.
        a = openings * growth
        b = stands * growth + openings * demand
        root = isqrt(b * b + 4 * a * (quota - 1 - initial))
        start = 1 + (root - b) // (2 * a)
        if start < n:
            # Recenter the booking product on years start through last.
            count = n - start
            active += openings * start
            volume += growth * start
            bookings12 = count * (3 * active * volume + (count * count - 1) * a)
            scaled -= 2 * (regular - bulk) * bookings12

    return scaled // 24

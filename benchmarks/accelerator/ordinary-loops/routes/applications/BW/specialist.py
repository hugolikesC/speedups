"""Price the two tariff periods separately, using their endpoint volumes.

Within a period of d days, the straight line joining the first and last
carton counts exceeds the actual count on day j by
additions * extra * j * (d - 1 - j), with j starting at zero.
The sum of j * (d - 1 - j) is d * (d - 1) * (d - 2) / 6.
"""


def _packed(days, shops, additions, cartons, extra):
    if not days:
        return 0
    last = days - 1
    first_load = shops * cartons
    last_load = (shops + additions * last) * (cartons + extra * last)
    correction = additions * extra * last * (last - 1)
    return days * (3 * (first_load + last_load) - correction) // 6


def total(n, start, effective, shops, additions, cartons, extra, old, new, fee):
    # The effective day is the first day billed at the new rate. Growth
    # continues through the switch, and the flat fee applies on every day.
    before = min(n, max(0, effective - start))
    cost = n * fee + old * _packed(before, shops, additions, cartons, extra)
    if before < n:
        shops += additions * before
        cartons += extra * before
        cost += new * _packed(n - before, shops, additions, cartons, extra)
    return cost

"""Print-run costs from arithmetic series and the first use of each cartridge."""

from math import gcd


def _cartridges(m, h, p, q, offset):
    # Cartridge j+1 first appears at run T(j) = (q*j + offset)//p.
    # For j=1..h it contributes m-T(j) purchases. We may include a
    # threshold exactly at m, which contributes zero.
    starts = h * (q * (h + 1) + 2 * offset) // 2
    if p != 1:
        # Coprime q and p give every remainder once per p thresholds.
        # The available increments and capacities give p <= 5.
        tail = h % p
        residues = (h - tail) * (p - 1) // 2
        for j in range(1, tail + 1):
            residues += (q * j + offset) % p
        starts = (starts - residues) // p
    return m * (h + 1) - starts


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, paper, ink), overtime = expr
    first = b - d + 1
    span = a * (n - 1)
    cost = paper[1] * n * (2 * first + span) // 2

    # Sum the strictly positive overtime tail backwards from the last run.
    excess = span + overtime[5]
    if excess > 0:
        runs = (excess - 1) // a + 1
        cost += overtime[6][1] * runs * (2 * excess - a * (runs - 1)) // 2

    price = ink[2]
    h = (first + span - 1) // d
    # Every run starts with at least one cartridge. Up to three per
    # order, even the smallest carton discount cannot apply.
    if h < 3:
        units = n * (h + 1)
        if h:
            units -= (d - first) // a + 1
        if h == 2:
            units -= (2 * d - first) // a + 1
        return cost + units * price[7]

    # T(j) = (j*d + a - first)//a is the first x with first + a*x > j*d.
    # Flooring the offset during reduction is exact even when negative,
    # since (v//g)//p equals v//(g*p).
    g = gcd(a, d)
    p, q, offset = a // g, d // g, (a - first) // g
    units = _cartridges(n, h, p, q, offset)

    # Each of the one or two discounts reprices the entire order.
    # Differences of prefix totals charge each tier exactly once.
    billed = 0
    while type(price) is tuple:
        j = -price[5] - 1
        if j > h:
            return cost + (units - billed) * price[7]
        stop = (q * j + offset) // p
        before = _cartridges(stop, j, p, q, offset)
        cost += (before - billed) * price[7]
        billed = before
        price = price[6]
    return cost + (units - billed) * price

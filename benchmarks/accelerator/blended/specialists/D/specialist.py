"""Sum the moving-box invoices by counting pickups that need each extra cage."""

from math import gcd


def _excess(m, a, r, d):
    """Sum 1 + (r + j*d)//a for j below m, with d and a coprime."""
    # Twice the sum before rounding, scaled by a.
    gross = m * (2 * (a + r) + (m - 1) * d)
    if a == 1:
        return gross // 2

    # Each full group of a remainders permutes 0 through a-1. Growth
    # is at most five boxes, so at most four remainders need inspection.
    tail = m % a
    correction = (m - tail) * (a - 1)
    for j in range(tail):
        correction += 2 * ((r + j * d) % a)
    return (gross - correction) // (2 * a)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, haul, (_, inspection, staging) = expr
    rate = inspection[2]
    trial, standard, contract = -rate[5], rate[6], rate[7]

    # The minimum haul charge applies to every pickup. Inspection is
    # an arithmetic series with an additional rate on the trial prefix.
    twice_first = 2 * (b - d + 1)
    boxes = n * (twice_first + a * (n - 1)) // 2
    cost = n * haul[6]
    if n <= trial:
        cost += standard * boxes
    else:
        early = trial * (twice_first + a * (trial - 1)) // 2
        cost += contract * boxes + (standard - contract) * early

    fee = haul[4]
    covered = -haul[5] // fee
    last, r = divmod(a * (n - 1) + b, d)
    if last <= covered:
        return cost

    # The last pickup needs 'last' cages. Going back i pickups, cage
    # last-j is needed while a*i <= r + j*d. All charged levels exceed
    # the initial one cage, so each width ends inside the schedule.
    g = gcd(a, d)
    if g > 1:
        a, r, d = a // g, r // g, d // g
    cost += fee * _excess(last - covered, a, r, d)
    if staging:
        bay = -staging[5]
        if last > bay:
            cost += staging[6][1] * _excess(last - bay, a, r, d)
    return cost

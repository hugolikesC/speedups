"""Exact renewal revenue for a fixed family size and capped late fees."""

from math import isqrt


def solve(n, expr):
    _, (_, passes, price), fee = expr
    early = -price[4]
    if n <= early:
        return n * passes * price[5]

    tickets = passes * (early * price[5] + (n - early) * price[6])
    late = n + fee[4] - 1  # The deadline itself is free of late fees.
    if late <= 0:
        return tickets

    limit = fee[6]
    half, cap = limit[2], limit[6]
    bound = (cap - 1) // half
    # The last d with d(d+1) <= bound is floor(sqrt(bound)) or one less.
    k = isqrt(bound)
    if k * (k + 1) > bound:
        k -= 1
    if k > late:
        k = late
    return tickets + half * k * (k + 1) * (k + 2) // 3 + (late - k) * cap

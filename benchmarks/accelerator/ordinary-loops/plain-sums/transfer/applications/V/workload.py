"""Sum venue reservation fees in cents.

The first group has first_group people. Each subsequent group adds growth
people. Every desk has the same positive seat count and costs the same fee.
A partly occupied desk costs the full fee. Groups cannot share desks.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_group = rng.randint(1, 36)
    growth = rng.randint(1, 4)
    seats = rng.choice((2, 3, 4, 6, 8))
    desk_fee = rng.choice((750, 900, 1250, 1500))
    return n, first_group, growth, seats, desk_fee


def total(n, first_group, growth, seats, desk_fee):
    # Moving ahead by 'seats' reservations adds exactly 'growth' full desks.
    # Sum each such arithmetic progression, visiting at most one block.
    blocks, tail = divmod(n, seats)
    desks = 0
    for i in range(min(n, seats)):
        people = first_group + i * growth
        first_desks = (people + seats - 1) // seats
        count = blocks + (i < tail)
        desks += count * first_desks + growth * count * (count - 1) // 2
    return desks * desk_fee


def check(n, first_group, growth, seats, desk_fee):
    fee = 0
    people = first_group
    for _ in range(n):
        full, leftover = divmod(people, seats)
        fee += full * desk_fee
        if leftover:
            fee += desk_fee
        people += growth
    return fee

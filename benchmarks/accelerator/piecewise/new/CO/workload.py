"""Rental ledger for a reserved rendering workstation."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    delay = rng.randint(0, 20)
    initial = 100 * rng.randint(12, 35)
    half_step = 25 * rng.randint(2, 6)
    cap = 100 * rng.randint(80, 260)
    regular = 100 * rng.randint(80, 180)
    reduced = regular - 100 * rng.randint(10, 25)
    storage = rng.randint(1, 5)
    quota = (n * rng.randint(2, 6) + 9) // 10

    # Uncapped credit before slot x is x*(initial + half_step*(x-1)).
    slope = initial - half_step
    accrued = ("*", "x", ("+", ("*", half_step, "x"), slope))
    full_credit = ("-", -initial, ("*", 2 * half_step, "x"))
    crossing = ("if", ">", half_step, initial + half_step, initial - cap,
                ("-", accrued, cap), full_credit)
    outage = ("if", ">=", half_step, slope, -cap, 0, crossing)

    rate = ("if", "<", 0, 1, -(delay + quota), regular, reduced)
    files = ("*", storage, ("-", "x", delay))
    online = ("+", rate, files)
    return n, ("if", "<", 0, 1, -delay, outage, online)


def direct(n, expr):
    """Charge actual online slots and consume the credit allowance in order."""
    _, _, _, _, offset, outage, online = expr
    delay = -offset
    _, _, half_step, slope, negative_cap, _, _ = outage
    due = slope + half_step
    increment = 2 * half_step
    remaining = -negative_cap
    _, rate, files = online
    _, _, _, _, change, regular, reduced = rate
    quota = -change - delay
    storage = files[1]

    balance = 0
    for _ in range(min(n, delay)):
        if due >= remaining:
            balance -= remaining
            break
        balance -= due
        remaining -= due
        due += increment
    for uptime in range(n - delay):
        rent = regular if uptime < quota else reduced
        balance += rent + uptime * storage
    return balance

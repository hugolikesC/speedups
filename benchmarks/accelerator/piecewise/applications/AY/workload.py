"""Family pool admission renewals with a graduated late fee per invoice."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    passes = rng.randint(2, 6)
    standard = 100 * rng.randint(28, 64)
    discount = 100 * rng.randint(2, 7)
    early_days = rng.randint(4, 12)
    deadline = early_days + rng.randint(10, 21)
    half_step = 5 * rng.randint(1, 4)
    cap = 100 * rng.randint(6, 20)

    price = ("if", "<", 0, 1, -early_days, standard - discount, standard)
    days = ("-", "x", deadline)
    accrued = ("*", half_step, ("*", days, ("+", days, 1)))
    # Expand half_step * (x - deadline) * (x - deadline + 1) - cap.
    limited = (
        "if", "<", half_step, half_step * (1 - 2 * deadline),
        half_step * deadline * (deadline - 1) - cap, accrued, cap,
    )
    fee = ("if", "<=", 0, 1, -deadline, 0, limited)
    return n, ("+", ("*", passes, price), fee)


def direct(n, expr):
    _, (_, passes, price), fee = expr
    early_days = -price[4]
    early = passes * price[5]
    regular = passes * price[6]
    deadline = -fee[4]
    limited = fee[6]
    half_step, cap = limited[2], limited[6]
    # The last uncapped invoice has d*(d+1) <= (cap-1)//half_step.
    last = deadline + (isqrt(1 + 4 * ((cap - 1) // half_step)) - 1) // 2
    maximum = regular + cap
    total = 0
    for day in range(n):
        if day < early_days:
            total += early
        elif day <= deadline:
            total += regular
        elif day <= last:
            late = day - deadline
            total += regular + half_step * late * (late + 1)
        else:
            total += maximum
    return total

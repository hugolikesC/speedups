"""Estimate warming cabinet use in a kitchen serving preordered lunches.

At the start of minute x, the kitchen has the opening orders plus a steady
stream of new orders. The first batch is already partway through cooking.
Its size covers one cycle of arrivals. If completed batches outnumber the
whole batches claimed by orders, the spare meals occupy the cabinet for
that minute. Add these counts to obtain meal-minutes of hot holding.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle = rng.randint(5, 12)
    rate = rng.randint(2, 7)
    phase = cycle - rng.randint(1, cycle // 2)
    booked = rng.randint(1, rate * (phase - 1))
    params = {
        "n": n,
        "cycle": cycle,
        "rate": rate,
        "phase": phase,
        "booked": booked,
        "batch": cycle * rate,
    }
    source = (
        "sum(batch * ((x + phase) // cycle) - rate * x - booked "
        "for x in range(n) "
        "if (x + phase) // cycle > (rate * x + booked) // batch)"
    )
    return source, params


def direct(params):
    # A negative balance represents customers still waiting for meals.
    balance = -params["booked"]
    remaining = params["cycle"] - params["phase"]
    usage = 0
    for _ in range(params["n"]):
        if remaining == 0:
            balance += params["batch"]
            remaining = params["cycle"]
        if balance > 0:
            usage += balance
        balance -= params["rate"]
        remaining -= 1
    return usage

"""Sum the affordable venue quotes for a touring band's show, in dollars.

The base booking covers the required soundcheck. Each option adds x extra
15-minute soundcheck blocks with a technician and y half-hour rehearsal
blocks without one. The tour sets separate time and cash limits on extras.
The sum is the numerator of the average quote across feasible options.
"""

from random import Random


SOURCE = (
    "sum(base + sound*x + room*y for x in range(n) for y in range(h) "
    "if x + 2*y <= slots and sound*x + room*y <= funds)"
)


def generate(seed, n, h):
    rng = Random(seed)
    base = rng.randint(150, 350)
    sound = rng.randint(30, 45)
    room = rng.randint(38, 50)
    # The tour can cover a share of the longest proposed extension.
    # Technician time costs more per minute, so either limit can bind.
    share = rng.randint(45, 60)
    checks = max(0, n - 1)
    rehearsals = max(0, h - 1)
    slots = share * (checks + 2 * rehearsals) // 100
    funds = share * (sound * checks + room * rehearsals) // 100
    return SOURCE, {
        "n": n, "h": h, "base": base, "sound": sound, "room": room,
        "slots": slots, "funds": funds,
    }


def direct(params):
    minutes = 15 * params["slots"]
    budget = params["base"] + params["funds"]
    total = 0
    for checks in range(params["n"]):
        subtotal = params["base"] + checks * params["sound"]
        for rehearsals in range(params["h"]):
            quote = subtotal + rehearsals * params["room"]
            if 15 * checks + 30 * rehearsals <= minutes and quote <= budget:
                total += quote
    return total

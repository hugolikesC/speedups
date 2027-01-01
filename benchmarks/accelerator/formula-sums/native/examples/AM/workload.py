"""How many ticket blanks will a box office waste over a run of shows?

Show x, starting at zero, needs first + step * x tickets. Each roll has
a few blanks reserved for a test print, leaving usable tickets for sale.
Rolls carry the show date, so leftover blanks cannot serve the next show.
Waste includes both test prints and the unused end of the final roll.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    roll = rng.choice((250, 500, 1000))
    usable = roll - rng.randint(1, 4)
    step = rng.randint(12, 60)
    # The first booking nearly fills its rolls. The next needs one more.
    first = rng.randint(1, 4) * usable - rng.randrange(step)
    source = (
        "sum(roll * ((step * x + first + usable - 1) // usable) "
        "- first - step * x for x in range(n))"
    )
    return source, {"n": n, "roll": roll, "usable": usable,
                    "first": first, "step": step}


def direct(params):
    roll = params["roll"]
    usable = params["usable"]
    tickets = params["first"]
    waste = 0
    for _ in range(params["n"]):
        full, tail = divmod(tickets, usable)
        waste += full * (roll - usable)
        if tail:
            waste += roll - tail
        tickets += params["step"]
    return waste

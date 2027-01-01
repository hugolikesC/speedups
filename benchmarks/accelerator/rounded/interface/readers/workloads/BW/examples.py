"""Replacement timers for lamps installed in stages on a touring light rig."""

from random import Random


def examples(seed):
    rng = Random(seed)
    # Number the lights from newest to oldest. A lamp is replaced as
    # soon as it completes a cycle, even at the last show of a tour.
    n = rng.randint(64, 128)
    cycle = rng.randint(36, 60)
    first = rng.randint(1, cycle - 1)
    gap = rng.randint(1, 3)
    tour = rng.randint(8, 28)
    common = dict(n=n, first=first, gap=gap, cycle=cycle)

    # The parts ledger uses shows. The technician bills per change
    # from an hour meter, with the same run time at every show.
    costs = dict(hours=rng.randint(4, 8), lamp=rng.randint(3200, 9500),
                 labor=rng.randint(800, 2000))
    changes = "((first + gap*x)//cycle)"
    by_hours = "((hours*first + hours*gap*x)//(hours*cycle))"
    age = f"(first + gap*x - cycle*{changes})"

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", dict(common, **extra)

    return (
        job("Lamps replaced", changes),
        job("Shows until replacement", f"cycle - {age}"),
        job("Sum of squared lamp ages", f"{age} * {age}"),
        job("Parts and labor in cents", f"lamp*{changes} + labor*{by_hours}", **costs),
        job("Squared gaps to tour end",
            f"(-(first + gap*x) + cycle*(1 + {changes}) - tour)**2", tour=tour),
        # Cubing the age gives older lamps more weight in the wear score.
        job("Cubic wear score",
            " ( first + x*gap - ((gap*x+first)//cycle)*cycle ) ** 3"),
        # The forecast needs two different offsets. The stronger wear
        # penalty exceeds degree three even though each power is small.
        job("Changes during next tour",
            f"(first + gap*x + tour)//cycle - {changes}", tour=tour),
        job("Quartic wear score", f"{age}**2 * {age}**2"),
    )

"""A landing transfers independent groups of ferry passengers by launch.

Groups grow by a fixed number of riders. Each group starts boarding at
once. Full launches leave six minutes apart until everyone is aboard.
An exact multiple of capacity leaves the final launch full.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    seats = rng.randint(18, 36)
    step = rng.randint(1, 4)
    # Include groups just below, exactly at and just above one full launch.
    first = seats - step * rng.randint(1, 3)
    common = dict(n=rng.randint(16, 40), seats=seats, first=first, step=step)

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", {**common, **extra}

    riders = "(first + step*x)"
    # k counts the full launches preceding the last one.
    k = "((first + step*x - 1)//seats)"
    same = "((x*step + (first - 1)) // seats)"
    last = f"({riders} - seats*{k})"
    # Alternatively find the launch count by rounding up, then subtract one.
    prior = "(- (-(first + step*x) // seats) - 1)"
    miss = f"({riders} - seats * {prior} - target)"
    return (
        job("Launches required", f"1 + {k}"),
        job("Riders on final launches", last),
        # Waiting times are 0, 6, ..., 6*k minutes.
        job("Passenger minutes waiting",
            f"3 * {k} * (2*{riders} - seats*(1 + {same}))"),
        # A rider sharing a launch with m people in total sees m - 1 others.
        job("Fellow passengers counted per rider",
            f"{k}*seats*(seats - 1) + {last}*({last} - 1)"),
        job("Squared deviations from target occupancy",
            f"{prior} * (seats - target)**2 + {miss}**2",
            target=seats - rng.randint(2, 6)),
        # Full launches contribute seats times the first k squared waits.
        job("Sum of squared passenger waits",
            f"6*seats*{k}*({same} - 1)*(2*{k} - 1) + 36*{same}**2*{last}"),
        # A different capacity introduces an independent rounded line.
        job("Launches saved with extra seats",
            f"{k} - (first + step*x - 1)//(seats + extra)",
            extra=rng.randint(3, 9)),
        # Emphasizing long waits with a fourth power exceeds cubic degree.
        job("Fourth powers of final launch waits",
            f"(6*{k})**2 * (6*{same})**2"),
    )

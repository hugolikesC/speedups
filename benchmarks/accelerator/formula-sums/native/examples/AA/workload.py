"""Budget nightly cleanup in cents for a public festival.

On day x, starting at zero, the plaza has x more rows and x more columns
of floor panels than on opening day. The crew can wash up to the planned
midpoint area by hand each night. For a larger floor the venue hires a
scrubber for the night and pays a lower cleaning rate on every panel.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    rows = rng.randint(8, 24)
    cols = rng.randint(10, 30)
    # Average the opening and closing dimensions, then round the resulting
    # area down to whole panels. Odd runs have one day exactly at capacity.
    growth = max(0, n - 1)
    capacity = (2 * rows + growth) * (2 * cols + growth) // 4
    params = dict(n=n, rows=rows, cols=cols, capacity=capacity,
                  hand=rng.randint(12, 22), scrub=rng.randint(3, 8),
                  hire=100 * rng.randint(25, 75))
    source = (
        "sum(hand * (rows+x) * (cols+x) if (rows+x) * (cols+x) <= capacity "
        "else hire + scrub * (rows+x) * (cols+x) for x in range(n))"
    )
    return source, params


def direct(params):
    rows = params["rows"]
    cols = params["cols"]
    budget = 0
    for _ in range(params["n"]):
        panels = rows * cols
        if panels > params["capacity"]:
            budget += params["hire"] + params["scrub"] * panels
        else:
            budget += params["hand"] * panels
        rows += 1
        cols += 1
    return budget

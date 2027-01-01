"""A planner tries to round quantities to whole packs on a two-axis grid.

Grid prices and filters both forbid floor division. Each example has one
such operation, even where it would divide exactly or the grid is empty.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 26)
    h = rng.randint(7, 19)
    pack = rng.randint(2, 7)
    limit = rng.randint(5, 14)

    def grid(price, rule="", rows=n, cols=h):
        suffix = " if " + rule if rule else ""
        source = f"sum({price} for x in range(n) for y in range(h){suffix})"
        params = {"n": rows, "h": cols}
        if "pack" in source:
            params["pack"] = pack
        return source, params

    # Adding a second loop rules out even a floor that uses only x.
    for price in (
        "((3 * x + 1) // pack)",
        f"((y + 1) // {pack}) + x",
        "((x + y) // pack)",
        "y - ((2 - 3 * x) // 4)",
        "(x + 1) * ((y + 2) // 3)",
        "(y - ((x + 1) // pack)) ** 2",
        "x + (y // 1)",
        "((pack * x + pack * y) // pack)",
        "x + y + ((pack + 1) // pack)",
        "x + 0 * ((x - y) // 2)",
    ):
        yield grid(price)

    yield grid("((2 * x + 3) // pack) + y", f"x + y < {limit}")
    for rule in (
        "(x // 3) < y",
        "x <= ((y + 1) // pack)",
        "((x + y) // pack) == 2",
        f"((x - y) // {pack}) >= 0",
        "y > (x // 1)",
        f"x + y <= {limit} and y >= ((x + 2) // 3)",
        f"(y // pack) <= x and x < {limit} and y > 1",
    ):
        yield grid("x + 2 * y", rule)

    yield grid("((x + y + 1) // 2)", rows=0)
    yield grid("x * y", "x < (y // pack)", cols=0)

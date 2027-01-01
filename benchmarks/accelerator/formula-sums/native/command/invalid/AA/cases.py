"""A zero or negative period is invalid as a floor divisor, even on an empty range."""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 70)
    lag = rng.randint(1, 7)
    for period in (0, -1, -rng.randint(10, 99)):
        yield (
            "sum(((3*x - lag)//period) for x in range(n))",
            dict(n=n, lag=lag, period=period),
        )
        yield (
            "sum(x + ((x + 1)//period)**2 for x in range(n))",
            dict(n=0, period=period),
        )
        yield (
            "sum(((2*x + 1)//period) * (x - ((2*x + 1)//period)) for x in range(n))",
            dict(n=n, period=period),
        )
        yield (
            "sum(x for x in range(n) if ((x + lag)//period) <= ((2*x + 3)//5))",
            dict(n=n, lag=lag, period=period),
        )
        yield (
            "sum(((x + 1)//4) if ((x + 1)//4) > ((3*x - lag)//period) else 0 for x in range(n))",
            dict(n=n, lag=lag, period=period),
        )
        yield (
            f"sum(1 + ((lag - x)//{period}) for x in range(n))",
            dict(n=n, lag=lag),
        )
        yield (
            f"sum(1 for x in range(n) if ((x + 2)//7) == ((x + 3)//{period}))",
            dict(n=n),
        )

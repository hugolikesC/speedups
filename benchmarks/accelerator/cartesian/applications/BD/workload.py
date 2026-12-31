"""Synthetic makeup-water demand for trays on a shared irrigation schedule."""

from random import Random


def _tray(rng):
    # Larger trays use more outlets with a smaller nominal flow per outlet.
    installed, nominal = rng.choice(((8, 560), (12, 420), (16, 300), (24, 220)))
    outlets = installed - rng.randrange(1 + installed // 4)
    flow = nominal + rng.randint(-10, 10)
    slope = flow // rng.randint(20, 35)
    lag = installed // 8 + rng.randrange(3)
    return outlets, flow, slope, lag


def _pulse(rng, restart):
    # Valve seconds, pump startup seconds, regulator step, recovered parts per thousand.
    if restart:
        return (rng.randint(85, 120), rng.randint(5, 9),
                rng.randint(0, 2), rng.randint(450, 700))
    if rng.randrange(12) == 0:
        # Rinse water bypasses the return tank.
        return rng.randint(25, 40), rng.randint(2, 5), 2, 0
    return (rng.randint(40, 75), rng.randint(1, 3),
            rng.randint(-2, 1), rng.randint(300, 600))


def generate(seed, n):
    """Return tray and pulse tables with an expression for net nanolitres."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 rows per source")
    rng = Random(seed)
    trays = tuple(_tray(rng) for _ in range(n))
    run_length = rng.randint(4, 8)
    pulses = tuple(_pulse(rng, i % run_length == 0) for i in range(n))

    outlets, nominal, slope, lag = (("col", 0, k) for k in range(4))
    duration, startup, step, recovery = (("col", 1, k) for k in range(4))
    flow = ("+", nominal, ("*", slope, step))
    seconds = ("-", ("-", duration, startup), lag)
    gross_ul = ("*", ("*", outlets, flow), seconds)
    net_nl = ("*", gross_ul, ("-", 1000, recovery))
    return (trays, pulses), net_nl

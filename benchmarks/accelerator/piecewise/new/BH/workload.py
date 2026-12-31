"""Net job credits for a sequence of software compatibility test runs."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial = rng.randint(3, 9)
    covered = rng.randint(11, 19)
    allowance = covered * (covered - 1)
    install_rate = rng.randint(2, 5)
    ordinary = rng.randint(5, 12)
    reserved = ordinary - rng.randint(1, 3)
    grant = rng.randint(100, 400)
    start = n * rng.randint(20, 40) // 100
    stop = max(start + 1, (n * rng.randint(60, 85) + 99) // 100)

    versions = ("+", initial, "x")
    installs = ("*", install_rate, versions)
    migrations = ("*", versions, ("-", versions, 1))
    excess = (
        "if", ">", 1, 2 * initial - 1, initial * (initial - 1) - allowance,
        ("-", migrations, allowance), 0,
    )
    rate = (
        "if", "<", 0, 1, -start, ordinary,
        ("if", "<", 0, 1, -stop, reserved, ordinary),
    )
    welcome = ("if", "==", 0, 1, 0, -grant, 0)
    return n, ("+", ("+", installs, ("*", excess, rate)), welcome)


def direct(n, expr):
    if not n:
        return 0
    _, charges, welcome = expr
    _, installs, metered = charges
    _, install_rate, (_, initial, _) = installs
    _, excess, rate = metered
    allowance = excess[5][2]
    start, stop = -rate[4], -rate[6][4]
    ordinary, reserved = rate[5], rate[6][5]

    total = welcome[5]
    for x in range(n):
        versions = initial + x
        total += versions * install_rate
        extra = versions * (versions - 1) - allowance
        if extra > 0:
            total += extra * (reserved if start <= x < stop else ordinary)
    return total

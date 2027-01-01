"""Total parking charges in cents for a grid of metered stay durations.

A short-stay lot bills only completed blocks. Each adjacent pair of
completed blocks incurs an extension fee. The fee rises by a fixed amount
for each successive pair to discourage long stays. A partial final block
adds neither a block charge nor an extension.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The meter records milliseconds. Begin at least one full block into
    # the stay and within five seconds of another billing threshold.
    d = 60000 * rng.choice((5, 10, 15))
    b = rng.randint(2, 6) * d - rng.randint(1, 5000)
    a = rng.randint(40, 120)
    price = rng.randint(25, 70)
    first = rng.randint(8, 24)
    step = rng.randint(1, 3)

    # For y complete blocks there are y-1 adjacent pairs. Their fees
    # start at first and rise by 2*step cents, totaling
    # (y-1) * (first + step*(y-2)).
    c = (2*step - first, 0, price + first - 3*step, 0, 0, step, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    step = c[5]
    first = 2*step - c[0]
    price = c[2] - first + 3*step
    total = 0
    for x in range(n):
        blocks = (b + x*a) // d
        pairs = blocks - 1
        charge = blocks * price
        if pairs:
            last = first + (pairs - 1) * 2*step
            charge += pairs * (first + last) // 2
        total += charge
    return total

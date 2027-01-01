"""Count printed color samples for a design newsletter's insert series.

The first issue introduces a palette of inks. Each later issue adds one.
An insert shows lettering in every ink on every other background ink.
Reversing the colors gives a different sample, so k inks need k*(k-1)
samples.

Members receive every issue. Trial groups all start together and drop
out in equal batches. The last group receives the final issue, the
previous group stops one interval earlier, and so on. At zero-based
issue x, each full interval left after this issue adds one more active
group to the final group. Total samples equal samples per insert times
copies mailed, summed over the series.
"""

from random import Random


_SOURCE = (
    "sum(((inks + x) * (inks + x - 1)) * "
    "(members + batch * (1 + ((n - 1 - x) // interval))) "
    "for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    return _SOURCE, {
        "n": n,
        "inks": rng.randint(3, 12),
        "members": rng.randint(150, 850),
        "batch": rng.randint(9, 65),
        "interval": rng.randint(2, 9),
    }


def direct(params):
    n = params["n"]
    inks, members = params["inks"], params["members"]
    batch, interval = params["batch"], params["interval"]
    last = n - 1
    total = 0
    for x in range(n):
        colors = inks + x
        copies = members + batch * (1 + (last - x) // interval)
        total += colors * (colors - 1) * copies
    return total

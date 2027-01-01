"""Price workshop kit rentals by counting loose kits over a repeating cycle.

The participant counts form an arithmetic progression. With fixed gain and
crate size, the loose counts visit each remainder congruent to the starting
count modulo their greatest common divisor once per cycle. Those remainders
in sorted order form another arithmetic progression. Only the final partial
cycle needs individual counts, at most seven for these crate sizes.
"""

from math import gcd


def total(params):
    n = params["n"]
    if not n:
        return 0
    first = params["first"]
    size = params["size"]
    if n == 1:
        crates, loose = divmod(first, size)
    else:
        gain = params["gain"]
        kits = n * (2 * first + (n - 1) * gain) // 2
        step = gcd(gain, size)
        period = size // step
        cycles, tail = divmod(n, period)

        # The smallest remainder is first % step. The largest exceeds
        # that by size - step. Each full cycle restores the initial phase.
        loose = cycles * period * (2 * (first % step) + size - step) // 2
        for i in range(tail):
            loose += (first + i * gain) % size
        crates = (kits - loose) // size
    return crates * params["crate"] + loose * params["single"]

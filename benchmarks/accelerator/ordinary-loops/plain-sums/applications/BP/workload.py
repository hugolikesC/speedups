"""Score a set of trial seeks on an archival tape.

Each trial begins with the tape rewound, so the target block number is
the distance travelled in blocks. The archive assigns a cubic penalty
to long seeks and a small handling fee for every block passed. The
result is the sum of planning points across all trials.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    step = rng.randint(1, 3)
    weight = rng.randint(3, 5)
    fee = rng.randint(1, 2)
    if distant:
        start += 10**10
    stop = start + n * step
    return start, stop, step, weight, fee


def total(start, stop, step, weight, fee):
    return sum(
        weight * distance ** 3 + fee * distance
        for distance in range(start, stop, step)
    )


def check(start, stop, step, weight, fee):
    # Write twice each distance as twice_mean plus a centred deviation.
    # Symmetric deviations cancel in odd powers. Their squares sum to
    # step**2 * n * (n**2 - 1) / 3. Expanding the cube gives the sum below.
    n = (stop - start) // step
    twice_mean = start + (stop - step)
    distance_sum = n * twice_mean // 2
    cube_sum = n * twice_mean * (twice_mean ** 2 + step ** 2 * (n ** 2 - 1)) // 8
    return weight * cube_sum + fee * distance_sum

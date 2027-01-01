"""Calculate inspection fees in cents for two looms weaving matching panels.

The looms start half a row apart to stagger the load on the drive. Each
initial offset measures milliseconds already spent on the first row.
A camera samples once a second, starting at second zero. Matching row
counts allow a joint review. Unequal counts require separate reviews.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    row_ms = rng.choice((80, 96, 104, 120, 132, 150, 160, 180))
    left_ms = rng.randrange(row_ms)
    right_ms = (left_ms + row_ms // 2) % row_ms
    joint_cents = rng.randint(1, 4)
    separate_cents = 2 * joint_cents + rng.randint(0, 2)
    return n, row_ms, left_ms, right_ms, joint_cents, separate_cents


def total(samples, row_ms, left_ms, right_ms, joint_cents, separate_cents):
    cost = 0
    for second in range(samples):
        if (
            (1000 * second + left_ms) // row_ms
            == (1000 * second + right_ms) // row_ms
        ):
            cost += joint_cents
        else:
            cost += separate_cents
    return cost


def check(samples, row_ms, left_ms, right_ms, joint_cents, separate_cents):
    # Follow the trailing loom within its row. A joint review is possible
    # only if the leading loom has yet to cross the next row boundary.
    gap = abs(left_ms - right_ms)
    progress = min(left_ms, right_ms) % row_ms
    matched = 0
    for _ in range(samples):
        if progress + gap < row_ms:
            matched += 1
        progress = (progress + 1000) % row_ms
    return matched * joint_cents + (samples - matched) * separate_cents

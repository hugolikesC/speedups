"""Sum the position errors of a carriage moving along a single rail.

The two lists pair target and measured positions by index and must have
equal length. Coordinates are signed integer micrometres from the rail's
midpoint. Each miss contributes its magnitude in micrometres, so overshoots
and undershoots both add to the total. An empty run has zero error.
"""

from random import Random


def generate(seed, n):
    """Simulate a shared sensor offset and independent noise at each stop."""
    rng = Random(seed)
    offset = rng.randint(-8, 8)
    targets = [rng.randint(-250_000, 250_000) for _ in range(n)]
    measured = [target + offset + rng.randint(-25, 25) for target in targets]
    return targets, measured


def total(targets, measured):
    pairs = zip(targets, measured, strict=True)
    return sum(abs(actual - target) for target, actual in pairs)


def check(targets, measured):
    """Use the identity |a - b| = a + b - 2 min(a, b) for each pair."""
    if len(targets) != len(measured):
        raise ValueError("Each target needs one measurement")
    lower_sum = sum(map(min, targets, measured))
    return sum(targets) + sum(measured) - 2 * lower_sum

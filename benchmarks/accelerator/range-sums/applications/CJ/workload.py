"""Total pairwise distance spread in a bicycle gearing table."""

from random import Random


def generate(seed, n):
    """Compare n front rings at n cadences on a fixed 15-tooth rear cog."""
    bits = Random(seed).getrandbits
    wheel_mm = 2000 + bits(7)
    tooth_step = 1 + bits(1)
    first_rpm = 60 + 5 * bits(2)
    rpm_step = 2 + bits(2)

    # Over 15 minutes the number of crank turns equals 15 times the cadence.
    # Dividing by the rear tooth count leaves the cadence as an exact factor.
    cadence = ("+", first_rpm, ("*", rpm_step, ("var", 0)))
    tooth_gap = ("*", tooth_step, ("-", ("var", 1), ("var", 2)))
    distance_gap = ("*", ("*", wheel_mm, cadence), tooth_gap)
    return ((n,), (n, 0), (0, 0, 1)), distance_gap


def direct(bounds, expr):
    """Visit every pair of distinct rings once per cadence."""
    _, rollout, gap = expr
    _, wheel_mm, cadence = rollout
    _, first_rpm, increment = cadence
    rpm_step = increment[1]
    mm_per_step = wheel_mm * gap[1]
    rings = range(bounds[1][0])
    total = 0
    for sample in range(bounds[0][0]):
        scale = mm_per_step * (first_rpm + sample * rpm_step)
        for larger in rings:
            for smaller in range(larger):
                total += scale * (larger - smaller)
    return total

"""Sum the distances to approaching trays on a timed conveyor.

A camera takes its first reading at time zero and another every second.
Each reading is the distance in centimetres along the belt from the camera
to the next tray. A tray directly under the camera counts as zero. The sum
is the numerator of the mean distance across all readings.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spacing_cm = rng.randint(32, 96)
    first_cm = rng.randint(0, 24)
    speed_cm_per_s = rng.randint(3, 24)
    return n, first_cm, speed_cm_per_s, spacing_cm


def total(n, first_cm, speed_cm_per_s, spacing_cm):
    return sum((first_cm - speed_cm_per_s * i) % spacing_cm for i in range(n))


def check(n, first_cm, speed_cm_per_s, spacing_cm):
    """Track successive trays by the belt travel needed to reach the camera."""
    next_tray = first_cm
    travel = 0
    distance_sum = 0
    for _ in range(n):
        while next_tray < travel:
            next_tray += spacing_cm
        distance_sum += next_tray - travel
        travel += speed_cm_per_s
    return distance_sum

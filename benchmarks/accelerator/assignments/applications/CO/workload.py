"""Compare driven and freely rolling wheel counters on a model train."""

from random import Random


NAMES = ("drive_count", "idler_count", "drive_step", "alternate", "idler_step",
         "position_um", "error_um")

SOURCE = """drive_count += drive_step
idler_count += idler_step
drive_step, alternate = alternate, drive_step
position_um = 250 * idler_count
error_um = 200 * drive_count - position_um"""


def generate(seed):
    """Start partway through a constant-speed calibration pass."""
    rng = Random(seed)
    direction = rng.choice((-1, 1))
    idler = rng.randint(12, 47)
    # The idler measures 250 micrometres per count and the drive axle
    # measures 200. Allow a small disagreement over two samples.
    pair = (5 * idler + 1) // 2 + rng.randint(-2, 2)
    drive_step = direction * (pair // 2)
    alternate = direction * (pair - pair // 2)
    idler_step = direction * idler

    samples = rng.randint(0, 75)
    drive_count = (samples // 2) * (drive_step + alternate)
    if samples % 2:
        drive_count += drive_step
        drive_step, alternate = alternate, drive_step
    idler_count = samples * idler_step
    position_um = 250 * idler_count
    error_um = 200 * drive_count - position_um
    return drive_count, idler_count, drive_step, alternate, idler_step, position_um, error_um


def direct(state, ticks):
    """Record both encoders every 100 milliseconds and refresh the displays."""
    drive_count, idler_count, drive_step, alternate, idler_step, position_um, error_um = state
    for _ in range(ticks):
        drive_count += drive_step
        idler_count += idler_step
        drive_step, alternate = alternate, drive_step
        position_um = 250 * idler_count
        error_um = 200 * drive_count - position_um
    return drive_count, idler_count, drive_step, alternate, idler_step, position_um, error_um

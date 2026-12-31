"""Advance the two alternating drive samples and constant idler exactly."""


def advance(state, ticks):
    """Return the seven wheel-counter fields after ticks samples."""
    if ticks == 0:
        return tuple(state)

    drive, idler, step, alternate, idler_step, _, _ = state
    drive += (ticks // 2) * (step + alternate)
    if ticks & 1:
        drive += step
        step, alternate = alternate, step
    idler += ticks * idler_step
    position = 250 * idler
    error = 200 * drive - position
    return drive, idler, step, alternate, idler_step, position, error

"""Preview a rolling cart on a rectangular guideway with corner stops."""

from itertools import cycle, islice
from random import Random


def _phase(dx, dy, duration, acceleration):
    # Position and travel are in half millimetres. Speed is in millimetres
    # per tenth of a second, with acceleration per squared tenth.
    gain = 2 * duration
    kick = duration * acceleration
    shift = duration * kick
    return (
        (1, 0, dx * gain, 0, dx * shift),
        (0, 1, dy * gain, 0, dy * shift),
        (0, 0, 1, 0, kick),
        (0, 0, gain, 1, shift),
    )


def generate(seed, ticks):
    bits = Random(seed).getrandbits
    run = 16 + bits(3)
    cross = 9 + bits(3)
    drive = 3 + bits(2)
    lateral = 3 + bits(2)
    turn = 1 if bits(1) else -1
    # The preview begins halfway along the first straight, at peak speed.
    state = (bits(15) - 16384, bits(15) - 16384, run * drive, bits(19))
    schedule = (
        _phase(1, 0, run, -drive),
        _phase(0, turn, cross, lateral),
        _phase(0, turn, cross, -lateral),
        _phase(-1, 0, run, drive),
        _phase(-1, 0, run, -drive),
        _phase(0, -turn, cross, lateral),
        _phase(0, -turn, cross, -lateral),
        _phase(1, 0, run, drive),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    x, y, speed, distance = state
    phases = tuple(
        (trip[2], trip[4], velocity[4], east[2] // trip[2], north[2] // trip[2])
        for east, north, velocity, trip in schedule
    )
    for gain, shift, kick, dx, dy in islice(cycle(phases), ticks):
        travel = gain * speed + shift
        x += dx * travel
        y += dy * travel
        speed += kick
        distance += travel
    return x, y, speed, distance

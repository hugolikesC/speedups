"""Exposure repeatability of three-step inspection lamps and their controllers."""

from random import Random


def _lamp(rng, nominal):
    # One meter offset and one efficiency variation affect all three readings.
    dark = rng.randint(20, 65)
    gain = rng.choice((975, 990, 1000, 1010, 1025)) + rng.randint(-4, 4)
    readings = tuple(
        dark + (power * gain + 500) // 1000 + rng.randint(-4, 4)
        for power in nominal
    )
    return (dark, *readings)


def _pulse(rng, nominal):
    # Standard exposures occur twice as often as either short or long ones.
    command = rng.choice(((12, 16, 8), (20, 24, 16), (20, 24, 16), (8, 32, 40)))
    target = sum(power * duration for power, duration in zip(nominal, command))

    # A late switch lengthens one stage and shortens the next.
    first, second, end = (rng.choice((-1, 0, 0, 0, 0, 1)) for _ in range(3))
    low, mid, high = command
    return low + first, mid + second - first, high + end - second, target


def _formula():
    dark = ("col", 0, 0)
    stages = tuple(
        ("*", ("-", ("col", 0, step + 1), dark), ("col", 1, step))
        for step in range(3)
    )
    delivered = ("+", ("+", stages[0], stages[1]), stages[2])
    error = ("-", delivered, ("col", 1, 3))
    return "*", error, error


def generate(seed, n):
    """Return calibration and timing records plus the squared error expression."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer record count from 1 through 8192")
    rng = Random(seed)
    nominal = (1800, 4200, 7800)
    lamps = tuple(_lamp(rng, nominal) for _ in range(n))
    pulses = tuple(_pulse(rng, nominal) for _ in range(n))
    return (lamps, pulses), _formula()

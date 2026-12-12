"""Deterministic filters for three collections of measurement records."""

from random import Random


def _at_speed(row):
    return 1450 <= row[0] <= 1550


def _warm(row):
    return row[1] >= 65


def _agree(row):
    return abs(row[2] - row[3]) <= 2


def _pump(draw):
    rows = []
    for _ in range(20_000):
        rpm = 1000 + int(draw() * 1001)
        degrees = 25 + int(draw() * 76)
        pressure = 180 + int(draw() * 121)
        second = pressure + int(draw() * 9) - 4
        rows.append([rpm, degrees, pressure, second])
    return rows


def _low_scatter(row):
    # Population standard deviation at most 6 mg, using integer arithmetic.
    _, readings = row
    n = len(readings)
    return n * sum(x * x for x in readings) - sum(readings) ** 2 <= (6 * n) ** 2


def _on_target(row):
    target, readings = row
    return abs(sum(readings) - target * len(readings)) <= 8 * len(readings)


def _settled(row):
    _, readings = row
    return abs(sum(readings[-4:]) - sum(readings[:4])) <= 4 * 12


def _weighing(draw):
    rows = []
    for _ in range(5000):
        target = 1000 * (10 + int(draw() * 90))
        bias = int(draw() * 31) - 15
        drift = int(draw() * 29) - 14
        noise = 3 + int(draw() * 10) + abs(drift) // 5
        readings = [target + bias + (i * drift) // 11 + int(draw() * (2 * noise + 1)) - noise
                    for i in range(-11, 12)]
        rows.append([target, readings])
    return rows


def _in_band(axis):
    def within_limit(row):
        trace = row[axis]
        return max(trace) - min(trace) <= 20

    return within_limit


def _stage(draw):
    # Three consecutive passes of a positioning stage. The driving axis
    # changes, with some vibration transmitted to the other two axes.
    wave = (0, 1, 0, -1)
    rows = []
    for drive in range(3):
        for _ in range(2400):
            motion = 8 + int(draw() * 7) if draw() < 0.82 else int(draw() * 4)
            row = []
            for axis in range(3):
                amplitude = motion if axis == drive else motion // 4
                phase = int(draw() * 4)
                jitter = 3 + int(draw() * 6)
                trace = [amplitude * wave[(i + phase) % 4] + int(draw() * (2 * jitter + 1)) - jitter
                         for i in range(12)]
                row.append(trace)
            rows.append(row)
    return rows


def cases(seed):
    """Return fresh batches of (name, three Boolean predicates, ordered rows)."""
    draw = Random(seed).random
    return [
        ("n-pump", (_at_speed, _warm, _agree), _pump(draw)),
        ("n-weighing", (_low_scatter, _on_target, _settled), _weighing(draw)),
        ("n-stage", tuple(_in_band(axis) for axis in range(3)), _stage(draw)),
    ]

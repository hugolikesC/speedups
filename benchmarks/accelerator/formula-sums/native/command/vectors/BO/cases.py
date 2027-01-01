"""Two lifts pass each other on signed height scales sampled at integer ticks.

The readings round down to floor numbers. At a chosen tick they either
agree once or differ by one and reverse order on the next tick. Each
monitoring charge uses only the first lift and elapsed time.
"""

from random import Random


def _readings(rng, n, direction, jump, slow):
    unit = rng.randint(2, 8)
    pitch = rng.randint(2, 8)
    last = min(n - 2, 3 * 10**12)
    tick = rng.choice((1, last, rng.randint(1, last)))
    if slow:
        # At the meeting tick both readings land on exact boundaries.
        # One lift drops a floor on either side, so there is no tie plateau.
        gain, drift = direction, -direction
        start = -direction * (tick % unit)
        phase = 0
    else:
        # Both rounded readings change by at least one floor per tick.
        gain = direction * rng.randint(unit + 1, 2 * unit - 1)
        drift = -direction * rng.randint(pitch + 1, 2 * pitch - 1)
        start = rng.randint(-11, 11)
        phase = rng.randrange(pitch)
    level = (gain * tick + start) // unit
    bias = (level + direction * jump) * pitch + phase - drift * tick
    return pitch, {
        "n": n, "gain": gain, "start": start, "unit": unit,
        "drift": drift, "bias": bias, "fee": rng.randint(1, 80),
    }


def cases(seed):
    rng = Random(seed)
    left = "((gain*x + start)//unit)"
    for direction, jump, charge in (
        (1, 0, f"fee + {left}**2"),
        (-1, 0, f"fee + (x - {left})**2"),
        (1, 1, f"fee + x*{left}*{left}"),
        (-1, 1, f"fee + (x + 1)*(x + {left})**2"),
    ):
        ops = ("<", "<=", ">=", ">")
        if not jump:
            ops += ("==", "!=")
        for op in ops:
            for large in (False, True):
                slow = op == "=="
                if large:
                    n = 10**15 if slow else rng.randint(10**12, 3 * 10**12)
                else:
                    n = rng.randint(5, 80)
                pitch, params = _readings(rng, n, direction, jump, slow)
                guard = f"{left} {op} ((drift*x + bias)//{pitch})"
                if large == (direction > 0):
                    source = f"sum({charge} if {guard} else -fee for x in range(n))"
                else:
                    source = f"sum({charge} for x in range(n) if {guard})"
                yield source, params

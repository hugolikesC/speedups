"""Three ordered streams with changing rejection rates. Python 3.10+."""

from random import Random
from typing import NamedTuple


def _in_plot(fix):
    x, y = fix["position_mm"]
    return 0 <= x < 50_000 and 0 <= y < 25_000


def _stationary(fix):
    vx, vy = fix["velocity_mm_s"]
    return vx*vx + vy*vy <= 80*80


def _accurate(fix):
    return fix["solution"] == "fixed" and fix["h95_mm"] <= 40


def _fixes(rng):
    # One fix per second during setup, a walk with stops and a wait under trees.
    uncertain = set()
    for start, count in ((0, 4), (48, 6), (96, 39)):
        uncertain.update(rng.sample(range(start, start + 48), count))
    x, y = -4400, 12_000
    rows = []
    for second in range(144):
        moving = 36 <= second < 43 or (48 <= second < 96 and second % 12 < 10)
        vx = rng.randint(900, 1080) if moving else rng.randint(-25, 25)
        vy = rng.randint(-25, 25)
        x, y = x + vx, y + vy
        if second in uncertain:
            solution = rng.choice(("float", "fixed"))
            error = rng.randint(120, 250) if solution == "float" else rng.randint(45, 100)
        else:
            solution, error = "fixed", rng.randint(11, 36)
        rows.append({"elapsed_ms": 1000 * (second + 1), "position_mm": [x, y],
                     "velocity_mm_s": [vx, vy], "solution": solution, "h95_mm": error})
    return rows


def _mass(order):
    return sum(line[0] * line[1] for line in order["lines"]) <= 25_000


def _volume(order):
    return sum(q * length * width * height
               for q, _, length, width, height, _ in order["lines"]) <= 80_000


def _available(order):
    return all(line[0] <= line[5] for line in order["lines"])


def _orders(rng):
    # Three fulfilment streams, with dense goods, bulky goods and low stocks.
    # Line fields are quantity, unit grams, three sides in cm and units on hand.
    rows = []
    for low, high, small, large, stock_limit in (
        (1020, 1620, 8, 15, 256),
        (80, 750, 13, 20, 256),
        (125, 1450, 9, 18, 16),
    ):
        for _ in range(1536):
            lines = [(rng.randint(1, 3), rng.randint(low, high),
                      rng.randint(small, large), rng.randint(small, large),
                      rng.randint(small, large), rng.randrange(stock_limit))
                     for _ in range(rng.randint(9, 15))]
            rows.append({"order": len(rows), "lines": lines})
    return rows


class _Frame(NamedTuple):
    sequence: int
    status: int
    jitter_us: int
    rpm_start: int
    rpm_end: int
    samples: tuple[int, ...]


def _synchronized(frame):
    return frame.status & 3 == 0 and frame.jitter_us <= 40


def _steady(frame):
    return 1760 <= frame.rpm_start <= 1840 and abs(frame.rpm_end - frame.rpm_start) <= 12


def _vibration(frame):
    """Band check on the root mean square after subtracting the window mean."""
    n = len(frame.samples)
    total = sum(frame.samples)
    energy = n * sum(x*x for x in frame.samples) - total*total
    return (70*n)**2 <= energy <= (420*n)**2


def _frames(rng):
    # One revolution at 16 angular samples. The harmonic is scaled by 100.
    tone = (0, 38, 71, 92, 100, 92, 71, 38, 0, -38, -71, -92, -100, -92, -71, -38)
    rows = []
    # Timing faults dominate during interference. Speed changes dominate
    # during ramps. Percentages control the synthetic operating periods.
    for interference, ramping in ((70, 4), (4, 72), (63, 6), (5, 68)):
        for _ in range(2048):
            sync_loss = rng.randrange(100) < interference
            speed_change = rng.randrange(100) < ramping
            status = rng.randrange(4) * 4
            jitter = rng.randrange(41)
            if sync_loss:
                if rng.randrange(2):
                    status |= rng.choice((1, 2))
                else:
                    jitter += 41
            rpm = rng.randint(1775, 1825)
            drift = rng.randint(-12, 12)
            if speed_change:
                sign = rng.choice((-1, 1))
                if rng.randrange(2):
                    rpm += sign * rng.randint(110, 350)
                else:
                    drift += sign * rng.randint(40, 90)
            phase = rng.randrange(16)
            bias = 2048 + rng.randint(-120, 120)
            band = rng.randrange(8)
            if band == 0:
                amplitude = rng.randint(20, 52)
            elif band == 1:
                amplitude = rng.randint(740, 1060)
            else:
                amplitude = rng.randint(190, 490)
            samples = tuple(bias + tone[(phase + j) % 16] * amplitude // 100
                            + rng.randint(-15, 15) for j in range(16))
            rows.append(_Frame(len(rows), status, jitter, rpm, rpm + drift, samples))
    return rows


def cases(seed):
    """Build a fresh list of (name, predicate tuple, row list) triples."""
    rng = Random(seed)
    return [
        ("o-rover", (_in_plot, _stationary, _accurate), _fixes(rng)),
        ("o-parcels", (_mass, _volume, _available), _orders(rng)),
        ("o-spindle", (_synchronized, _steady, _vibration), _frames(rng)),
    ]

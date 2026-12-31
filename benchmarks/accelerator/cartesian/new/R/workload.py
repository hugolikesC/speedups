"""Registration error of moving stage scenery under projected effects."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 motion segments")
    rng = Random(seed)

    # A moving panel follows a constant velocity during each segment.
    # Store mm per second, prediction lead in ms and duration in frames.
    motion = []
    for _ in range(n):
        speed = 25 * rng.randint(4, 40)
        vx, vy = rng.choice(((0, 0), (speed, 0), (-speed, 0), (0, speed),
                             (0, -speed), (speed, speed // 2), (-speed, speed // 2)))
        lead = rng.choice((32, 40, 48))
        frames = rng.randint(6, 48) if vx or vy else rng.randint(24, 120)
        motion.append((vx, vy, lead, frames))

    # Each observation bin has two signed offsets in micrometres, a delay
    # in ms and a frequency. An obscured marker gives a later, noisier fix.
    tracking = []
    for _ in range((n + 1) // 2):
        obscured = rng.randrange(9) == 0
        spread = 40 if obscured else 10
        dx = 100 * rng.randint(-spread, spread)
        dy = 100 * rng.randint(-spread, spread)
        age = rng.randint(8, 16) + (16 if obscured else 0)
        count = rng.randint(1, 3) if obscured else rng.randint(3, 12)
        tracking.append((dx, dy, age, count))

    # The output stage adds a separate displacement and display delay.
    # A small diagonal alignment drift affects both axes together.
    display = []
    for _ in range((n + 7) // 8):
        drift = 125 * rng.randint(-8, 8)
        dx = drift + 50 * rng.randint(-3, 3)
        dy = -drift + 50 * rng.randint(-3, 3)
        delay = rng.choice((17, 25, 33, 50))
        count = rng.randint(1, 4) if delay == 50 else rng.randint(5, 20)
        display.append((dx, dy, delay, count))

    vx, vy, lead, duration = (("col", 0, j) for j in range(4))
    tx, ty, age, fixes = (("col", 1, j) for j in range(4))
    px, py, delay, outputs = (("col", 2, j) for j in range(4))
    timing = ("-", lead, ("+", age, delay))
    x = ("+", ("+", tx, px), ("*", vx, timing))
    y = ("+", ("+", ty, py), ("*", vy, timing))
    squared = ("+", ("*", x, x), ("*", y, y))
    weight = ("*", duration, ("*", fixes, outputs))
    return (tuple(motion), tuple(tracking), tuple(display)), ("*", weight, squared)

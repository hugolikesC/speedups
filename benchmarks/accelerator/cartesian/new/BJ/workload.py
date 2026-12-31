"""Estimate the additional DC energy from keeping a photovoltaic site clean."""

from random import Random


def _hours(rng, n):
    # Twelve daylight hours. Radiation fields count units of 10 W per square metre.
    sky = (8, 27, 46, 62, 75, 82, 81, 74, 62, 45, 26, 9)
    for i in range(n):
        hour = i % len(sky)
        if hour == 0:
            cloud = rng.randrange(11)
            morning = rng.randint(4, 26)
            breeze = rng.randint(1, 8)
        cloud = min(10, max(0, cloud + rng.choice((-2, -1, 0, 0, 1, 2))))
        beam = sky[hour] * (10 - cloud) // 10
        diffuse = 2 + sky[hour] * (8 + 3 * cloud) // 100
        ambient = morning + (beam + diffuse) // 9 + (2 if hour >= 6 else 0)
        cooling = max(0, breeze + rng.randint(-2, 2))
        yield beam, diffuse, ambient, cooling


def _array(rng):
    if rng.randrange(3) == 0:
        module_watts = rng.randrange(300, 366, 5)
        coefficient = rng.randint(36, 44)
    else:
        module_watts = rng.randrange(385, 461, 5)
        coefficient = rng.randint(28, 36)
    watts = rng.randint(8, 24) * module_watts
    flush_mount = rng.randrange(3) == 0
    rise = rng.randint(31, 37) if flush_mount else rng.randint(22, 29)
    loss = rng.randint(0, 12 if flush_mount else 7)
    return watts, coefficient, rise, loss


def _gain():
    beam, diffuse, air, cooling = (("col", 0, k) for k in range(4))
    watts, coefficient, rise, loss = (("col", 1, k) for k in range(4))

    def output(transmission):
        # Both the incident and transmitted fractions use hundredths.
        exposure = ("*", ("+", beam, diffuse), transmission)
        # Cell temperature above 25 degrees C, scaled by 10,000.
        heat = ("+", ("*", 10_000, ("-", air, 25)), ("*", ("-", rise, cooling), exposure))
        factor = ("-", ("*", 10_000, 10_000), ("*", coefficient, heat))
        return ("*", exposure, factor)

    return ("*", watts, ("-", output(100), output(("-", 100, loss))))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected n between 1 and 8192")
    rng = Random(seed)
    weather = tuple(_hours(rng, n))
    arrays = tuple(_array(rng) for _ in range((n + 3) // 4))
    return (weather, arrays), _gain()

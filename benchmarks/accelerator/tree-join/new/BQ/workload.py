"""Generate a district watering calendar for planted beds."""

from random import Random


def _controllers(rng, remaining):
    """Allocate planting records to controllers, keeping small tails together."""
    district = 0
    while remaining:
        district += 1
        for _ in range(rng.randint(3, 7)):
            size = rng.randint(12, 36)
            if remaining - size < 8:
                size = remaining
            yield district, size
            remaining -= size
            if not remaining:
                return


def _dates(rng, n):
    first = rng.randrange(7)
    rain = False
    for day in range(min(28, n)):
        rain = rng.randrange(10) < (5 if rain else 1)
        yield (0 if rain else 1), day, (first + day) % 7, day // 7


def _runs(rng, profiles, n):
    for profile in range(profiles):
        pulses = min(n, rng.choice((1, 1, 1, 2, 2, 3)))
        first = 5 * rng.randrange(48, 67)
        gap = rng.choice((30, 45, 60))
        for pulse in range(pulses):
            duration = rng.randint(1, 2) if pulses == 1 else 1
            yield duration, profile, first + gap * pulse, pulse


def generate(seed, n):
    """Build the zone, planting, weekday, run and date tables."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    dates = tuple(_dates(rng, n))
    weekdays = tuple(dict.fromkeys(row[2] for row in dates))
    profiles = max(1, min(6, n // 3))
    runs = tuple(_runs(rng, profiles, n))

    zones, plantings, schedule = [], [], []
    for controller, (district, size) in enumerate(_controllers(rng, n)):
        frequency = min(len(weekdays), rng.choice((1, 2, 2, 3, 3, 3, 4, 5)))
        regular, weekend = rng.randrange(profiles), rng.randrange(profiles)
        for weekday in sorted(rng.sample(weekdays, frequency)):
            profile = regular if weekday < 5 else weekend
            schedule.append((1, weekday, profile, controller))

        while size:
            zone = len(zones)
            active = 0 if rng.randrange(20) == 0 else 1
            zones.append((active, district, zone, controller))
            crop = rng.randrange(12)
            blocks = min(size, rng.choice((2, 3, 3, 4, 5, 6, 8)))
            for block in range(blocks):
                beds = 2 if rng.randrange(4) == 0 else 1
                plantings.append((beds, crop, block, zone))
            size -= blocks

    tables = (tuple(zones), tuple(plantings), tuple(schedule), runs, dates)
    edges = ((0, 2, 3), (0, 3, 3), (2, 2, 1), (2, 1, 2))
    return tables, edges, 1

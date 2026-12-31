"""Rolling passenger capacity by departure delay at a bus interchange."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    minute = rng.randrange(1440)
    delay = 0
    times = []
    rows = []
    for _ in range(n):
        local = minute % 1440
        if 420 <= local < 540 or 960 <= local < 1080:
            interval, target = rng.randint(1, 3), 160
            places = rng.choice((65, 85, 110))
        elif local < 300 or local >= 1380:
            interval, target = rng.randint(12, 20), -10
            places = rng.choice((40, 65))
        else:
            interval, target = rng.randint(3, 7), 40
            places = rng.choice((40, 65, 85))

        delay = (3 * delay + target) // 4 + rng.randint(-70, 70)
        if rng.randrange(60) == 0:
            delay += rng.randint(120, 420)
        times.append(minute)
        rows.append((delay, places))
        minute += interval

    if not q:
        return tuple(rows), ()

    # Independent delay cutoffs in seconds, including crossed settings.
    lower = range(-180, 181)
    upper = range(60, 901)
    bands = range(len(lower) * len(upper))
    requests = []
    left = 0
    for right, minute in enumerate(times, 1):
        # Spread reports evenly over departures, ending at the last one.
        due = right * q // n - len(requests)
        if not due:
            continue
        while times[left] <= minute - 240:
            left += 1
        for choice in rng.sample(bands, due):
            a, b = divmod(choice, len(upper))
            requests.append((left, right, lower[a], upper[b]))

    return tuple(rows), tuple(requests)

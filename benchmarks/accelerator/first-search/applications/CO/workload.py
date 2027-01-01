"""Check a bank of climate stations for unexpected temperature readings.

Nearby rooms produce many readings with the same leading digits. The log
review looks for some opening readings and for odd hundredths of a degree
that would signal a station using a finer scale than the usual 0.02 C.
"""

from random import Random


def _reading(hundredths):
    return f"{hundredths // 100}.{hundredths % 100:02d} C"


def generate(seed, count, length, terms):
    rng = Random(seed)
    site = rng.randrange(100, 1000)
    # Work in sensor steps of 0.02 C until formatting the exported values.
    low = rng.randint(1000, 1100)
    band = range(low, low + max(256, count, terms))
    starts = rng.sample(band, count)
    files = []
    for station, start in enumerate(starts, 1):
        log = bytearray(b"elapsed_s,station,temperature\n")
        level = start
        for tick in range(length):
            row = f"{15 * tick:05d},{site}{station:03d},{_reading(2 * level)}\n"
            log.extend(row.encode("ascii"))
            if len(log) >= length:
                break
            # A thermostat keeps short fluctuations within 0.12 C.
            level += rng.choice((-1, 0, 0, 1))
            level = min(start + 6, max(start - 6, level))
        files.append(bytes(log[:length]))

    regular = min(count, terms // 2)
    values = [2 * step for step in rng.sample(starts, regular)]
    nearby = rng.sample(band, terms - regular)
    values.extend(2 * step + 1 for step in nearby)
    rng.shuffle(values)
    return tuple(files), tuple(_reading(value).encode("ascii") for value in values)

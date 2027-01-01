"""Estimate the memory cost of provisional meter snapshots in byte-milliseconds.

A meter and its mirror publish at the same rate with different phases. While
the meter leads, an export service holds an extra snapshot of the run so far.
The snapshot includes a header and one fixed-size record per reading.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    rate = rng.randint(150, 210)  # readings per second
    # Phases are in thousandths of a reading. Both counters start at zero.
    lag = rng.randint(425, 575)
    meter_phase = rng.randrange(lag, 1000)
    mirror_phase = meter_phase - lag
    header = rng.choice((32, 48, 64, 96, 128))
    record = rng.choice((8, 12, 16, 24, 32))
    return n, rate, meter_phase, mirror_phase, header, record


def total(n, rate, meter_phase, mirror_phase, header, record):
    cost = 0
    for ms in range(n):
        published = (rate * ms + meter_phase) // 1000
        confirmed = (rate * ms + mirror_phase) // 1000
        if published > confirmed:
            cost += header + record * published
    return cost


def check(n, rate, meter_phase, mirror_phase, header, record):
    # Count the lifetime of each provisional snapshot. The mirror always
    # catches up before the next publication, so these intervals are disjoint.
    held_ms = 0
    record_ms = 0
    reading = 1
    while 1000 * reading <= (n - 1) * rate + meter_phase:
        threshold = 1000 * reading
        first = (threshold - meter_phase + rate - 1) // rate
        release = (threshold - mirror_phase + rate - 1) // rate
        duration = min(release, n) - first
        held_ms += duration
        record_ms += reading * duration
        reading += 1
    return header * held_ms + record * record_ms

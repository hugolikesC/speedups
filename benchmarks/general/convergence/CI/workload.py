"""Reconstruct the peak marker on a portable power meter."""

from random import Random


def _history(draw):
    # A recording can start partway through a load cycle.
    rating = (15, 30, 45, 65, 100)[draw(5)]
    initial = draw(2 * rating + 1)
    count = 1024 + draw(1024)
    load = draw(rating + 1)
    samples = bytearray()
    while len(samples) < count:
        samples.extend(bytes((load,)) * (50 + draw(211)))
        if len(samples) >= count:
            break
        target = draw(rating + 1)
        span = 3 + draw(20)
        for tick in range(1, span + 1):
            level = (load * (span - tick) + target * tick + span // 2) // span
            samples.append(min(rating, max(0, level + draw(7) - 3)))
        load = target
    return initial, bytes(samples[:count])


def cases(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    # Samples are in watts. The marker is in half-watts.
    table = tuple(bytes(max(2 * watts, state - 1) for state in range(201))
                  for watts in range(101))
    histories = tuple(_history(draw) for _ in range(48))
    return {"Portable power meter peak display": (table, histories)}


def special(label, table, histories):
    """Find the largest contribution after allowing for decay at each tick."""
    ceiling = len(table[0]) - 1
    answers = []
    for initial, samples in histories:
        n = len(samples)
        if not n:
            answers.append(initial)
            continue
        last = n - 1
        best = max(initial - n, 2 * samples[last])
        # Even a full-scale reading at index i has decayed to ceiling-(last-i).
        start = max(0, n + best - ceiling)
        while start < last:
            watts = max(samples[start:last])
            peak = 2 * watts
            if peak - 1 <= best:
                break
            i = samples.rfind(watts, start, last)
            best = max(best, peak - (last - i))
            # All earlier samples in this window are dominated by this one.
            # Later candidates have at most watts-1, tightening the age bound.
            start = max(i + 1, n + best - (peak - 2))
        answers.append(best)
    return tuple(answers)

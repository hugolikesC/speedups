"""Find the first uploaded boarding for a scheduled stop and net fare."""

from random import Random


_RADIX = 10_000
_FORMATS = ((1, 1), (1, 0), (5, 0), (5, 1))


def project(row):
    _, _, stop, unit, gross, amount, discount = row
    paid = amount - discount if gross else amount
    return stop * _RADIX + paid * unit


def special(rows, requests):
    """Resolve the audit list in one pass, retaining only requested keys."""
    first = dict.fromkeys(requests, -1)
    remaining = len(first)
    if not remaining:
        return ()
    lookup = first.get
    for index, (_, _, stop, unit, gross, amount, discount) in enumerate(rows):
        paid = amount - discount if gross else amount
        key = stop * _RADIX + paid * unit
        if lookup(key) == -1:
            first[key] = index
            remaining -= 1
            if not remaining:
                break
    return tuple(map(first.__getitem__, requests))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    fares = tuple(200 + 50 * pick(5) for _ in range(6))
    # The audit list comes from the service plan, independently of boardings.
    requests = []
    for line, fare in enumerate(fares):
        origin = 100 * (line + 1)
        for segment in (1, 9, 17):
            stop = origin + segment + pick(8)
            for cents in (fare, fare // 2, 0):
                requests.append(stop * _RADIX + cents)
        # No boarding should be charged at the alighting-only terminus.
        requests.append((origin + 25) * _RADIX + fare)

    full = []
    partial = []
    first_line = pick(6)
    for reader in range(12):
        line = reader % 6
        unit, gross = _FORMATS[reader % 4]
        base = fares[line] // unit
        origin = 100 * (line + 1)
        sequence = 0
        for position in range(1, 25):
            for _ in range(2 + pick(3)):
                sequence += 1
                ticket = pick(10)
                discount = 0 if ticket < 6 else base // 2 if ticket < 8 else base
                amount = base if gross else base - discount
                row = (reader, sequence, origin + position, unit, gross, amount, discount)
                full.append(row)
                if (line - first_line) % 6 < 3:
                    partial.append(row)

    audit = tuple(requests)
    return {"ordinary": (tuple(full), audit), "adverse": (tuple(partial), audit)}

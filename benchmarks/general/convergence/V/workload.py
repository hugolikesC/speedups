"""End-of-shift parcel counts for barcode exception lanes."""

from itertools import islice
from random import Random


_LABEL = "Parcels awaiting destination lookup at shift change"
_CAPACITY = 32


def _table():
    # Each tick first dispatches pending lookups, then admits newly scanned parcels.
    return tuple(
        bytes(min(_CAPACITY, max(0, pending - slots) + arrivals)
              for pending in range(_CAPACITY + 1))
        for slots in range(5) for arrivals in range(5)
    )


def _batch(draw, probability):
    return ((draw() < probability) + (draw() < probability)
            + (draw() < probability) + (draw() < probability))


def _shift(draw):
    pending = int(draw() * (_CAPACITY + 1))
    service = (6 + int(draw() * 5)) / 16
    log = bytearray()
    # A ten-second gate cycle. Trailer waves change the mix of incoming parcels.
    remaining = 8 * 60 * 6
    while remaining:
        ticks = min(remaining, 30 + int(draw() * 91))
        demand = (3 + int(draw() * 11)) / 16
        for _ in range(ticks):
            log.append(5 * _batch(draw, service) + _batch(draw, demand))
        remaining -= ticks
    return pending, bytes(log)


def cases(seed):
    rng = Random(seed)
    histories = tuple(_shift(rng.random) for _ in range(32))
    return {_LABEL: (_table(), histories)}


def _finish(table, initial, events):
    # A suffix maps input x to x + shift clipped to [low, high].
    # Limit the more expensive reverse work if the lane stays unsaturated.
    budget = len(events) // 8
    low, high, shift = 0, _CAPACITY, 0
    for code in islice(reversed(events), budget):
        row = table[code]
        bottom = row[0] + shift
        if bottom >= high:
            return high
        top = row[-1] + shift
        if top <= low:
            return low
        if bottom > low:
            low = bottom
        if top < high:
            high = top
        # At 16 pending parcels, neither limit can bind in a single tick.
        shift += row[16] - 16

    state = initial
    for code in islice(events, len(events) - budget):
        state = table[code][state]
    state += shift
    return low if state < low else high if state > high else state


def special(label, table, histories):
    return tuple(_finish(table, initial, events) for initial, events in histories)

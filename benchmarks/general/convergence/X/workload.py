"""Reconstruct net stock in bins with a bounded backorder queue."""

from random import Random


_CHANGES = (-1, -2, -3, -4, 1, 12, 24, 36)
_BACKLOG = 24
_SHELF = 96


def cases(seed):
    random = Random(seed).random
    top = _BACKLOG + _SHELF
    table = tuple(bytes(min(top, max(0, s + change)) for s in range(top + 1))
                  for change in _CHANGES)
    histories = []
    for _ in range(16):
        initial = int(random() * (top + 1))
        events = bytearray()
        for _ in range(312):
            # The standing delivery normally brings two cartons of twelve.
            shipment = int(random() * 10)
            events.append(5 if shipment == 0 else 7 if shipment == 9 else 6)
            for _ in range(2):
                for _ in range(6 + int(random() * 5)):
                    size = int(random() * 100)
                    events.append(0 if size < 60 else 1 if size < 90
                                  else 2 if size < 98 else 3)
                if random() < 0.1:
                    events.append(4)
        histories.append((initial, bytes(events)))
    return {"Product stock and backorders across replenishment cycles":
            (table, tuple(histories))}


def _finish(initial, events, shifts, top):
    # For the suffix processed so far the final state is the incoming
    # state plus offset, clipped to [peak, top + trough].
    offset = peak = trough = 0
    for event in reversed(events):
        offset += shifts[event]
        if offset > peak:
            if offset - trough >= top:
                return top + trough
            peak = offset
        elif offset < trough:
            if peak - offset >= top:
                return peak
            trough = offset
    return min(top + trough, max(peak, initial + offset))


def special(label, table, histories):
    """Specialize to the supplied clipped additive stock transitions."""
    top = len(table[0]) - 1
    # For a positive shift, the first entry is its magnitude. For a
    # negative shift, the final entry is top plus that shift.
    shifts = tuple(row[0] + row[-1] - top for row in table)
    return tuple(_finish(initial, events, shifts, top) for initial, events in histories)

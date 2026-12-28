"""Loose stock remaining after packing orders and covering backorders."""

from random import Random


_CARTON = 24
_MOVEMENTS = (-1, -6, 1, 24)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes((s + change) % _CARTON for s in range(_CARTON))
                  for change in _MOVEMENTS)
    histories = []
    for _ in range(32):
        on_hand = pick(61)
        backorders = pick(31)
        bundle_percent = 5 + pick(12)
        events = bytearray()
        for _ in range(12):
            # Morning deliveries are scanned one carton at a time.
            events.extend([3] * (5 + pick(5)))
            for _ in range(90 + pick(70)):
                kind = pick(100)
                if kind < 4:
                    events.append(2)
                elif kind < 4 + bundle_percent:
                    events.append(1)
                else:
                    events.append(0)
        histories.append(((on_hand - backorders) % _CARTON, bytes(events)))
    return {"Loose notebooks after filling backorders": (table, tuple(histories))}


def special(label, table, histories):
    """Each transition adds its image of zero modulo the carton size."""
    size = len(table[0])
    single = table[0][0]
    bundle = table[1][0]
    credit = table[2][0]
    # Receiving a full carton adds zero modulo size.
    return tuple((start + single * events.count(0) + bundle * events.count(1)
                  + credit * events.count(2)) % size
                 for start, events in histories)

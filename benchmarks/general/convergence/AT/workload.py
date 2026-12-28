"""Final inventory balances for products with limited stock and backorders."""

from bisect import bisect_right
from random import Random


_BACKORDERS = 24
_STORAGE = 96
_CHANGES = (-1, -2, -3, -4, -6, -12, 1, 12, 24, 36)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def opening():
        p = draw(100)
        if p < 10:
            return draw(_BACKORDERS)
        if p < 30:
            return _BACKORDERS
        if p < 85:
            return _BACKORDERS + 1 + draw(24)
        return _BACKORDERS + 25 + draw(_STORAGE - 24)

    def transactions(n):
        cartons = 1 + draw(3)
        interval = 7 * cartons
        spread = interval // 2
        remaining = draw(interval + 1)
        codes = bytearray()
        for _ in range(n):
            if remaining == 0:
                codes.append(6 + cartons)
                remaining = interval + draw(2 * spread + 1) - spread
            else:
                # Six order sizes, then single-unit returns.
                codes.append(bisect_right((54, 77, 87, 92, 95, 96), draw(100)))
                remaining -= 1
        return bytes(codes)

    limit = _BACKORDERS + _STORAGE
    table = tuple(bytes(max(0, min(limit, state + change))
                        for state in range(limit + 1))
                  for change in _CHANGES)
    lengths = [draw(13) for _ in range(36)]
    lengths.extend(30 + draw(471) for _ in range(16))
    lengths.extend(3240 + draw(4761) for _ in range(12))
    for i in range(len(lengths) - 1, 0, -1):
        j = draw(i + 1)
        lengths[i], lengths[j] = lengths[j], lengths[i]
    histories = tuple((opening(), transactions(n)) for n in lengths)
    return {"Product stock and backorders": (table, histories)}


def special(label, table, histories):
    """Recover clipped increments from the table and compose long tails."""
    cap = len(table[0]) - 1
    moves = tuple(row[0] + row[cap] - cap for row in table)
    results = []
    for state, events in histories:
        if len(events) <= cap:
            for event in events:
                state = table[event][state]
        else:
            # The suffix maps x to x + shift clipped to [high, cap + low].
            shift = low = high = 0
            for event in reversed(events):
                shift += moves[event]
                if shift > high:
                    if shift >= cap + low:
                        state = cap + low
                        break
                    high = shift
                elif shift < low:
                    if shift <= high - cap:
                        state = high
                        break
                    low = shift
            else:
                state = min(cap + low, max(high, state + shift))
        results.append(state)
    return tuple(results)

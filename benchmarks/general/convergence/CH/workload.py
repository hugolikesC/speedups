"""Remaining print credit for shared copy rooms."""

from random import Random


_MONO = 0
_COLOR = 1
_GRANT = 2


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    balances = range(241)
    table = (bytes(max(0, b - 1) for b in balances),
             bytes(max(0, b - 4) for b in balances),
             bytes(min(240, b + 80) for b in balances))
    histories = []
    for _ in range(44):
        initial = draw(241)
        # Each room prints its own recurring packet, sometimes with a color chart.
        packet = bytearray([_COLOR] + [_MONO] * (4 + draw(4)))
        if draw(2):
            packet[2 + draw(len(packet) - 2)] = _COLOR
        events = bytearray()
        for _ in range(24 + draw(9)):
            events.append(_GRANT)
            events.extend(packet * (6 + draw(5)))
            for _ in range(2 + draw(7)):
                events.append(_MONO if draw(4) else _COLOR)
        histories.append((initial, bytes(events)))
    return {"shared-copy-room-credits": (table, tuple(histories))}


def _balance(initial, events, cap, extra, grant):
    # The processed suffix maps b to clamp(b + shift, low, high).
    # Its values at 0 and cap are low and high respectively.
    low = shift = 0
    high = cap
    end = len(events)
    while end:
        i = events.rfind(_GRANT, 0, end)
        start = i + 1
        shift -= end - start + extra * events.count(_COLOR, start, end)
        if i < 0:
            break
        # Prepending a run of page charges can only lower the upper endpoint.
        upper = cap + shift
        if upper <= low:
            return low
        if upper < high:
            high = upper
        # Prepending the grant can only raise the lower endpoint.
        shift += grant
        if shift >= high:
            return high
        if shift > low:
            low = shift
        end = i
    return min(high, max(low, initial + shift))


def special(label, table, histories):
    mono, color, grants = table
    cap = len(mono) - 1
    extra = mono[cap] - color[cap]
    grant = grants[0]
    return tuple(_balance(b, events, cap, extra, grant) for b, events in histories)

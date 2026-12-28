"""End-of-shift blank fare card inventory at transit ticket machines."""

from random import Random


CAPACITY = 160
PACK = 40


def cases(seed):
    draw = Random(seed).random
    dispense = bytes(max(0, x - 1) for x in range(CAPACITY + 1))
    restock = bytes(min(CAPACITY, x + PACK) for x in range(CAPACITY + 1))
    histories = []
    for _ in range(16):
        # The station has a characteristic traffic level and two commuter peaks.
        traffic = int(13 * draw())
        morning = 2 + int(3 * draw())
        afternoon = 18 + int(3 * draw())
        for _ in range(3):
            initial = 64 + int(97 * draw())
            events = bytearray()
            for slot in range(24):
                peak = morning <= slot < morning + 3 or afternoon <= slot < afternoon + 3
                requests = 28 + traffic + int(13 * draw()) + (14 if peak else 0)
                before = int((requests + 1) * draw())
                visit = draw()
                packs = 0 if visit < 0.06 else 2 if peak and visit < 0.38 else 1
                events.extend(bytes(before))
                events.extend(b"\x01" * packs)
                events.extend(bytes(requests - before))
            histories.append((initial, bytes(events)))
    return {"Fare card stock at bus and tram ticket machines":
            ((dispense, restock), tuple(histories))}


def _finish(initial, events, limit, pack):
    # The processed suffix maps x to clamp(x + shift, low, high).
    low = shift = 0
    high = limit
    end = len(events)
    while end:
        pos = events.rfind(1, 0, end)
        # Every event after this delivery, up to end, removes one if available.
        shift -= end - pos - 1
        top = limit + shift
        if top <= low:
            return low
        if top < high:
            high = top
        if pos < 0:
            break
        # Prepend the delivery. A full tray diverts excess cards.
        shift += pack
        if shift >= high:
            return high
        if shift > low:
            low = shift
        end = pos
    value = initial + shift
    return low if value < low else high if value > high else value


def special(label, table, histories):
    """Use only the two clipped translations specified by this application."""
    limit = len(table[0]) - 1
    pack = table[1][0]
    return tuple(_finish(initial, events, limit, pack) for initial, events in histories)

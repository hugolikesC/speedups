"""Closing stock or backorders for a set of replenished product bins."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    # Net balance -6 through 24 is stored as a byte from 0 through 30.
    table = tuple(
        bytes(min(30, max(0, s + change)) for s in range(31))
        for change in (-1, -2, -3, 12, 24)
    )
    histories = []
    for _ in range(40):
        initial = int(draw() * 31)
        events = bytearray()
        late = False
        for _ in range(26 * 5):
            # A missed carton arrives with the next working day's shipment.
            if late:
                events.append(4)
                late = False
            elif draw() < 0.08:
                late = True
            else:
                events.append(3)
            for _ in range(6 + int(draw() * 5)):
                size = draw()
                events.append(0 if size < 0.6 else 1 if size < 0.9 else 2)
        histories.append((initial, bytes(events)))
    return {"Closing stock and backorders for product bins": (table, tuple(histories))}


def _close(initial, events, change, width):
    # Before convergence, the suffix maps x to x + shift clipped to
    # [peak, width + trough], where peak and trough include the empty suffix.
    shift = peak = trough = 0
    for event in reversed(events):
        shift += change[event]
        if shift > peak:
            if shift >= width + trough:
                return width + trough
            peak = shift
        elif shift < trough:
            if shift + width <= peak:
                return peak
            trough = shift
    return min(width + trough, max(peak, initial + shift))


def special(label, table, histories):
    """Recover signed movements from the supplied clipped translations."""
    width = len(table[0]) - 1
    change = tuple(row[0] + row[-1] - width for row in table)
    return tuple(_close(initial, events, change, width) for initial, events in histories)

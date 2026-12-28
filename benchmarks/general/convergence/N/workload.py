"""Replay recorded pace and buffer signals for a simulated carton line."""

from random import Random


def _table():
    rows = []
    for pace in (-1, 0, 1):
        for fill in (-1, 0, 1):
            row = bytearray()
            for feeder in range(9):
                left = 9*min(8, max(0, feeder + pace - fill))
                for sealer in range(9):
                    right = min(8, max(0, sealer + pace + fill))
                    row.append(left + right)
            rows.append(bytes(row))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random()*n)

    histories = []
    for _ in range(40):
        initial = draw(81)
        ticks = 4*(360 + draw(241))
        events = bytearray()
        fill = 0  # The buffer starts in the middle band.
        while len(events) < ticks:
            # Quiet, normal or busy demand over the next 10 to 30 minutes.
            down, up = ((9, 2), (4, 4), (4, 4), (2, 9))[draw(4)]
            duration = min(40 + draw(81), ticks-len(events))
            for _ in range(duration):
                roll = draw(20)
                pace = -1 if roll < down else 1 if roll >= 20-up else 0
                if draw(4) == 0:
                    band = draw(5)
                    fill = -1 if band == 0 else 1 if band == 4 else 0
                events.append(3*(pace+1) + fill+1)
        histories.append((initial, bytes(events)))
    return {"Carton feeder and sealer modes across factory shifts": (_table(), tuple(histories))}


def _level(initial, events, delta):
    # Until the first saturation of the entire start range, the suffix maps
    # x to x+shift clipped to [peak, 8+trough]. Include the empty suffix.
    shift = peak = trough = 0
    for event in reversed(events):
        shift += delta[event]
        if shift > peak:
            if shift-trough >= 8:
                return 8+trough
            peak = shift
        elif shift < trough:
            if peak-shift >= 8:
                return peak
            trough = shift
    return min(8+trough, max(peak, initial+shift))


def special(label, table, histories):
    """Recover both signed changes from the supplied clipped transitions."""
    feed = tuple(row[0]//9 + row[-1]//9 - 8 for row in table)
    seal = tuple(row[0]%9 + row[-1]%9 - 8 for row in table)
    result = []
    for initial, events in histories:
        feeder = _level(initial//9, events, feed)
        sealer = _level(initial%9, events, seal)
        result.append(9*feeder + sealer)
    return tuple(result)

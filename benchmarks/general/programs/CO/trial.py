"""Exact final states from finite histories with observable suffixes."""

from random import Random


def label():
    return (
        "Closing stock after deliveries and withdrawals",
        "Cursor column after wrapping words on a 24-column display",
        "Rounded sensor smoothing after a sample history",
        "Stock movements that cancel in pairs",
    )


def cases(seed):
    draw = Random(seed).random

    def histories(kind, states, codes, paired=False):
        series = []
        for _ in range(12):
            initial = int(states * draw())
            n = 3072 + int(1024 * draw())
            if paired:
                stream = bytearray()
                for _ in range(n // 2):
                    units = 1 + int(3 * draw())
                    stream.extend((units, units + 3))
            else:
                stream = bytearray(1 + int(codes * draw()) for _ in range(n))
                # Some histories include a stocktake, hard break or reset.
                if draw() < 0.5:
                    stream[int(n * draw())] = 0
            series.append((initial, bytes(stream)))
        return kind, tuple(series)

    return {
        "first": histories("stock", 13, 6),
        "second": histories("wrap", 25, 12),
        "third": histories("sensor", 16, 16),
        "adverse": histories("stock", 13, 6, paired=True),
    }


def direct(payload):
    kind, series = payload
    result = []
    for state, stream in series:
        if kind == "stock":
            for e in stream:
                if e == 0:
                    state = 0
                elif e <= 3:
                    state = min(12, state + e)
                else:
                    state = max(0, state - (e - 3))
        elif kind == "wrap":
            for e in stream:
                if e == 0:
                    state = 0
                elif state and state + 1 + e <= 24:
                    state += 1 + e
                else:
                    state = e
        else:
            for e in stream:
                state = (3 * state + e + 1) // 4 if e else 0
        result.append(state)
    return tuple(result)


def _tables(kind):
    # Each transition maps every possible incoming state to its successor.
    if kind == "stock":
        return (bytes(13),) + tuple(
            bytes(min(12, max(0, s + change)) for s in range(13))
            for change in (1, 2, 3, -1, -2, -3)
        )
    if kind == "wrap":
        return (bytes(25),) + tuple(
            bytes(s + 1 + w if 0 < s <= 23 - w else w for s in range(25))
            for w in range(1, 13)
        )
    return (bytes(16),) + tuple(
        bytes((3 * s + value + 2) // 4 for s in range(16))
        for value in range(16)
    )


def _forward(table, state, stream):
    reset = stream.rfind(0)
    if reset >= 0:
        state = 0
        stream = stream[reset + 1:]
    for e in stream:
        state = table[e][state]
    return state


def strong(payload):
    kind, series = payload
    table = _tables(kind)
    return tuple(_forward(table, start, stream) for start, stream in series)


def _finish(table, series):
    result = []
    misses = 0
    for start, stream in series:
        n = len(stream)
        budget = min(128, n // 16)
        if not budget or misses >= 2:
            result.append(_forward(table, start, stream))
            continue

        # image[s] is the final state given s just before the suffix.
        image = table[stream[-1]]
        for size in range(1, budget + 1):
            if image[0] == image[-1] and image[1:] == image[:-1]:
                result.append(image[0])
                misses = 0
                break
            if size < budget:
                earlier = table[stream[-size - 1]]
                image = earlier.translate(image.ljust(256, b'\0'))
        else:
            # The map still depends on the prefix. Resolve its input once.
            state = _forward(table, start, stream[:-budget])
            result.append(image[state])
            misses += 1
    return tuple(result)


def optimized(payload):
    kind, series = payload
    return _finish(_tables(kind), series)

"""Reuse complete state traces across consecutive byte snapshots."""

from random import Random


def label():
    return (
        "Inventory levels after corrections to daily stock movements",
        "Terminal cursor columns after edits to a stream of keystrokes",
        "Display brightness mode after revised ambient light readings",
        "Inventory corrections that change the entire remaining history",
    )


def _pick(rng, options):
    # Use the reproducible Random.random stream for every small index.
    return options[int(rng.random() * len(options))]


def _revisions(rng, alphabet, replacements):
    data = bytearray(_pick(rng, alphabet) for _ in range(512))
    series = [bytes(data)]
    for _ in range(39):
        width = _pick(rng, (1, 1, 1, 2, 3))
        i = _pick(rng, range(len(data) - width + 1))
        for k in range(i, i + width):
            j = _pick(rng, range(len(replacements)))
            if replacements[j] == data[k]:
                j = (j + 1) % len(replacements)
            data[k] = replacements[j]
        series.append(bytes(data))
    return tuple(series)


def _persistent(rng):
    # Opposing movements stay away from both capacity limits.
    data = bytearray((128, 128))
    for _ in range(255):
        change = _pick(rng, range(-4, 5))
        data.extend((128 + change, 128 - change))
    series = [bytes(data)]
    for _ in range(39):
        data[0] = 124 + (data[0] - 124 + _pick(rng, range(1, 9))) % 9
        series.append(bytes(data))
    return tuple(series)


def cases(seed):
    rng = Random(seed)
    movements = range(114, 143)
    keys = b"abcdefghijklmnopqrstuvwxyz     \t\t\t\n\n\r\b"
    return {
        "first": ("stock", _revisions(rng, movements, movements)),
        "second": ("columns", _revisions(rng, keys, b"\t\n\b abc")),
        "third": ("light", _revisions(rng, range(256), range(256))),
        "adverse": ("stock", _persistent(rng)),
    }


# Bulk loops keep per-event Python callback dispatch out of full scans.
def _stock(data, state):
    result = bytearray()
    for value in data:
        state += value - 128
        if state < 0:
            state = 0
        elif state > 24:
            state = 24
        result.append(state)
    return bytes(result)


def _stock_step(state, value):
    state += value - 128
    return 0 if state < 0 else 24 if state > 24 else state


def _columns(data, state):
    result = bytearray()
    for value in data:
        if value == 10 or value == 13:
            state = 0
        elif value == 9:
            state = (state + 8) & 120
        elif value == 8:
            if state:
                state -= 1
        else:
            state = (state + 1) & 127
        result.append(state)
    return bytes(result)


def _column_step(state, value):
    if value == 10 or value == 13:
        return 0
    if value == 9:
        return (state + 8) & 120
    if value == 8:
        return state - 1 if state else 0
    return (state + 1) & 127


def _light(data, state):
    result = bytearray()
    for value in data:
        if value >= 168:
            state = 1
        elif value < 88:
            state = 0
        result.append(state)
    return bytes(result)


def _light_step(state, value):
    return 1 if value >= 168 else 0 if value < 88 else state


def _program(tag):
    if tag == "stock":
        return 12, _stock, _stock_step
    if tag == "columns":
        return 0, _columns, _column_step
    if tag == "light":
        return 0, _light, _light_step
    raise ValueError("unknown operation")


def direct(payload):
    tag, snapshots = payload
    start, scan, _ = _program(tag)
    return tuple(scan(data, start) for data in snapshots)


def strong(payload):
    """Memoize complete transitions by incoming state and exact block bytes."""
    tag, snapshots = payload
    start, scan, _ = _program(tag)
    memo = {}
    answers = []
    previous = None
    for data in snapshots:
        if data == previous:
            answers.append(answers[-1])
            continue
        previous = data
        parts = []
        state = start
        for i in range(0, len(data), 32):
            block = data[i:i+32]
            key = state, block
            result = memo.get(key)
            if result is None:
                result = scan(block, state)
                memo[key] = result
            parts.append(result)
            state = result[-1]
        answers.append(b"".join(parts))
    return tuple(answers)


def optimized(payload):
    """Use the last trace itself as a checkpoint at every event."""
    tag, snapshots = payload
    start, scan, step = _program(tag)
    answers = []
    trace = bytearray()
    previous = 0
    for data in snapshots:
        packed = int.from_bytes(data, "little")
        answer = None
        if not answers or len(trace) != len(data):
            answer = scan(data, start)
            trace = bytearray(answer)
        else:
            diff = previous ^ packed
            if not diff:
                answers.append(answers[-1])
                continue
            # Equal lengths make the packed representation exact, even for zeros.
            first = ((diff & -diff).bit_length() - 1) // 8
            last = (diff.bit_length() - 1) // 8
            state = trace[first - 1] if first else start
            limit = min(len(data), first + 32)
            if last >= limit:
                trace[first:] = scan(data[first:], state)
            else:
                for i in range(first, limit):
                    state = step(state, data[i])
                    if i >= last and state == trace[i]:
                        if i == first:
                            answer = answers[-1]
                        break
                    trace[i] = state
                else:
                    if limit < len(data):
                        trace[limit:] = scan(data[limit:], state)
        previous = packed
        answers.append(bytes(trace) if answer is None else answer)
    return tuple(answers)

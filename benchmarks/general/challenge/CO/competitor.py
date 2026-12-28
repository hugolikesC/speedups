"""Final states for clipped stock, wrapped words and rounded smoothing."""


def _stock(start, data, opposite):
    moves = (0, 1, 2, 3, -1, -2, -3)
    # Opposite moves make one-sided clamps. All such clamps share [3, 9].
    # Avoid a history-sized test unless the last three pairs qualify.
    n = len(data)
    if (n >= 64 and opposite[data[-1]] == data[-2]
            and opposite[data[-3]] == data[-4]
            and opposite[data[-5]] == data[-6]):
        offset = n & 1
        first = data[offset::2]
        if first.translate(opposite) == data[offset + 1::2]:
            if offset:
                start = min(12, max(0, start + moves[data[0]])) if data[0] else 0
            if start < 3:
                floor = 3 if 6 in first else 2 if 5 in first else 1 if 4 in first else 0
                return max(start, floor)
            if start > 9:
                cap = 9 if 3 in first else 10 if 2 in first else 11 if 1 in first else 12
                return min(start, cap)
            return start

    # The suffix maps x to x + total clipped between peak and 12 + valley.
    peak = valley = total = 0
    for event in reversed(data):
        if event == 0:
            return peak
        total += moves[event]
        if total > peak:
            if total - valley >= 12:
                return 12 + valley
            peak = total
        elif total < valley:
            if peak - total >= 12:
                return peak
            valley = total
    return min(12 + valley, max(peak, start + total))


def _wrap(start, data, identity):
    # A character at index s-1 encodes the final column from positive s.
    # Prepending a word shifts the map left and appends one uniform run.
    if not data:
        return start
    image = identity
    last = ""
    same = 0
    for word in reversed(data[-96:]):
        if not word:
            return ord(last) if last else 0
        value = image[word - 1]
        span = word + 1
        if last == value:
            same += span
            if same >= 24:
                return ord(value)
        else:
            same = span
            last = value
        image = image[span:] + value * span

    if len(data) > 96:
        reset = data.rfind(0, 0, -96)
        if reset >= 0:
            start = 0
        for word in data[reset + 1:-96]:
            end = start + word + 1
            start = end if start and end <= 24 else word
    # Before a nonempty suffix, columns zero and 24 act identically.
    return ord(image[start - 1])


def _sensor(start, data, steps):
    # Rounding preserves order. Equal extreme trajectories certify every input.
    n = len(data)
    for size in (16, 32, 64):
        if size >= n:
            break
        low, high = 0, 15
        for code in data[-size:]:
            step = steps[code]
            low = step[low]
            high = step[high]
        if low == high:
            return low

    reset = data.rfind(0)
    if reset >= 0:
        start = 0
        data = data[reset + 1:]
    for code in data:
        start = steps[code][start]
    return start


def competitor(payload):
    kind, histories = payload
    if kind == "stock":
        # Zero has no inverse. Its sentinel cannot match a valid event.
        inverse = bytes.maketrans(b"\x00\x01\x02\x03\x04\x05\x06",
                                  b"\xff\x04\x05\x06\x01\x02\x03")
        return tuple(_stock(s, data, inverse) for s, data in histories)
    if kind == "wrap":
        identity = bytes(range(1, 25)).decode("ascii")
        return tuple(_wrap(s, data, identity) for s, data in histories)
    ramp = bytes(i // 4 for i in range(64))
    steps = (bytes(16),) + tuple(ramp[k:k + 48:3] for k in range(2, 18))
    return tuple(_sensor(s, data, steps) for s, data in histories)

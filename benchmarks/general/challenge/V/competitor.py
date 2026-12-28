"""State traces via carry propagation, tabulated transitions and stock shifts."""


def _lights(snapshots):
    # A base-256 digit plus one plus the incoming bit emits a carry for
    # bright, no carry for dim, and repeats the carry for a neutral sample.
    digits = b"\x01" * 88 + b"\xfe" * 80 + b"\xff" * 88
    carry = b"\x01\x01" + b"\x00" * 254
    answers = []
    size = -1
    for data in snapshots:
        if len(data) != size:
            size = len(data)
            ones = int.from_bytes(b"\x01" * size, "little")
        number = int.from_bytes(data.translate(digits), "little")
        summed = (number + ones).to_bytes(size + 1, "little")
        answers.append(summed[:-1].translate(carry))
    return tuple(answers)


def _cursor_table():
    advance = bytes(range(1, 128)) + b"\x00"
    retreat = b"\x00" + bytes(range(127))
    tab = bytes((i + 8) & 120 for i in range(128))
    reset = bytes(128)
    return ((advance,) * 8 + (retreat, tab, reset, advance, advance, reset)
            + (advance,) * 242)


def _shift(old, start, delta):
    # Strictly interior old states certify that no previous step clipped.
    # Mark invalid old states and out-of-range shifted states with 255.
    lo = max(1, -delta)
    hi = min(23, 24 - delta)
    if lo > hi:
        return None
    table = (b"\xff" * lo + bytes(range(lo + delta, hi + delta + 1))
             + b"\xff" * (255 - hi))
    tail = old[start:].translate(table)
    return None if 255 in tail else tail


def competitor(payload):
    """Return one immutable post-event state string per input snapshot."""
    tag, snapshots = payload
    if tag == "light":
        return _lights(snapshots)
    if tag == "stock":
        initial = 12
        clamp = bytes(128) + bytes(range(25)) + b"\x18" * 127
    elif tag == "columns":
        initial = 0
        moves = _cursor_table()
    else:
        raise ValueError("unknown operation")

    # Repeated whole snapshots need no replay. Keep the last *computed*
    # snapshot as the base for the next miss, even across intervening hits.
    memo = {}
    answers = []
    old = None
    for data in snapshots:
        result = memo.get(data)
        if result is not None:
            answers.append(result)
            continue

        n = len(data)
        packed = int.from_bytes(data, "big")
        if old is None or n != len(old):
            begin, end = 0, n
            buf = bytearray(n)
        else:
            change = previous ^ packed
            begin = n - ((change.bit_length() + 7) >> 3)
            end = n - (((change & -change).bit_length() - 1) >> 3)
            buf = bytearray(old)

        state = buf[begin - 1] if begin else initial
        if tag == "columns":
            for i in range(begin, n):
                state = moves[data[i]][state]
                if i + 1 >= end and state == buf[i]:
                    break
                buf[i] = state
        else:
            for i in range(begin, end):
                state = clamp[state + data[i]]
                buf[i] = state
            if end < n and state != old[end - 1]:
                shifted = None
                if n - end >= 64 and old.find(0, end) < 0 and old.find(24, end) < 0:
                    shifted = _shift(old, end, state - old[end - 1])
                if shifted is not None:
                    buf[end:] = shifted
                else:
                    for i in range(end, n):
                        state = clamp[state + data[i]]
                        if state == buf[i]:
                            break
                        buf[i] = state

        result = bytes(buf)
        previous, old = packed, result
        memo[data] = result
        answers.append(result)
    return tuple(answers)

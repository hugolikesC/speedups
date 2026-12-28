"""Packed prefix products, group corrections, and descending level searches."""


def _peaks(data, initial):
    # Each new first occurrence fixes the part up to the next higher level.
    stop = len(data)
    runs = []
    for level in range(15, initial, -1):
        pos = data.find(level, 0, stop)
        if pos >= 0:
            runs.append(bytes((level,)) * (stop - pos))
            stop = pos
            if not stop:
                break
    if stop:
        runs.append(bytes((initial,)) * stop)
    return b"".join(reversed(runs))


def _scan(tag, start, data):
    n = len(data)
    if n < 64:
        result = bytearray()
        if tag == "week":
            for token in data:
                start = (start + token) % 7
                result.append(start)
        elif tag == "duty":
            for token in data:
                start ^= token
                result.append(start)
        else:
            for token in data:
                turn = start - token if start & 4 else start + token
                start = ((start ^ token) & 4) | (turn & 3)
                result.append(start)
        return bytes(result)

    if n > 4096:
        parts = []
        for p in range(0, n, 4096):
            block = _scan(tag, start, data[p:p + 4096])
            parts.append(block)
            start = block[-1]
        return b"".join(parts)

    # A lane holds a product of 1, 2, 4, ... consecutive tokens. The shifted
    # word holds the earlier of the two products. Missing lanes are identity.
    if tag == "duty":
        word = int.from_bytes(data, "little") ^ start
        shift = 8
        while shift < 8 * n:
            word ^= word << shift
            shift *= 2
        return (word & ((1 << (8 * n)) - 1)).to_bytes(n, "little")

    stop = 8 * (n + 1)
    ones = int.from_bytes(b"\x01" * (n + 1), "little")
    shift = 8
    if tag == "week":
        week = b"\x00\x01\x02\x03\x04\x05\x06"
        residues = data.translate(week * 36 + week[:4])
        word = (int.from_bytes(residues, "little") << 8) | start
        low = 15 * ones
        high = 8 * ones
        while shift < stop:
            sums = (word + (word << shift)) & low
            # Sums are 0..12. Bit 3 of sum+1 marks lanes needing minus 7.
            carry = (sums + ones) & high
            word = sums - (carry - (carry >> 3))
            shift *= 2
    else:
        word = (int.from_bytes(data, "little") << 8) | start
        turns = 3 * ones
        mirrors = 4 * ones
        while shift < stop:
            older = word << shift
            # Negating an odd turn modulo four toggles its second bit.
            flip = (older >> 1) & (word << 1)
            rotation = ((older + word) ^ flip) & turns
            word = rotation | ((older ^ word) & mirrors)
            shift *= 2
    return (word >> 8).to_bytes(n, "little")


def _correction(tag, old, new):
    if tag == "duty":
        return old ^ new
    if tag == "week":
        return (new - old) % 7
    mirror = (new ^ old) & 4
    return mirror | ((new + old if mirror else new - old) & 3)


def _table(tag, delta):
    # Only the valid state bytes can occur in a trace.
    if tag == "week":
        days = b"\x00\x01\x02\x03\x04\x05\x06"
        return (days[delta:] + days[:delta]).ljust(256, b"\x00")
    if tag == "duty":
        ordered = int.from_bytes(bytes(range(16)), "little")
        copies = int.from_bytes(bytes((delta,)) * 16, "little")
        return (ordered ^ copies).to_bytes(256, "little")
    row = bytes(((delta ^ state) & 4) |
                ((delta - state if delta & 4 else delta + state) & 3)
                for state in range(8))
    return row.ljust(256, b"\x00")


def competitor(payload):
    tag, initial, original, edits = payload
    if tag == "peak":
        data = bytearray(original)
        replies = [_peaks(data, initial)]
        for a, b, insert in edits:
            data[a:b] = insert
            replies.append(_peaks(data, initial))
        return tuple(replies)
    if tag not in ("week", "tile", "duty"):
        raise ValueError(tag)

    trace = _scan(tag, initial, original)
    replies = [trace]
    tables = [None] * 16
    for a, b, insert in edits:
        if a == b and not insert:
            replies.append(trace)
            continue
        before = trace[a - 1] if a else initial
        patch = _scan(tag, before, insert) if insert else b""
        after = patch[-1] if patch else before
        old = trace[b - 1] if b else initial
        suffix = trace[b:]
        if suffix and after != old:
            # If an old suffix state is old * t, left multiply by after * old^-1.
            delta = _correction(tag, old, after)
            table = tables[delta]
            if table is None:
                table = tables[delta] = _table(tag, delta)
            suffix = suffix.translate(table)
        trace = b"".join((trace[:a], patch, suffix))
        replies.append(trace)
    return tuple(replies)

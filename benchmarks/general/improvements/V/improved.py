"""Repair isolated parts of a state trace and transport offsets across gaps."""


def _machine(tag):
    # transitions[event][incoming], using canonical event numbers
    if tag == "stock":
        # A movement beyond either end of the range is a constant map.
        classes = bytes(105) + bytes(range(1, 48)) + b"\x30" * 104
        ramp = bytes(24) + bytes(range(25)) + b"\x18" * 24
        return 12, classes, tuple(ramp[v:v+25] for v in range(49))
    if tag == "columns":
        classes = bytes(8) + b"\1\2\3\0\0\3" + bytes(242)
        moves = (bytes(range(1, 128)) + b"\0",
                 b"\0" + bytes(range(127)),
                 bytes((s + 8) & 120 for s in range(128)),
                 bytes(128))
        return 0, classes, moves
    if tag == "light":
        classes = bytes(88) + b"\1" * 80 + b"\2" * 88
        return 0, classes, (b"\0\0", b"\0\1", b"\1\1")
    raise ValueError("unknown operation")


def _scan(data, word, start, moves, tag):
    if tag == "light":
        # At each byte 254 + event + carry emits the next mode as carry.
        n = len(data)
        addend = int.from_bytes(b"\xfe" * n, "little")
        sums = (word + addend).to_bytes(n + 1, "little")
        return sums[:-1].translate(b"\1\1" + bytes(254))
    result = bytearray()
    for value in data:
        start = moves[value][start]
        result.append(start)
    return bytes(result)


def _transport(tag, data, buf, pos, end, state, before, moves, tables):
    """Handle long propagation through unchanged events. buf[pos:end] is old."""
    # Try the whole gap once. After a failed guard, restrict speculation
    # to small windows and grow only as successful work pays for it.
    width = end - pos
    while end - pos >= 32:
        limit = min(pos + width, end)
        delta = state - before
        if tag == "stock":
            # Strictly interior old levels certify the previous step was exact.
            table = tables.get(delta)
            if table is None:
                ramp = b"\xff" * 24 + bytes(range(25)) + b"\xff" * 24
                table = b"\xff" + ramp[25+delta:48+delta] + b"\xff" * 232
                tables[delta] = table
            shifted = buf[pos:limit].translate(table)
            bad = shifted.find(255)
        else:
            # An advance commutes with every rotation. Tabs commute with
            # multiples of eight. A neutral light sample is the identity.
            if tag == "columns":
                guard = b"\0\1\1\1" if delta % 8 else b"\0\1\0\1"
            else:
                guard = b"\1\0\1\1"
            bad = data[pos:limit].translate(guard + b"\0" * 252).find(1)

        stop = limit if bad < 0 else pos + bad
        if stop > pos:
            before = buf[stop - 1]
            if tag == "stock":
                buf[pos:stop] = shifted if bad < 0 else shifted[:bad]
            elif tag == "columns":
                rotation = delta & 127
                table = tables.get(rotation)
                if table is None:
                    circle = bytes(range(128)) * 3
                    table = circle[rotation:rotation+256]
                    tables[rotation] = table
                buf[pos:stop] = buf[pos:stop].translate(table)
            else:
                buf[pos:stop] = bytes((state,)) * (stop - pos)
            state = buf[stop - 1]
            pos = stop
        if bad < 0:
            width *= 2
            continue

        # Run the failing transition exactly. A few more ordinary steps
        # avoid paying for a new table probe at every obstacle.
        width = 64
        for i in range(pos, min(end, pos + 8)):
            before = buf[i]
            state = moves[data[i]][state]
            if state == before:
                return
            buf[i] = state
            pos = i + 1
    for i in range(pos, end):
        state = moves[data[i]][state]
        if state == buf[i]:
            return
        buf[i] = state


def _repair(tag, data, buf, a, b, end, before, start, moves, tables):
    """Recompute [a,b), then propagate across [b,end) only as needed."""
    state = buf[a - 1] if a else start
    for i in range(a, b):
        state = moves[data[i]][state]
        buf[i] = state
    if state == before or b == end:
        return
    limit = min(b + 8, end)
    for i in range(b, limit):
        before = buf[i]
        state = moves[data[i]][state]
        if state == before:
            return
        buf[i] = state
    if limit < end:
        _transport(tag, data, buf, limit, end, state, before, moves, tables)


def _wide(tag, data, word, diff, a, b, old, start, moves, tables):
    # Project the exact XOR to a byte mask. Each long zero run is a
    # separate opportunity to join the old computation.
    mask = diff.to_bytes(b, "little").translate(b"\0" + b"\1" * 255)
    gap = mask.find(bytes(16), a)
    if gap < 0 and (tag == "light" or (a == 0 and b == len(data))):
        return _scan(data, word, start, moves, tag)
    buf = bytearray(old)
    while gap >= 0:
        stop = mask.index(1, gap + 16)  # b-1 is the final changed event
        _repair(tag, data, buf, a, gap, stop, old[gap - 1], start, moves, tables)
        a = stop
        gap = mask.find(bytes(16), a)
    _repair(tag, data, buf, a, b, len(data), old[b - 1], start, moves, tables)
    return bytes(buf)


def improved(payload):
    """Produce immutable post-event states for every complete snapshot."""
    tag, snapshots = payload
    start, classes, moves = _machine(tag)
    memo = {}
    tables = {}
    answers = []
    old = None
    last_raw = None
    for raw in snapshots:
        if raw == last_raw:
            answers.append(old)
            continue
        last_raw = raw
        data = raw.translate(classes)
        hit = memo.get(data)
        if hit is not None:
            previous, old = hit
            answers.append(old)
            continue

        word = int.from_bytes(data, "little")
        n = len(data)
        if old is None:
            result = _scan(data, word, start, moves, tag)
        elif n != len(old):
            # Compare once aligned at the front, once aligned at the back.
            # Clip the reusable suffix so the two ranges cannot overlap.
            m = len(old)
            diff = word ^ previous
            a = min(m, n)
            if diff:
                a = min(a, ((diff & -diff).bit_length() - 1) >> 3)
            aligned = previous << (8 * (n - m)) if n > m else previous >> (8 * (m - n))
            b = max(a + max(n - m, 0), ((word ^ aligned).bit_length() + 7) >> 3)
            cut = m - (n - b)
            before = old[cut - 1] if cut else start
            buf = bytearray(old)
            buf[a:cut] = bytes(b - a)
            _repair(tag, data, buf, a, b, n, before, start, moves, tables)
            result = bytes(buf)
        else:
            # Distinct canonical byte strings of the same length differ.
            diff = word ^ previous
            a = ((diff & -diff).bit_length() - 1) >> 3
            b = (diff.bit_length() + 7) >> 3
            if b - a >= 18:
                result = _wide(tag, data, word, diff, a, b, old, start, moves, tables)
            else:
                # Avoid allocating a trace when the only correction is
                # invisible in the particular state it reaches.
                state = moves[data[a]][old[a-1] if a else start]
                if b == a + 1 and state == old[a]:
                    memo[data] = word, old
                    previous = word
                    answers.append(old)
                    continue
                buf = bytearray(old)
                buf[a] = state
                last = b - 1
                limit = min(n, b + 8)
                for i in range(a + 1, limit):
                    state = moves[data[i]][state]
                    if i >= last and state == old[i]:
                        break
                    buf[i] = state
                else:
                    if limit < n:
                        _transport(tag, data, buf, limit, n, state, old[limit-1],
                                   moves, tables)
                result = bytes(buf)
        memo[data] = word, result
        previous, old = word, result
        answers.append(result)
    return tuple(answers)

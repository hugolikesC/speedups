"""Exact final states via suffix proofs and verified runs of periodic input."""


def _prefix(state, data, end, rows):
    """Apply data[:end] once, skipping whole repeated blocks on a state cycle."""
    reset = data.rfind(0, 0, end)
    if reset >= 0:
        state = 0
    pos = reset + 1
    if end - pos < 128:
        for code in data[pos:end]:
            state = rows[code][state]
        return state

    # Compare overlapping spans of the original bytes without copying long runs.
    view = memoryview(data)
    while end - pos >= 128:
        anchor = data[pos:pos + 64]
        match = data.find(anchor, pos + 1, pos + 128)
        if match < 0:
            for code in anchor:
                state = rows[code][state]
            pos += 64
            continue

        period = match - pos
        stop = match + 64
        while stop < end:
            width = min(stop - pos, end - stop)
            src = stop - period
            if not data.startswith(view[src:src + width], stop):
                break
            stop += width

        count, tail = divmod(stop - pos, period)
        if count < 4:
            for code in data[pos:stop]:
                state = rows[code][state]
        else:
            block = anchor[:period]
            seen = {}
            orbit = []
            while count and state not in seen:
                seen[state] = len(orbit)
                orbit.append(state)
                for code in block:
                    state = rows[code][state]
                count -= 1
            if count:
                first = seen[state]
                state = orbit[first + count % (len(orbit) - first)]
            for code in block[:tail]:
                state = rows[code][state]
        pos = stop

    for code in data[pos:end]:
        state = rows[code][state]
    return state


def _stock(state, data, opposite, rows):
    moves = (0, 1, 2, 3, -1, -2, -3)
    n = len(data)
    # Opposite moves need not repeat a fixed pattern. Verify each pair.
    if (n >= 64 and opposite[data[-1]] == data[-2]
            and opposite[data[-3]] == data[-4]
            and opposite[data[-5]] == data[-6]):
        begin = 0
        offset = n & 1
        first = data[offset::2]
        second = data[offset + 1::2]
        mapped = first.translate(opposite)
        paired = mapped == second
        if not paired:
            # A reset can invalidate earlier pairs. The aligned end is unchanged.
            begin = data.rfind(0) + 1
            if begin:
                offset = begin + ((n - begin) & 1)
                skip = offset // 2
                paired = mapped.startswith(memoryview(second)[skip:], skip)
                if paired:
                    first = first[skip:]
                    state = 0
        if paired:
            if offset != begin:
                e = data[begin]
                state = min(12, max(0, state + moves[e])) if e else 0
            if state < 3:
                floor = 3 if 6 in first else 2 if 5 in first else 1 if 4 in first else 0
                return max(state, floor)
            if state > 9:
                cap = 9 if 3 in first else 10 if 2 in first else 11 if 1 in first else 12
                return min(state, cap)
            return state

    # A nonconstant suffix acts as a clipped translation.
    peak = valley = total = 0
    end = n
    while end:
        begin = end - 128 if end > 128 else 0
        for event in reversed(data[begin:end]):
            if not event:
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
        end = begin
        # A slow suffix can end right at a change of regime. Continue
        # backwards unless repetition actually crosses the current boundary.
        if end < 128 or data.find(data[end - 64:end + 64], end - 63, end + 128) < 0:
            continue
        if not rows:
            levels = list(range(13))
            rows.append([0] * 13)
            rows.extend(levels[d:] + [12] * d for d in (1, 2, 3))
            rows.extend([0] * d + levels[:-d] for d in (1, 2, 3))
        state = _prefix(state, data, end, rows)
        break
    return min(12 + valley, max(peak, state + total))


def _wrap(state, data, rows):
    if not data:
        return state
    # Empty-line answers indexed by suffix length. The first break moves
    # monotonically toward the left as words are prepended.
    recent = data[:-129:-1]
    answers = [0]
    cut = run = last = 0
    free = 25
    for word in recent:
        if not word:
            return last
        cost = word + 1
        free -= cost
        while free < 0:
            free += recent[cut] + 1
            cut += 1
        value = answers[cut] if cut else 24 - free
        if value == last:
            run += cost
            if run >= 24:
                return value
        else:
            run = cost
            last = value
        answers.append(value)

    if len(data) > 128:
        if not rows:
            cols = list(range(25))
            rows.append([0] * 25)
            rows.extend([w] + cols[w + 2:] + [w] * (w + 1) for w in range(1, 13))
        state = _prefix(state, data, len(data) - 128, rows)
    if not state:
        return last
    free -= state + 1
    while free < 0:
        free += recent[cut] + 1
        cut += 1
    return answers[cut] if cut else 24 - free


def _sensor(state, data, rows):
    # Order preservation makes the extreme trajectories sufficient.
    n = len(data)
    for size in (16, 32, 64):
        if n <= size:
            break
        low, high = 0, 15
        for code in data[-size:]:
            step = rows[code]
            low = step[low]
            high = step[high]
        if low == high:
            return low
    return _prefix(state, data, n, rows)


def improved(payload):
    kind, histories = payload
    rows = []
    if kind == "stock":
        opposite = bytes.maketrans(b"\x00\x01\x02\x03\x04\x05\x06",
                                   b"\xff\x04\x05\x06\x01\x02\x03")
        return tuple(_stock(s, data, opposite, rows) for s, data in histories)
    if kind == "wrap":
        return tuple(_wrap(s, data, rows) for s, data in histories)
    ramp = [i // 4 for i in range(64)]
    rows = [[0] * 16] + [ramp[k:k + 48:3] for k in range(2, 18)]
    return tuple(_sensor(s, data, rows) for s, data in histories)

"""Evaluate binary replay jobs on finite columns of states or time intervals."""

_PAIRS = (((0, 0), (0, 1)), ((1, 0), (1, 1)))


def _evaluate(kind, spec, columns, ones):
    """Apply a Boolean network to many assignments in parallel."""
    if kind == 'kits':
        ready = columns.copy()
        for a, b, c, d in spec:
            ready.append((ready[a] & ready[b]) | (ready[c] & ready[d]))
        return ready

    if kind == 'rail':
        events = [ones]
        for incoming in spec:
            available = 0
            for prior, service in incoming:
                available |= columns[service] & events[prior]
            events.append(available)
        return events

    start, patch = spec
    channels = [ones if signal else 0 for signal in start]
    for a, b, control in patch:
        left = channels[a]
        right = channels[b]
        exchange = columns[control] & (left ^ right)
        channels[a] = left ^ exchange
        channels[b] = right ^ exchange
    return channels


def _states(kind, spec, initial, edits):
    # Lane s represents control assignment s. One byte per lane enables
    # direct indexing on every observation, even for a repeated assignment.
    size = 1 << len(initial)
    columns = []
    state = 0
    for i, value in enumerate(initial):
        span = 1 << i
        state += value * span
        row = (bytes(span) + b'\x01' * span) * (size >> (i + 1))
        columns.append(int.from_bytes(row, 'little'))
    ones = int.from_bytes(b'\x01' * size, 'little')
    table = [x.to_bytes(size, 'little') for x in _evaluate(kind, spec, columns, ones)]

    flags = list(initial)
    answers = []
    for key, value, watch in edits:
        old = flags[key]
        if old != value:
            flags[key] = value
            state ^= 1 << key
        answers.append(_PAIRS[old][table[watch][state]])
    return tuple(answers), tuple(flags), tuple(row[state] for row in table)


def competitor(payload):
    kind, spec, initial, edits = payload
    n = len(edits)
    # Compare widths before constructing anything exponential.
    if len(initial) < n.bit_length() and (8 << len(initial)) <= n:
        return _states(kind, spec, initial, edits)

    # A live interval starting at s stores 2**s. Zero means off.
    opened = list(initial)
    columns = [0] * len(initial)
    answers = []
    for t, (key, value, _) in enumerate(edits):
        low = opened[key]
        if low:
            answers.append(_PAIRS[1])
            if not value:
                columns[key] |= (1 << t) - low
                opened[key] = 0
        else:
            answers.append(_PAIRS[0])
            if value:
                opened[key] = 1 << t

    # For an empty queue, include one lane for the initial state.
    width = n or 1
    end = 1 << width
    for key, low in enumerate(opened):
        if low:
            columns[key] |= end - low
    out = _evaluate(kind, spec, columns, end - 1)
    for t, (_, _, watch) in enumerate(edits):
        answers[t] = answers[t][(out[watch] >> t) & 1]
    last = width - 1
    return tuple(answers), tuple(x >> last for x in columns), tuple(x >> last for x in out)

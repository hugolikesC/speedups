"""Bounded Boolean replay by signed transition differences."""

_OFF = ((0, 0), (0, 1))
_ON = ((1, 0), (1, 1))
_BY_OUTPUT = ((_OFF[0], _ON[0]), (_OFF[1], _ON[1]))
# Each transition supplies a biased difference and both possible replies.
_STEPS = (((1, _OFF), (0, _OFF)), ((2, _ON), (1, _ON)))

# Maximum lane counts per batch, limiting temporary column width.
_BITS = 512
_BYTES = 4096


def _network(kind, spec, inputs, one):
    """Each set position of one represents an independent Boolean evaluation."""
    if kind == "kits":
        out = inputs.copy()
        for a, b, c, d in spec:
            out.append((out[a] & out[b]) | (out[c] & out[d]))
        return out

    if kind == "rail":
        out = [one]
        for incoming in spec:
            possible = 0
            for src, key in incoming:
                possible |= out[src] & inputs[key]
            out.append(possible)
        return out

    signals, patch = spec
    out = [one if bit else 0 for bit in signals]
    for a, b, key in patch:
        x, y = out[a], out[b]
        flip = (x ^ y) & inputs[key]
        out[a], out[b] = x ^ flip, y ^ flip
    return out


def _recurrent(kind, spec, initial, edits):
    """Memoize visited states relative to the initial setting."""
    flags = list(initial)
    state = 0
    out = [_BY_OUTPUT[b] for b in _network(kind, spec, flags, 1)]
    seen = {0: out}
    replies = []
    for key, value, watch in edits:
        old = flags[key]
        if old != value:
            state ^= 1 << key
            flags[key] = value
            out = seen.get(state)
            if out is None:
                out = [_BY_OUTPUT[b] for b in _network(kind, spec, flags, 1)]
                seen[state] = out
        replies.append(out[watch][old])
    return tuple(replies), tuple(flags), tuple(pair[0][1] for pair in out)


def _bits(kind, spec, flags, batch):
    """Accumulate differences directly with one bit per observation."""
    columns = [-x for x in flags]
    rows = []
    zero, one = _OFF, _ON
    for j, (key, value, _) in enumerate(batch):
        x = columns[key]
        if x < 0:
            rows.append(one)
            if not value:
                columns[key] = x + (1 << j)
        else:
            rows.append(zero)
            if value:
                columns[key] = x - (1 << j)

    # Eliminate sign extension before evaluating the network.
    mask = (1 << len(batch)) - 1
    columns = [x & mask for x in columns]
    outputs = _network(kind, spec, columns, mask)
    for j, (_, _, watch) in enumerate(batch):
        rows[j] = rows[j][(outputs[watch] >> j) & 1]
    last = len(batch) - 1
    return rows, tuple(x >> last for x in columns), outputs, last


def _bytes(kind, spec, initial, batch):
    """Let one subtraction per control propagate differences through bytes."""
    length = len(batch)
    neutral = b"\x01" * length
    one = int.from_bytes(neutral, "little")
    digits = [bytearray(neutral) for _ in initial]
    flags = list(initial)
    rows = []
    steps = _STEPS
    for j, (key, value, _) in enumerate(batch):
        digits[key][j], pair = steps[flags[key]][value]
        flags[key] = value
        rows.append(pair)

    # The integer subtraction fills each active byte with 255. Keep its low bit.
    columns = [(int.from_bytes(row, "little") - one - bit) & one
               for row, bit in zip(digits, initial)]
    outputs = _network(kind, spec, columns, one)
    table = [x.to_bytes(length, "little") for x in outputs]
    for j, (_, _, watch) in enumerate(batch):
        rows[j] = rows[j][table[watch][j]]
    return rows, tuple(flags), outputs, 8 * (length - 1)


def improved(payload):
    kind, spec, initial, edits = payload
    n, k = len(initial), len(edits)
    if not k:
        return (), initial, tuple(_network(kind, spec, list(initial), 1))

    # Compare the state-space cost with the unavoidable number of replies.
    # Check bit length before forming an exponential.
    if n < k.bit_length() or k > _BITS:
        if kind == "audio":
            work = n + len(spec[0]) + len(spec[1])
        elif kind == "kits":
            work = n + len(spec)
        else:
            work = n + 1 + len(spec) + sum(map(len, spec))
        if n < k.bit_length() and (work << n) <= k:
            return _recurrent(kind, spec, initial, edits)

    if k <= _BITS:
        replies, flags, outputs, last = _bits(kind, spec, initial, edits)
    else:
        # Trade wider gates for direct byte access on edit-heavy streams.
        if min(k, _BYTES) >= 4 * work:
            replay, width = _bytes, _BYTES
        else:
            replay, width = _bits, _BITS
        flags = initial
        replies = []
        for start in range(0, k, width):
            part, flags, outputs, last = replay(kind, spec, flags, edits[start:start + width])
            replies.extend(part)

    return tuple(replies), flags, tuple(x >> last for x in outputs)

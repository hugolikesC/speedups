"""Online byte-script edits using the algebra of each rule family."""


def _keys(source, ops, edits):
    # P maps original codes to final codes. Prepending a swap exchanges columns.
    identity = bytes.maketrans(b"", b"")
    p = bytearray(identity)
    for a, b in reversed(ops):
        p[a], p[b] = p[b], p[a]
    answers = [source.translate(p)]
    q = None
    left = bytearray(identity)
    right = bytearray(identity)
    lo, hi = 0, len(ops)-1
    split = (len(ops)+1) // 2
    reach = len(ops).bit_length()

    for i, new in edits:
        old = ops[i]
        if new == old:
            answers.append(answers[-1])
            continue
        if i < split:
            # A long outward move leaves the old focus for the other cursor.
            if lo-i > reach:
                split = (i+lo+1) // 2
            # Inverse of the prefix strictly before lo.
            while lo < i:
                a, b = ops[lo]
                left[a], left[b] = left[b], left[a]
                lo += 1
            while lo > i:
                lo -= 1
                a, b = ops[lo]
                left[a], left[b] = left[b], left[a]
            side, table, inverse = left, p, q
        else:
            # Forward suffix strictly after hi. Start maintaining P^-1 only
            # when the first edit on this side needs it.
            if i-hi > reach:
                split = (hi+i+1) // 2
            if q is None:
                q = bytearray(bytes.maketrans(p, identity))
            while hi > i:
                a, b = ops[hi]
                right[a], right[b] = right[b], right[a]
                hi -= 1
            while hi < i:
                hi += 1
                a, b = ops[hi]
                right[a], right[b] = right[b], right[a]
            side, table, inverse = right, q, p

        # Cancel the old transposition before applying the new one. Their
        # supports may overlap, so update the inverse after each exchange.
        a, b = old
        c, d = new
        x, y = side[a], side[b]
        u, v = side[c], side[d]
        if inverse is None:
            table[x], table[y] = table[y], table[x]
            table[u], table[v] = table[v], table[u]
        else:
            s, t = table[x], table[y]
            table[x], table[y] = t, s
            inverse[s], inverse[t] = y, x
            s, t = table[u], table[v]
            table[u], table[v] = t, s
            inverse[s], inverse[t] = v, u
        ops[i] = new
        answers.append(source.translate(p))
    return tuple(answers)


def _extend(ops, saved, pos, stop, shift, low, high):
    # Prepend rules to the suffix. Keep the output values at 0 and 255.
    for j in range(pos, stop, -1):
        saved[j] = shift, low, high
        shift += ops[j]
        if shift > low:
            low = shift if shift < high else high
        elif shift + 255 < high:
            high = shift + 255 if shift + 255 > low else low
    return shift, low, high


def _ramp(identity, low, high):
    return identity[low:low+1]*510 + identity[low:high+1] + identity[high:high+1]*510


def _stock(source, ops, edits):
    # The tail after the focus acts as clip(x + shift, low, high).
    identity = bytes.maketrans(b"", b"")
    saved = [None] * len(ops)
    shift, low, high = _extend(ops, saved, len(ops)-1, 0, 0, 0, 255)
    short = len(source) <= 256
    prefix = source if short else identity
    plain = _ramp(identity, 0, 255)
    band = plain if low == 0 and high == 255 else _ramp(identity, low, high)
    offset = 510 + shift - low if low < high else 510
    pos = 0
    j = offset + ops[0]
    answers = [source.translate(band[j:j+256])]

    for i, delta in edits:
        if ops[i] == delta:
            answers.append(answers[-1])
            continue
        if pos != i:
            a, b = low, high
            if i > pos:
                while pos < i:
                    saved[pos] = prefix
                    j = 510 + ops[pos]
                    prefix = prefix.translate(plain[j:j+256])
                    pos += 1
                shift, low, high = saved[i]
            else:
                shift, low, high = _extend(ops, saved, pos, i, shift, low, high)
                pos = i
                prefix = saved[i]
            if low != a or high != b:
                band = _ramp(identity, low, high)
            offset = 510 + shift - low
        ops[i] = delta
        if low == high:
            answers.append(answers[-1])
            continue
        j = offset + delta
        result = prefix.translate(band[j:j+256])
        answers.append(result if short else source.translate(result))
    return tuple(answers)


def _layers(source, ops, edits):
    # Store a bit plane as a packed integer with one low bit per byte lane.
    short = len(source) <= 256
    data = source if short else bytes.maketrans(b"", b"")
    size = len(data)
    raw = int.from_bytes(data, "little")
    ones = int.from_bytes(b"\x01"*size, "little")
    planes = [(raw >> t) & ones for t in range(8)]
    columns = [1 << t for t in range(8)]
    saved = [0] * len(ops)
    for j in range(len(ops)-1, 0, -1):
        a, b = ops[j]
        saved[j] = columns[a]
        columns[a] ^= columns[b]
    pos = 0
    base = 0
    for t in range(8):
        base ^= planes[t] * columns[t]
    a, b = ops[0]
    value = base ^ (planes[a] * columns[b])
    out = value.to_bytes(size, "little")
    answers = [out if short else source.translate(out)]

    for i, new in edits:
        if ops[i] == new:
            answers.append(answers[-1])
            continue
        if pos != i:
            # Exclude the new focus from both sides. Saving one overwritten
            # cell per crossed rule also works for noninvertible bit clears.
            while pos < i:
                a, b = ops[pos]
                saved[pos] = planes[b]
                planes[b] ^= planes[a]
                pos += 1
                a, b = ops[pos]
                columns[a] = saved[pos]
            while pos > i:
                a, b = ops[pos]
                saved[pos] = columns[a]
                columns[a] ^= columns[b]
                pos -= 1
                a, b = ops[pos]
                planes[b] = saved[pos]
            base = value ^ (planes[a] * columns[b])
        ops[i] = new
        a, b = new
        value = base ^ (planes[a] * columns[b])
        out = value.to_bytes(size, "little")
        answers.append(out if short else source.translate(out))
    return tuple(answers)


def competitor(payload):
    """Return the complete initial and subsequent immutable byte snapshots."""
    kind, source, program, edits = payload
    if not program:
        return (source,)
    if not source:
        return (source,) + tuple(source for _ in edits)
    if kind == "keys":
        return _keys(source, list(program), edits)
    if kind == "stock":
        return _stock(source, list(program), edits)
    if kind == "layers":
        return _layers(source, list(program), edits)
    raise ValueError(kind)

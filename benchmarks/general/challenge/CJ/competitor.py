"""Exact online point edits using the algebra of each application."""

from itertools import accumulate


def _text(initial, edits):
    # One unsigned lane per prefix, including the empty one. First prefix
    # is most significant. Keep every minimum lane at exactly the guard bit.
    values = [1 if c == "(" else -1 if c == ")" else 0 for c in initial]
    depths = list(accumulate(values, initial=0))
    total = depths[-1]
    closes = -min(depths)
    size = (len(values).bit_length() + 8) // 8
    width = 8 * size
    unit = ((1 << (len(depths) * width)) - 1) // ((1 << width) - 1)
    guard = 1 << (width - 1)
    markers = guard * unit
    bias = guard + closes
    lanes = int.from_bytes(b"".join((d + bias).to_bytes(size, "big") for d in depths), "big")
    answers = []
    for i, c in edits:
        new = 1 if c == "(" else -1 if c == ")" else 0
        delta = new - values[i]
        if delta:
            values[i] = new
            total += delta
            affected = unit >> ((i + 1) * width)
            # For a rise, provisionally raise the minimum just as far.
            # Either way only downward corrections of at most two remain.
            if delta > 0:
                closes -= delta
                affected -= unit
            lanes += affected * delta
            if lanes & markers != markers:
                lanes += unit
                closes += 1
                if lanes & markers != markers:
                    lanes += unit
                    closes += 1
        answers.append((closes, total + closes))
    return tuple(answers)


def _route(initial, edits):
    # Global endpoint plus the pose immediately before the cursor.
    legs = list(initial)
    heading = x = y = 0
    for t, u, v in legs:
        if heading == 1:
            u, v = -v, u
        elif heading == 2:
            u, v = -u, -v
        elif heading == 3:
            u, v = v, -u
        x += u
        y += v
        heading = (heading + t) & 3

    answers = []
    pos = angle = px = py = 0
    for i, replacement in edits:
        old = legs[i]
        if old == replacement:
            answers.append((heading, x, y))
            continue
        while pos < i:
            t, u, v = legs[pos]
            if angle == 1:
                u, v = -v, u
            elif angle == 2:
                u, v = -u, -v
            elif angle == 3:
                u, v = v, -u
            px += u
            py += v
            angle = (angle + t) & 3
            pos += 1
        while pos > i:
            pos -= 1
            t, u, v = legs[pos]
            angle = (angle - t) & 3
            if angle == 1:
                u, v = -v, u
            elif angle == 2:
                u, v = -u, -v
            elif angle == 3:
                u, v = v, -u
            px -= u
            py -= v

        # Rotate the endpoint around the pivot, then correct the leg's
        # own displacement. Its replacement moves before the new turn.
        t, u, v = old
        turn, a, b = replacement
        r = (turn - t) & 3
        if r == 1:
            x, y = px + py - y, py + x - px
            u, v = -v, u
        elif r == 2:
            x, y = 2 * px - x, 2 * py - y
            u, v = -u, -v
        elif r == 3:
            x, y = px + y - py, py + px - x
            u, v = v, -u
        u, v = a - u, b - v
        if angle == 1:
            u, v = -v, u
        elif angle == 2:
            u, v = -u, -v
        elif angle == 3:
            u, v = v, -u
        x += u
        y += v
        heading = (heading + r) & 3
        legs[i] = replacement
        answers.append((heading, x, y))
    return tuple(answers)


def _roster(initial, edits):
    # Binary count planes across all hours, least significant plane separate.
    rows = list(initial)
    high = [0] * (len(rows).bit_length() - 1)
    parity = 0
    for row in rows:
        carry = parity & row
        parity ^= row
        j = 0
        while carry:
            bits = high[j]
            high[j] = bits ^ carry
            carry &= bits
            j += 1

    # Subtract one from floor(count/2), retaining the inverted borrow
    # as an extra plane. That top plane tests count >= 2 directly.
    borrow = (1 << 168) - 1
    for j, bits in enumerate(high):
        high[j] = bits ^ borrow
        borrow &= high[j]
    high.append(borrow ^ ((1 << 168) - 1))

    answers = []
    for i, row in edits:
        flip = rows[i] ^ row
        rows[i] = row
        parity ^= flip
        carry = flip & (parity ^ row)
        j = 0
        while carry:
            high[j] ^= carry
            # Increment through a new zero, decrement through a new one.
            carry &= high[j] ^ row
            j += 1
        overlap = high[-1]
        answers.append((overlap | parity, overlap))
    return tuple(answers)


def competitor(payload):
    tag, initial, edits = payload
    if not edits:
        return ()
    if tag == "text":
        return _text(initial, edits)
    if tag == "route":
        return _route(initial, edits)
    if tag == "roster":
        return _roster(initial, edits)
    raise ValueError(tag)

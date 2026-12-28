"""Point-edit reductions with a reversible component and smaller cached views."""

from functools import reduce
from operator import or_


def _letter(c):
    return 1 if c == "(" else -1 if c == ")" else 0


def _unmatched(a, b):
    remaining = a[1] - b[0]
    if remaining > 0:
        return a[0], b[1] + remaining
    return a[0] - remaining, b[1]


def _forward(a, b):
    angle, x, y = a
    turn, u, v = b
    if angle == 1:
        u, v = -v, u
    elif angle == 2:
        u, v = -u, -v
    elif angle == 3:
        u, v = v, -u
    return (angle + turn) & 3, x + u, y + v


def _tree(rows, rest, answers, text):
    """Finish scattered edits in a compact ordered tree with n actual leaves."""
    n = len(rows)
    size = 1 << (n - 1).bit_length()
    cut = 2 * n - size
    if text:
        symbols = ((0, 0), (0, 1), (1, 0))  # indexed by 0, 1, -1
        rows = [symbols[v] for v in rows]
        join = _unmatched
    else:
        join = _forward
    # The deepest leaves come first in traversal order, before the shallow ones.
    tree = [None] * (2 * n)
    tree[n:size] = rows[cut:]
    tree[size:] = rows[:cut]
    for j in range(n - 1, 0, -1):
        tree[j] = join(tree[j * 2], tree[j * 2 + 1])
    answers.append(tree[1])
    for i, change in rest:
        j = size + i
        if j >= 2 * n:
            j -= n
        value = symbols[_letter(change)] if text else change
        while value != tree[j]:
            tree[j] = value
            if j == 1:
                break
            j //= 2
            value = join(tree[j * 2], tree[j * 2 + 1])
        answers.append(tree[1])
    return tuple(answers)


def _text(initial, edits):
    rows = [1 if c == "(" else -1 if c == ")" else 0 for c in initial]
    n = len(rows)
    stream = iter(edits)
    pos, c = next(stream)
    rows[pos] = _letter(c)
    # Left entries are unmatched closes before a cut, right entries are
    # unmatched opens after a cut. The point between the two views is mutable.
    edge = [0] * (n + 1)
    depth = low = 0
    for j in range(pos):
        depth += rows[j]
        if depth < low:
            low = depth
        edge[j + 1] = -low
    tail = high = 0
    for j in range(n - 1, pos, -1):
        tail += rows[j]
        if tail > high:
            high = tail
        edge[j] = high
    total = depth + rows[pos] + tail
    closes = max(-low, high - total)
    answers = [(closes, total + closes)]

    budget = n
    height = (n - 1).bit_length()
    for i, c in stream:
        v = _letter(c)
        old = rows[i]
        if old == v:
            answers.append(answers[-1])
            continue
        gap = abs(i - pos)
        if gap > height:
            budget -= gap - height
            if budget < 0:
                rows[i] = v
                del edge
                return _tree(rows, stream, answers, True)

        while pos < i:
            depth += rows[pos]
            a = edge[pos]
            needed = -depth
            pos += 1
            edge[pos] = needed if needed > a else a
        while pos > i:
            b = edge[pos + 1]
            tail = total - depth
            edge[pos] = tail if tail > b else b
            pos -= 1
            depth -= rows[pos]

        rows[i] = v
        total += v - old
        closes = edge[i]
        opens = edge[i + 1]
        if opens - total > closes:
            closes = opens - total
        else:
            opens = total + closes
        answers.append((closes, opens))
    return tuple(answers)


def _back(leg, tail):
    # Only the displacement of the suffix is needed, in four orientations.
    t, u, v = leg
    x = u + tail[-t]
    y = v + tail[1 - t]
    return x, y, -x, -y


def _route(initial, edits):
    rows = list(initial)
    n = len(rows)
    stream = iter(edits)
    pos, leg = next(stream)
    rows[pos] = leg
    # Prefix poses through pos. Local suffix displacements beyond pos.
    # The all-zero sentinel works for both indexing conventions.
    edge = [(0, 0, 0)] * (n + 1)
    pose = edge[-1]
    for j in range(pos + 1):
        pose = edge[j] = _forward(pose, rows[j])
    heading, x, y = pose
    angle = heading
    tail = edge[n]
    for j in range(n - 1, pos, -1):
        tail = edge[j] = _back(rows[j], tail)
        heading += rows[j][0]
    heading &= 3
    answers = [(heading, x + tail[-angle], y + tail[1 - angle])]

    budget = n
    height = (n - 1).bit_length()
    for i, leg in stream:
        old = rows[i]
        if old == leg:
            answers.append(answers[-1])
            continue
        gap = abs(i - pos)
        if gap > height:
            budget -= gap - height
            if budget < 0:
                rows[i] = leg
                del edge
                return _tree(rows, stream, answers, False)

        while pos > i:
            edge[pos] = _back(rows[pos], edge[pos + 1])
            pos -= 1
        while pos + 1 < i:
            pos += 1
            edge[pos] = _forward(edge[pos - 1], rows[pos])
        rows[i] = leg
        pos = i
        heading = (heading + leg[0] - old[0]) & 3
        angle, x, y = edge[i] = _forward(edge[i - 1], leg)
        tail = edge[i + 1]
        answers.append((heading, x + tail[-angle], y + tail[1 - angle]))
    return tuple(answers)


def _upper_union(upper, carry, mask):
    j = 0
    while carry:
        upper[j] ^= carry
        carry &= upper[j] ^ mask
        j += 1
    return reduce(or_, upper, 0)


def _roster(initial, edits):
    rows = list(initial)
    stream = iter(edits)
    pos, value = next(stream)
    rows[pos] = value

    # Four low binary digits across all hours. Keep only a union of the
    # higher digits on the answer path until some count crosses a multiple of 16.
    upper = [0] * max(0, len(rows).bit_length() - 4)
    one = rows[-1] if len(rows) & 1 else 0
    two = four = eight = 0
    # A full adder absorbs two masks before any higher digit is touched.
    for i in range(1, len(rows), 2):
        a, b = rows[i - 1], rows[i]
        flip = a ^ b
        c2 = (a & b) | (one & flip)
        one ^= flip
        c4 = two & c2
        two ^= c2
        c8 = four & c4
        four ^= c4
        carry = eight & c8
        eight ^= c8
        j = 0
        while carry:
            before = upper[j]
            upper[j] ^= carry
            carry &= before
            j += 1
    many = reduce(or_, upper, 0)
    top = eight | many
    both = two | four | top
    answers = [(one | both, both)]

    for i, mask in stream:
        old = rows[i]
        if mask == old:
            answers.append(answers[-1])
            continue
        rows[i] = mask
        parity_without = one ^ old
        one = parity_without ^ mask
        carry = parity_without & (old ^ mask)
        # For increments propagate through a new zero. For decrements
        # propagate through a new one. Both directions can occur together.
        if carry:
            two ^= carry
            carry &= two ^ mask
            if carry:
                four ^= carry
                carry &= four ^ mask
                if carry:
                    eight ^= carry
                    carry &= eight ^ mask
                    if carry:
                        many = _upper_union(upper, carry, mask)
                    top = eight | many
            both = two | four | top
        answers.append((one | both, both))
    return tuple(answers)


def improved(payload):
    tag, initial, edits = payload
    if not edits:
        return ()
    if tag == "text":
        return _text(initial, edits)
    if tag == "route":
        return _route(initial, edits)
    return _roster(initial, edits)

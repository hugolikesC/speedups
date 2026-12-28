"""Online byte scans with exact relabeling of retained suffixes."""

from itertools import accumulate, repeat
from operator import mod, xor
from random import Random


def _week(start, data):
    return bytes(map(mod, accumulate(data, initial=start), repeat(7)))[1:]


def _toggle(start, data):
    return bytes(accumulate(data, xor, initial=start))[1:]


def _peak(start, data):
    return bytes(accumulate(data, max, initial=start))[1:]


def _kernel(tag):
    # Each row gives the state after applying each possible suffix product.
    if tag == 'week':
        return _week, 7, lambda s: bytes((s + t) % 7 for t in range(7))
    if tag == 'duty':
        return _toggle, 16, lambda s: bytes(s ^ t for t in range(16))
    if tag == 'peak':
        return _peak, 16, lambda s: bytes(max(s, t) for t in range(16))
    if tag != 'tile':
        raise ValueError('unknown application')

    # R^r F^f composed with a local orientation. Reflection reverses turns.
    rows = tuple(bytes(((s ^ t) & 4) | ((s - t if s & 4 else s + t) & 3)
                       for t in range(8)) for s in range(8))

    def compose(s, data):
        out = bytearray()
        for token in data:
            s = rows[s][token]
            out.append(s)
        return bytes(out)

    return compose, 8, rows.__getitem__


def direct(payload):
    tag, initial, original, edits = payload
    scan, _, _ = _kernel(tag)
    data = bytearray(original)
    answers = [scan(initial, data)]
    for a, b, insert in edits:
        data[a:b] = insert
        answers.append(scan(initial, data))
    return tuple(answers)


def strong(payload):
    """Retain the complete prefix and reuse the suffix on exact convergence."""
    tag, initial, original, edits = payload
    scan, _, _ = _kernel(tag)
    data = bytearray(original)
    trace = scan(initial, data)
    answers = [trace]
    for a, b, insert in edits:
        data[a:b] = insert
        start = trace[a - 1] if a else initial
        piece = scan(start, insert) if insert else b''
        now = piece[-1] if piece else start
        old = trace[b - 1] if b else initial
        if now == old or b == len(trace):
            tail = trace[b:]
        else:
            tail = scan(now, data[a + len(insert):])
        trace = b''.join((trace[:a], piece, tail))
        answers.append(trace)
    return tuple(answers)


def optimized(payload):
    tag, initial, original, edits = payload
    scan, size, row = _kernel(tag)
    rows = tuple(row(i) for i in range(size))
    # If every old row is injective, the trace alone suffices for all edits.
    bijective = all(len(set(r)) == size for r in rows)
    data = None if bijective else bytearray(original)
    tables = {}
    trace = scan(initial, original)
    answers = [trace]
    for a, b, insert in edits:
        if data is not None:
            data[a:b] = insert
        start = trace[a - 1] if a else initial
        piece = scan(start, insert) if insert else b''
        now = piece[-1] if piece else start
        old = trace[b - 1] if b else initial
        if now == old or b == len(trace):
            tail = trace[b:]
        else:
            pair = old, now
            if pair not in tables:
                table = bytes.maketrans(rows[old], rows[now])
                # Conflicting targets for an old byte make relabeling unsound.
                if not bijective and rows[old].translate(table) != rows[now]:
                    table = None
                tables[pair] = table
            table = tables[pair]
            if table is None:
                tail = scan(now, data[a + len(insert):])
            else:
                tail = trace[b:].translate(table)
        trace = b''.join((trace[:a], piece, tail))
        answers.append(trace)
    return tuple(answers)


def label():
    return ('Completion weekdays after editing task durations',
            'Tile orientation after local turns and mirror operations',
            'Four-person duty roster after shift handovers',
            'Running peak in a revised stream of sensor levels')


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def make_stream(tag, n, count, initial, choices):
        def tokens(k):
            return bytes(choices[pick(len(choices))] for _ in range(k))

        raw = tokens(n)
        changes = []
        for _ in range(count):
            at = pick(n - 10)
            removed = pick(7)
            part = tokens(pick(7) if removed else 1 + pick(6))
            changes.append((at, at + removed, part))
            n += len(part) - removed
        return tag, initial, raw, tuple(changes)

    first = make_stream('week', 1800 + pick(150), 24, pick(7), range(1, 15))
    second = make_stream('tile', 1050 + pick(120), 25, pick(8), (1, 3, 4, 1, 2, 7))
    third = make_stream('duty', 1700 + pick(200), 26, pick(16),
                        (1, 2, 4, 8, 3, 5, 6, 9, 10, 12))

    # Correct an overstated early sensor reading in successive revisions.
    n = 1400 + pick(250)
    raw = bytes([15]) + bytes(pick(6) for _ in range(n - 1))
    edits = tuple((0, 1 + pick(4), bytes([p]) + bytes(pick(6) for _ in range(pick(5))))
                  for p in range(14, 5, -1))
    adverse = 'peak', 0, raw, edits
    return {'first': first, 'second': second, 'third': third, 'adverse': adverse}

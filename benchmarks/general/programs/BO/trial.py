"""First matching position after each online splice of an editable sequence."""

from random import Random


def _prepare(payload):
    kind, key, initial, edits = payload
    if kind == 'marker':
        data = bytearray(initial)
        return data, data.find, key, len(key) - 1, edits

    data = list(initial)
    if kind == 'vacancy':
        index = data.index

        def vacant(value, start=0, stop=1 << 62):
            try:
                return index(value, start, stop)
            except ValueError:
                return -1

        return data, vacant, key, 0, edits

    if kind == 'jump':
        def jump(limit, start=0, stop=1 << 62):
            for i in range(start, min(len(data), stop) - 1):
                if abs(data[i + 1] - data[i]) >= limit:
                    return i
            return -1

        return data, jump, key, 1, edits
    raise ValueError('Unknown operation')


def direct(payload):
    data, find, key, _, edits = _prepare(payload)
    answers = [find(key)]
    for lo, hi, block in edits:
        data[lo:hi] = block
        answers.append(find(key))
    return tuple(answers)


def strong(payload):
    """Index the first hit in each block of starts and maintain their minimum."""
    data, find, key, halo, edits = _prepare(payload)
    size = max(16, (len(data) + 31) // 32)
    absent = 1 << 62

    def head(i):
        p = find(key, i * size, (i + 1) * size + halo)
        return absent if p < 0 else p

    heads = [head(i) for i in range((len(data) + size - 1) // size)]
    best = min(heads, default=absent)
    answers = [-1 if best == absent else best]
    for lo, hi, block in edits:
        data[lo:hi] = block
        first = max(0, lo - halo) // size
        if hi - lo != len(block):
            # Realign the affected suffix after insertions and deletions.
            count = (len(data) + size - 1) // size
            heads[first:] = [head(i) for i in range(first, count)]
            best = min(heads, default=absent)
        else:
            for i in range(first, (hi + size - 1) // size):
                old = heads[i]
                if old < lo - halo:
                    continue
                new = head(i)
                heads[i] = new
                if new < best:
                    best = new
                elif old == best and new > best:
                    best = min(heads)
        answers.append(-1 if best == absent else best)
    return tuple(answers)


def optimized(payload):
    """Keep the first hit overall and the first hit of one certified suffix."""
    data, find, key, halo, edits = _prepare(payload)
    p = find(key)
    edge, tail = 0, -1
    answers = [p]
    for lo, hi, block in edits:
        data[lo:hi] = block
        a = lo - halo
        if a < 0:
            a = 0
        end = lo + len(block)
        shift = end - hi
        if 0 <= p < a:
            # Keep the winner. Repair a separate suffix only if it is cheap.
            if edge:
                if a < edge or a <= tail < hi:
                    edge = 0
                elif tail < 0 or tail >= hi:
                    q = find(key, a, end + halo) if a < end else -1
                    if q >= 0:
                        tail = q
                    elif tail >= 0:
                        tail += shift
            answers.append(p)
            continue

        if 0 <= p < hi:
            if not edge or 0 <= tail < hi:
                p = find(key, a)
                edge = 0
                answers.append(p)
                continue
            # Lost the winner. Bridge any gap up to the certified suffix.
            if edge > hi:
                end = edge + shift
            p = tail
            edge = 0

        if p >= 0:
            p += shift
        q = find(key, a, end + halo) if a < end else -1
        if q >= 0:
            # A new earlier hit wins. Keep the old answer for starts >= end.
            edge, tail, p = end, p, q
        elif edge:
            # The entire splice was before the old hit and its backup.
            edge += shift
            if tail >= 0:
                tail += shift
        answers.append(p)
    return tuple(answers)


def label():
    return ('Text editor locating the first outstanding TODO',
            'Storage allocator finding the lowest vacant bin',
            'Monitor flagging the first abrupt change in pressure',
            'Corrections that alternately expose two early pressure alarms')


def _notes(draw):
    n = 1400 + draw(300)
    marker = b'TODO:'
    late = n - 90 - draw(180)

    def line(i):
        return f'NOTE: task {i:04d} in batch {draw(10000):04d} awaits review.\n'.encode('ascii')

    lines = [line(i) for i in range(n)]
    stride = len(lines[0])
    lines[late] = marker + lines[late][5:]
    edits = []
    for i in range(80):
        row = draw(n)
        pos = row * stride
        if i in (10, 50):
            edits.append((pos, pos, line(n)))
            n += 1
        elif i in (24, 68):
            edits.append((pos, pos + stride, b''))
            n -= 1
        elif i in (15, 57):
            flag = draw(n // 2) * stride
            edits.append((flag, flag + 5, marker))
        elif i in (20, 62):
            edits.append((flag, flag + 5, b'NOTE:'))
        else:
            batch = pos + 25
            edits.append((batch, batch + 4, f'{draw(10000):04d}'.encode('ascii')))
    return 'marker', marker, b''.join(lines), tuple(edits)


def _bins(draw):
    n = 1500 + draw(400)
    owners = [1000 + draw(9000) for _ in range(n)]
    owners[n - 1 - draw(100)] = 0
    writes = []
    for i in range(56):
        if i % 14 == 3:
            released = draw(n // 2)
            writes.append((released, released + 1, (0,)))
        elif i % 14 == 7:
            writes.append((released, released + 1, (1000 + draw(9000),)))
        else:
            length = 1 + draw(4)
            start = draw(n - length + 1)
            writes.append((start, start + length, tuple(1000 + draw(9000) for _ in range(length))))
    return 'vacancy', 0, tuple(owners), tuple(writes)


def _pressure(draw, churn):
    n = 320 + draw(90)
    readings = [990 + draw(21) for _ in range(n)]
    readings[n - 1 - draw(60)] = 1080
    edits = []
    if churn:
        for _ in range(16):
            later, earlier = 20 + draw(10), 1 + draw(10)
            for j in (later, earlier):
                edits.append((j, j + 1, (1070 + draw(21),)))
            for j in (earlier, later):
                edits.append((j, j + 1, (990 + draw(21),)))
    else:
        for i in range(62):
            if i in (10, 42):
                j = 1 + draw(n // 2)
                edits.append((j, j + 1, (1070 + draw(21),)))
                edits.append((j, j + 1, (990 + draw(21),)))
                continue
            k = 1 + draw(3)
            start = draw(n - k + 1)
            edits.append((start, start + k, tuple(990 + draw(21) for _ in range(k))))
    return 'jump', 40, tuple(readings), tuple(edits)


def cases(seed):
    random = Random(seed).random

    def draw(bound):
        return int(random() * bound)

    return {'first': _notes(draw), 'second': _bins(draw),
            'third': _pressure(draw, False), 'adverse': _pressure(draw, True)}

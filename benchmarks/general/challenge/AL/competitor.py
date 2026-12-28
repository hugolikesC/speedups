"""Priority-ordered bit vectors and clipped footprint translations."""

from functools import reduce
from itertools import chain
from operator import and_


def _log(text, patterns):
    n = len(text)
    all_starts = (1 << n) - 1
    symbols = [None] * 256
    # A 256-byte window selects one input symbol for binary conversion.
    equality = b"0" * 255 + b"1" + b"0" * 255
    out = []
    for pattern in patterns:
        if b"?" not in pattern:
            out.append(text.find(pattern))
            continue
        if len(pattern) > n:
            out.append(-1)
            continue
        live = all_starts
        for offset, symbol in enumerate(pattern):
            if symbol == 63:
                continue
            positions = symbols[symbol]
            if positions is None:
                table = equality[255 - symbol:511 - symbol]
                positions = symbols[symbol] = int(text.translate(table), 2)
            live &= positions << offset
            if not live:
                break
        # The highest bit denotes the earliest possible start. If it is
        # too late for the trailing wildcards, every lower bit is too late.
        first = n - live.bit_length()
        out.append(first if first + len(pattern) <= n else -1)
    return tuple(out)


def _catalog(columns, requests):
    size = len(columns[0])
    if size == 0:
        return (-1,) * len(requests)
    answers = []
    prefix = range(min(16, size))
    levels = b"0" * 256 + b"1" * 256
    masks = {}
    full = (1 << size) - 1
    for query in requests:
        if len(query) == 2:
            # A two-column scan avoids all indexing on an early match.
            (a, low), (b, high) = query
            x, y = columns[a], columns[b]
            for i in prefix:
                if x[i] >= low and y[i] >= high:
                    break
            else:
                i = -1
            if i >= 0 or size <= 16:
                answers.append(i)
                continue

        live = full
        for test in query:
            mask = masks.get(test)
            if mask is None:
                key, minimum = test
                table = levels[256 - minimum:512 - minimum]
                mask = masks[test] = int(columns[key].translate(table), 2)
            live &= mask
            if not live:
                break
        answers.append(size - live.bit_length() if live else -1)
    return tuple(answers)


def _floor(board, shapes):
    w, h = len(board[0]), len(board)
    if not w:
        return (0,) * len(shapes)
    digits = bytes.maketrans(b".#", b"10")
    free = int(b"".join(board)[::-1].translate(digits), 2)
    # In the unpadded board, the rightmost x columns would wrap into
    # the next row. Replicate the legal start columns at every row.
    starts = int((b"0" * (w - 1) + b"1") * h, 2)
    aligned = {}
    for point in set(chain.from_iterable(shapes)):
        x, y = point
        if x >= w or y >= h:
            aligned[point] = 0
        else:
            columns = starts * ((1 << (w - x)) - 1)
            aligned[point] = (free >> (y * w + x)) & columns
    select = aligned.__getitem__
    return tuple(reduce(and_, map(select, shape)).bit_count() for shape in shapes)


def competitor(payload):
    kind, source, requests = payload
    if kind == "catalog":
        return _catalog(source, requests)
    if kind == "log":
        return _log(source, requests)
    return _floor(source, requests)

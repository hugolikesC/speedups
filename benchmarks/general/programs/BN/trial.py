"""Reuse immutable output after a state-independent reset within a page."""

from random import Random


def label():
    return (
        "Lay out catalog text with hard line breaks",
        "Replay warehouse movements across bin changes",
        "Dither grayscale tile strips with black margins",
        "Dither fresh continuous-tone strips in small tiles",
    )


def _columns(width, used, page):
    out = bytearray()
    for size in page:
        if size:
            start = used + (used != 0)
            if start + size > width:
                start = 0
            out.append(start)
            used = start + size
        else:
            out.append(255)
            used = 0
    return used, bytes(out)


def _stock(capacity, stock, page):
    out = bytearray()
    for move in page:
        if move == 255:
            stock = 0
        else:
            stock += move - 127
            if stock < 0:
                stock = 0
            elif stock > capacity:
                stock = capacity
        out.append(stock)
    return stock, bytes(out)


def _dither(quantum, error, page):
    out = bytearray()
    for gray in page:
        if not gray:
            error = 0
        else:
            error += gray
        if error >= quantum:
            error -= quantum
            out.append(255)
        else:
            out.append(0)
    return error, bytes(out)


def _kernel(operation):
    if operation == "columns":
        return _columns, b'\x00'
    if operation == "stock":
        return _stock, b'\xff'
    if operation == "dither":
        return _dither, b'\x00'
    raise ValueError("unknown operation")


def direct(payload):
    operation, setting, jobs = payload
    step, _ = _kernel(operation)
    answers = []
    for state, pages in jobs:
        chunks = []
        for page in pages:
            state, row = step(setting, state, page)
            chunks.append(row)
        answers.append((state, b''.join(chunks)))
    return tuple(answers)


def strong(payload):
    operation, setting, jobs = payload
    step, marker = _kernel(operation)
    reset = marker[0]
    memo = {}
    answers = []
    for state, pages in jobs:
        chunks = []
        for page in pages:
            # Even different entry states match if the first token resets.
            key = (page, 0 if page and page[0] == reset else state)
            result = memo.get(key)
            if result is None:
                result = memo[key] = step(setting, state, page)
            state, row = result
            chunks.append(row)
        answers.append((state, b''.join(chunks)))
    return tuple(answers)


def optimized(payload):
    operation, setting, jobs = payload
    step, marker = _kernel(operation)
    memo = {}
    parts = {}
    answers = []
    for state, pages in jobs:
        chunks = []
        for page in pages:
            key = page, state
            result = memo.get(key)
            if result is None:
                part = parts.get(page)
                if part is None:
                    result = step(setting, state, page)
                    cut = page.find(marker)
                    if cut < 0:
                        parts[page] = False
                    else:
                        parts[page] = page[:cut], result[1][cut:], result[0]
                elif part:
                    prefix, tail, end = part
                    head = step(setting, state, prefix)[1] if prefix else b''
                    result = end, head + tail
                else:
                    result = step(setting, state, page)
                memo[key] = result
            state, row = result
            chunks.append(row)
        answers.append((state, b''.join(chunks)))
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def shuffled(pages):
        order = list(pages)
        for i in range(len(order) - 1, 0, -1):
            j = draw(i + 1)
            order[i], order[j] = order[j], order[i]
        return tuple(order)

    # Editions of a catalog share sections, with a repeated notice inserted.
    sections = tuple(bytes(1 + draw(12) if draw(12) else 0 for _ in range(64))
                     for _ in range(10))
    editions = []
    for _ in range(7):
        order = shuffled(sections)
        i = draw(11)
        editions.append((draw(45), order[:i] + (sections[0],) + order[i:]))

    # Compare shift schedules using common blocks of receipts and withdrawals.
    blocks = tuple(bytes(109 + draw(46) if draw(10) else 255 for _ in range(64))
                   for _ in range(11))
    schedules = tuple((draw(80), shuffled(blocks)) for _ in range(7))

    # Each print strip draws from a library of repeated motifs.
    tiles = tuple(bytes(1 + draw(255) if draw(8) else 0 for _ in range(64))
                  for _ in range(10))
    strips = tuple((0, tuple(tiles[draw(10)] for _ in range(11))) for _ in range(7))

    # Fresh, short continuous-tone tiles provide no reusable black boundary.
    photos = tuple((0, tuple(bytes(1 + draw(255) for _ in range(8))
                             for _ in range(12))) for _ in range(24))
    return {
        "first": ("columns", 64, tuple(editions)),
        "second": ("stock", 220, schedules),
        "third": ("dither", 255, strips),
        "adverse": ("dither", 255, photos),
    }

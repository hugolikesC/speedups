"""Bounding boxes for successive vector poster exports."""

from random import Random


def label():
    return (
        "Update object bounds while dragging groups in a vector poster",
        "Recompute every outline while resizing a whole poster preview",
    )


def _export(shapes, scale=1000):
    lines = []
    for feature, points in enumerate(shapes):
        coords = " ".join(str(v * scale // 1000) for pair in points for v in pair)
        lines.append(f"{feature} {coords}\n")
    return "".join(lines).encode("ascii")


def cases(seed):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    def outline():
        x, y = 20 + below(1050), 20 + below(1500)
        w, h = 12 + below(150), 12 + below(100)
        kind = below(5)
        if kind == 0:
            return ((x, y + h), (x + w // 2, y), (x + w, y + h))
        if kind == 1:
            return ((x, y), (x + w, y), (x + w + h // 2, y + h // 2),
                    (x + w, y + h), (x, y + h))
        return ((x, y), (x + w, y), (x + w, y + h), (x, y + h))

    original = tuple(outline() for _ in range(82 + below(15)))
    layers = list(original)
    edits = [_export(layers)]
    for _ in range(4):
        size = 1 + below(5)
        start = below(len(layers) - size + 1)
        dx = (1 + below(9)) * (-1 if below(2) else 1)
        dy = below(13) - 6
        for _ in range(4 + below(2)):
            for i in range(start, start + size):
                layers[i] = tuple((x + dx, y + dy) for x, y in layers[i])
            edits.append(_export(layers))

    increment = 7 + below(12)
    previews = tuple(_export(original, 1000 + i * increment) for i in range(len(edits)))
    return {
        "ordinary": ("geometry", tuple(edits)),
        "adverse": ("geometry", previews),
    }


def _box(line):
    values = tuple(map(int, line.split()))
    x, y = values[1::2], values[2::2]
    return values[0], min(x), min(y), max(x), max(y)


def _amount(line):
    key, qty, price, rate = map(int, line.split())
    total = qty * price
    rebate = (total * rate + 5000) // 10000
    return key, total, rebate, total - rebate


def _words(line):
    key, _, text = line.partition(b" ")
    return key, tuple(sorted(set(text.lower().split())))


def _replace(parse, previous, current, answers):
    a, b = len(previous), len(current)
    remaining = min(a, b)
    if remaining < 32 or (previous[:16] != current[:16] and previous[-16:] != current[-16:]):
        return tuple(map(parse, current.splitlines()))

    # Verify disjoint blocks of decreasing size from either end.
    left = 0
    step = 1 << (remaining.bit_length() - 1)
    while step >= 16:
        if remaining >= step and current.startswith(previous[left:left + step], left):
            left += step
            remaining -= step
        if remaining >= step and current.endswith(previous[a - step:a], left, b):
            a -= step
            b -= step
            remaining -= step
        step //= 2
    left = current.rfind(b"\n", 0, left) + 1
    # Require a shared newline before the first reused trailing record.
    newline = current.find(b"\n", b)
    right = len(current) if newline < 0 else newline + 1

    result = tuple(map(parse, current[left:right].splitlines()))
    if left:
        result = answers[:current.count(b"\n", 0, left)] + result
    if right < len(current):
        tail = current.count(b"\n", right) + int(not current.endswith(b"\n"))
        result += answers[-tail:]
    return result


def special(payload):
    operation, exports = payload
    if operation == "geometry":
        parse = _box
    elif operation == "orders":
        parse = _amount
    elif operation == "search":
        parse = _words
    else:
        raise ValueError("unknown operation")
    previous, answers = b"", ()
    history = []
    for current in exports:
        if current != previous:
            answers = _replace(parse, previous, current, answers)
            previous = current
        history.append(answers)
    return tuple(history)

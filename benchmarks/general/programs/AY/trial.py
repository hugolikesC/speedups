"""Coalesce different prefix lengths within one immutable batch of requests."""

from random import Random


def label():
    return (
        "Editor caret columns for previews of tabbed text",
        "Daily inventory projections for several planning horizons",
        "Raster lines clipped to different viewport widths",
        "Short label previews at just one length per source",
    )


def _columns(line, n):
    columns = []
    x = 0
    for ch in line[:n]:
        x += 8 - x % 8 if ch == 9 else 1
        columns.append(x)
    return tuple(columns)


def _levels(source, n):
    stock, capacity, week = source
    levels = []
    for day in range(n):
        stock += week[day % 7]
        if stock < 0:
            stock = 0
        elif stock > capacity:
            stock = capacity
        levels.append(stock)
    return tuple(levels)


def _line(source, n):
    y0, y1, width = source
    rise = y1 - y0
    half = width // 2
    return tuple(y0 + (x * rise + half) // width for x in range(n))


def _kernel(tag):
    if tag == "columns":
        return _columns
    if tag == "inventory":
        return _levels
    if tag == "line":
        return _line
    raise ValueError("unknown operation")


def direct(payload):
    tag, sources, queries = payload
    draw = _kernel(tag)
    return tuple(draw(sources[i], n) for i, n in queries)


def _exact(draw, sources, queries, answers):
    for key in answers:
        i, n = key
        answers[key] = draw(sources[i], n)
    return tuple(map(answers.__getitem__, queries))


def strong(payload):
    tag, sources, queries = payload
    return _exact(_kernel(tag), sources, queries, dict.fromkeys(queries))


def optimized(payload):
    tag, sources, queries = payload
    draw = _kernel(tag)
    answers = dict.fromkeys(queries)
    longest = {}
    for i, n in answers:
        if n > longest.get(i, -1):
            longest[i] = n
    if len(longest) == len(answers):
        return _exact(draw, sources, queries, answers)

    # All requests are known. Compute only the longest requested prefix
    # per active source. Store each distinct shorter tuple just once.
    for i, n in longest.items():
        longest[i] = draw(sources[i], n)
    for key in answers:
        i, n = key
        answers[key] = longest[i][:n]
    return tuple(map(answers.__getitem__, queries))


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(n * random())

    def shuffle(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = pick(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    def previews(tag, sources, common, limit):
        queries = []
        for i in range(len(sources)):
            # Shared presets plus individual view sizes or reporting dates.
            lengths = list(common) * 3
            lengths.extend(1 + pick(limit) for _ in range(11 + pick(5)))
            queries.extend((i, n) for n in lengths)
        return tag, sources, shuffle(queries)

    def text(size):
        return bytes(9 if pick(7) == 0 else 32 + pick(95) for _ in range(size))

    lines = tuple(text(80 + pick(41)) for _ in range(3 + pick(2)))
    first = previews("columns", lines, (8, 16, 32, 64), 80)

    plans = []
    for _ in range(4 + pick(2)):
        capacity = 50 + pick(101)
        week = tuple(pick(41) - 20 for _ in range(7))
        plans.append((pick(capacity + 1), capacity, week))
    second = previews("inventory", tuple(plans), (7, 14, 28, 56), 56)

    segments = tuple((pick(241) - 120, pick(241) - 120, 96 + pick(80))
                     for _ in range(3 + pick(2)))
    third = previews("line", segments, (16, 32, 48, 64), 96)

    labels = tuple(text(12 + pick(13)) for _ in range(120 + pick(41)))
    queries = []
    for i in range(len(labels)):
        size = 4 + pick(7)
        queries.extend((i, size) for _ in range(1 + pick(3)))
    adverse = "columns", labels, shuffle(queries)
    return {"first": first, "second": second, "third": third, "adverse": adverse}

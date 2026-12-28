"""Incrementally map complete, ordered records across successive exports."""

from functools import cache
from random import Random


def _line_total(row):
    item, count, price, rebate = map(int, row.split())
    gross = count * price
    discount = (gross * rebate + 5000) // 10000
    return item, gross, discount, gross - discount


def _bounds(row):
    feature, *coords = map(int, row.split())
    xs, ys = coords[::2], coords[1::2]
    return feature, min(xs), min(ys), max(xs), max(ys)


def _terms(row):
    key, text = row.split(b" ", 1)
    return key, tuple(sorted(set(text.lower().split())))


def _kernel(operation):
    if operation == "orders":
        return _line_total
    if operation == "geometry":
        return _bounds
    if operation == "search":
        return _terms
    raise ValueError(operation)


def direct(payload):
    operation, snapshots = payload
    parse = _kernel(operation)
    return tuple(tuple(map(parse, data.splitlines())) for data in snapshots)


def strong(payload):
    operation, snapshots = payload
    parse = cache(_kernel(operation))
    answers = []
    previous, result = b"", ()
    for data in snapshots:
        if data != previous:
            result = tuple(map(parse, data.splitlines()))
            previous = data
        answers.append(result)
    return tuple(answers)


def _overlap(previous, data):
    """Return byte offset of a verified suffix, or -1 for a fresh split."""
    if previous and not previous.endswith(b"\n"):
        return -1
    if data.startswith(previous):
        return 0
    end = data.find(b"\n")
    if end >= 0:
        # The leading LF anchors the match at a record boundary.
        start = previous.find(b"\n" + data[:end + 1]) + 1
        if start and len(previous) - start <= len(data):
            if data.startswith(previous[start:]):
                return start
    return -1


def optimized(payload):
    operation, snapshots = payload
    parse = cache(_kernel(operation))
    answers = []
    previous, result = b"", ()
    for data in snapshots:
        if data != previous:
            cut = _overlap(previous, data)
            if cut < 0:
                result = tuple(map(parse, data.splitlines()))
            else:
                if cut:
                    result = result[previous.count(b"\n", 0, cut):]
                tail = data[len(previous) - cut:]
                result += tuple(map(parse, tail.splitlines()))
            previous = data
        answers.append(result)
    return tuple(answers)


def label():
    return ("Discounted line totals for growing order exports",
            "Feature bounds for scrolling map windows",
            "Search terms for a rolling document feed",
            "Search terms after repeated ranking shuffles")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def order(i):
        return (f"{i} {1 + draw(12)} {25 + draw(25000)} {25 * draw(61)}\n"
                .encode("ascii"))

    def shape(i):
        points = [i]
        for _ in range(3 + draw(3)):
            points.extend((draw(2001) - 1000, draw(2001) - 1000))
        return (" ".join(map(str, points)) + "\n").encode("ascii")

    words = (b"Cloud", b"forest", b"wind", b"river", b"trail", b"Rain",
             b"east", b"lake", b"Frost", b"valley", b"cloud", b"Dawn")

    def note(i):
        text = b" ".join(words[draw(len(words))] for _ in range(4 + draw(5)))
        return str(i).encode("ascii") + b" " + text + b"\n"

    orders = [order(i) for i in range(48 + draw(16))]
    growing = []
    for _ in range(32):
        for _ in range(2 + draw(6)):
            orders.append(order(len(orders)))
        growing.append(b"".join(orders))

    features = [shape(i) for i in range(320)]
    windows = []
    start = draw(10)
    width = 112 + draw(24)
    for _ in range(26):
        windows.append(b"".join(features[start:start + width]))
        start += 1 + draw(6)

    documents = [note(i) for i in range(400)]
    feed = []
    left, right = 0, 124 + draw(16)
    correction = 10 + draw(8)
    for t in range(28):
        if t == correction:
            middle = (left + right) // 2
            documents[middle] = note(middle)
        feed.append(b"".join(documents[left:right]))
        left += draw(6)
        right += 2 + draw(5)

    shuffled = documents[:128 + draw(16)]
    rankings = []
    for _ in range(24):
        for i in range(len(shuffled) - 1, 0, -1):
            j = draw(i + 1)
            shuffled[i], shuffled[j] = shuffled[j], shuffled[i]
        rankings.append(b"".join(shuffled))

    return {"first": ("orders", tuple(growing)),
            "second": ("geometry", tuple(windows)),
            "third": ("search", tuple(feed)),
            "adverse": ("search", tuple(rankings))}

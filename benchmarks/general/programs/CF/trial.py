"""Repair cached summaries after ordered point replacements."""

from functools import reduce
from math import isqrt
from random import Random


def label():
    return ("Completion time after dispatch schedule changes",
            "Longest line after edits to document fragments",
            "Maximum fall after corrections to tank level readings",
            "Frequent changes in a short job queue")


# Each summary starts with the answer for that span in isolation.

def _finish(rows):
    end = 0
    for ready, duration in rows:
        if ready > end:
            end = ready
        end += duration
    return end


def _schedule(rows):
    end = elapsed = 0
    for ready, duration in rows:
        if ready > end:
            end = ready
        end += duration
        elapsed += duration
    return end, elapsed


def _chain(left, right):
    return max(left[0] + right[1], right[0]), left[1] + right[1]


def _width(rows):
    return max(map(len, b"".join(rows).split(b"\n")))


def _lines(rows):
    lines = b"".join(rows).split(b"\n")
    first = len(lines[0])
    if len(lines) == 1:
        return first, first, first, True
    return max(map(len, lines)), first, len(lines[-1]), False


def _splice(left, right):
    a, head, tail, whole = left
    b, front, back, unbroken = right
    return (max(a, b, tail + front),
            head + front if whole else head,
            tail + back if unbroken else back,
            whole and unbroken)


def _fall(rows):
    peak = drop = 0
    for x in rows:
        if x > peak:
            peak = x
        elif peak - x > drop:
            drop = peak - x
    return drop


def _levels(rows):
    peak = drop = 0
    low = rows[0]
    for x in rows:
        if x > peak:
            peak = x
        elif peak - x > drop:
            drop = peak - x
        if x < low:
            low = x
    return drop, peak, low


def _connect(left, right):
    a, hi, lo = left
    b, top, bottom = right
    return (max(a, b, hi - bottom),
            hi if hi > top else top, lo if lo < bottom else bottom)


def _operations(tag):
    if tag == "jobs":
        return _finish, _schedule, _chain, (0, 0)
    if tag == "text":
        return _width, _lines, _splice, (0, 0, 0, True)
    if tag == "tank":
        return _fall, _levels, _connect, (0, 0, 1 << 32)
    raise ValueError(tag)


def direct(payload):
    tag, initial, edits = payload
    score = _operations(tag)[0]
    rows = list(initial)
    out = [score(rows)]
    for i, value in edits:
        if rows[i] == value:
            out.append(out[-1])
        else:
            rows[i] = value
            out.append(score(rows))
    return tuple(out)


def strong(payload):
    """Flat square-root decomposition, retaining unchanged block summaries."""
    tag, initial, edits = payload
    if not initial:
        return (0,)
    _, summarize, join, _ = _operations(tag)
    rows = list(initial)
    width = isqrt(len(rows))
    blocks = [summarize(rows[i:i + width]) for i in range(0, len(rows), width)]
    answer = reduce(join, blocks)[0]
    out = [answer]
    for i, value in edits:
        if rows[i] != value:
            rows[i] = value
            j = i // width
            start = j * width
            new = summarize(rows[start:start + width])
            if new != blocks[j]:
                blocks[j] = new
                answer = reduce(join, blocks)[0]
        out.append(answer)
    return tuple(out)


def optimized(payload):
    """Maintain an ordered reduction tree with eight raw records per leaf."""
    tag, initial, edits = payload
    if not initial:
        return (0,)
    _, summarize, join, empty = _operations(tag)
    rows = list(initial)
    base = 1 << ((len(rows) - 1) // 8).bit_length()
    tree = [empty] * (2 * base)
    for i in range(0, len(rows), 8):
        tree[base + i // 8] = summarize(rows[i:i + 8])
    for j in range(base - 1, 0, -1):
        tree[j] = join(tree[j * 2], tree[j * 2 + 1])
    out = [tree[1][0]]
    for i, value in edits:
        if rows[i] != value:
            rows[i] = value
            start = i - i % 8
            j = base + i // 8
            new = summarize(rows[start:start + 8])
            while new != tree[j]:
                tree[j] = new
                j //= 2
                if not j:
                    break
                new = join(tree[j * 2], tree[j * 2 + 1])
        out.append(tree[1][0])
    return tuple(out)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def job(i):
        return 5 * i + draw(12), 1 + draw(10)

    def queue(n, count):
        rows = tuple(job(i) for i in range(n))
        return "jobs", rows, tuple((i, job(i)) for i in (draw(n) for _ in range(count)))

    def fragment():
        word = bytes(97 + draw(26) for _ in range(2 + draw(10)))
        return word + (b"\n" if draw(41) == 0 else b" ")

    first = queue(455 + draw(50), 170 + draw(10))
    size = 905 + draw(105)
    source = tuple(fragment() for _ in range(size))
    edits = tuple((draw(size), fragment()) for _ in range(95 + draw(5)))
    second = "text", source, edits

    n = 385 + draw(60)
    readings = tuple(8000 + 5*i + draw(240) for i in range(n))
    changes = []
    for _ in range(45 + draw(5)):
        i = 1 + draw(n - 1)
        changes.append((i, readings[i] - 500 - draw(1500)))
        for _ in range(2):
            j = draw(n)
            changes.append((j, 8000 + 5*j + draw(240)))
        changes.append((i, readings[i]))
    third = "tank", readings, tuple(changes)
    adverse = queue(17 + draw(7), 380 + draw(20))
    return {"first": first, "second": second, "third": third, "adverse": adverse}

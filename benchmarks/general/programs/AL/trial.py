"""Eliminate candidate positions with intersections of shifted predicate masks."""

from operator import itemgetter
from random import Random


def label():
    return ("Find masked digit strings in a log",
            "Choose the first catalog item meeting all minimum specifications",
            "Count clear placements of footprints on a floor plan",
            "Choose catalog items with easy and rarely repeated requirements")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def digits(n):
        return bytes(48 + pick(5) for _ in range(n))

    log = digits(384)
    masks = []
    for t in range(36):
        length = 13 + pick(5)
        start = pick(len(log) - length + 1)
        sample = log[start:start + length] if t % 3 == 0 else digits(length)
        mask = bytearray(b"?" * length)
        i = pick(2)
        while i < length:
            mask[i] = sample[i]
            i += 2 + pick(2)
        masks.append(bytes(mask))

    def catalog(fields, count, choices, size):
        columns = tuple(bytes(pick(256) for _ in range(count)) for _ in range(fields))
        requests = []
        for _ in range(44):
            pool = list(range(fields))
            requests.append(tuple((pool.pop(pick(len(pool))), choices[pick(len(choices))])
                                  for _ in range(size)))
        return "catalog", columns, tuple(requests)

    offers = catalog(8, 320, (144, 160, 176, 192, 208), 5)
    board = tuple(bytes(46 if draw() < 0.72 else 35 for _ in range(24))
                  for _ in range(24))
    shapes = []
    for _ in range(18):
        # A connected footprint grown one grid edge at a time.
        points = [(0, 0)]
        for _ in range(10 + pick(9)):
            x, y = points[pick(len(points))]
            dx, dy = ((0, 1), (1, 0), (0, -1), (-1, 0))[pick(4)]
            if (x + dx, y + dy) not in points:
                points.append((x + dx, y + dy))
        x0, y0 = map(min, zip(*points))
        shapes.append(tuple((x - x0, y - y0) for x, y in points))

    return {"first": ("log", log, tuple(masks)),
            "second": offers,
            "third": ("floor", board, tuple(shapes)),
            "adverse": catalog(20, 320, tuple(range(16, 120)), 2)}


def _find(text, pattern):
    if b"?" not in pattern:
        return text.find(pattern)
    tests = [(d, v) for d, v in enumerate(pattern) if v != 63]
    for i in range(len(text) - len(pattern) + 1):
        for d, v in tests:
            if text[i + d] != v:
                break
        else:
            return i
    return -1


def _choose(columns, query, prefix=False):
    tests = [(columns[k], v) for k, v in query]
    count = len(columns[0])
    for i in range(min(count, 8) if prefix else count):
        for col, v in tests:
            if col[i] < v:
                break
        else:
            return i
    return -1


def _placements(board, shape):
    total = 0
    nx = len(board[0]) - max(dx for dx, _ in shape)
    ny = len(board) - max(dy for _, dy in shape)
    for y in range(ny):
        for x in range(nx):
            for dx, dy in shape:
                if board[y + dy][x + dx] != 46:
                    break
            else:
                total += 1
    return total


def direct(payload):
    tag, data, requests = payload
    fn = {"log": _find, "catalog": _choose, "floor": _placements}[tag]
    return tuple(fn(data, q) for q in requests)


def _anchored(text, queries):
    positions = {}
    for i, v in enumerate(text):
        positions.setdefault(v, []).append(i)

    def find(pattern):
        if b"?" not in pattern:
            return text.find(pattern)
        tests = [(d, v) for d, v in enumerate(pattern) if v != 63]
        limit = len(text) - len(pattern)
        if not tests:
            return 0 if limit >= 0 else -1
        anchor = min(tests, key=lambda t: len(positions.get(t[1], ())))
        tests.remove(anchor)
        d, v = anchor
        for p in positions.get(v, ()):
            i = p - d
            if i < 0:
                continue
            if i > limit:
                break
            for offset, expected in tests:
                if text[i + offset] != expected:
                    break
            else:
                return i
        return -1
    return tuple(find(pattern) for pattern in queries)


def _selective(columns, queries):
    def choose(query):
        # On uniform byte ratings a higher threshold passes fewer rows.
        tests = sorted(query, key=itemgetter(1), reverse=True)
        if not tests:
            return 0 if columns[0] else -1
        k, level = tests[0]
        rest = [(v, columns[f]) for f, v in tests[1:]]
        for i, value in enumerate(columns[k]):
            if value < level:
                continue
            for v, col in rest:
                if col[i] < v:
                    break
            else:
                return i
        return -1
    return tuple(choose(q) for q in queries)


def _rows(board, shapes):
    table = bytes.maketrans(b".#", b"10")
    rows = [int(row[::-1].translate(table), 2) for row in board]
    full = (1 << len(board[0])) - 1

    def count(shape):
        total = 0
        for y in range(len(rows) - max(dy for _, dy in shape)):
            valid = full
            for dx, dy in shape:
                valid &= rows[y + dy] >> dx
                if not valid:
                    break
            total += valid.bit_count()
        return total
    return tuple(count(shape) for shape in shapes)


def strong(payload):
    tag, data, requests = payload
    if tag == "log":
        return _anchored(data, requests)
    if tag == "catalog":
        return _selective(data, requests)
    return _rows(data, requests)


class _Masks(dict):
    """Bit i says that source cell i satisfies the given test."""

    def __init__(self, sources, minimum=False):
        self.sources = sources
        self.minimum = minimum

    def __missing__(self, key):
        field, value = key
        source = self.sources[field]
        if self.minimum:
            table = b"0" * value + b"1" * (256 - value)
        else:
            table = b"0" * value + b"1" + b"0" * (255 - value)
        bits = int(source.translate(table)[::-1], 2) if source else 0
        self[key] = bits
        return bits

    def survivors(self, count, tests):
        valid = (1 << max(0, count)) - 1
        for field, value, offset in tests:
            valid &= self[field, value] >> offset
            if not valid:
                break
        return valid


def _first(bits):
    return (bits & -bits).bit_length() - 1


def _ordered(data, requests, log):
    masks = _Masks((data,) if log else data, minimum=not log)
    size = len(data) if log else len(data[0])
    answers = []
    front = False
    for q in requests:
        # A recent early hit earns a bounded direct search on the next query.
        if log and b"?" not in q:
            answer = data.find(q)
        else:
            count = size - len(q) + 1 if log else size
            answer = -1
            if front:
                answer = _find(data[:len(q) + 7], q) if log else _choose(data, q, True)
            if answer < 0 and (not front or count > 8):
                if log:
                    tests = ((0, v, d) for d, v in enumerate(q) if v != 63)
                else:
                    tests = ((k, v, 0) for k, v in q)
                answer = _first(masks.survivors(count, tests))
        answers.append(answer)
        front = 0 <= answer < 8
    return tuple(answers)


def optimized(payload):
    tag, data, requests = payload
    if tag != "floor":
        return _ordered(data, requests, tag == "log")

    width = len(data[0])
    padding = b"#" * width
    flat = b"".join(row + padding for row in data)
    masks = _Masks((flat,))
    stride = 2 * width

    def count(shape):
        if any(x >= width for x, _ in shape):
            return 0
        tests = ((0, 46, y * stride + x) for x, y in shape)
        return masks.survivors(len(flat), tests).bit_count()

    return tuple(count(shape) for shape in requests)

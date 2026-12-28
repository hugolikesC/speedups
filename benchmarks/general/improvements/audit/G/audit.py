"""Check complete mapped windows and diagnose repeated output patterns."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bound(x, n, default):
    if x is None:
        return default
    if x < 0:
        x += n
    return min(n, max(0, x))


def convert(kind, row):
    if kind == "ink":
        return bin(row).count("1")
    if kind == "packets":
        tick = int.from_bytes(row[:4], "little")
        axes = tuple(int.from_bytes(row[k:k + 2], "little", signed=True)
                     for k in (4, 6, 8))
        return (tick,) + axes + (int.from_bytes(row[10:], "little"),)
    if kind == "tabs":
        text = []
        column = 0
        for char in row:
            if char == "\t":
                width = 8 - column % 8
                text.append(" " * width)
                column += width
            else:
                text.append(char)
                column = 0 if char in "\r\n" else column + 1
        return "".join(text)
    raise ValueError(kind)


def reference(payload):
    kind, rows, requests = payload
    n = len(rows)
    answers = []
    for left, right in requests:
        lo = bound(left, n, 0)
        hi = bound(right, n, n)
        answers.append(tuple(convert(kind, rows[i]) for i in range(lo, hi)))
    return tuple(answers)


def exact(actual, expected, where):
    if type(actual) is not type(expected):
        raise AssertionError((where, type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((where, len(actual), len(expected)))
        for i, (x, y) in enumerate(zip(actual, expected)):
            exact(x, y, f"{where}[{i}]")
    elif actual != expected:
        raise AssertionError((where, actual, expected))


def exhaustive():
    # Every unit-step endpoint pair from just beyond either end, plus None.
    # The two single-dot masks convert to the same count.
    for n in range(5):
        endpoints = (None,) + tuple(range(-n - 1, n + 2))
        requests = tuple(product(endpoints, repeat=2))
        for rows in product((0, 1, 2, (1 << 144) - 1), repeat=n):
            yield "ink", rows, requests


def boundaries():
    huge = 10 ** 60
    for kind in ("tabs", "packets", "ink"):
        yield kind, (), ()
        yield kind, (), ((None, None), (-huge, huge))
    yield "ink", (1, 2), ()
    yield "ink", (3, 4), ((1, 1),)
    yield "ink", (3, 4), ((None, -1),)
    yield "ink", (3, 4), ((-huge, huge), (1, 2), (0, 2), (None, None))
    text = ("", "\t", "a\tbb", "01234567\t", "x\r\ty\n\tz", "界\t", "a\v\tb", "\0\t")
    packets = tuple(i.to_bytes(4, "little") + b"\x00\x80\xff\x7f\xff\xff\xff\xff"
                    for i in range(64))
    for n in (7, 8, 15, 16, 31, 32, 33, 47, 48, 49, 64):
        for kind, rows in (("tabs", (text * 8)[:n]), ("packets", packets[:n]),
                           ("packets", (packets[:2] * 32)[:n])):
            yield kind, rows, ((0, 1), (1, n - 1), (n - 1, n))
            yield kind, rows, ((n - 1, n), (0, 1), (1, n - 1))
            yield kind, rows, ((None, None), (2, -1), (2 - n, n - 1),
                               (-huge, huge), (n, 0), (None, 0), (1, 4))
            yield kind, rows, ((5, n), (0, 3), (2, 6), (2, 4))


def stripe(index, bands):
    # Nine cells choose a left or right dot. Repeat the motif in up to eight bands.
    motif = sum(1 << (2 * j + ((index >> j) & 1)) for j in range(9))
    return sum(motif << (18 * b) for b in range(bands))


def crops(bands, defect):
    width = 192
    rows = [stripe(i, bands[i % len(bands)]) for i in range(2 * width - 1)]
    if defect:
        rows[width - 1] ^= 1
    if len(set(rows)) != len(rows) or max(rows).bit_length() > 144:
        raise AssertionError("scanline construction")
    order = tuple(range(0, width, 2)) + tuple(range(width - 1, 0, -2))
    return "ink", tuple(rows), tuple((i, i + width) for i in order)


def periodic_demo(payload):
    """Only for a single fully covered ink span with positive-length in-range crops."""
    _, rows, requests = payload
    block = tuple(map(int.bit_count, rows))
    # Longest proper prefix that is also a suffix, via the prefix function.
    border = [0] * len(block)
    for i in range(1, len(block)):
        k = border[i - 1]
        while k and block[i] != block[k]:
            k = border[k - 1]
        if block[i] == block[k]:
            k += 1
        border[i] = k
    period = len(block) - border[-1]
    table = {}
    reply = []
    for a, b in requests:
        key = (a % period, b - a)
        if key not in table:
            table[key] = block[a:b]
        reply.append(table[key])
    return tuple(reply), period


def slots(answers):
    # Count each live inner tuple once, including value-equal but separate tuples.
    unique = {id(window): window for window in answers}
    return sum(map(len, unique.values()))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage  audit.py trial.py improved.py")
    direct = load("original", sys.argv[1]).direct
    improved = load("proposal", sys.argv[2]).improved
    saved = []
    requests = 0

    def check(name, payload, demonstrate=False):
        nonlocal requests
        expected = reference(payload)
        replies = [direct(payload), improved(payload)]
        exact(replies[0], expected, name + " direct")
        exact(replies[1], expected, name + " improved")
        requests += len(expected)
        if demonstrate:
            demo, period = periodic_demo(payload)
            exact(demo, expected, name + " periodic")
            replies.append(demo)
            print(name, len(payload[1]), "rows,", len(expected), "windows,",
                  len(set(expected)), "distinct answers, period", period,
                  "inner slots direct/improved/demo", *(slots(r) for r in replies))
        saved.append((name, expected, replies))

    for name, jobs in (("exhaustive", exhaustive()), ("boundaries", boundaries())):
        start = len(saved)
        for i, payload in enumerate(jobs):
            check(f"{name} {i} {payload[0]}", payload)
        print(name, len(saved) - start, "batches")
    check("constant", crops((8,), False), True)
    check("four bands", crops((8, 6, 7, 5), False), True)
    check("one changed dot", crops((8,), True), True)
    for name, expected, replies in saved:
        for i, reply in enumerate(replies):
            exact(reply, expected, f"retained {name} reply {i}")
    print("PASS", len(saved), "batches,", requests, "requests,",
          sum(len(row[2]) for row in saved), "retained replies rechecked")


if __name__ == "__main__":
    main()

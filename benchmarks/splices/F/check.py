"""Standalone synthetic checks for byte-splice validation."""

from operator import add
from random import Random

from validate import summary_bytes, validate


def require(ok):
    if not ok:
        raise AssertionError("unexpected result")


def reject(arg, error=ValueError, fn=validate):
    try:
        fn(arg)
    except error:
        return
    raise AssertionError(f"{fn.__name__} accepted invalid input")


class Offset(int):
    pass


class Blob(bytes):
    def __repr__(self):
        raise AssertionError("subclass formatted before validation")


class Record(tuple):
    pass


def summaries():
    largest = (1 << 128) - 1
    nested = ((((None, True, False, largest, -largest, bytes(range(128))),),),)
    half = (None,) * 32
    for good in (nested, (half, half), (), ((),) * 64, b"'\\\0\xff", (1,)):
        raw = summary_bytes(good)
        require(type(raw) is bytes and raw == ascii(good).encode("ascii"))
    example = (None, True, 1, -7, b"\0\n\\\xff", ())
    require(summary_bytes(example) == br"(None, True, 1, -7, b'\x00\n\\\xff', ())")
    require(summary_bytes((True, (False,))) != summary_bytes((1, (0,))))
    for bad in (largest + 1, -largest - 1, b"x" * 129, (nested,),
                (half, half, 0), ((),) * 65):
        reject(bad, ValueError, summary_bytes)
    for bad in (1.0, "x", [], {}, bytearray(), iter(()), (Offset(0),),
                (Blob(),), Record((1,))):
        reject(bad, TypeError, summary_bytes)


class Scan:
    __hash__ = None

    def __call__(self, data):
        require(type(data) is bytes)
        return len(data), data[:4], data[-4:], (data.count(b"\r\n"), b"\xff" in data, None)


class Merge:
    __hash__ = None

    def __call__(self, a, b):
        border = a[2].endswith(b"\r") and b[1].startswith(b"\n")
        counts = a[3][0] + b[3][0] + border, a[3][1] or b[3][1], None
        return a[0] + b[0], (a[1] + b[1])[:4], (a[2] + b[2])[-4:], counts


def replay(seed):
    rng = Random(seed)
    body = bytes(range(256)) * 96
    edits = [(0, 0, body), (0, 2, b"\r"), (1, 1, b"\n"), (1, 2, b"")]
    n = len(body) - 1
    while len(edits) < 47:
        start = rng.randrange(n + 1)
        stop = min(n, start + rng.randrange(16))
        data = rng.randbytes(rng.randrange(16))
        edits.append((start, stop, data))
        n += len(data) - (stop - start)
    edits.append((0, n, b""))

    # Independent replay by mutable slice assignment.
    buf = bytearray()
    expected = [(0, b"", b"", (0, False, None))]
    for start, stop, data in edits:
        buf[start:stop] = data
        count = buf.count(b"\r\n")
        flags = count, 255 in buf, None
        expected.append((len(buf), bytes(buf[:4]), bytes(buf[-4:]), flags))
    saved = edits.copy()
    got = validate((b"", Scan(), Merge(), edits))
    require(type(got) is list and ascii(got) == ascii(expected) and edits == saved)
    require(validate((b"", lambda d: None, lambda a, b: None, edits)) == [None] * 49)


def sized(total, count):
    n, r = divmod(total, count + 1)
    edits = [(n, n, b"x"), (n, n + 1, b""), (0, 1, b"z")]
    edits += [(0, 0, b"")] * (count - 4)
    edits.append((0, 1, b"p" * r))
    return b"x" * n, len, add, edits


def limits():
    for total, count in ((1_000_000, 48), (20_000_000, 128)):
        initial, _, _, edits = sized(total, count)
        volume = 0

        def scan(data):
            nonlocal volume
            volume += len(data)
            return len(data)

        n, r = divmod(total, count + 1)
        want = [n, n + 1] + [n] * (count - 2) + [n + r - 1]
        require(validate((initial, scan, add, edits)) == want)
        require(sum(want) == total and volume <= 4 * total + 8192)
    for total, count in ((999_999, 48), (20_000_001, 128), (1_500_000, 47), (1_500_000, 129)):
        reject(sized(total, count))

    limit = 512 * 1024
    block = b"x" * limit
    tail = [(0, 0, b"")] * 45
    page = [(0, 0, block), (0, 1, b"a"), (0, limit, b"")] + tail
    require(validate((b"", len, add, page)) == [0, limit, limit] + [0] * 46)
    full = [(0, 1, b""), (0, 0, b"x"), (0, 1, b"a"), (0, limit, b"")] + tail[1:]
    require(validate((block, len, add, full))[0] == limit)
    reject((block + b"x", len, add, full))
    reject((b"", len, add, [(0, 0, block + b"x")] + page[1:]))
    reject((b"", len, add, [page[0], (0, 1, b"xx"), (0, limit + 1, b"")] + tail))


def malformed():
    initial = b"a" * 24_000
    steps = [(1, 1, b"x"), (2, 3, b""), (4, 5, b"z")] + [(0, 0, b"")] * 45
    case = initial, len, add, steps
    reject(list(case), TypeError)
    reject(Record(case), TypeError)
    reject(case[:3])
    reject((Blob(initial), len, add, steps), TypeError)
    reject((initial, len, add, tuple(steps)), TypeError)
    reject((initial, None, add, steps), TypeError)
    reject((initial, len, None, steps), TypeError)
    for i in range(3):
        changed = steps.copy()
        changed[i] = (0, 0, b"")
        reject((initial, len, add, changed))
    for edit in ([0, 0, b""], Record(steps[0]), (False, 0, b""), (0, True, b""),
                 (Offset(0), 0, b""), (0, 0, Blob()), (0, 0, bytearray())):
        reject((initial, len, add, steps[:-1] + [edit]), TypeError)
    for edit in ((0, 1), (-1, 0, b""), (1, 0, b""), (0, 24_001, b""), (0, 1 << 256, b"")):
        reject((initial, len, add, steps[:-1] + [edit]))


def counterexamples():
    initial, _, _, steps = sized(1_000_000, 48)

    def tagged(data):
        return len(data), False

    def wrong_group(a, b):
        # For three single bytes only the right grouping has the wrong flag.
        return a[0] + b[0], 0 if (a[0], b[0]) == (1, 2) else False

    def wrong_prefix(a, b):
        # A prefix operation hides the bad middle pair in both final answers.
        return b"Z" if (a, b) == (b"\xff", b"A") else a or b

    def alternating(n):
        nonlocal turn
        if n < len(initial):
            return n, False
        turn = not turn
        return n, False if turn else 0

    turn = False
    reject((initial, lambda d: alternating(len(d)), lambda a, b: (a[0] + b[0], False), steps))
    reject((initial, tagged, lambda a, b: alternating(a[0] + b[0]), steps))
    reject((initial, tagged, wrong_group, steps))
    reject((initial, lambda d: d[:1], wrong_prefix, steps))
    reject((initial, len, lambda a, b: 0 if not a else a + b, steps))
    reject((initial, len, lambda a, b: 0 if not b else a + b, steps))
    reject((initial, Scan(), lambda a, b: Merge()(b, a), steps))
    reject((initial, lambda d: [] if b"\x80" in d else len(d), add, steps), TypeError)
    reject((initial, len, lambda a, b: (1.0,), steps), TypeError)


if __name__ == "__main__":
    summaries()
    replay(1)
    replay(2)
    limits()
    malformed()
    counterexamples()
    print("OK. Ordered rescans, summary encoding, bounds and law violations checked.")

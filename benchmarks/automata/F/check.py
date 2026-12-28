"""Standalone synthetic checks for complete finite-state replay."""

from random import Random

from validate import reference, validate

LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def require(condition):
    if not condition:
        raise AssertionError("unexpected result")


def reject(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"{fn.__name__} accepted invalid input")


def pair(actual, expected):
    require(type(actual) is tuple and len(actual) == 2)
    require(all(type(x) is int for x in actual) and actual == expected)


def replay(sample, expected):
    saved = sample[3].copy()
    got = validate(sample)
    require(sample[3] == saved and type(got) is list and len(got) == len(expected))
    for row, want in zip(got, expected):
        pair(row, want)


def source_costs():
    # Three distinguished bytes. All others preserve state and add zero.
    moves = {0: (1, 2, 0), 255: (2, 1, 0)}
    prices = {0: (HIGH, -7, 13), 255: (LOW, 19, -23), 128: (HIGH, LOW, -5)}
    t = tuple(tuple(moves.get(b, (s, s, s))[s] for b in range(256)) for s in range(3))
    c = tuple(tuple(prices.get(b, (0, 0, 0))[s] for b in range(256)) for s in range(3))
    a, b, x = b"\x00", b"\xff", b"\x80"
    for data, answers in (
        (b"", ((0, 0), (1, 0), (2, 0))),
        (a + b, ((1, HIGH + 19), (0, -30), (2, LOW + 13))),
        (b + a, ((0, LOW + 13), (2, 12), (1, HIGH - 23))),
        (x + x, ((0, 2 * HIGH), (1, 2 * LOW), (2, -10))),
    ):
        for state, want in enumerate(answers):
            pair(reference(data, t, c, state), want)

    edits = [(1, 1, b), (0, 2, b + a), (0, 2, a + x + x), (0, 1, b""),
             (0, 2, b""), (0, 0, b), (1, 1, b""), (1, 1, b"\x01" * 40960)]
    edits.extend((1, 2, bytes([j])) for j in range(2, 50))
    expected = [(1, HIGH), (1, HIGH + 19), (0, LOW + 13), (1, HIGH + 2 * LOW),
                (0, 2 * HIGH), (0, 0)] + [(2, LOW)] * 51
    replay((a, t, c, edits), expected)


def backwards(seed):
    rng = Random(seed)
    for n in (1, 5, 16):
        t = tuple(tuple(rng.randrange(n) for _ in range(256)) for _ in range(n))
        c = tuple(tuple(rng.randint(LOW, HIGH) for _ in range(256)) for _ in range(n))
        data = bytes(range(256)) + rng.randbytes(40)
        # Prepend one byte at a time to a known suffix, for all start states.
        suffix = [(s, 0) for s in range(n)]
        for b in reversed(data):
            after = [suffix[row[b]] for row in t]
            suffix = [(end, score + row[b]) for (end, score), row in zip(after, c)]
        for state, want in enumerate(suffix):
            pair(reference(data, t, c, state), want)


def binary_edits(seed):
    # State 15 means the previous byte was FF. Each FF 00 pair earns a bonus.
    rng = Random(seed)
    row = tuple(b % 15 for b in range(255)) + (15,)
    t = (row,) * 16
    c = tuple(tuple(b - 128 + (501 if s == 15 and b == 0 else 0)
                    for b in range(256)) for s in range(16))

    def answer(buf):
        end = 15 if buf[-1] == 255 else buf[-1] % 15
        return end, sum(buf) - 128 * len(buf) + 501 * buf.count(b"\xff\x00")

    initial = rng.randbytes(38_000)
    buf = bytearray(initial)
    expected = [answer(buf)]
    edits = []
    for i in range(56):
        if i == 0:
            change = (len(buf), len(buf), b"\xff")
        elif i == 1:
            change = (len(buf), len(buf), b"\x00")
        elif i == 2:
            change = (0, 2, b"\x80")
        elif i == 55:
            change = (0, len(buf), b"")
        else:
            start = rng.randrange(len(buf) + 1)
            change = (start, min(len(buf), start + rng.randrange(16)), rng.randbytes(rng.randrange(16)))
        edits.append(change)
        start, stop, data = change
        buf[start:stop] = data
        expected.append(answer(buf) if buf else (0, 0))
    replay((initial, t, c, edits), expected)


def sized(total, count):
    n, r = divmod(total, count + 1)
    t = ((1,) * 256, (0,) * 256)
    c = (tuple(LOW + b for b in range(255)) + (HIGH,),) * 2
    edits = [(n, n, b"\xff"), (n, n + 1, b"")]
    edits.extend((0, 1, bytes([j])) for j in range(1, count - 2))
    edits.append((0, 1, bytes(r)))
    return bytes(n), t, c, edits


def bounds():
    for total, count in ((2_000_000, 56), (12_000_000, 104)):
        n, r = divmod(total, count + 1)
        last = n + r - 1
        expected = [(n % 2, n * LOW), ((n + 1) % 2, n * LOW + HIGH)]
        expected.extend((n % 2, n * LOW + j) for j in range(count - 2))
        expected.append((last % 2, last * LOW))
        replay(sized(total, count), expected)
    for total, count in ((1_999_999, 56), (12_000_001, 104), (2_500_000, 55), (2_500_000, 105)):
        reject(ValueError, validate, sized(total, count))

    m = 256 * 1024
    block = bytes(m)
    t, c = ((0,) * 256,), (tuple(range(256)),)
    pair(reference(block + b"\xff", t, c), (0, 255))
    edits = [(0, 0, block)] + [(0, 1, bytes([j])) for j in range(1, 8)]
    edits += [(0, m, b""), (0, 0, b"\x01")] + [(0, 1, bytes([j])) for j in range(2, 47)]
    edits.append((0, 1, b""))
    expected = [(0, j) for j in (0, *range(8), 0, *range(1, 47), 0)]
    replay((b"", t, c, edits), expected)
    replay((block, t, c, edits[1:] + edits[:1]), expected[1:] + expected[1:2])
    reject(ValueError, validate, (block + b"x", t, c, [(0, 2, b"a")] + edits[2:] + edits[:1]))
    reject(ValueError, validate, (b"", t, c, [(0, 0, block + b"x")] + edits[1:]))
    too_long = edits[:7] + [(0, 1, b"xx"), (0, m + 1, b"")] + edits[9:]
    reject(ValueError, validate, (b"", t, c, too_long))


class Index(int):
    pass


class Row(tuple):
    pass


class Data(bytes):
    pass


def malformed():
    doc = bytes(40_000)
    row = (0,) * 256
    table = (row,) * 16
    edits = [(1, 1, b"x"), (2, 3, b""), (4, 5, b"y")] + [(0, 0, b"")] * 53
    case = doc, table, table, edits
    reject(TypeError, validate, list(case))
    reject(TypeError, validate, Row(case))
    reject(ValueError, validate, case[:-1])
    reject(TypeError, validate, (Data(doc), *case[1:]))
    reject(TypeError, validate, (*case[:3], tuple(edits)))
    reject(TypeError, reference, Data(doc), table, table)
    for i in (True, Index(1), 1.0):
        reject(TypeError, reference, b"", table, table, i)
    for i in (-1, 16):
        reject(ValueError, reference, b"", table, table, i)
    for i in range(3):
        altered = edits.copy()
        altered[i] = (0, 0, b"")
        reject(ValueError, validate, (*case[:3], altered))
    for bad in ([0, 0, b""], Row(edits[0]), (False, 0, b""), (0, True, b""),
                (Index(0), 0, b""), (0, 0, Data()), (0, 0, bytearray())):
        reject(TypeError, validate, (*case[:3], edits[:-1] + [bad]))
    for bad in ((0, 1), (-1, 0, b""), (1, 0, b""), (0, 1 << 75, b"")):
        reject(ValueError, validate, (*case[:3], edits[:-1] + [bad]))
    reject(ValueError, validate, (*case[:3], edits[:-2] + [(0, len(doc), b""), (0, 1, b"")]))

    def invalid(t, c, error=ValueError):
        reject(error, reference, b"", t, c)
        reject(error, validate, (doc, t, c, edits))

    invalid((), ())
    invalid(table + (row,), table + (row,))
    invalid(table, table[:-1])
    for bad in (list(table), Row(table), table[:-1] + (Row(row),), table[:-1] + (list(row),)):
        invalid(bad, table, TypeError)
        invalid(table, bad, TypeError)
    for bad in (row[:-1], row + (0,)):
        invalid(table[:-1] + (bad,), table)
        invalid(table, table[:-1] + (bad,))
    # The final cell is never reached from the initial state.
    for x in (-1, 16, LOW - 1, HIGH + 1, True, Index(0), 1.0):
        bad = table[:-1] + (row[:-1] + (x,),)
        if type(x) is not int:
            invalid(bad, table, TypeError)
            invalid(table, bad, TypeError)
        elif x in (-1, 16):
            invalid(bad, table)
        else:
            invalid(table, bad)


if __name__ == "__main__":
    source_costs()
    for seed in (1, 2):
        backwards(seed)
        binary_edits(seed)
    bounds()
    malformed()
    print("OK. Full replay, start states, source costs, size limits and invalid inputs.")

"""Untimed checks. Run python -IBS stress.py [path/to/_fanout.EXT.so].

Without an extension, exercise the tests against a selective Python model.
All valid answers are checked separately by eager, stable two-key sorting.
"""
import gc
import importlib.util
import signal
import sys
from collections import Counter
from itertools import groupby
from operator import itemgetter
from pathlib import Path


def reader(source):
    if type(source) is int:
        if source < 0:
            raise ValueError
    elif not callable(source):
        raise TypeError
    seen = None

    def read(row):
        nonlocal seen
        if type(source) is int:
            if type(row) is not tuple:
                raise TypeError
            key = row[source]
        else:
            key = source(row)
        if type(key) not in (int, bytes, str) or (seen and type(key) is not seen):
            raise TypeError
        seen = type(key)
        return key

    return read


def model(rows, primary, secondary, limit=None):
    """Self-check target only. Keep callback state out of the eager oracle."""
    if type(rows) is not tuple:
        raise TypeError
    first, second = reader(primary), reader(secondary)
    if limit is not None:
        if type(limit) is not int:
            raise TypeError
        if limit < 0:
            raise ValueError
    k = len(rows) if limit is None else min(limit, len(rows))
    if not k or len(rows) < 2:
        return rows[:k]
    out = []
    by_first = sorted((first(row), i) for i, row in enumerate(rows))
    for _, group in groupby(by_first, itemgetter(0)):
        block = [rows[i] for _, i in group]
        if len(block) > 1:
            block.sort(key=second)
        out.extend(block[:k - len(out)])
        if len(out) == k:
            break
    return tuple(out)


def same(actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError("wrong return type or length")
    for i, (a, b) in enumerate(zip(actual, expected)):
        if a is not b:
            raise AssertionError(f"wrong row identity at position {i}")


def raises(error, fn, *args, **kwargs):
    expected = error if isinstance(error, type) else type(error)
    try:
        fn(*args, **kwargs)
    except expected as exc:
        if expected is not error and exc is not error:
            raise AssertionError("replacement exception") from exc
        exc.__traceback__ = None
    else:
        raise AssertionError(f"expected {expected.__name__}")


class Opaque:
    __slots__ = ("keys",)

    def __init__(self, keys):
        self.keys = keys

    def __eq__(self, other):
        raise AssertionError("row or payload compared")

    __lt__ = __eq__


def exercise(rank, label, pairs, limits, modes=(0, 1, 2, 3)):
    # Exact tuples with an unorderable payload. Each source can independently
    # be a field or a callback. Count observed positions, not just totals.
    rows = tuple((a, Opaque(None), b, i) for i, (a, b) in enumerate(pairs))
    n = len(rows)
    eager = tuple(sorted(rows, key=lambda r: (r[0], r[2])))
    freq = Counter(r[0] for r in rows)
    cases = 0
    for k in limits:
        expected = eager[:k]
        active = bool(expected) and n > 1
        first_work = bytes([int(active)]) * n
        second_work = bytes(active and freq[r[0]] > 1 and r[0] <= expected[-1][0]
                            for r in rows)
        for mode in modes:
            p = bytearray(n)
            s = bytearray(n)

            def primary(row):
                p[row[3]] += 1
                return row[0]

            def secondary(row):
                s[row[3]] += 1
                return row[2]

            try:
                a, b = (primary if mode & 1 else 0), (secondary if mode & 2 else 2)
                if mode & 1:
                    result = rank(rows=rows, secondary=b, limit=k, primary=a)
                else:
                    result = rank(rows, a, b, k)
                same(result, expected)
                if mode & 1 and p != first_work:
                    raise AssertionError("primary coverage")
                if mode & 2 and s != second_work:
                    raise AssertionError("secondary coverage")
            except Exception as exc:
                raise AssertionError((label, n, k, mode)) from exc
            cases += 1
    return cases


HUGE = 1 << 400
EDGE = (-(1 << 63), -1, 0, (1 << 63) - 1, 1, -(1 << 32), 1 << 32)
TEXT = ("", "z", "a", "a\0", "a\0a", "é", "e\u0301", "Ω", "中", "\udfff",
        "\U00010000", "\U0010ffff", "a" * 96 + "ñ", "a" * 96 + "中")
BLOB = (b"", b"\0", b"\0\xff", b"a", b"a\0", b"\x80", b"\xff", b"a" * 96 + b"\x01")


def matrix(rank):
    cases = 0
    for n in (0, 1, 2, 3, 4, 63, 64, 65, 127, 128, 129, 255, 256, 257, 260, 261, 513):
        limits = sorted({0, 1, 2, 16, 63, 64, 65, n // 4, n // 4 + 1,
                         max(0, n - 1), n, n + 1, HUGE}) + [None]
        cases += exercise(rank, "stable", ((0, 0) for _ in range(n)), limits)
        cases += exercise(rank, "unique", ((-i, i) for i in range(n)), limits)
        cases += exercise(rank, "moving cutoff",
                          ((-i // 37, (n - i) % 9) for i in range(n)), limits)
        cases += exercise(rank, "mixed groups",
                          (((31 * i + 7) % 89, i % 3) for i in range(n)), limits)
        for left, right in ((EDGE, EDGE), (TEXT, BLOB), (BLOB, TEXT)):
            pairs = ((left[i % len(left)], right[(5 * i) % len(right)]) for i in range(n))
            cases += exercise(rank, type(left[0]).__name__, pairs, limits)

    # Shift from machine integers to arbitrary precision during collection,
    # in the discarded tail and during refinement of an oversized cutoff tie.
    for pos in (0, 63, 64, 65, 255, 256):
        for big in (-(1 << 63) - 1, 1 << 63, -HUGE, HUGE):
            keys = [big if i == pos else EDGE[i % len(EDGE)] for i in range(257)]
            for pairs in (zip(keys, range(257)), ((0, v) for v in keys)):
                cases += exercise(rank, f"overflow {pos} {big}", pairs, (1, 64, 65, None))

    # A narrow prefix can hide wide values. Conversely the first distinct
    # values may be followed by one large tie strictly below the whole prefix.
    for cut in (63, 64, 65):
        for keys in (
            [0] * cut + [-(i << 44) for i in range(513 - cut)],
            list(range(cut)) + [-1] * (513 - cut),
            [1 << 62] * cut + ([-(1 << 63), (1 << 63) - 1] * 257)[:513 - cut],
            ["x"] * cut + (list(TEXT) * 33)[:513 - cut],
        ):
            pairs = ((v, -i % 41) for i, v in enumerate(keys))
            cases += exercise(rank, f"prefix {cut}", pairs, (1, 64, 65, 128, 129, None))

    # Inclusive widths immediately around single- and double-byte boundaries.
    for width in (255, 256, 257, 65535, 65536, 65537):
        for low in (-(1 << 63), (1 << 63) - width):
            keys = [low + (73 * i) % width for i in range(512)] + [low + width - 1]
            pairs = ((x, i % 7) for i, x in enumerate(keys))
            cases += exercise(rank, f"span {low} {width}", pairs, (64, 65, 128, 129, None))

    for n in (4095, 4096, 4097, 8193):
        limits = (1, 64, 65, n // 4, n // 4 + 1, None)
        for width in (1, 64, 65):
            pairs = (((73 * i) % width, (n - i) % 137) for i in range(n))
            cases += exercise(rank, f"width {width}", pairs, limits, (0, 3))
    return cases


def contract(rank):
    class Tuples(tuple):
        pass

    class Number(int):
        pass

    class Text(str):
        pass

    class Blob(bytes):
        pass

    rows = ((1, 2), (1, 1))
    for bad in (list(rows), iter(rows), Tuples(rows), None):
        raises(TypeError, rank, bad, 0, 1, 0)
    for bad in (True, 0.0, Number(1), "0", [], object()):
        raises(TypeError, rank, rows, 0, 1, bad)
        raises(TypeError, rank, (), bad, 1)
        raises(TypeError, rank, (), 0, bad)
    for bad in (-1, -HUGE):
        raises(ValueError, rank, (), 0, 1, bad)
        raises(ValueError, rank, (), bad, 1)
        raises(ValueError, rank, (), 0, bad, 0)
    raises(TypeError, rank, rows, None, 1)
    raises(TypeError, rank, rows, 0)
    raises(TypeError, rank, rows, 0, 1, 2, 3)
    raises(TypeError, rank, rows, 0, 1, limit=1, extra=2)
    raises(TypeError, rank, rows, 0, 1, primary=0)
    for bad in (2, HUGE):
        raises(IndexError, rank, rows, bad, 1)
        raises(IndexError, rank, rows, 0, bad, 1)
    for bad in (Tuples((1, 2)), [1, 2], None):
        raises(TypeError, rank, (bad, bad), 0, 1)
        raises(TypeError, rank, (bad, bad), lambda r: 0, 1)
    for bad in (False, 1.0, Number(1), None, b"mixed", "mixed"):
        raises(TypeError, rank, ((1, 2), (bad, 3)), 0, 1)
        raises(TypeError, rank, ((1, 2), (1, bad)), 0, 1)
        raises(TypeError, rank, rows, lambda r: bad if r[1] == 2 else 1, 1)
    for bad in (False, 1.0, Number(1), Text("bad"), Blob(b"bad")):
        raises(TypeError, rank, rows, lambda r: bad, 1)
        raises(TypeError, rank, rows, 0, lambda r: bad)
    raises(TypeError, rank, ((1, 2), (1, 1), (2, ""), (2, "x")), 0, 1)

    # Never touch a missing secondary field on a singleton or irrelevant tie.
    short = ((2,), (1,), (2,))
    same(rank(short, 0, HUGE, limit=1), short[1:2])
    same(rank(rows[:1], HUGE, HUGE), rows[:1])
    same(rank(rows, HUGE, HUGE, limit=0), ())
    left, right = tuple([1, 2]), tuple([1, 2])
    aliases = (left, right, right, left)
    same(rank(aliases, 0, 1), aliases)
    opaque = tuple(Opaque((i % 3, i % 7)) for i in range(257))
    same(rank(opaque, lambda r: r.keys[0], lambda r: r.keys[1], 65),
         tuple(sorted(opaque, key=lambda r: r.keys)[:65]))


def cleanup(rank):
    class Failure(Exception):
        pass

    # Pin dynamic, non-small keys and inspect ownership on every exit path.
    first_key = int("9876543210123456789")
    second_key = bytes(bytearray(b"not interned"))
    rows = tuple((i,) for i in range(257))
    error = Failure()
    counts = [0, 0]

    def read(side, key):
        counts[side] += 1
        if side == fail and counts[side] == at:
            raise error
        return key

    def first(row):
        return read(0, first_key)

    def second(row):
        return read(1, second_key)

    watch = (rows, *rows, first, second, first_key, second_key, error)

    def refs():
        gc.collect()
        return tuple(map(sys.getrefcount, watch))

    before = refs()
    for k in (1, 64, 65, None):
        for fail in (0, 1, None):
            for at in (1, 64, 65, len(rows)):
                counts[:] = (0, 0)
                if fail is None:
                    same(rank(rows, first, second, k), rows[:k])
                    break
                raises(error, rank, rows, first, second, k)
                if counts[fail] != at:
                    raise AssertionError("callback continued after error")
        if refs() != before:
            raise AssertionError(f"reference imbalance at limit {k}")


def reentry(rank):
    rows = ((1, 0), (0, 1))

    def nested(row):
        same(rank(rows, 0, 1, 1), rows[1:])
        return row[0]

    def recursive(row):
        return rank(rows, recursive, 1)

    same(rank(rows, nested, 1), rows[::-1])
    depth = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(80)
        raises(RecursionError, rank, rows, recursive, 1)
    finally:
        sys.setrecursionlimit(depth)
    same(rank(rows, 0, 1), rows[::-1])


def interruption(rank):
    # Synchronous delivery tests Python callback interruption and unwind.
    # It cannot test latency while native code runs without callbacks.
    if not hasattr(signal, "pthread_sigmask"):
        return "skipped"
    if signal.SIGINT in signal.pthread_sigmask(signal.SIG_BLOCK, ()):
        return "blocked"
    rows = tuple((0, i) for i in range(4097))

    def stop(signum, frame):
        raise KeyboardInterrupt

    def interrupt(row):
        if row[1] == 4095:
            signal.raise_signal(signal.SIGINT)
        return 0

    previous = signal.signal(signal.SIGINT, stop)
    try:
        raises(KeyboardInterrupt, rank, rows, interrupt, 1, 64)
        raises(KeyboardInterrupt, rank, rows, 0, interrupt, 65)
    finally:
        signal.signal(signal.SIGINT, previous)
    same(rank(rows, 0, 1, 64), rows[:64])
    return "passed"


def main():
    name, rank = "offline model", model
    if len(sys.argv) == 2:
        path = Path(sys.argv[1]).resolve(strict=True)
        name = "_frontier" if path.name.startswith("_frontier.") else "_fanout"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rank = module.rank
    elif len(sys.argv) != 1:
        raise SystemExit(__doc__)
    cases = matrix(rank)
    contract(rank)
    cleanup(rank)
    reentry(rank)
    status = interruption(rank)
    print(f"{name}: {cases} matrix cases passed, contract/cleanup/reentry passed, SIGINT {status}")


if __name__ == "__main__":
    main()

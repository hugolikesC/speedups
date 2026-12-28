"""Compare interleaved editors with a complete byte-by-byte table walk."""

import gc
from pathlib import Path
from random import Random
import sys
import weakref


class Scanner:
    __hash__ = None

    def __init__(self, n, rng, rotate):
        self.states = n
        self.transitions = tuple(
            tuple((s + b) % n if rotate else rng.randrange(n) for b in range(256))
            for s in range(n))
        self.costs = tuple(
            tuple(rng.choice((-2**31, 2**31 - 1, s - b, rng.randrange(-300, 301)))
                  for b in range(256)) for s in range(n))
        self.table = tuple(tuple(zip(t, c)) for t, c in zip(self.transitions, self.costs))

    def __call__(self, data, s, /):
        assert type(data) is bytes and type(s) is int and 0 <= s < self.states
        score = 0
        for b in data:
            s, cost = self.table[s][b]
            score += cost
        return s, score

    def scan(self, data, /):
        return tuple(self(data, s) for s in range(self.states))

    def merge(self, left, right, /):
        return tuple((right[s][0], score + right[s][1]) for s, score in left)

    def reference(self, data):
        s = total = 0
        for byte in data:
            total += self.costs[s][byte]
            s = self.transitions[s][byte]
        return s, total


def equal(actual, expected):
    assert type(actual) is tuple and len(actual) == 2
    assert all(type(x) is int for x in actual) and actual == expected


def run(make, seed, rotate):
    rng = Random(seed)
    streams, saved = [], []
    for n in (1, 3, 16):
        op = Scanner(n, rng, rotate)
        data = bytes(range(256)) * 49
        engine = make(data, op.scan, op.merge, op, n)
        equal(engine.value(), op.reference(data))
        streams.append([op, engine, data])

    for turn in range(105):
        for row in streams:
            op, engine, raw = row
            size = len(raw)
            i = rng.randrange(size + 1)
            j = min(size, i + rng.randrange(80))
            patch = rng.randbytes(rng.randrange(80))
            if turn < 21:
                i, j, patch = 0, 1, bytes([turn % 7])
            elif turn == 21:
                i, j, patch = 0, 2048, b""
            elif turn % 23 == 0:
                i, j, patch = 0, size, b""
            elif turn % 23 == 1:
                patch = rng.randbytes(9000)
            elif turn % 8 == 3:
                i = j = 0
            elif turn % 8 == 4:
                i = j = size
            elif turn % 8 == 5:
                i = j = size // 2
            elif turn % 8 == 6:
                patch = raw[i:j]
            elif turn % 8 == 7:
                i, j = sorted((i, rng.randrange(size + 1)))
            row[2] = raw[:i] + patch + raw[j:]
            expected = op.reference(row[2])
            result = engine.replace(i, j, patch)
            equal(result, expected)
            equal(engine.value(), expected)
            equal(engine.value(), expected)
            saved.append((result, expected))
    del engine, streams, row
    for pair, expected in saved:
        equal(pair, expected)


def release(make):
    if sys.implementation.name != "cpython":
        return
    enabled = gc.isenabled()
    gc.disable()
    try:
        for n in (1, 16):
            op = Scanner(n, Random(1), True)
            raw = bytes(range(256)) * 64
            before = sys.getrefcount(raw)
            e = make(raw, op.scan, op.merge, op, n)
            refs = weakref.ref(e), weakref.ref(op)
            for byte in (1, 2, 1, 3, 1):
                e.replace(0, 1, bytes((byte,)))
            equal(e.replace(0, len(raw), b""), (0, 0))
            assert sys.getrefcount(raw) == before
            e.replace(0, 0, raw)
            e.replace(3, 5, b"xyz")
            del e, op
            assert all(ref() is None for ref in refs)
            assert sys.getrefcount(raw) == before
    finally:
        if enabled:
            gc.enable()


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from engine import make

    for seed in (1, 2):
        for rotate in (True, False):
            run(make, seed, rotate)
    release(make)
    print("OK 1260 edits with signed costs, persistent and converging states")


if __name__ == "__main__":
    main()

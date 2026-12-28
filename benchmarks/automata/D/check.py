"""Compare every revision with a fresh source-state table walk."""

import importlib.util
import random
import sys
import weakref
from pathlib import Path


def reference(doc, transitions, costs):
    state = total = 0
    for byte in doc:
        state, total = transitions[state][byte], total + costs[state][byte]
    return state, total


class Scanner:
    __hash__ = None

    def __init__(self, table, costs):
        self.table, self.costs = table, costs

    def __call__(self, buf, state, /):
        assert type(buf) is bytes and type(state) is int
        assert 0 <= state < len(self.table)
        score = 0
        for byte in buf:
            score += self.costs[state][byte]
            state = self.table[state][byte]
        return state, score

    def scan(self, buf, /):
        return tuple(self(buf, state) for state in range(len(self.table)))

    def merge(self, left, right, /):
        return tuple((right[t][0], cost + right[t][1]) for t, cost in left)


def check_pair(pair, expected):
    assert type(pair) is tuple and pair == expected, (pair, expected)
    assert all(type(x) is int for x in pair)


def exercise(make, doc, table, costs, edits):
    step = Scanner(table, costs)
    engine = make(doc, step.scan, step.merge, step, len(table))
    retained = [(engine.value(), reference(doc, table, costs))]
    check_pair(*retained[0])
    for start, stop, data in edits:
        assert 0 <= start <= stop <= len(doc)
        doc = doc[:start] + data + doc[stop:]
        expected = reference(doc, table, costs)
        pair = engine.replace(start, stop, data)
        check_pair(pair, expected)
        check_pair(engine.value(), expected)
        retained.append((pair, expected))
        yield
    refs = weakref.ref(engine), weakref.ref(step)
    del engine, step
    if sys.implementation.name == "cpython":
        assert all(ref() is None for ref in refs)
    for pair, expected in retained:
        check_pair(pair, expected)


def random_case(make, seed, n):
    rng = random.Random(seed)
    trans = tuple(tuple(rng.randrange(n) if seed == 1 else (s + b) % n
                        for b in range(256)) for s in range(n))
    costs = tuple(tuple(rng.randint(-2**31, 2**31 - 1) for _ in range(256))
                  for _ in range(n))
    doc = bytes(range(256)) * 49

    def edits():
        size = len(doc)
        cursor = 0
        for i in range(160):
            if i == 100:
                a, b, data = 0, size, b""
            elif i == 101 or size > 32768:
                a, b, data = 0, size, rng.randbytes(8193)
            elif i % 19 == 0:
                a, b = sorted((rng.randrange(size+1), rng.randrange(size+1)))
                data = rng.randbytes(rng.choice((0, 63, 4097, 8192)))
            else:
                pos = min(size, max(0, cursor + rng.randint(-9, 9)))
                a = rng.choice((0, size, pos, pos, rng.randrange(size+1)))
                b = min(size, a + rng.choice((0, 1, 2, 64, 2049)))
                data = rng.randbytes(rng.choice((0, 1, 2, 127, 512)))
            yield a, b, data
            size += len(data) - (b - a)
            cursor = a + len(data)

    return exercise(make, doc, trans, costs, edits())


def main():
    path = Path(__file__).resolve().with_name("engine.py")
    spec = importlib.util.spec_from_file_location("_cursor_engine", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    make = module.make
    runs = [random_case(make, seed, n) for seed in (1, 2) for n in (1, 2, 7, 16)]

    # Resets, converging paths, hidden state changes and overflowing joins.
    trans = tuple(tuple(0 if b == 0 else s ^ int(b in (33, 255))
                        for b in range(256)) for s in range(2))
    weights = {0: (7, -5), 33: (12, 12), 63: (3, 19), 46: (3, -23), 43: (11, 11)}
    costs = tuple(tuple(weights.get(b, (0, 0))[s] for b in range(256))
                  for s in range(2))
    runs.append(exercise(make, b"?", trans, costs,
                         [(0, 1, b"."), (0, 0, b"\xff"), (0, 2, b"")]))
    runs.append(exercise(make, b"~\0?", trans, costs,
                         [(0, 1, b"!"), (1, 2, b""), (0, 2, b"")]))
    runs.append(exercise(make, b"~"*4094 + b"\0?", trans, costs, [
        (0, 0, b"~"*4096), (0, 0, b"\xff"), (8193, 8193, b"+"),
        (0, 0, b"\xff"), (1, 8194, b"")]))
    runs.append(exercise(make, b"", ((0,)*256,), ((-2**31, 2**31-1)*128,), [
        (0, 0, b""), (0, 0, b"\0"*9), (0, 9, b"\xff"*10000),
        (512, 513, b"\0"), (512, 513, b"\0"), (0, 10000, b"")]))
    count = 0
    while runs:
        for run in runs.copy():
            try:
                next(run)
                count += 1
            except StopIteration:
                runs.remove(run)
    print("Passed", count, "interleaved edits, retained answers and release checks")


if __name__ == "__main__":
    main()

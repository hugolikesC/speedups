"""Whole rescans, an independent byte automaton and adversarial splices."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def same(actual, expected):
    require(type(actual) is tuple and len(actual) == 5 and
            all(type(x) is int and 0 <= x < 2**128 for x in actual) and
            actual == expected, (actual, expected))


def oracle(data):
    mode = 0
    commas, lines = [0, 0], [0, 0]
    for x in data:
        if x == 34:
            mode ^= 1
        elif x == 44:
            commas[mode] += 1
        elif x == 10:
            lines[mode] += 1
    return mode, commas[0], lines[0], commas[1], lines[1]


def check_splits():
    same(merge(scan(b'"'), scan(b",\n")), (1, 0, 0, 1, 1))
    same(merge(scan(b",\n"), scan(b'"')), (1, 1, 1, 0, 0))
    for size in range(5):
        for word in product(b'",\nx', repeat=size):
            data = bytes(word)
            expected = oracle(data)
            same(scan(data), expected)
            index = special(data, scan, merge)
            for i in range(size + 1):
                for j in range(i, size + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    same(merge(merge(a, b), c), expected)
                    same(merge(a, merge(b, c)), expected)
                    for insert in (b"", b'"', b",", b"\n", b"\xff"):
                        same(index.replace(i, j, insert), oracle(data[:i] + insert + data[j:]))
                        same(index.replace(i, i + len(insert), data[i:j]), expected)
    data = bytes(range(256)) + b'\r\n,"wet ""ink""\n\\",\x00'
    for i in range(len(data) + 1):
        same(merge(scan(data[:i]), scan(data[i:])), oracle(data))


class Replay:
    def __init__(self, doc, full=scan, combine=merge):
        self.doc = doc
        self.full = full
        self.engine = special(doc, full, combine)
        self.saved = []
        self.verify(self.engine.value())

    def verify(self, reply):
        expected = self.full(self.doc)
        same(expected, oracle(self.doc))
        same(reply, expected)
        same(self.engine.value(), expected)
        same(self.engine.value(), expected)
        self.saved.append((reply, expected))
        return expected

    def replace(self, start, stop, data):
        require(type(start) is type(stop) is int and 0 <= start <= stop <= len(self.doc)
                and type(data) is bytes, (start, stop))
        self.doc = self.doc[:start] + data + self.doc[stop:]
        return self.verify(self.engine.replace(start, stop, data))

    def retained(self):
        for actual, expected in self.saved:
            same(actual, expected)


def generated(seed):
    (initial, full, combine, edits), = cases(seed).values()
    require(type(initial) is bytes and type(edits) is list and len(edits) == 96, seed)
    run = Replay(initial, full, combine)
    lengths = [len(initial)]
    inside = sum(run.engine.value()[3:])
    kinds = set()
    for t, edit in enumerate(edits, 1):
        start, stop, data = edit
        require(type(edit) is tuple and data != run.doc[start:stop], t)
        kinds.add((start < stop, bool(data)))
        expected = run.replace(*edit)
        lengths.append(len(run.doc))
        cut = (start + stop + t) % (len(run.doc) + 1)
        same(combine(full(run.doc[:cut]), full(run.doc[cut:])), expected)
        require(expected[0] == int(t % 6 in (2, 3)), (seed, t))
        if t % 6 == 0:
            require(expected[:3] == (0, 1284, 321), (seed, t))
            require(sum(expected[3:]) == inside + t // 6, (seed, t))
    run.retained()
    require(len(kinds) == 3 and max(lengths) <= 512 * 1024, kinds)
    require(2**20 <= sum(lengths) <= 2**21, lengths)
    print(f"seed {seed} OK, {len(edits)} edits, {sum(lengths)} total bytes")


def stress(seed):
    rng = Random(seed)
    a, b = Replay(b""), Replay((b'",\n"\x00,' * 137) + bytes(range(256)))
    for i in range(240):
        run = a if i % 2 else b
        n = len(run.doc)
        x = rng.randrange(n + 1)
        y = x + rng.randrange(min(n - x, 48) + 1)
        data = bytes(rng.randrange(256) for _ in range(rng.randrange(65)))
        if i % 17 == 0:
            x, y, data = 0, n, b""
        elif i % 13 == 0:
            x, y, data = 0, n, bytes(range(256)) * 5
        elif i % 7 == 0:
            x, y, data = 0, 0, b'"'
        elif i % 3 == 0:
            data = b'"\n,""' * rng.randrange(12)
        run.replace(x, y, data)
    for run in (a, b):
        # Keep marker order but move their offsets, then cut a relocated quote.
        run.replace(0, len(run.doc), b'a,"b\nc",d')
        run.replace(0, 5, b'foo,bar"\n')
        run.replace(7, 8, b"")
        run.replace(0, 3, b"x" * 35)
        run.replace(35, 36, b'"')
        run.replace(0, len(run.doc), b'""' + b",\n" * 1024)
        run.replace(1, 1, b'"')
        run.replace(1, 2, b"")
        run.replace(0, 4, b'"",\n')
        run.replace(0, 0, b"")
        run.retained()


if __name__ == "__main__":
    check_splits()
    for seed in (1, 2):
        generated(seed)
        stress(seed)
    print("split, retention and interleaved splice checks OK")

"""Differential checks for editor summaries, including every kind of seam."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def oracle(data):
    # A neutral placeholder prevents the two surviving neighbors from pairing.
    rest = data.replace(b"\r\n", b"\0")
    return (len(data), rest.count(b"\r"), rest.count(b"\n"), len(data) - len(rest),
            data[:1] == b"\n", data[-1:] == b"\r", data[-1:] == b"\n")


def same(got, want):
    assert type(got) is tuple and tuple(map(type, got)) == (int, int, int, int, bool, bool, bool)
    assert got == want, (got, want)


def split(data, a, b, read=scan, combine=merge):
    x, y, z = read(data[:a]), read(data[a:b]), read(data[b:])
    want = oracle(data)
    same(read(data), want)
    same(combine(combine(x, y), z), want)
    same(combine(x, combine(y, z)), want)


class Replay:
    def __init__(self, data, read=scan, combine=merge):
        self.doc = data
        self.read = read
        self.engine = special(data, read, combine)
        self.saved = []
        self.verify(self.engine.value())

    def verify(self, reply):
        want = oracle(self.doc)
        same(self.read(self.doc), want)
        same(reply, want)
        same(self.engine.value(), want)
        same(self.engine.value(), want)
        self.saved.append((reply, want))

    def edit(self, a, b, data):
        assert type(a) is type(b) is int and 0 <= a <= b <= len(self.doc)
        assert type(data) is bytes
        self.doc = self.doc[:a] + data + self.doc[b:]
        self.verify(self.engine.replace(a, b, data))

    def finish(self):
        for reply, want in self.saved:
            same(reply, want)


def seams():
    ends = (b"", b"\r", b"\n", b"x")
    spans = ends + tuple(a + b for a, b in product(ends[1:], repeat=2))
    for x, y, z in product(spans, repeat=3):
        split(x + y + z, len(x), len(x) + len(y))
    for left, right, old in product(ends, ends, spans):
        run = Replay(left + old + right)
        p = len(left)
        for new in spans:
            run.edit(p, p + len(old), new)
            run.edit(p, p + len(new), old)
        run.finish()


def moving_gap():
    # Jump across irregular markers in both directions, exhaust the gap,
    # and check every prefix to expose displaced interior line endings.
    run = Replay(b"".join(b"x" * i + b"\r\n\n\r" for i in range(1, 66)))
    run.edit(1, 1, b"\r")
    p = len(run.doc) - 1
    run.edit(p, p, b"\n")
    run.edit(1, 1, b"\r")
    run.edit(2, 2, b"\n" + b"\xff" * 1020 + b"\r")
    run.edit(1024, 1024, b"\n")
    for end in range(len(run.doc), 0, -1):
        run.edit(end - 1, end, b"")
    run.finish()


def stress(seed):
    rng = Random(seed)
    raw = bytes(range(256))
    for i in range(len(raw) + 1):
        split(raw, i, i)
    runs = (Replay(b""), Replay(raw * 17))
    for k in range(640):
        run = runs[k % 2]
        n = len(run.doc)
        a = rng.randrange(n + 1)
        b = rng.randint(a, min(a + 64, n))
        if k % 71 == 0:
            run.edit(0, n, b"")
        elif k % 31 == 0:
            run.edit(a, a, b"\n" + raw * 13 + b"\r")
        elif k % 17 == 0:
            run.edit(a, n, b"")
        else:
            paste = rng.choice((b"", b"\n", b"\r", b"\r\n", b"\n\r", rng.randbytes(32)))
            run.edit(a, b, paste)
        n = len(run.doc)
        i = rng.randrange(n + 1)
        split(run.doc, i, rng.randint(i, n))
        other = runs[1 - k % 2]
        same(other.engine.value(), oracle(other.doc))
    for run in runs:
        run.finish()


def generated(seed):
    samples = cases(seed)
    assert list(samples) == ["mixed-endings"]
    initial, read, combine, edits = samples["mixed-endings"]
    assert type(initial) is bytes and type(edits) is list and 48 <= len(edits) <= 128
    again = cases(seed)["mixed-endings"]
    assert (initial, edits) == (again[0], again[3])
    run = Replay(initial, read, combine)
    lengths = [len(initial)]
    changes = set()
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        a, b, data = edit
        assert len(data) <= 512 * 1024
        changes.add((a < b, bool(data)))
        run.edit(a, b, data)
        split(run.doc, a, a + len(data), read, combine)
        lengths.append(len(run.doc))
    run.finish()
    assert {(False, True), (True, False), (True, True)} <= changes
    assert max(lengths) <= 512 * 1024 and 1_000_000 <= sum(lengths) <= 20_000_000
    print(f"seed {seed} passed, {len(edits)} edits, {sum(lengths):,} bytes across all states")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable the checks")
    seams()
    moving_gap()
    for test_seed in (1, 2):
        stress(test_seed)
        generated(test_seed)

"""Differential checks for arbitrary byte splits, repairs and independent editors."""

from random import Random
from zlib import adler32

from workload import cases, merge, scan, special


_P = 65521


def _equal(got, expected):
    assert type(got) is tuple and len(got) == 2
    assert all(type(x) is int and 0 <= x < 2**128 for x in got)
    assert got == expected, (got, expected)


def _laws():
    # This prefix wraps the low residue to zero, so its offset is -1.
    wrap = b"\xff" * 256 + b"\xf0"
    assert scan(wrap)[1] & 65535 == 0
    large = (bytes(range(256)) * 513)[:2 * _P + 3]
    for data in (b"", b"\x00", b"\xff\x00\x80", wrap, wrap + large, large):
        n = len(data)
        a = (1 + sum(data)) % _P
        b = (n + sum((n - i) * x for i, x in enumerate(data))) % _P
        expected = n, (b << 16) | a
        _equal(scan(data), expected)
        cuts = (0, 1, 2, 257, _P - 1, _P, _P + 1, 2 * _P, n - 1, n)
        for i in cuts:
            if 0 <= i <= n:
                _equal(merge(scan(data[:i]), scan(data[i:])), expected)
                for j in cuts:
                    if i <= j <= n:
                        x, y, z = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                        _equal(merge(merge(x, y), z), expected)
                        _equal(merge(x, merge(y, z)), expected)


class _Replay:
    def __init__(self, data):
        self.data = data
        self.editor = special(data, scan, merge)
        self.saved = []
        self.check(self.editor.value())

    def check(self, answer):
        want = len(self.data), adler32(self.data)
        for got in (answer, self.editor.value(), self.editor.value(), scan(self.data)):
            _equal(got, want)
        self.saved.append((answer, want))

    def edit(self, start, stop, payload):
        assert type(start) is type(stop) is int and type(payload) is bytes
        assert 0 <= start <= stop <= len(self.data)
        self.data = self.data[:start] + payload + self.data[stop:]
        self.check(self.editor.replace(start, stop, payload))

    def history(self):
        for answer, expected in self.saved:
            _equal(answer, expected)


def _generated(seed):
    sample = cases(seed)
    assert list(sample) == ["strip-scan-repair"] and sample == cases(seed)
    initial, read, combine, edits = sample["strip-scan-repair"]
    assert type(initial) is bytes and read is scan and combine is merge
    assert type(edits) is list and 48 <= len(edits) <= 128
    run = _Replay(initial)
    sizes = [len(initial)]
    kinds = set()
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        start, stop, data = edit
        assert len(data) <= 512 * 1024
        kinds.add((start != stop, bool(data)))
        run.edit(*edit)
        sizes.append(len(run.data))
        left, right = scan(run.data[:start]), scan(run.data[start + len(data):])
        _equal(merge(merge(left, scan(data)), right), run.editor.value())
    assert {(False, True), (True, False), (True, True)} <= kinds
    assert max(sizes) <= 512 * 1024 and 1_000_000 <= sum(sizes) <= 20_000_000
    assert sizes[15::16] == [384 * 512] * 5
    run.history()
    print(f"seed {seed} | {len(edits)} edits, {sum(sizes)} total bytes, peak {max(sizes)}")


def _stress(seed):
    rng = Random(seed)
    a = _Replay(b"")
    b = _Replay(rng.randbytes(3 * _P + 41))
    a.edit(0, 0, b"")
    a.edit(0, 0, b"left\x01\x00\x01right")
    # Equal summaries can represent different bytes. The next deletion exposes it.
    assert scan(a.data[4:7]) == scan(b"\x00\x02\x00")
    a.edit(4, 7, b"\x00\x02\x00")
    a.edit(4, 5, b"")
    b.edit(_P, _P, bytes(_P))
    b.edit(_P, 2 * _P, b"")
    # A whole modulus of bytes before a saved prefix moves its offset.
    b.edit(2 * _P, 2 * _P, b"x")
    b.edit(1, 1, rng.randbytes(_P))
    b.edit(3 * _P + 1, 3 * _P + 1, b"y")
    b.edit(1, 1 + _P, b"")
    b.edit(2 * _P + 2, 2 * _P + 2, b"z")
    b.edit(_P, _P + 5, b"\xff")
    b.edit(_P - 2, _P + 3, b"\x00\xff")
    b.edit(7, len(b.data) - 9, b"cut")
    for i in range(256):
        run = a if i % 2 else b
        n = len(run.data)
        start = rng.randrange(n + 1)
        stop = min(n, start + rng.randrange(513))
        length = rng.choice((0, 1, stop - start, rng.randrange(769)))
        if i % 43 == 0:
            start, stop, length = 0, n, rng.randrange(8000)
        run.edit(start, stop, rng.randbytes(length))
        split = rng.randrange(len(run.data) + 1)
        _equal(merge(scan(run.data[:split]), scan(run.data[split:])), run.editor.value())
    for run in (b, a):
        run.edit(0, len(run.data), b"")
        run.edit(0, 0, bytes(range(256)))
        run.history()


if __name__ == "__main__":
    _laws()
    for _seed in (1, 2):
        _generated(_seed)
        _stress(_seed)
    print("All checksum checks passed.")

"""Check the editable log against a separate whole-document run finder."""

from itertools import combinations_with_replacement, product
from random import Random
import re

from workload import _BLOCK, cases, merge, scan, special


def oracle(data):
    n = len(data)
    prefix = suffix = best = first = 0
    for run in re.finditer(rb"[\x60-\x9f]+", data):
        a, b = run.span()
        if a == 0:
            prefix = b
        if b == n:
            suffix = n - a
        if b - a > best:
            best, first = b - a, a
    return n, prefix, suffix, best, first


def same(got, expected):
    assert type(got) is tuple and got == expected, (got, expected)
    assert all(type(x) is int and 0 <= x < 2**128 for x in got)


def cuts(data, i, j):
    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
    expected = oracle(data)
    same(scan(data), expected)
    same(merge(merge(a, b), c), expected)
    same(merge(a, merge(b, c)), expected)


def boundaries():
    for n in range(8):
        for row in product((95, 96), repeat=n):
            data = bytes(row)
            for i, j in combinations_with_replacement(range(n + 1), 2):
                cuts(data, i, j)
    alphabet = bytes(range(256))
    for i in range(257):
        cuts(alphabet, i, i)
    # Equal longest runs in separate blocks, then a splice joining them.
    run = b"\x9f" * (_BLOCK + 1)
    log = Checked(run + b"\xa0" + run)
    log.edit(len(run), len(run) + 1, b"")
    log.edit(len(run), len(run), b"\x5f")
    # Across the cursor, first preserve both classes, then move the separator.
    log.edit(len(run), len(run) + 2, b"\xff\x60")
    log.edit(len(run), len(run) + 2, b"\x60\xff")
    log.edit(0, len(log.data), b"\0" * (3 * _BLOCK))
    log.edit(_BLOCK, _BLOCK, b"\x60")
    log.edit(0, len(log.data), b"")
    log.edit(0, 0, b"")


class Checked:
    def __init__(self, data):
        self.data = data
        self.engine = special(data, scan, merge)
        self.history = []
        self.check(self.engine.value())

    def check(self, result):
        expected = oracle(self.data)
        same(scan(self.data), expected)
        same(result, expected)
        same(self.engine.value(), expected)
        same(self.engine.value(), expected)
        self.history.append((result, expected))

    def edit(self, start, stop, patch):
        assert type(start) is type(stop) is int and type(patch) is bytes
        assert 0 <= start <= stop <= len(self.data)
        self.data = self.data[:start] + patch + self.data[stop:]
        self.check(self.engine.replace(start, stop, patch))

    def retained(self):
        for got, expected in self.history:
            same(got, expected)


def replay(seed):
    sample = cases(seed)
    assert list(sample) == ["sensor-streak"] and sample == cases(seed)
    initial, read, combine, edits = sample["sensor-streak"]
    assert type(initial) is bytes and read is scan and combine is merge
    assert type(edits) is list and 48 <= len(edits) <= 128
    log = Checked(initial)
    total = peak = len(initial)
    kinds = set()
    for turn, edit in enumerate(edits):
        assert type(edit) is tuple and len(edit) == 3
        i, j, patch = edit
        size = j - i
        kinds.add((bool(size), bool(patch), size != len(patch)))
        assert len(patch) <= 512 * 1024
        # Verify that repair coordinates still address the intended packets.
        if turn % 6 in (0, 5):
            assert log.data[i - size:i] == log.data[i:j]
        elif turn % 6 in (1, 4):
            assert log.data[i:j] == b"\xff" * size
        elif turn % 6 == 3:
            assert patch == bytes(v + 1 for v in log.data[i:j])
        log.edit(*edit)
        total += len(log.data)
        peak = max(peak, len(log.data))
    log.retained()
    assert {(True, False, True), (False, True, True), (True, True, True)} <= kinds
    assert 1_000_000 <= total <= 20_000_000 and peak <= 512 * 1024
    print(f"seed {seed} passed, {len(edits)} edits, {total} bytes over all snapshots")


def stress(seed):
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    def noise(n):
        return bytes(pick(256) for _ in range(n))

    streams = Checked(b""), Checked(noise(4 * _BLOCK + 1))
    for step in range(320):
        stream = streams[step % 2]
        n = len(stream.data)
        i = pick(n + 1)
        j = i + pick(min(n - i, 128) + 1)
        patch = noise(pick(129))
        mode = (step // 2) % 32
        if mode == 0:
            i, j, patch = 0, n, noise(4 * _BLOCK + pick(3) - 1)
        elif mode in (2, 3, 4):
            i = j = _BLOCK + mode - 3
        elif mode == 7:
            patch = stream.data[i:j]
        elif mode == 11:
            i, j, patch = 0, 0, b"\x60" * (3 * _BLOCK)
        elif mode == 12:
            i, j, patch = n, n, b"\x60\xff" * _BLOCK
        elif mode == 18:
            patch = b""
        elif mode == 26:
            i, j, patch = 0, n, b""
        stream.edit(i, j, patch)
        doc = stream.data
        a, b = sorted((pick(len(doc) + 1), pick(len(doc) + 1)))
        cuts(doc, a, b)
    for stream in streams:
        stream.retained()


if __name__ == "__main__":
    boundaries()
    for trial in (1, 2):
        replay(trial)
        stress(trial)
    print("arbitrary splits, ties and interleaved edits passed")

"""Whole-document references, boundary laws and interleaved editor tests."""

import re
from itertools import product
from random import Random

from workload import cases, merge, scan, special


def _reference(data):
    words = len(data.split())
    breaks = len(re.findall(rb"\r\n?|\n", data))
    return (len(data), words, breaks, data[0] if data else None, data[-1] if data else None)


def _exact(actual, wanted):
    assert type(actual) is tuple and actual == wanted, (actual, wanted)
    assert all(type(a) is type(b) for a, b in zip(actual, wanted))


def _boundaries():
    empty = scan(b"")
    _exact(empty, _reference(b""))
    single = [scan(bytes([i])) for i in range(256)]
    for a in range(256):
        _exact(single[a], _reference(bytes([a])))
        for b in range(256):
            pair = bytes((a, b))
            expected = _reference(pair)
            _exact(scan(pair), expected)
            _exact(merge(single[a], single[b]), expected)

    for triple in product((0, 9, 10, 13, 32, 255), repeat=3):
        a, b, c = (single[i] for i in triple)
        expected = _reference(bytes(triple))
        _exact(merge(a, merge(b, c)), expected)
        _exact(merge(merge(a, b), c), expected)
    for data in (b"", b"ab\r\r\n\nc", b"\x00 a\t\v\f z", bytes(range(256)), "café 漢字".encode()):
        expected = _reference(data)
        for cut in range(len(data) + 1):
            _exact(merge(scan(data[:cut]), scan(data[cut:])), expected)


class _Replay:
    def __init__(self, initial):
        self.text = initial
        self.editor = special(initial, scan, merge)
        self.saved = []
        self._check(self.editor.value())

    def _check(self, reply):
        wanted = _reference(self.text)
        _exact(scan(self.text), wanted)
        _exact(reply, wanted)
        _exact(self.editor.value(), wanted)
        _exact(self.editor.value(), wanted)
        assert self.editor._part(0, len(self.text)) == self.text
        assert 0 <= len(self.editor.buf) - len(self.text) <= 512
        self.saved.append((reply, wanted))

    def edit(self, start, stop, data):
        assert type(start) is type(stop) is int and type(data) is bytes
        assert 0 <= start <= stop <= len(self.text)
        left, right = self.text[:start], self.text[stop:]
        self.text = left + data + right
        reply = self.editor.replace(start, stop, data)
        self._check(reply)
        a, b, c = scan(left), scan(data), scan(right)
        _exact(merge(a, merge(b, c)), reply)
        _exact(merge(merge(a, b), c), reply)

    def retained(self):
        for actual, wanted in self.saved:
            _exact(actual, wanted)


def _manuscript(seed):
    samples = cases(seed)
    assert type(samples) is dict and set(samples) == {"manuscript-counts"}
    sample = samples["manuscript-counts"]
    assert type(sample) is tuple
    initial, scanner, combine, edits = sample
    assert type(initial) is bytes and scanner is scan and combine is merge
    assert type(edits) is list and 48 <= len(edits) <= 128 and cases(seed) == samples
    run = _Replay(initial)
    total = largest = len(initial)
    kinds = set()
    previous = None
    joins = splits = revised = adjacent = 0
    for i, edit in enumerate(edits):
        assert type(edit) is tuple
        start, stop, data = edit
        assert len(data) <= 512 * 1024
        removed = run.text[start:stop]
        if i == len(edits) - 2:
            assert removed == edits[-1][2]
        kinds.add((bool(removed), bool(data)))
        adjacent += start == previous
        previous = start + len(data)
        before = run.editor.value()[1]
        run.edit(*edit)
        after = run.editor.value()[1]
        if removed == b" " and not data:
            assert after == before - 1
            joins += 1
        if not removed and data == b" ":
            assert after == before + 1
            splits += 1
        revised += removed == b" near dawn"
        total += len(run.text)
        largest = max(largest, len(run.text))
    run.retained()
    assert kinds == {(True, True), (True, False), (False, True)}
    assert 1_000_000 <= total <= 20_000_000 and largest <= 512 * 1024
    assert (joins, splits, revised) == (7, 21, 14) and adjacent > 0
    print(f"seed {seed}  edits {len(edits)}  adjacent {adjacent}  total bytes {total}"
          f"  joins {joins}  splits {splits}  final {run.editor.value()}")


def _positions():
    # Leave a live gap at each possible offset, then cross it from both sides.
    text = b"A\0\r\nZ\tB"
    for cursor, start in product(range(len(text) + 1), repeat=2):
        for stop in range(start, len(text) + 1):
            for data in (b"", b"\r", b"\n", b"\x00", b" ", b"\r\n", b"\xff z"):
                editor = special(text, scan, merge)
                editor.replace(cursor, cursor, b"!")
                editor.replace(cursor, cursor + 1, b"")
                after = text[:start] + data + text[stop:]
                _exact(editor.replace(start, stop, data), _reference(after))
                assert editor._part(0, len(after)) == after


def _stress(seed):
    rng = Random(seed)
    a, b = _Replay(bytes(range(256)) * 24), _Replay(b"\rX\n")
    for edit in (
        (2048, 2048, b"x"), (2040, 2056, b"Z" * 16), (2049, 2049, b"x" * 256),
        (2320, 2320, b"\rX\n"), (2300, 2301, b""), (2330, 2331, b""),
        (2200, 2450, b" "), (2200, 2240, b""),
    ):
        a.edit(*edit)
    for edit in ((1, 2, b""), (1, 1, b"X"), (0, 3, b""), (0, 0, b""), (0, 0, b"\0")):
        b.edit(*edit)

    for i in range(320):
        run = a if i % 2 else b
        n = len(run.text)
        start = int(rng.random() * (n + 1))
        stop = start + int(rng.random() * (min(80, n - start) + 1))
        if i % 7 == 0:
            stop = start
        if i % 53 == 0:
            start, stop = 0, n
        length = (0, 1, 2, 3, 9, 55, 257, 513)[int(rng.random() * 8)]
        run.edit(start, stop, bytes(int(rng.random() * 256) for _ in range(length)))
    for run in (a, b):
        run.edit(0, len(run.text) // 2, b"")
        run.edit(0, len(run.text), b"")
        run.edit(0, 0, b"new\r\ntext")
        run.retained()


if __name__ == "__main__":
    _boundaries()
    _positions()
    for test_seed in (1, 2):
        _manuscript(test_seed)
        _stress(test_seed)
    print("byte boundaries, merge laws and splice checks passed")

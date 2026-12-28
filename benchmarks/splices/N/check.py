"""Check inventory reports against complete rescans and an independent tally."""

from collections import Counter
from random import Random, getstate

from workload import cases, special


def _tally(doc):
    counts = Counter(doc)
    return (len(doc), counts[0], counts[253], counts[254], counts[255])


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == 5
    assert all(type(n) is int and 0 <= n < 2**128 for n in actual)
    assert actual == expected, (actual, expected)


def _split_laws(scan, merge):
    alphabet = bytes(range(256))
    zero = scan(b"")
    for c in alphabet:
        _same(scan(bytes([c])), _tally(bytes([c])))
    for doc in (b"", alphabet, alphabet[::-1], b"\x00\xfd\xfe\xff" * 39):
        expected = _tally(doc)
        _same(scan(doc), expected)
        _same(merge(zero, expected), expected)
        _same(merge(expected, zero), expected)
        for i in range(len(doc) + 1):
            _same(merge(scan(doc[:i]), scan(doc[i:])), expected)


def _step(engine, doc, edit, scan, merge, saved):
    assert type(edit) is tuple and len(edit) == 3
    start, stop, data = edit
    assert type(start) is type(stop) is int and 0 <= start <= stop <= len(doc)
    assert type(data) is bytes
    left, right = doc[:start], doc[stop:]
    updated = left + data + right
    expected = scan(updated)
    _same(expected, _tally(updated))
    a, b, c = scan(left), scan(data), scan(right)
    _same(merge(merge(a, b), c), expected)
    _same(merge(a, merge(b, c)), expected)
    result = engine.replace(start, stop, data)
    _same(result, expected)
    _same(engine.value(), expected)
    _same(engine.value(), expected)
    saved.append((result, expected))
    return updated


def _history(seed):
    before = getstate()
    sample = cases(seed)
    assert sample == cases(seed) and before == getstate()
    assert type(sample) is dict and tuple(sample) == ("rack-inventory",)
    record = sample["rack-inventory"]
    assert type(record) is tuple and len(record) == 4
    initial, scan, merge, edits = record
    assert type(initial) is bytes and type(edits) is list and len(edits) == 96
    assert 98_304 <= len(initial) <= 164_160
    _split_laws(scan, merge)
    engine = special(initial, scan, merge)
    doc, total = initial, len(initial)
    spans, same_report = len(initial), 0
    saved = [(engine.value(), _tally(doc))]
    _same(saved[0][0], scan(initial))
    _same(engine.value(), saved[0][1])
    kinds, regions = Counter(), set()
    for edit in edits:
        start, stop, data = edit
        cut, added = stop - start, len(data)
        assert max(cut, added) <= 320 and cut + added > 0
        assert doc[start:stop] != data
        spans += cut + added
        regions.add(8 * start // len(doc))
        if not cut:
            kinds["insert"] += 1
        elif not added:
            kinds["delete"] += 1
        elif cut != added:
            kinds["resize"] += 1
        else:
            kinds["overwrite"] += 1
        doc = _step(engine, doc, edit, scan, merge, saved)
        same_report += saved[-1][0] == saved[-2][0]
        assert 98_304 <= len(doc) <= 164_160
        total += len(doc)
    assert kinds == {"insert": 16, "delete": 16, "resize": 16, "overwrite": 48}
    assert regions == set(range(8)) and 1_000_000 <= total <= 20_000_000
    assert 0 < same_report < len(edits)
    for result, expected in saved:
        _same(result, expected)
    print(f"seed {seed} passed, {len(initial)} to {len(doc)} bins, {total} bytes over 97 states")
    print(f"  initial and edited spans cover {spans} bytes, {same_report} unchanged reports")
    return record


def _edges(scan, merge):
    saved = []
    engine = special(b"", scan, merge)
    _same(engine.value(), _tally(b""))
    _step(engine, b"", (0, 0, b"\x00"), scan, merge, saved)
    # Move a marker without changing totals in both partial-update branches.
    for stop in (2, 3):
        doc = b"\xfdABC"
        engine = special(doc, scan, merge)
        move = (0, stop, doc[1:stop] + doc[:1])
        doc = _step(engine, doc, move, scan, merge, saved)
        _step(engine, doc, (0, 1, b""), scan, merge, saved)
    codes = (0, 1, 252, 253, 254, 255)
    for old in codes:
        for new in codes:
            doc = bytes([254, old, 0])
            engine = special(doc, scan, merge)
            _step(engine, doc, (1, 2, bytes([new])), scan, merge, saved)
    for result, expected in saved:
        _same(result, expected)


def _stress(seed, scan, merge):
    rng = Random(seed)
    original = b"\xfdA"
    docs = [original, original]
    engines = [special(original, scan, merge) for _ in range(2)]
    saved = []

    def change(i, edit):
        docs[i] = _step(engines[i], docs[i], edit, scan, merge, saved)
        _same(engines[1 - i].value(), _tally(docs[1 - i]))

    # Same counts, different positions. A later deletion distinguishes them.
    change(0, (0, 2, b"A\xfd"))
    change(0, (0, 1, b""))
    change(1, (1, 2, b"\x00"))
    change(0, (0, 0, b"abc"))
    change(0, (3, 4, b""))
    change(1, (0, 2, b""))
    change(1, (0, 0, b""))
    change(1, (0, 0, bytes(range(256)) * 128))
    change(1, (1, len(docs[1]) - 1, b"\xfd"))
    change(0, (0, 3, b"abc"))
    for k in range(512):
        i = k % 2
        n = len(docs[i])
        start = int(rng.random() * (n + 1))
        stop = min(n, start + int(rng.random() * 48))
        size = int(rng.random() * 48)
        data = bytes(int(rng.random() * 256) for _ in range(size))
        if k % 7 == 0:
            stop = start
        elif k % 7 == 1:
            data = b""
        elif k % 7 == 2:
            data = b"\x00\xfd\xfe\xff" * (1 + size // 4)
        change(i, (start, stop, data))
    for result, expected in saved:
        _same(result, expected)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    a, b = _history(1), _history(2)
    assert a[0] != b[0] and a[3] != b[3]
    _edges(a[1], a[2])
    _stress(1, a[1], a[2])
    _stress(2, b[1], b[2])
    print("Split laws and interleaved histories passed")


if __name__ == "__main__":
    main()

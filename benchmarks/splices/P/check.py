"""Whole-document, algebraic and edit checks for the menu layout."""
import gc
import sys
import weakref
from itertools import accumulate, product
from random import Random, getstate

if __package__:
    from .workload import _MIN, cases, merge, scan, special
else:
    from workload import _MIN, cases, merge, scan, special


def _reference(doc):
    # Count bytes directly, even for invalid UTF-8 and CRLF input.
    breaks = width = peak = 0
    first = None
    for byte in doc:
        if byte == 10:
            if first is None:
                first = width
            peak = max(peak, width)
            breaks += 1
            width = 0
        else:
            width += 1
    return breaks, width if first is None else first, width, max(peak, width)


def _equal(answer, expected):
    assert type(answer) is tuple and answer == expected
    assert all(type(v) is int and 0 <= v < 2**128 for v in answer)


def _split(doc, i, j, expected):
    a, b, c = scan(doc[:i]), scan(doc[i:j]), scan(doc[j:])
    _equal(merge(merge(a, b), c), expected)
    _equal(merge(a, merge(b, c)), expected)


def _verify(engine, doc, answer):
    expected = _reference(doc)
    _equal(scan(doc), expected)
    _equal(answer, expected)
    _equal(engine.value(), expected)
    _equal(engine.value(), expected)
    return expected


def _start(doc):
    engine = special(doc, scan, merge)
    _verify(engine, doc, engine.value())
    return engine


def _step(engine, doc, i, j, data):
    assert type(i) is type(j) is int and 0 <= i <= j <= len(doc)
    assert type(data) is bytes
    changed = doc[:i] + data + doc[j:]
    expected = _verify(engine, changed, engine.replace(i, j, data))
    _split(changed, i, i + len(data), expected)
    return changed


def _small():
    # One ordinary byte and one LF cover every line-break pattern of length <= 5.
    docs = [bytes(t) for n in range(6) for t in product((10, 255), repeat=n)]
    for doc in docs:
        engine = _start(doc)
        for i in range(len(doc) + 1):
            for j in range(i, len(doc) + 1):
                _split(doc, i, j, _reference(doc))
                for data in docs[:7]:
                    changed = _step(engine, doc, i, j, data)
                    assert _step(engine, changed, i, i + len(data), doc[i:j]) == doc
    doc = bytes(range(256)) + b"\r\n" + "café 🌐".encode() + b"\x00\n\xff"
    for i in range(len(doc) + 1):
        _split(doc, i, i, _reference(doc))


def _boundaries():
    lines = [b"x" * (i % 17) for i in range(5 * _MIN + 1)]
    lines[_MIN - 1] = lines[3 * _MIN] = b"y" * 300
    doc = b"\n".join(lines)
    engine = _start(doc)
    for row in (_MIN, 2 * _MIN, 4 * _MIN):
        start = sum(len(line) + 1 for line in lines[:row])
        for pos in (start - 2, start - 1, start, start + 1):
            changed = _step(engine, doc, pos, pos + 1, b"\n\x00\n")
            assert _step(engine, changed, pos, pos + 3, doc[pos:pos + 1]) == doc
    doc = _step(engine, doc, 7, len(doc) - 21, b"\n" * (2 * _MIN))
    # Every interior width eventually becomes the reported first width.
    while b"\n" in doc:
        doc = _step(engine, doc, 0, doc.index(b"\n") + 1, b"")
    doc = _step(engine, doc, 0, len(doc), b"z" * 131072)
    doc = _step(engine, doc, 65536, 65536, b"\n")
    doc = _step(engine, doc, 65536, 65537, b"")
    for data in (b"\n" * 32768, b"", b"\n", b""):
        doc = _step(engine, doc, 0, len(doc), data)
    assert len(engine.blocks) == 1 and engine.blocks[0].spans == [1]
    if sys.implementation.name == "cpython":
        enabled = gc.isenabled()
        gc.disable()
        try:
            ref = weakref.ref(engine)
            del engine
            assert ref() is None
        finally:
            if enabled:
                gc.enable()


def _stress(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    docs = [b"", b"\n" * (3 * _MIN) + b"\xff"]
    engines = [_start(d) for d in docs]
    for k in range(500):
        p = k % 2
        doc = docs[p]
        i = draw(len(doc) + 1) if k % 5 else len(doc)
        j = min(len(doc), i + draw(80)) if k % 3 else i
        data = bytes(10 if draw(5) == 0 else draw(256) for _ in range(draw(72)))
        if k % 7 == 0:
            data = b""
        docs[p] = _step(engines[p], doc, i, j, data)
        _equal(engines[1 - p].value(), scan(docs[1 - p]))
        blocks = engines[p].blocks
        for block in blocks:
            assert 0 < len(block.spans) < 2 * _MIN
            assert len(blocks) == 1 or len(block.spans) >= _MIN
            assert block.ends == list(accumulate(block.spans))
            assert block.peak == max(block.spans)
        assert engines[p].limits == list(accumulate(sum(b.spans) for b in blocks))
        spans = [w for block in blocks for w in block.spans]
        assert spans == [len(line) + 1 for line in docs[p].split(b"\n")]


def _menu(seed):
    samples = cases(seed)
    assert list(samples) == ["menu-layout"] and samples == cases(seed)
    doc, read, combine, edits = samples["menu-layout"]
    assert read is scan and combine is merge and type(doc) is bytes
    assert len(doc) <= 512 * 1024
    assert type(edits) is list and 48 <= len(edits) <= 128
    engine = _start(doc)
    total = len(doc)
    warnings = int(engine.value()[-1] > 80)
    kinds = set()
    retained = []
    for edit in edits:
        assert type(edit) is tuple
        i, j, data = edit
        kinds.add((i < j, bool(data)))
        retained.append((engine.value(), scan(doc)))
        doc = _step(engine, doc, i, j, data)
        total += len(doc)
        warnings += int(engine.value()[-1] > 80)
        assert max(len(doc), len(data)) <= 512 * 1024
    for old, expected in retained:
        _equal(old, expected)
    assert {(False, True), (True, False), (True, True)} <= kinds
    assert 1_000_000 <= total <= 2_000_000
    assert 0 < warnings < len(edits) + 1
    print(f"seed {seed} | {len(edits)} edits | {total} bytes across all versions "
          f"| {warnings} versions over 80 bytes per line")


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    state = getstate()
    _small()
    _boundaries()
    for seed in (1, 2):
        _menu(seed)
        _stress(seed)
    assert getstate() == state


if __name__ == "__main__":
    check()

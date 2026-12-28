"""Whole-document oracle, exhaustive short edits and interleaved byte stress."""
from hashlib import sha256
from itertools import accumulate, product
from random import Random

from workload import _LIMIT, cases, merge, scan, special


def _same(got, want):
    assert type(got) is tuple and len(got) == 3
    assert all(type(v) is int and v.bit_length() <= 128 for v in got)
    assert got == want, (got, want)


def _oracle(data):
    path = list(accumulate((1 if c == 123 else -1 for c in data if c in (123, 125)),
                           initial=0))
    return path[-1], min(path), max(path)


def _split(left, middle, right, want):
    a, b, c = scan(left), scan(middle), scan(right)
    _same(merge(merge(a, b), c), want)
    _same(merge(a, merge(b, c)), want)


def _step(engine, doc, edit, saved):
    start, stop, data = edit
    assert type(start) is type(stop) is int and 0 <= start <= stop <= len(doc)
    assert type(data) is bytes and len(data) <= 512 * 1024
    left, right = doc[:start], doc[stop:]
    updated = left + data + right
    want = _oracle(updated)
    _same(scan(updated), want)
    _split(left, data, right, want)
    result = engine.replace(start, stop, data)
    _same(result, want)
    _same(engine.value(), want)
    _same(engine.value(), want)
    saved.append((result, want))
    return updated


def _small():
    _same(scan(b"}{"), (0, -1, 0))
    _same(scan(b"{}\xff\0"), (0, 0, 1))
    _same(scan(b"}}{{{"), (1, -2, 1))
    raw = bytes(range(256))
    for i in range(len(raw) + 1):
        _split(raw[:i], b"", raw[i:], (0, 0, 1))
        _split(raw[i:][::-1], b"", raw[:i][::-1], (0, -1, 0))
    words = [bytes(w) for n in range(6) for w in product(b"{}\xff", repeat=n)]
    patches = [word for word in words if len(word) <= 2]
    for doc in words:
        path = [doc.count(b"{", 0, k) - doc.count(b"}", 0, k)
                for k in range(len(doc) + 1)]
        want = path[-1], min(path), max(path)
        _same(scan(doc), want)
        engine = special(doc, scan, merge)
        _same(engine.value(), want)
        for i in range(len(doc) + 1):
            for j in range(i, len(doc) + 1):
                _split(doc[:i], doc[i:j], doc[j:], want)
                if len(doc) <= 3:
                    for patch in patches:
                        after = doc[:i] + patch + doc[j:]
                        _same(engine.replace(i, j, patch), _oracle(after))
                        _same(engine.replace(i, i + len(patch), doc[i:j]), want)


def _seams():
    # First move a brace without changing the projection. Then change the
    # projection without changing its summary. Split both results immediately.
    doc, saved = b"", []
    engine = special(doc, scan, merge)
    for edit in [(0, 0, b"{x}"), (0, 3, b"x{}"), (0, 1, b""),
                 (0, 2, b"{{}}{}"), (0, 6, b"{}{{}}"), (1, 2, b""),
                 (0, 5, b"{" * 128 + b"}" * 128), (128, 128, b"\0\xff"),
                 (0, 97, b""), (31, 33, b"}{"), (0, 161, b"")]:
        doc = _step(engine, doc, edit, saved)
    for got, want in saved:
        _same(got, want)


def _stress(seed):
    rng = Random(seed)
    docs = [b"", bytes(range(256)) + b"}" * 256 + b"{" * 512]
    engines = [special(doc, scan, merge) for doc in docs]
    saved = []
    for k in range(240):
        idx = k % 2
        doc = docs[idx]
        n = len(doc)
        a = rng.choice((0, n, rng.randrange(n + 1)))
        b = min(n, a + rng.randrange(200))
        payload = rng.choice((rng.randbytes(200), b"", b"{" * 129, b"}" * 127,
                              b"\xff{}\0" * 32, doc[a:b]))
        if k % 50 == 0:
            a, b, payload = 0, n, b""
        if k % 50 == 1:
            a, b, payload = 0, n, b"{" * 1024 + b"}" * 1024
        docs[idx] = _step(engines[idx], doc, (a, b, payload), saved)
        _same(engines[1 - idx].value(), _oracle(docs[1 - idx]))
    for got, want in saved:
        _same(got, want)


def _sample(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["template-braces"]
    sample = samples["template-braces"]
    assert type(sample) is tuple
    initial, read, combine, edits = sample
    assert type(initial) is bytes and read is scan and combine is merge
    assert type(edits) is list and 48 <= len(edits) <= 128
    engine = special(initial, read, combine)
    doc = initial
    saved = [(engine.value(), _oracle(doc))]
    _same(scan(doc), saved[0][1])
    _same(engine.value(), saved[0][1])
    digest = sha256(initial)
    total = largest = len(initial)
    full = bound = initial.count(b"{") + initial.count(b"}")
    kinds = set()
    for edit in edits:
        assert type(edit) is tuple
        a, b, data = edit
        kinds.add((a < b, bool(data)))
        added = data.count(b"{") + data.count(b"}")
        if added or doc.count(b"{", a, b) or doc.count(b"}", a, b):
            bound += added + 2 * _LIMIT
        doc = _step(engine, doc, edit, saved)
        full += doc.count(b"{") + doc.count(b"}")
        total += len(doc)
        largest = max(largest, len(doc))
        digest.update(len(doc).to_bytes(8, "big"))
        digest.update(doc)
    assert {(False, True), (True, False), (True, True)} <= kinds
    assert 2**20 <= total <= 2**21 and largest <= 512 * 1024
    assert samples == cases(seed)
    for got, want in saved:
        _same(got, want)
    invalid = sum((net, low) != (0, 0) for (net, low, _), _ in saved)
    assert 0 < invalid < len(edits) and saved[-1][0][:2] == (0, 0)
    print(f"seed {seed} | {len(edits)} edits | {total} bytes summed | "
          f"{largest} peak | {invalid} unbalanced versions")
    print(f"  Brace loop iterations | rescan {full} | specialist at most {bound}")
    print("  SHA256", digest.hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    _small()
    _seams()
    for number in (1, 2):
        _sample(number)
        _stress(number)
    print("OK")

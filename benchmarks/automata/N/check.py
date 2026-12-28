"""Check the scanner, overlapping literal matches and edited results independently."""

from random import Random, getstate
from re import finditer

from workload import cases, special


_TOKEN = b"||slot||"


def _walk(doc, transitions, costs):
    state = score = 0
    for b in doc:
        score += costs[state][b]
        state = transitions[state][b]
    return state, score


def _literal(doc):
    # A zero-width pattern permits another hit inside the preceding one.
    count = sum(1 for _ in finditer(rb"(?=\|\|slot\|\|)", doc))
    suffix = max(k for k in range(8) if doc.endswith(_TOKEN[:k]))
    return suffix, count


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == 2
    assert all(type(v) is int for v in actual)
    assert actual == expected, (actual, expected)


def _tables(transitions, costs):
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 8
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int for x in row)
    for s in range(8):
        for b in range(256):
            pair = transitions[s][b], costs[s][b]
            _same(pair, _literal(_TOKEN[:s] + bytes([b])))


def _change(engine, doc, edit, tables, saved):
    assert type(edit) is tuple and len(edit) == 3
    start, stop, data = edit
    assert type(start) is type(stop) is int and 0 <= start <= stop <= len(doc)
    assert type(data) is bytes
    updated = doc[:start] + data + doc[stop:]
    expected = _walk(updated, *tables)
    _same(expected, _literal(updated))
    actual = engine.replace(start, stop, data)
    _same(actual, expected)
    _same(engine.value(), expected)
    _same(engine.value(), expected)
    saved.append((actual, expected))
    return updated


def _history(seed):
    before = getstate()
    sample = cases(seed)
    assert sample == cases(seed) and getstate() == before
    assert type(sample) is dict and tuple(sample) == ("template-slots",)
    record = sample["template-slots"]
    assert type(record) is tuple and len(record) == 4
    initial, transitions, costs, edits = record
    assert type(initial) is bytes and type(edits) is list and len(edits) == 64
    tables = transitions, costs
    _tables(*tables)
    engine = special(initial, *tables)
    doc = initial
    saved = [(engine.value(), _walk(doc, *tables))]
    _same(saved[0][0], _literal(doc))
    lengths, splits = [len(doc)], set()
    search_bytes = len(doc)
    for i, edit in enumerate(edits):
        start, stop, data = edit
        turn, action = divmod(i, 8)
        assert doc[start:stop] != data and max(stop - start, len(data)) <= 256 * 1024
        if action == 0:
            assert start == stop and len(data) >= 10_000
        elif action == 1:
            assert stop - start >= 10_000 and not data
        elif action == 2:
            split = (turn + 1) * 8192 - start
            assert 0 < split < 8 and data.startswith(_TOKEN)
            splits.add(split)
        elif action == 4:
            assert stop > start and data
        old_score = engine.value()[1]
        # These histories always use the local counting path.
        assert old_score > 0 and stop - start <= len(doc) - (stop - start)
        flanks = min(7, start) + min(7, len(doc) - stop)
        search_bytes += stop - start + len(data) + 2 * flanks
        doc = _change(engine, doc, edit, tables, saved)
        lengths.append(len(doc))
        state, score = engine.value()
        if action == 3:
            assert score - old_score == (-2 if data == b"?" else 0)
        elif action == 6:
            assert (state, score) == (2, old_score + 1)
        elif action == 7:
            assert 1 <= state <= 7 and score == old_score - 1
    del engine
    for actual, expected in saved:
        _same(actual, expected)
    assert splits == set(range(1, 8))
    assert 2_000_000 <= sum(lengths) <= 12_000_000 and max(lengths) <= 256 * 1024
    print(f"seed {seed} passed, {sum(lengths)} bytes across 65 states, "
          f"longest {max(lengths)}, final result {saved[-1][0]}")
    print(f"  initial hits {saved[0][0][1]}, plain count {initial.count(_TOKEN)}, "
          f"initial plus search windows {search_bytes} bytes")
    return record


def _stress(seed, tables):
    rng = Random(seed)
    docs = [b"", bytes(range(256))]
    engines = [special(doc, *tables) for doc in docs]
    saved = []
    for i in range(2):
        _same(engines[i].value(), _walk(docs[i], *tables))

    def change(i, start, stop, data):
        docs[i] = _change(engines[i], docs[i], (start, stop, data), tables, saved)
        _same(engines[1 - i].value(), _literal(docs[1 - i]))

    change(0, 0, 0, b"")
    change(0, 0, 0, _TOKEN + b"\x00\xff")
    change(0, 0, 10, b"\x00" + _TOKEN + b"\xff")
    change(0, 0, 1, b"")
    change(1, 0, len(docs[1]), b"")
    # Create and break the same match by editing inside every possible split.
    for split in range(1, 8):
        change(1, 0, len(docs[1]), _TOKEN[:split] + b"!" + _TOKEN[split:])
        change(1, split, split + 1, b"")
        change(1, split, split, b"!")
    # Starts just before, at and after a counting chunk boundary.
    for gap in range(-7, 2):
        left = b"||slot||slot||" + b"x" * (65536 + gap - 14)
        change(0, 0, len(docs[0]), left + b"||slot|||slot||slot||")
    # A local scan at a nonzero offset. The first hit ends exactly on the
    # chunk boundary, the second overlaps it and the third uses the old tail.
    change(0, 0, len(docs[0]), b"z" * 65560 + _TOKEN)
    pos = len(docs[0]) - 6
    pasted = b"x" * 65528 + b"||slot||slot||"
    change(0, pos, pos, pasted)
    _same(engines[0].value(), (2, 3))
    change(0, pos, pos + len(pasted), b"")
    _same(engines[0].value(), (2, 1))
    change(0, 0, len(docs[0]), b"||" + b"slot||slot|||" * 11000)
    change(0, 3, len(docs[0]) - 5, b"\x00")

    pool = (b"", b"|", b"||", _TOKEN, _TOKEN[1:], _TOKEN[2:], b"slot", b"\xff")
    for j in range(400):
        i = j % 2
        n = len(docs[i])
        start = int(rng.random() * (n + 1))
        stop = min(n, start + int(rng.random() * 13))
        if j % 3:
            data = pool[int(rng.random() * len(pool))]
        else:
            data = bytes(int(rng.random() * 256) for _ in range(int(rng.random() * 16)))
        change(i, start, stop, data)
    engines.clear()
    for actual, expected in saved:
        _same(actual, expected)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    a, b = _history(1), _history(2)
    assert a[0] != b[0] and a[3] != b[3] and a[1:3] == b[1:3]
    for seed in (1, 2):
        _stress(seed, a[1:3])
    print("Transition, overlap, boundary and interleaving checks passed")


if __name__ == "__main__":
    main()

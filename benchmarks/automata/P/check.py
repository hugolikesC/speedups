"""Compare the marker counter with an independent finite-state table walk."""
import json
from itertools import product
from random import Random, getstate

if __package__:
    from .workload import cases, special
else:
    from workload import cases, special


def _walk(doc, transitions, costs):
    state = score = 0
    for byte in doc:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def _check_reply(engine, doc, tables, answer):
    expected = _walk(doc, *tables)
    assert expected == (0, len(doc.split(b"\x1e")) - 1)
    for pair in (answer, engine.value(), engine.value()):
        assert type(pair) is tuple and pair == expected
        assert all(type(v) is int for v in pair)
    return answer, expected


def _start(initial, tables):
    engine = special(initial, *tables)
    _check_reply(engine, initial, tables, engine.value())
    return engine


def _edit(engine, doc, tables, start, stop, data, saved=None):
    assert type(start) is type(stop) is int and 0 <= start <= stop <= len(doc)
    assert type(data) is bytes
    new = doc[:start] + data + doc[stop:]
    checked = _check_reply(engine, new, tables, engine.replace(start, stop, data))
    if saved is not None:
        saved.append(checked)
    return new


def _small(tables):
    # Every marker/nonmarker pattern up to length four, every cut, every
    # payload up to length two, then undo through the same engine.
    docs = [bytes(p) for n in range(5) for p in product((0, 30), repeat=n)]
    for doc in docs:
        engine = _start(doc, tables)
        for i in range(len(doc) + 1):
            for j in range(i, len(doc) + 1):
                for data in docs[:7]:
                    new = _edit(engine, doc, tables, i, j, data)
                    assert _edit(engine, new, tables, i, i + len(data), doc[i:j]) == doc


def _edges(tables):
    assert _start(b'\x1e{"tag":"\\u001e"}\n\x1e', tables).value() == (0, 2)
    doc = b"\x1eA\x1e"
    engine = _start(doc, tables)
    # Moving a marker preserves the total but changes a later deletion.
    for edit in ((0, 2, b"A\x1e"), (1, 2, b""), (2, 2, b"\x1e"),
                 (2, 2, b"\xff\x1e"), (0, 5, b""), (0, 0, b""),
                 (0, 0, bytes(range(256)) * 1024), (1, 262143, b"\x1e"),
                 (0, 3, b"\x1e" * 8192), (0, 8191, b""), (0, 1, b"")):
        doc = _edit(engine, doc, tables, *edit)
    # Grow a mutable buffer in the middle and remove both new boundaries.
    doc = _edit(engine, doc, tables, 0, 0, b"A\x1eBC")
    doc = _edit(engine, doc, tables, 2, 3, b"\xff")
    doc = _edit(engine, doc, tables, 2, 2, bytes(range(256)) * 1023)
    assert _edit(engine, doc, tables, 1, len(doc) - 1, b"") == b"AC"


def _interleave(seed, tables):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    docs = [b"", bytes(range(256))]
    engines = [_start(d, tables) for d in docs]
    for k in range(400):
        p = k % 2
        doc = docs[p]
        i = draw(len(doc) + 1)
        j = i + draw(len(doc) - i + 1)
        data = bytes(30 if draw(5) == 0 else draw(256) for _ in range(draw(80)))
        if k % 13 == 0:
            i, j = 0, len(doc)
        elif k % 5 == 0:
            i = j = len(doc)
        elif k % 7 == 0:
            data = b""
        docs[p] = _edit(engines[p], doc, tables, i, j, data)
        assert engines[1 - p].value() == _walk(docs[1 - p], *tables)


def _complete(doc, batch):
    # Offsetting duplicate and missing records can hide a bad repair.
    prefix, *records = doc.split(b"\x1e")
    assert not prefix and 900 <= len(records) <= 1200
    for seq, data in enumerate(records, 1):
        row = json.loads(data)
        assert data.endswith(b"\n") and (row["batch"], row["seq"]) == (batch, seq)
        assert row["probe"] == 1 + (seq - 1) % 12


def _sample(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["telemetry-imports"]
    assert samples == cases(seed)
    doc, transitions, costs, edits = samples["telemetry-imports"]
    tables = transitions, costs
    for table in tables:
        assert type(table) is tuple and len(table) == 1
        assert type(table[0]) is tuple and len(table[0]) == 256
        assert all(type(x) is int for x in table[0])
    assert transitions[0] == (0,) * 256
    assert costs[0] == (0,) * 30 + (1,) + (0,) * 225
    assert type(doc) is bytes and len(doc) <= 256 * 1024
    assert type(edits) is list and 56 <= len(edits) <= 104
    engine = _start(doc, tables)
    saved = [(engine.value(), _walk(doc, *tables))]
    total = len(doc)
    imports = 0
    partial = set()
    for patch in edits:
        assert type(patch) is tuple and len(patch) == 3
        i, j, data = patch
        if i == 0 and j == len(doc):
            _complete(doc, imports + 1)
            assert data != doc
            imports += 1
        else:
            partial.add((i < j, bool(data)))
        doc = _edit(engine, doc, tables, i, j, data, saved)
        total += len(doc)
        assert max(len(data), len(doc)) <= 256 * 1024
    _complete(doc, imports + 1)
    del engine
    assert all(actual == expected for actual, expected in saved)
    assert {(False, True), (True, False), (True, True)} <= partial
    assert imports * 5 > len(edits) * 4
    assert 2_000_000 <= total <= 12_000_000
    print(f"seed {seed} | {imports} full replacements | {len(edits) - imports} "
          f"local changes | {total} bytes across all versions")
    return tables


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    state = getstate()
    for seed in (1, 2):
        tables = _sample(seed)
        _interleave(seed, tables)
    _small(tables)
    _edges(tables)
    assert getstate() == state


if __name__ == "__main__":
    check()

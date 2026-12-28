"""Standalone differential checks for the load-strip scanner."""

from gc import collect
from random import Random
from weakref import ref

from workload import _capture, cases, special


def walk(data, transitions, costs):
    state = score = 0
    for byte in data:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def expect(actual, expected):
    assert type(actual) is tuple and len(actual) == 2
    assert all(type(v) is int for v in actual)
    assert actual == expected, (actual, expected)


def generated(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["load-strip"]
    assert samples == cases(seed)
    sample = samples["load-strip"]
    assert type(sample) is tuple and len(sample) == 4
    doc, transitions, costs, edits = sample
    assert type(doc) is bytes
    assert type(edits) is list and 56 <= len(edits) <= 104
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 16
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(v) is int for v in row)
    for j in range(16):
        for b in range(256):
            assert transitions[j][b] == (j + 1) % 16
            assert costs[j][b] == (2 * j - 15) * (b - 128)

    engine = special(doc, transitions, costs)
    expected = walk(doc, transitions, costs)
    expect(engine.value(), expected)
    saved = [(engine.value(), expected)]
    sizes = [len(doc)]
    changes = set()
    for k, edit in enumerate(edits):
        assert type(edit) is tuple and len(edit) == 3
        start, stop, data = edit
        assert type(start) is type(stop) is int and type(data) is bytes
        assert 0 <= start <= stop <= len(doc) and len(data) <= 256 * 1024
        removed = doc[start:stop]
        assert removed != data
        changes.add((bool(removed), bool(data)))
        if k == len(edits) - 2:
            repaired = doc
        elif removed and data:
            assert removed == bytes(len(data))  # zero-filled outage
        elif removed:
            assert removed == doc[stop:stop + len(removed)]  # duplicate
        doc = doc[:start] + data + doc[stop:]
        result = engine.replace(start, stop, data)
        expected = walk(doc, transitions, costs)
        expect(result, expected)
        expect(engine.value(), expected)
        saved.append((result, expected))
        sizes.append(len(doc))

    assert doc.startswith(repaired) and len(doc) == 5120 * 16
    rng = Random(seed)
    assert doc == _capture(lambda n: int(rng.random() * n))
    assert changes == {(True, False), (False, True), (True, True)}
    assert max(sizes) <= 256 * 1024 and 2_000_000 <= sum(sizes) <= 12_000_000
    assert {n % 16 for n in sizes} == set(range(16))
    weak = ref(engine)
    del engine
    if weak() is not None:
        collect()
    assert weak() is None
    for result, expected in saved:
        expect(result, expected)
    print(f"Seed {seed} passed {len(edits)} edits and {sum(sizes)} document bytes")
    return transitions, costs


def known(transitions, costs):
    for b in (0, 128, 255):
        for r in range(16):
            engine = special(bytes([b]) * (32 + r), transitions, costs)
            expect(engine.value(), (r, r * (r - 16) * (b - 128)))
    engine = special(b"\x81\x7f", transitions, costs)
    expect(engine.value(), (2, -2))
    expect(engine.replace(1, 1, b"\x80"), (3, -4))
    for row, score in ((b"\x00" * 8 + b"\xff" * 8, 16320),
                       (b"\xff" * 8 + b"\x00" * 8, -16320)):
        expect(special(row, transitions, costs).value(), (0, score))


def interleaved(transitions, costs):
    docs = [bytes(range(256)) * 49, b""]
    engines = [special(d, transitions, costs) for d in docs]
    saved = []
    rng = [Random(1), Random(2)]

    def update(i, start, stop, data):
        old = docs[i]
        assert 0 <= start <= stop <= len(old)
        docs[i] = old[:start] + data + old[stop:]
        result = engines[i].replace(start, stop, data)
        expected = walk(docs[i], transitions, costs)
        expect(result, expected)
        expect(engines[i].value(), expected)
        saved.append((result, expected))

    expect(engines[1].value(), (0, 0))
    for i in range(16):
        update(0, 0, 0, b"\x80")
        update(1, i, i, bytes([255 - i]))
    update(1, 0, 16, docs[0][::-1])
    for pos in (15, 4097, 16, 4096, 17, 4095, 8192):
        update(0, pos, pos + 1, b"\xff\x00")
        update(1, pos, pos, b"\x00")
    update(0, 7, 8200, b"")
    update(1, 0, 0, b"")

    for k in range(96):
        for i, random in enumerate(rng):
            n = len(docs[i])
            if k % 32 == 0:
                update(i, 0, n, b"")
                update(i, 0, 0, random.randbytes(8192 + random.randrange(32)))
            else:
                start = random.randrange(n + 1)
                width = random.randrange(min(n - start, 128) + 1)
                payload = random.randbytes(random.randrange(129))
                update(i, start, start + width, payload)
    for i in range(2):
        expect(engines[i].value(), walk(docs[i], transitions, costs))
        update(i, 0, len(docs[i]), b"")
    engines.clear()
    for result, expected in saved:
        expect(result, expected)


def main():
    tables = generated(1)
    other = generated(2)
    assert tables == other
    known(*tables)
    interleaved(*tables)
    print("Load-strip table, score and interleaved binary checks passed")


if __name__ == "__main__":
    main()

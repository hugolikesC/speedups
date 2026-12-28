"""Standalone differential checks for the rolling ingest log."""

from random import Random

from workload import cases, merge, scan, special


MARK = b"\x1eEVT|"


def naive(data):
    hits = start = 0
    while True:
        pos = data.find(MARK, start)
        if pos < 0:
            return hits, data[:4], data[-4:]
        hits += 1
        start = pos + 1


def split(data, i, j):
    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
    assert merge(merge(a, b), c) == scan(data) == merge(a, merge(b, c))


def replay(docs):
    forward, reverse = special(scan, merge), special(scan, merge)
    expected = [naive(d) for d in docs]
    saved = []
    for i, data in enumerate(docs):
        a = forward.apply(data)
        b = reverse.apply(docs[-1 - i])
        assert a == expected[i] == scan(data)
        assert b == expected[-1 - i]
        saved.append((a, b))
    del forward, reverse
    assert saved == list(zip(expected, reversed(expected)))


def toys():
    tiny = [b"", b"\x00\xff", MARK, MARK[:3], MARK + MARK,
            b"\xff" + MARK[:4] + MARK + b"\x00", b"\x1eEVX|" + MARK[2:]]
    for data in tiny:
        for i in range(len(data) + 1):
            for j in range(i, len(data) + 1):
                split(data, i, j)
    edge = MARK + b"!" * 27 + bytes(range(32))
    old = b"abc" + MARK + bytes(range(96)) + MARK + MARK[:3]
    repeat = b"!" + b"x" * 40 + MARK + b"x" * 40 + b"y" * 64
    replay(tiny + [MARK[:4], MARK, MARK, MARK[:4], MARK, b"",
                   edge, edge[32:] + b"!", edge, edge[:32],
                   old, old[5:], old, old[3:] + MARK[3:],
                   old, old[5:] + MARK[3:], repeat, repeat[46:] + b"?" * 46,
                   bytes(range(256)), b""])


def revisions(docs):
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1000000 <= sum(map(len, docs)) <= 8000000
    partial = truncated = rotated = 0
    for old, new in zip(docs, docs[1:]):
        if new.startswith(old):
            if not old.endswith(b"\n"):
                assert 0 < len(new) - len(old) < 80
                assert 0 <= new.find(MARK, len(old) - 4) < len(old)
                partial += 1
        elif old.startswith(new):
            truncated += 1
        else:
            cut = old.index(new[:12])  # tag and unique serial
            assert cut > 0 and new.startswith(old[cut:])
            assert len(new) > len(old) - cut
            rotated += 1
    assert partial == 8 and truncated == 2 and rotated > 0


def seeded(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def binary():
        return bytes(draw(256) for _ in range(draw(200)))

    inputs = cases(seed)
    assert list(inputs) == ["ingest-log"]
    read, combine, docs = inputs["ingest-log"]
    assert read is scan and combine is merge
    assert docs == cases(seed)["ingest-log"][2]
    revisions(docs)
    samples = []
    for _ in range(128):
        data = binary() + MARK * draw(4) + binary() + MARK[:draw(5)]
        cut = draw(len(data) + 1)
        samples.extend((data, data[:cut], data, data[cut:] + MARK + binary()))
    for sequence in (samples, docs):
        replay(sequence)
        for data in sequence:
            n = len(data) + 1
            split(data, *sorted((draw(n), draw(n))))
    return docs[0][:256]


if __name__ == "__main__":
    toys()
    first, second = seeded(1), seeded(2)
    assert first != second
    print("ingest-log checks passed")

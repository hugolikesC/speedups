"""Check complete catalog replies, chunk composition and independent streams."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Decode every complete window directly in start order.
    totals = [0] * 8
    for i in range(len(data) - 3):
        width = data[i] + 256 * data[i + 1]
        height = data[i + 2] + 256 * data[i + 3]
        slot = 2 * (i % 4)
        totals[slot] += width * height
        if width and height > width:
            totals[slot + 1] += 1
    return len(data), data[:3], data[-3:], tuple(totals)


def verify(reply, expected):
    assert type(reply) is tuple and reply == expected
    length, head, tail, totals = reply
    assert type(length) is int and type(head) is type(tail) is bytes
    assert type(totals) is tuple and len(totals) == 8
    assert all(type(x) is int and x.bit_length() <= 256 for x in totals)
    assert len(repr(reply)) <= 8192


def split(data, i, j, wanted):
    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
    verify(merge(merge(a, b), c), wanted)
    verify(merge(a, merge(b, c)), wanted)


def replay(docs, rng):
    forward, reverse = special(), special()
    targets = [reference(d) for d in docs]
    saved = []
    for i, data in enumerate(docs):
        verify(scan(data), targets[i])
        for answer, expected in ((forward.apply(data), targets[i]),
                                 (reverse.apply(docs[-1 - i]), targets[-1 - i])):
            verify(answer, expected)
            saved.append((answer, expected))
        a, b = sorted((rng.randrange(len(data) + 1), rng.randrange(len(data) + 1)))
        split(data, a, b, targets[i])
    del forward, reverse
    for answer, expected in saved:
        verify(answer, expected)


def corners():
    example = bytes((2, 0, 3, 0, 5, 0, 4, 0, 255))
    assert scan(example)[3][:2] == (26, 1)
    for data in (example, bytes(12), b"\xff" * 15, bytes(range(17))):
        for end in range(len(data) + 1):
            part = data[:end]
            target = reference(part)
            verify(scan(part), target)
            for i in range(end + 1):
                for j in range(i, end + 1):
                    split(part, i, j, target)


def edits(rng):
    base = bytes(range(256))
    docs = [b"", b"a", b"ab", b"abc", b"abcd", b"", base, base]
    # Change the ends, overlap neighboring windows, and straddle the cutoff.
    for pos, width in ((0, 1), (1, 2), (252, 4), (255, 1), (64, 13), (64, 14)):
        patch = bytes(x ^ 255 for x in base[pos:pos + width])
        revised = base[:pos] + patch + base[pos + width:]
        docs.extend((revised, base, revised + b"\x00\xff", base[:-1], base))
    for _ in range(40):
        raw = rng.randbytes(rng.randrange(80, 520))
        cut = rng.randrange(len(raw))
        edited = raw[:cut] + b"\x00\xff" + raw[cut + 2:]
        docs.extend((raw, edited, edited[:-3], raw + b"\x00", raw[1:], b""))
    return docs


def main():
    corners()
    previous = {}
    for seed in (1, 2):
        rng = Random(seed)
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, = jobs
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        docs = jobs[name]
        assert type(docs) is tuple and 4 <= len(docs) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in docs)
        assert 80000 <= sum(map(len, docs)) <= 1600000
        if previous:
            assert name in previous and docs != previous[name]
        replay(docs, rng)
        replay(edits(rng), rng)
        previous = jobs
    print("Photo catalog checks passed")


if __name__ == "__main__":
    main()

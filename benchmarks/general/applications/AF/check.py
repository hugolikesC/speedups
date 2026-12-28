"""Check station totals, byte-level concatenation and online revisions."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    totals = [0] * 8
    for position, value in enumerate(data):
        totals[position % 8] += value
    return len(data), tuple(totals)


def exact(answer, expected):
    assert type(answer) is tuple and len(answer) == 2
    size, columns = answer
    assert type(size) is int and type(columns) is tuple
    assert all(type(n) is int for n in columns)
    assert answer == expected and len(repr(answer)) <= 8192


def split_checks():
    for data in (b"", b"\x00", b"\xff", bytes(range(19)), bytes(range(256))):
        expected = reference(data)
        exact(scan(data), expected)
        for i in range(len(data) + 1):
            exact(merge(scan(data[:i]), scan(data[i:])), expected)
            if len(data) <= 19:
                for j in range(i, len(data) + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    exact(merge(merge(a, b), c), expected)
                    exact(merge(a, merge(b, c)), expected)


def history(docs, rng):
    forward, backward = special(), special()
    expected = [reference(data) for data in docs]
    saved = []
    for i, data in enumerate(docs):
        exact(scan(data), expected[i])
        left, right = sorted(int(rng.random() * (len(data)+1)) for _ in range(2))
        a, b, c = scan(data[:left]), scan(data[left:right]), scan(data[right:])
        exact(merge(merge(a, b), c), expected[i])
        exact(merge(a, merge(b, c)), expected[i])

        result = forward.apply(data)
        exact(result, expected[i])
        saved.append((result, expected[i]))
        result = backward.apply(docs[-1-i])
        exact(result, expected[-1-i])
        saved.append((result, expected[-1-i]))
    del forward, backward
    for result, original in saved:
        exact(result, original)


def edges(rng):
    raw = bytes(int(rng.random() * 256) for _ in range(4097))
    docs = [b"", b"\x01", b"\x00" * 7, b"\xff" * 8, b"\xff" * 9]
    docs.extend(raw[:n] for n in (1023, 1024, 1025, 1031, 2048, 2047, 2049))
    docs.extend((raw, bytes(bytearray(raw)), raw[:1023] + b"\x00\xff" + raw[1025:],
                 b"x" + raw, raw[3:], raw[:2048] + raw[2056:], raw[::-1],
                 b"\xff" * 131072, b"", b"", raw[-5:]))
    history(docs, rng)


def main():
    split_checks()
    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        edges(rng)
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        (label, docs), = batch.items()
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(docs) is tuple and 4 <= len(docs) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 and len(d) % 8 == 0 for d in docs)
        assert 80000 <= sum(map(len, docs)) <= 1600000
        assert b"" in docs
        if previous:
            assert label == previous[0] and docs != previous[1]
        history(docs, rng)
        previous = label, docs
    print("OK")


if __name__ == "__main__":
    main()

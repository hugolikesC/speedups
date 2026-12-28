"""Check status totals against a line parser and exercise arbitrary joins."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    codes = (b"RUN", b"SHT", b"DPT", b"CXL")
    closed = data.split(b"\n")[:-1]
    counts = [0, 0, 0, 0]
    for line in closed:
        _, sep, field = line.rpartition(b"\t")
        if sep and field in codes:
            counts[codes.index(field)] += 1
    return len(closed), tuple(counts), data[:4], data[-4:]


def exact(value, target):
    assert type(value) is type(target)
    if type(target) is tuple:
        assert len(value) == len(target)
        for a, b in zip(value, target):
            exact(a, b)
    else:
        assert value == target


def splits(data, offsets):
    expected = reference(data)
    exact(scan(data), expected)
    assert len(repr(expected)) <= 8192
    for i in offsets:
        left, right = scan(data[:i]), scan(data[i:])
        exact(merge(left, right), expected)


def seams():
    for data in (b"", b"\n", b"\tRUN", b"RUN\n\tRUN\r\n", b"a\tSHT\n\tSHT\n",
                 b"\x00\tDPT\n\xff\tCXL\n", b"\tRUN\n\tSHT\n\tCXL\n\tDPT\n"):
        splits(data, range(len(data) + 1))
        for i in range(len(data) + 1):
            for j in range(i, len(data) + 1):
                a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                expected = reference(data)
                exact(merge(a, merge(b, c)), expected)
                exact(merge(merge(a, b), c), expected)
    data = bytes(range(256)) + b"\tDPT\n\tRUN\n" + bytes(range(255, -1, -1))
    splits(data, range(len(data) + 1))


def replay(client, stream, saved):
    for data in stream:
        expected = reference(data)
        answer = client.apply(data)
        exact(answer, expected)
        saved.append((answer, expected))


def main():
    seams()
    saved = []
    first, second = special(), special()
    assert first is not second
    body = b"\n07:00\tRUN\n" + b"\x00\xff\tDPT\n" * 310 + b"\n20:15\tCXL\n"
    edited = body.replace(b"DPT", b"SHT", 1)
    replay(first, (body, body, b"\tCXL" + body, edited, b"", b"\tRUN\n" + edited,
                   body[:1031], body[1:], b"\n20:\n07:" + bytes(1100)), saved)
    replay(second, (bytes(131072), b"\tRUN\n" * 26000, b"", b"\n"), saved)
    previous = None
    for seed in (1, 2):
        draw = Random(seed).random
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, stream = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 0 < len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(stream) is tuple and 4 <= len(stream) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000 and b"" in stream
        if previous is not None:
            assert previous[0] == label and previous[1] != stream
        previous = label, stream
        for data in stream:
            cuts = (0, len(data), *(int(draw() * (len(data) + 1)) for _ in range(8)))
            splits(data, cuts)
        replay(first, stream, saved)
        replay(second, stream[::-1], saved)
        raw = bytes(int(256 * draw()) for _ in range(4096))
        noisy = raw[:89] + b"\tCXL\n" + raw[89:] + b"\tSHT\n"
        splits(noisy, (int(draw() * len(noisy)) for _ in range(200)))
        replay(first, (raw, noisy, raw + body, b"\n", body + raw), saved)
        print(seed, len(stream), total, max(map(len, stream)))
    del first, second
    for answer, expected in saved:
        exact(answer, expected)
    print("checks passed")


if __name__ == "__main__":
    main()

"""Check complete displays against a raw byte-by-byte reference."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    slots = {ord("N"): 0, ord("L"): 1, ord("T"): 2, ord("C"): 3}
    totals = [0] * 4
    first = last = -1
    for i, ch in enumerate(data):
        if ch == 10 and i >= 2 and data[i - 2] == 9:
            field = slots.get(data[i - 1])
            if field is not None:
                totals[field] += 1
                if field == 3:
                    if first < 0:
                        first = i - 1
                    last = i - 1
    return len(data), data[:2], data[-2:], tuple(totals), first, last


def match(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            match(a, b)
    else:
        assert got == expected, (got, expected)


def splits(data, cuts):
    expected = reference(data)
    match(scan(data), expected)
    for i in cuts:
        a = scan(data[:i])
        match(merge(a, scan(data[i:])), expected)
        # Isolate a single byte so a marker can occupy three parts.
        b, c = scan(data[i:i + 1]), scan(data[i + 1:])
        match(merge(merge(a, b), c), expected)
        match(merge(a, merge(b, c)), expected)


def stream(snapshots):
    forward, reverse = special(), special()
    saved = []
    for left, right in zip(snapshots, reversed(snapshots)):
        for client, data in ((forward, left), (reverse, right)):
            want = reference(data)
            got = client.apply(data)
            match(got, want)
            match(scan(data), want)
            assert len(repr(got)) <= 8192
            saved.append((got, want))
    for got, want in saved:
        match(got, want)


def check_generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    name, batch = next(iter(jobs.items()))
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(batch) is tuple and 4 <= len(batch) <= 64
    assert all(type(raw) is bytes and len(raw) <= 131072 for raw in batch)
    assert 80000 <= sum(map(len, batch)) <= 1600000
    stream(batch)
    draw = Random(seed).random
    for data in batch:
        n = len(data)
        cuts = {0, n, n // 2}
        cuts.update(int(draw() * (n + 1)) for _ in range(8))
        for marker in (b"\tN\n", b"\tL\n", b"\tT\n", b"\tC\n"):
            start = data.find(marker)
            if start >= 0:
                cuts.update((start + 1, start + 2))
        splits(data, sorted(cuts))
    # A raw byte stream with valid markers, false starts and partial endings.
    raw = bytearray(int(256 * draw()) for _ in range(9000))
    for _ in range(60):
        i = int(draw() * (len(raw) - 2))
        raw[i:i + 3] = bytes((9, b"NLTCZ"[int(draw() * 5)], 10))
    cuts = [int(draw() * len(raw)) for _ in range(40)]
    cuts += [4094, 4095, 4096, 4097, 4098, 8191, 8192, 8193]
    binary = bytes(raw)
    splits(binary, cuts)
    stream((batch[0], binary, binary[1:], binary + b"\tC", b"", binary))
    return name, batch


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    name, first = check_generated(1)
    other, second = check_generated(2)
    assert name == other and first != second

    example = b"R02\tA\t0720\t3\tN\nR02\tB\t0730\t12\tC\n"
    match(scan(example), (31, b"R0", b"C\n", (1, 0, 0, 1), 29, 29))
    tiny = (example, b"", b"\t", b"\n", b"\tC", b"C\n", b"\tC\n", b"\tT\n\tC\n\tC\n",
            b"\tN\n\tL\n\tT\n\tC\n", b"\tC\r\n", b"\0\xff\tX\n\tC\n\t",
            bytes(range(256)) + b"\tC\n" + bytes(reversed(range(256))))
    for data in tiny:
        splits(data, range(len(data) + 1))

    # Change only a byte before a page boundary. The following page must
    # notice the new context even though its own bytes stayed unchanged.
    left = b"x" * 4094
    right = b"\n" + b"y" * 4095 + b"\tC\n"
    a = left + b"\tC" + right
    b = left + b"\tL" + right
    c = left + b"x\t" + b"C" + right
    d = left + b"xx" + b"C" + right
    large = b"\xff\tT\n" * 32768
    stream((a, b, b, a, c, d, c[1:], c[:-1], c[:4096], c[:4097], large, b"", a) + tiny)
    print("OK, full replies, retained results and split checks passed.")


if __name__ == "__main__":
    main()

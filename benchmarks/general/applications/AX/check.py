"""Run python3 -B check.py from this directory."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Consume one cell at a time, flushing the final fragment with a sentinel.
    breaks = max_width = over_width = max_height = over_height = 0
    rows = width = 0
    head = first_page = None
    for byte in data + b"\f":
        if byte != 10 and byte != 12:
            width += 1
            continue
        if head is None:
            head = width
        max_width = max(max_width, width)
        if width > 80:
            over_width += 1
        if byte == 10:
            rows += 1
        else:
            edge = (rows, head, width)
            if first_page is None:
                first_page = edge
            height = rows + int(width > 0)
            if height > 60:
                over_height += 1
            max_height = max(max_height, height)
            breaks += 1
            rows = 0
            head = None
        width = 0
    return breaks - 1, max_width, over_width, max_height, over_height, first_page, edge


def exact(actual, expected, depth=0):
    assert type(actual) is type(expected) and depth <= 8
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b, depth + 1)
    else:
        assert type(actual) is int and actual.bit_length() <= 256 and actual == expected


def splits(data, expected, positions):
    exact(scan(data), expected)
    assert len(repr(expected)) <= 8192
    for i in positions:
        exact(merge(scan(data[:i]), scan(data[i:])), expected)
    for i, j in zip(positions, positions[1:]):
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, b), c), expected)
        exact(merge(a, merge(b, c)), expected)


def online(series, answers):
    left, right = special(), special()
    held = []
    for i, data in enumerate(series):
        for engine, body, answer in ((left, data, answers[i]),
                                     (right, series[-1-i], answers[-1-i])):
            got = engine.apply(body)
            exact(got, answer)
            held.append((got, answer))
    del left, right, engine
    for got, answer in held:
        exact(got, answer)


def main():
    edges = (b"", b"\n", b"\f", b"\f\f", b"\n\f\n", b"\r\x00\xff\t", bytes(range(256)),
             b"x" * 80, b"x" * 81, b"x" * 170, b"\n" * 60, b"\n" * 60 + b"x",
             b"\n" * 130, b"\f\n" * 6, b"abc\fx", b"abcd\fx", b"abc\fx\f",
             b"abc\f\fx", b"abc\fx", b"abc\fx", b"abc", b"abcd", b"")
    expected = tuple(map(reference, edges))
    online(edges, expected)
    for data, answer in zip(edges, expected):
        splits(data, answer, range(len(data) + 1))

    previous = None
    for seed in (1, 2):
        random = Random(seed).random
        raw = bytes(int(random() * 256) for _ in range(3073))
        for data in (raw, b"\0" * 131072, b"\f" * 1024):
            cuts = (0, 1, 61, 80, 81, 255, 513, len(data) - 1, len(data))
            splits(data, reference(data), cuts)
        random_series = (raw, raw[:-1], raw, raw[13:], raw[:999] + b"\n\f" + raw[999:])
        online(random_series, tuple(map(reference, random_series)))

        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        name, series = next(iter(job.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(series) is tuple and 4 <= len(series) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in series)
        assert 80000 <= sum(map(len, series)) <= 1600000
        assert b"" in series and 1 < len(set(series)) < len(series)
        if previous:
            assert name == previous[0] and series != previous[1]
        previous = name, series
        expected = tuple(map(reference, series))
        online(series, expected)
        for data, answer in zip(series, expected):
            i = data.find(b"\f")
            cuts = (0,) if not data else (0, 1, 79, i - 1, i, i + 1, len(data) - 1, len(data))
            splits(data, answer, cuts)
    print("Proof checks passed")


if __name__ == "__main__":
    main()

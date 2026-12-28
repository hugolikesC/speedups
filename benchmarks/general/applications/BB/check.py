"""Independent marker decoding, concatenation laws and online replay."""

from random import Random

from workload import cases, merge, scan, special


def _reference(data):
    counts = [0, 0, 0, 0]
    first = last = -1
    codes = {80: 0, 82: 1, 72: 2, 68: 3}
    for i, byte in enumerate(data):
        if byte == 10 and i >= 2 and data[i - 2] == 9:
            index = codes.get(data[i - 1])
            if index is not None:
                counts[index] += 1
                if index == 2:
                    last = i - 2
                    if first == -1:
                        first = last
    return len(data), data[:2], data[-2:], tuple(counts), first, last


def _exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _exact(a, b)
    else:
        assert actual == expected


def _splits(data, cuts):
    expected = _reference(data)
    _exact(scan(data), expected)
    for i in cuts:
        _exact(merge(scan(data[:i]), scan(data[i:])), expected)
        # The middle piece can contain only the status letter.
        j = min(i + 1, len(data))
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        _exact(merge(merge(a, b), c), expected)
        _exact(merge(a, merge(b, c)), expected)


def _replay(pages):
    left, right = special(), special()
    expected = tuple(map(_reference, pages))
    saved = []
    for i, data in enumerate(pages):
        _exact(scan(data), expected[i])
        forward = left.apply(data)
        back = right.apply(pages[-1 - i])
        _exact(forward, expected[i])
        _exact(back, expected[-1 - i])
        saved.extend(((forward, expected[i]), (back, expected[-1 - i])))
    del left, right
    for answer, reference in saved:
        _exact(answer, reference)
        assert len(repr(answer)) <= 8192


def _edges():
    short = (b"", b"\t", b"H", b"\n", b"\tH", b"H\n", b"\tH\n", b"P\n\t",
             b"\tH\n\tD\n\tP\n\tR\n\tH\n", b"\xff\tH\r\n\tQ\n\tP\n\x00",
             bytes(range(256)))
    for data in short:
        _splits(data, range(len(data) + 1))
    raw = bytearray(b"x" * 12289)
    pages = [bytes(raw)]
    for start in (4094, 8191, 12286):
        raw[start:start + 3] = b"\tH\n"
        pages.append(bytes(raw))
    # Change just the lead-in on the preceding page, then the last byte.
    for i in (4095, 8191, 12288):
        raw[i] = 82
        pages.append(bytes(raw))
    _splits(pages[3], [4094, 4095, 4096, 8191, 8192, 12288])
    _replay(short + tuple(pages) + (pages[-1], b"\tR\nx" * 32768, b""))


def main():
    _edges()
    first = cases(1)
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and len(samples) == 1 and samples == cases(seed)
        name, snapshots = next(iter(samples.items()))
        assert type(name) is str and 0 < len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        assert name in first and (seed == 1 or first[name] != snapshots)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(data) is bytes and len(data) <= 131072 for data in snapshots)
        size = sum(map(len, snapshots))
        assert 80000 <= size <= 1600000
        _replay(snapshots)
        draw = Random(seed).random
        for data in snapshots:
            cuts = [int(draw() * (len(data) + 1)) for _ in range(4)]
            _splits(data, cuts)
            assert sum(_reference(data)[3]) == data.count(b"\n")
        noise = bytes(int(draw() * 256) for _ in range(300))
        mixed = noise[:103] + b"\tH\n\tD\n" + noise[103:] + b"\tH"
        _splits(mixed, range(len(mixed) + 1))
        print("Seed", seed, "snapshots", len(snapshots), "bytes", size)
    print("All summary, split, association and saved reply checks passed.")


if __name__ == "__main__":
    main()

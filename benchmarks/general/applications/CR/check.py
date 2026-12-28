"""Independent record, composition and online checks."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [[0] * 5 for _ in range(2)]
    for i in range(len(data) - 1):
        if data[i] % 2:
            row = counts[i % 2]
            row[0] += 1
            flags = data[i + 1]
            row[1] += int(not flags & 1)
            row[2] += int(not flags & 2)
            row[3] += int(not flags & 4)
            row[4] += int(flags % 8 == 7)
    return (len(data), data[0] if data else None, data[-1] if data else None,
            tuple(counts[0]), tuple(counts[1]))


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            exact(a, b)
    else:
        assert got == want


def cuts(data, points):
    expected = reference(data)
    exact(scan(data), expected)
    for i in points:
        left = scan(data[:i])
        right = scan(data[i:])
        exact(merge(left, right), expected)
        j = (i + len(data)) // 2
        mid, end = scan(data[i:j]), scan(data[j:])
        exact(merge(merge(left, mid), end), expected)
        exact(merge(left, merge(mid, end)), expected)


def online(snapshots):
    a, b = special(), special()
    saved = []
    answers = [reference(data) for data in snapshots]
    for i, data in enumerate(snapshots):
        exact(scan(data), answers[i])
        result = a.apply(data)
        exact(result, answers[i])
        assert len(repr(result)) <= 8192
        saved.append((result, answers[i]))
        j = len(snapshots) - 1 - i
        exact(b.apply(snapshots[j]), answers[j])
    del a, b
    for old, expected in saved:
        exact(old, expected)


def edits(data):
    return (b"", data, data, b"\xff" + data[1:], data[:-1] + b"\x00",
            data[:189] + b"\xfe\x07" + data[189:], data,
            data[:2049] + data[2055:], data[:-1], data[:-2],
            data[:-2] + b"\xff", data, data[::-1], b"\x01", b"\x01\x07", b"")


def main():
    small = (b"", b"\x01", b"\xff", b"\x01\x07", b"\xff\x00\x01",
             bytes(range(256)), bytes(range(255, -1, -1)))
    for data in small:
        cuts(data, range(len(data) + 1))
    online(small)
    for a in (0, 1, 254, 255):
        for b in range(256):
            exact(merge(scan(bytes([a])), scan(bytes([b]))), reference(bytes([a, b])))

    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("Photo export metadata preflight",)
        assert jobs == cases(seed)
        shots = jobs["Photo export metadata preflight"]
        assert type(shots) is tuple and 4 <= len(shots) <= 64 and shots != previous
        assert all(type(data) is bytes and len(data) <= 131072 for data in shots)
        total = sum(map(len, shots))
        assert 80000 <= total <= 1600000
        online(shots)
        previous = shots
        print(seed, len(shots), "snapshots,", total, "bytes")

        draw = Random(seed).random
        raw = bytes(int(draw() * 256) for _ in range(8193))
        for n in (17, 128, 129, 1023, 1024, 1025, 8193):
            cuts(raw[:n], [0, 1, n - 1, n] + [int(draw() * (n + 1)) for _ in range(15)])
        online(edits(raw))
        online(edits(raw[:-1]))
        for data in shots[::10]:
            cuts(data, (0, 1, 127, 128, 129, len(data) - 1, len(data)))
    online((b"\x00" * 131072, b"\xff" * 131072, b"\xff" * 131071, b""))
    print("OK")


if __name__ == "__main__":
    main()

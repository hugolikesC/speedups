"""Independent row parser and composition checks for the support dashboard."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [0] * 6
    first = -1
    pos = 0
    for row in data.split(b"\n"):
        if pos and len(row) >= 2 and row[1] == 9:
            index = b"NAWPEC".find(row[0])
            if index >= 0:
                counts[index] += 1
                if row[0] == ord("E") and first == -1:
                    first = pos
        pos += len(row) + 1
    return len(data), data[:2], data[-2:], tuple(counts), first


def exact(a, b):
    assert type(a) is type(b) and a == b, (a, b)
    if type(b) is tuple:
        for x, y in zip(a, b):
            exact(x, y)


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        right = scan(data[i:])
        exact(merge(scan(data[:i]), right), expected)
        # Isolate a single byte at a join, possibly the middle of a tag.
        j = max(0, i - 1)
        a, b = scan(data[:j]), scan(data[j:i])
        exact(merge(merge(a, b), right), expected)
        exact(merge(a, merge(b, right)), expected)


def generated(seed):
    item = cases(seed)
    assert type(item) is dict and len(item) == 1 and item == cases(seed)
    name, = item
    assert type(name) is str and 0 < len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    stream = item[name]
    assert type(stream) is tuple and 4 <= len(stream) <= 64
    assert all(type(s) is bytes and len(s) <= 131072 for s in stream)
    assert 80000 <= sum(map(len, stream)) <= 1600000
    return name, stream


def main():
    saved = []
    example = b"state\tcase\nN\t7\nE\t8\n"
    exact(scan(example), (19, b"st", b"8\n", (1, 0, 0, 0, 1, 0), 15))

    def check(client, data):
        expected = reference(data)
        value = client.apply(data)
        exact(scan(data), expected)
        exact(value, expected)
        assert len(repr(value)) <= 8192
        saved.append((value, expected))

    name, x = generated(1)
    title, y = generated(2)
    assert title == name and x != y
    first, second = special(), special()
    for i in range(max(len(x), len(y))):
        if i < len(x):
            check(first, x[i])
        if i < len(y):
            check(second, y[i])
    for seed, data in ((1, x[-1]), (2, y[-1])):
        draw = Random(seed).random
        splits(data, (int(draw() * (len(data) + 1)) for _ in range(20)))
        binary = bytes(int(draw() * 256) for _ in range(517))
        sample = binary[:220] + b"\nA\t\nE\t" + binary[220:]
        splits(sample, range(len(sample) + 1))
        check(first, sample)

    fields = b"".join(b"\n" + bytes([n]) + b"\t" for n in range(256))
    for data in (b"", b"\n", b"E\t", b"\nE", b"\nE\t", example, b"E\t1\nN\t2\nE\t3",
                 b"\xff\nE\t\x00\nE\t\nC\t\nA\t", fields, bytes(range(256)), b""):
        splits(data, range(len(data) + 1))
        check(first, data)

    # Grow, replace and truncate a field across adjacent counting windows.
    for pos in (2046, 2047, 2048, 2049, 4094, 4095, 4096, 4097):
        base = b"\x80" * pos
        for suffix in (b"\n", b"\nE", b"\nE\t", b"\nE\t", b"\nW\t",
                       b"\nW\t\nE\t", b"\nW!\nE\t", b"\nE", b""):
            check(second, base + suffix)
    check(second, b"\nE\t" * 43690 + b"\nE")
    check(second, bytes(131069) + b"\nE\t")
    check(second, b"")
    for reply, expected in saved:
        exact(reply, expected)
    print("Both feeds, saved answers, arbitrary bytes, split tags and resizing passed.")


if __name__ == "__main__":
    main()

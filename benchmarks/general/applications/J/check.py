"""Check the work order summaries against independent line-by-line counting."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    lines = data.split(b"\n")
    counts = [len(lines) - 1, 0, 0, 0, 0, 0, 0]
    names = (b"|Q", b"|R", b"|H", b"|I", b"|D", b"|X")
    for line in lines[:-1]:
        ending = line[-2:]
        if ending in names:
            counts[1 + names.index(ending)] += 1
    return tuple(counts), data[:2], data[-2:]


def exact(actual, expected):
    assert type(actual) is tuple and actual == expected
    counts, first, last = actual
    assert type(counts) is tuple
    assert all(type(x) is int and 0 <= x < 2**256 for x in counts)
    assert type(first) is bytes and type(last) is bytes
    assert len(repr(actual)) <= 8192


def check_splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        left, right = scan(data[:i]), scan(data[i:])
        exact(merge(left, right), expected)
        # Isolate one byte at the cut and exercise both parenthesizations.
        middle, rest = scan(data[i:i + 1]), scan(data[i + 1:])
        exact(merge(merge(left, middle), rest), expected)
        exact(merge(left, merge(middle, rest)), expected)


def check_stream(stream):
    forward, backward = special(), special()
    saved = []
    for data, other in zip(stream, reversed(stream)):
        for instance, raw in ((forward, data), (backward, other)):
            expected = reference(raw)
            exact(scan(raw), expected)
            reply = instance.apply(raw)
            exact(reply, expected)
            saved.append((reply, expected))
    for reply, expected in saved:
        exact(reply, expected)


def check_boundaries():
    # Every marker byte plus one representative for all other byte values.
    alphabet = b"|\nQRHIDX\x00"
    edges = [bytes(xs) for n in range(3) for xs in product(alphabet, repeat=n)]
    summaries = [(edge, scan(edge)) for edge in edges]
    for a, left in summaries:
        for b, right in summaries:
            exact(merge(left, right), reference(a + b))


def check_edges():
    sample = b"WO351000|WC03|PIN-527|0025|Q\n"
    exact(scan(sample), ((1, 1, 0, 0, 0, 0, 0), b"WO", b"Q\n"))
    short = (
        b"", b"\n", b"|", b"Q\n", b"|H", b"|I\n", b"|Q\n|R\n|H\n|I\n|D\n|X\n",
        b"|\x00\n|X\r\n||X\nD\n|D", bytes(range(256)), sample, sample[:-1], b"",
    )
    for data in short:
        check_splits(data, range(len(data) + 1))
    check_stream(short)
    largest = b"\x80" * (131072 - 3) + b"|Q\n"
    check_stream((largest, largest[:-1], largest, largest[-1:], b""))
    check_splits(largest, (1, 1025, 65536, 131070, 131071))

    # Change only the lookahead, truncate, append and move markers across blocks.
    for n in (1022, 1023, 1024, 2046, 2047, 2048):
        prefix = b"w" * n + b"|"
        stream = (
            prefix, prefix + b"Q", prefix + b"Q\n", prefix + b"Q\n",
            prefix + b"D\n", prefix + b"D\x00", prefix + b"D\n|R\n",
            prefix[1:] + b"X\n", b"", prefix + b"H\n", prefix, b"Q\n",
        )
        check_stream(stream)
        check_splits(stream[6], range(n - 3, n + 7))


def check_generated(seed):
    payload = cases(seed)
    assert type(payload) is dict and len(payload) == 1 and payload == cases(seed)
    (name, stream), = payload.items()
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(stream) is tuple and 4 <= len(stream) <= 64
    assert all(type(data) is bytes and len(data) <= 131072 for data in stream)
    total = sum(map(len, stream))
    assert 80000 <= total <= 1600000
    check_stream(stream)
    changes = []
    for i, data in enumerate(stream):
        counts, _, _ = reference(data)
        assert counts[0] == sum(counts[1:])
        cut = (i * 1451) % len(data)
        check_splits(data, (cut, len(data) // 2 + 1))
        if i:
            old = stream[i - 1].splitlines()
            new = data.splitlines()
            added = len(new) - len(old)
            assert added >= 0
            changes.append(sum(a != b for a, b in zip(old, new)) + added)
    assert min(changes) >= 0 and 1 <= max(changes) <= 4
    print(f"Seed {seed}, {len(stream)} snapshots, {total} bytes, "
          f"{sum(changes)} changed or added rows, {changes.count(0)} unchanged polls")

    draw = Random(seed).random
    binary = bytes(int(draw() * 256) for _ in range(4113))
    mixed = binary[:1023] + b"|X\n" + binary[1023:] + b"|Q"
    check_stream((binary, mixed, b"", mixed + b"\n", binary))
    check_splits(mixed, (0, 1, 5, 1023, 1024, 1025, 2047, 2048, len(mixed)))
    return name, stream


def main():
    if not __debug__:
        raise RuntimeError("Run checks with assertions enabled")
    check_boundaries()
    check_edges()
    first, a = check_generated(1)
    second, b = check_generated(2)
    assert first == second and a != b
    print("All checks passed")


if __name__ == "__main__":
    main()

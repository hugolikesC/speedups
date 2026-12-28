"""Differential checks for complete imports, partial records and reassembly."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Count express records to the right of each routine record.
    routine = express = pairs = 0
    previous = None
    for byte in reversed(data):
        if byte == 30:
            if previous == 69:
                express += 1
            elif previous == 82:
                routine += 1
                pairs += express
        previous = byte
    return routine, express, pairs, data[:1], data[-1:]


def exact(got, expected):
    assert type(got) is tuple and len(got) == 5
    assert tuple(map(type, got)) == (int, int, int, bytes, bytes)
    assert got == expected, (got, expected)
    assert len(repr(got)) <= 8192


def replay(client, data, cuts):
    expected = reference(data)
    got = client.apply(data)
    exact(got, expected)
    exact(scan(data), expected)
    for cut in cuts:
        exact(merge(scan(data[:cut]), scan(data[cut:])), expected)
    return got, expected


def boundaries(client):
    for size in range(6):
        for items in product((30, 69, 82, 255), repeat=size):
            data = bytes(items)
            _, expected = replay(client, data, range(size + 1))
            for i in range(size + 1):
                for j in range(i, size + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    exact(merge(merge(a, b), c), expected)
                    exact(merge(a, merge(b, c)), expected)

    for data in (bytes(range(256)), b"\x00\x1eR\xff\x1eE\x00\x1e",
                 b"\x1eR" * 500 + b"\x1eE" * 500, b"\x1e" * 131072):
        replay(client, data, (0, 1, 3, len(data) // 2, len(data) - 1, len(data)))


def main():
    clients = special(), special()
    assert clients[0] is not clients[1]
    saved = []
    names = []
    for seed in (1, 2):
        rng = Random(seed)
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, = jobs
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(x.isalnum() or x in " -" for x in name)
        names.append(name)
        data_set = jobs[name]
        assert type(data_set) is tuple and 4 <= len(data_set) <= 64
        assert 80000 <= sum(map(len, data_set)) <= 1600000
        for data in data_set:
            assert type(data) is bytes and len(data) <= 131072
            cuts = [0, 1, len(data), len(data) - 1, data.find(b"\x1eE") + 1]
            cuts.extend(int(rng.random() * (len(data) + 1)) for _ in range(4))
            saved.append(replay(clients[seed - 1], data, cuts))

        binary = bytes(int(256 * rng.random()) for _ in range(997))
        data = b"\x1eR".join((binary, b"\0\x1eE", binary[::-1], b"\x1e"))
        replay(clients[2 - seed], data, range(0, len(data), 7))
        for width in (1, 2, 13, 64, 255):
            summary = scan(b"")
            for i in range(0, len(data), width):
                summary = merge(summary, scan(data[i:i + width]))
            exact(summary, reference(data))
    assert names[0] == names[1] and cases(1) != cases(2)
    boundaries(clients[0])
    for answer, expected in saved:
        exact(answer, expected)
    print("ok")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()

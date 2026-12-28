"""Ordered snapshots, binary data and arbitrary concatenations."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [0] * 5
    start = True
    for byte in data:
        if start:
            counts[0] += 1
            column = b"NAWE".find(byte)
            if column >= 0:
                counts[column + 1] += 1
        start = byte == 10
    return (*counts, data[0] if data else None, not start)


def exact(answer, expected):
    assert type(answer) is tuple and answer == expected, (answer, expected)
    assert all(type(a) is type(e) for a, e in zip(answer, expected))
    assert len(repr(answer)) <= 8192


def check_joins(data, cuts, expected):
    for cut in cuts:
        left, right = scan(data[:cut]), scan(data[cut:])
        exact(merge(left, right), expected)
    pieces = [scan(data[i:j]) for i, j in zip(cuts, cuts[1:])]
    forward = backward = scan(b"")
    for piece in pieces:
        forward = merge(forward, piece)
    for piece in reversed(pieces):
        backward = merge(piece, backward)
    exact(forward, expected)
    exact(backward, expected)


def exercise(data, client, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    answer = client.apply(data)
    exact(answer, expected)
    exact(client.apply(data), expected)
    check_joins(data, sorted([0, len(data), *cuts]), expected)
    return answer, expected


def edges():
    client = special()
    for size in range(4):
        for word in product(b"NAWE\n\0\xff", repeat=size):
            data = bytes(word)
            expected = reference(data)
            exact(client.apply(data), expected)
            exact(scan(data), expected)
            for i in range(size + 1):
                for j in range(i, size + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    exact(merge(merge(a, b), c), expected)
                    exact(merge(a, merge(b, c)), expected)
    for data in (b"\n\nN\r\nE", b"X\tW\0\xff\n\n?\r", b"N\tNEW\nA\tAWAKE\n",
                 b"N\topen\nW\tpartial", b"\n"*131072, bytes(range(256))*512):
        exercise(data, client, range(min(20, len(data))))
    for seed in (1, 2):
        draw = Random(seed).random
        for size in (1, 31, 129, 1023, 4097, 19999):
            data = bytes(int(draw()*256) for _ in range(size))
            cuts = [int(draw() * (size+1)) for _ in range(29)]
            exercise(data, client, cuts)


def main():
    held = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, stream = next(iter(jobs.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(stream) is tuple and 4 <= len(stream) <= 64 and b"" in stream
        assert all(type(d) is bytes and len(d) <= 131072 for d in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000
        if previous:
            assert previous[0] == name and previous[1] != stream
        previous = name, stream
        client, other = special(), special()
        assert client is not other
        draw = Random(seed).random
        old_ids = set()
        replacements = 0
        for i, data in enumerate(stream):
            cuts = [int(draw() * (len(data)+1)) for _ in range(7)]
            if data:
                end = data.index(b"\n")
                cuts.extend((1, end-1, end, end+1, end+2, len(data)-1))
                ids = {row.split(b"\t")[1] for row in data.splitlines()}
                if old_ids and not old_ids.intersection(ids):
                    replacements += 1
                old_ids = ids
            held.append(exercise(data, client, cuts))
            reverse = stream[-1-i]
            exact(other.apply(reverse), reference(reverse))
        assert replacements >= 3
        print(seed, len(stream), total, replacements)
        del client, other
    edges()
    for answer, expected in held:
        exact(answer, expected)
    print("Snapshot types, merge laws, independent clients and retained replies agree.")


if __name__ == "__main__":
    main()

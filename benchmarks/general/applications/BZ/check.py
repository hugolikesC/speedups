"""Independent running balances and differential tests for complete snapshots."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    net, low, high = [0]*3, [0]*3, [0]*3
    for pos, byte in enumerate(data):
        lane = pos % 3
        net[lane] += byte - 256 if byte >= 128 else byte
        if net[lane] < low[lane]:
            low[lane] = net[lane]
        if net[lane] > high[lane]:
            high[lane] = net[lane]
    return (len(data),) + tuple(zip(net, low, high))


def exact(got, want):
    assert type(got) is tuple and len(got) == 4
    assert type(got[0]) is int and got == want, (got, want)
    for lane in got[1:]:
        assert type(lane) is tuple and len(lane) == 3
        assert all(type(v) is int and v.bit_length() <= 256 for v in lane)
    assert len(repr(got)) <= 8192


def splits(data):
    n = len(data)
    want = reference(data)
    exact(scan(data), want)
    for i in range(n+1):
        exact(merge(scan(data[:i]), scan(data[i:])), want)
        j = i + (17*i+7) % (n-i+1)
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, b), c), want)
        exact(merge(a, merge(b, c)), want)


def exercise(stream):
    first, second = special(), special()
    saved = []
    for data, other in zip(stream, reversed(stream)):
        for engine, snapshot in ((first, data), (second, other)):
            want = reference(snapshot)
            exact(scan(snapshot), want)
            reply = engine.apply(snapshot)
            exact(reply, want)
            saved.append((reply, want))
    return saved


def boundary_cases():
    example = bytes((5, 253, 1, 249, 4, 0, 4, 255, 254))
    exact(scan(example), (9, (2, -2, 5), (0, -3, 1), (-1, -1, 1)))
    for size in range(5):
        for row in product((0, 127, 128, 255), repeat=size):
            splits(bytes(row))
    splits(bytes(range(256)))
    stream = [b"", example, example, example[3:6]+example[:3]+example[6:]]
    for seed in (1, 2):
        draw = Random(seed).random
        raw = bytes(int(draw()*256) for _ in range(1153))
        splits(raw[:389])
        for n in (1, 2, 3, 191, 192, 193, 383, 384, 385, 1153):
            data = raw[:n]
            stream.extend((data, data[1:]+data[:1], data[::-1], data))
        for i in (0, 1, 191, 192, 193, 575, 576, 1152):
            stream.append(raw[:i] + bytes([raw[i] ^ 255]) + raw[i+1:])
    full = bytes(range(256)) * 512
    stream.extend((full, full[:-1]+b"\x80", full[::-1], b"", b""))
    return exercise(stream)


def main():
    saved = boundary_cases()
    previous = None
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
        name, = sample
        assert type(name) is str and name == "Delivery crate rack planning"
        stream = sample[name]
        assert type(stream) is tuple and 4 <= len(stream) <= 64
        assert previous != stream
        previous = stream
        assert all(type(s) is bytes and len(s) <= 131072 and len(s) % 3 == 0
                   for s in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000
        saved.extend(exercise(stream))
        print(seed, len(stream), "snapshots", total, "bytes")
    for reply, want in saved:
        exact(reply, want)
    print("All splits, full snapshots and retained replies passed.")


if __name__ == "__main__":
    main()

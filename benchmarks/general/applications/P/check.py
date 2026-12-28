"""Independent shot-by-shot checks for snapshots, cuts and retained replies."""
from itertools import product
from random import Random

import workload


def reference(data):
    made = missed = breaks = best = opening = current = 0
    for i, event in enumerate(data):
        if event == 1:
            made += 1
            current += 1
            best = max(best, current)
            if current == i + 1:
                opening = current
        else:
            if event == 0:
                missed += 1
            else:
                breaks += 1
            current = 0
    return made, missed, breaks, best, opening, current


def exact(value, expected):
    assert type(value) is tuple and len(value) == 6
    assert all(type(n) is int and 0 <= n < 2**256 for n in value)
    assert len(repr(value)) <= 8192
    assert value == expected, (value, expected)


def check(player, data, cuts):
    expected = reference(data)
    exact(workload.scan(data), expected)
    answer = player.apply(data)
    exact(answer, expected)
    for cut in cuts:
        a = workload.scan(data[:cut])
        b = workload.scan(data[cut:])
        exact(workload.merge(a, b), expected)
    return answer, expected


def small():
    player = workload.special()
    example = bytes([1, 1, 0, 1, 255, 1, 1, 1])
    answer, _ = check(player, example, range(9))
    assert answer == (6, 1, 1, 3, 2, 3)
    for length in range(7):
        for values in product((0, 1, 255), repeat=length):
            data = bytes(values)
            _, expected = check(player, data, range(length + 1))
            if length > 4:
                continue
            for i in range(length + 1):
                for j in range(i, length + 1):
                    a = workload.scan(data[:i])
                    b = workload.scan(data[i:j])
                    c = workload.scan(data[j:])
                    exact(workload.merge(workload.merge(a, b), c), expected)
                    exact(workload.merge(a, workload.merge(b, c)), expected)
    arbitrary = bytes(range(256)) + b"\x01" * 31 + bytes(reversed(range(256)))
    check(player, arbitrary, range(len(arbitrary) + 1))
    for data in (b"\x01" * 131072, b"\x02" + b"\x01" * 131070 + b"\x80",
                 b"\x00" * 4096, b"\xee" * 4096, b"\x01\x00" * 2048,
                 b"\xff".join(b"\x01" * n for n in range(1, 100))):
        check(player, data, (0, 1, len(data) // 2, len(data) - 1, len(data)))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    small()
    first, second = workload.special(), workload.special()
    assert first is not second
    saved = []
    previous = None
    for seed in (1, 2):
        generated = workload.cases(seed)
        assert type(generated) is dict and len(generated) == 1
        (name, frames), = generated.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(frames) is tuple and 4 <= len(frames) <= 64
        assert all(type(s) is bytes and len(s) <= 131072 for s in frames)
        assert 80000 <= sum(map(len, frames)) <= 1600000
        if previous:
            assert name == previous[0] and frames != previous[1]
        previous = name, frames
        rng = Random(seed)
        prior = None
        for data in frames:
            drills = data.split(b"\xff")
            assert 280 <= len(drills) <= 364
            assert all(len(d) == 50 and max(d) <= 1 for d in drills)
            if prior is not None:
                assert any(prior[-k:] == drills[:k] for k in range(140, 183))
            prior = drills
            n = len(data)
            cuts = (0, 1, 49, 50, 51, 52, n // 2, n - 1, n)
            answer, expected = check(first, data, cuts)
            saved.append((data, answer, expected))
            accumulated = workload.scan(b"")
            pos = 0
            while pos < n:
                stop = pos + 1 + int(rng.random() * 257)
                accumulated = workload.merge(accumulated, workload.scan(data[pos:stop]))
                pos = stop
            exact(accumulated, expected)
        assert workload.cases(seed) == generated
        print(seed, len(frames), "snapshots", sum(map(len, frames)), "bytes")
        for size in (13, 79, 213, 521):
            data = bytes(int(256 * rng.random()) for _ in range(size))
            check(second, data, range(size + 1))
    for data, answer, expected in reversed(saved):
        exact(second.apply(data), expected)
        exact(answer, expected)
    print("All checks passed")


if __name__ == "__main__":
    main()

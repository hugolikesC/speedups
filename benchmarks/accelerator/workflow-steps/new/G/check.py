"""Check the tape layout, signed motion and reproducible request generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, jobs = data
    assert all(type(seq) is tuple for seq in data)
    assert len(nxt) == len(cost) == n and len(jobs) == m
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    assert all(type(v) is int and 10 <= abs(v) <= 33 for v in cost)
    for job in jobs:
        assert type(job) is tuple and len(job) == 2
        pc, count = job
        assert type(pc) is int and 0 <= pc < n
        assert type(count) is int and horizon // 2 <= count <= horizon
    if m:
        assert jobs[0][1] == horizon


def check_passes(nxt, cost):
    # The first address of each tape starts its repeating portion.
    # Reconstruct the actual execution order, ignoring physical adjacency.
    seen = set()
    for start in range(len(nxt)):
        if start in seen:
            continue
        feeds = []
        pc = start
        while pc not in seen:
            seen.add(pc)
            feeds.append(cost[pc])
            pc = nxt[pc]
        if pc != start or len(nxt) < 3:
            assert all(v > 0 for v in feeds)
            continue
        pos = 0
        advance = 0
        while pos < len(feeds):
            turn = pos
            while turn < len(feeds) and feeds[turn] > 0:
                turn += 1
            outward = feeds[pos:turn]
            length = len(outward)
            assert 1 <= length <= 8
            assert feeds[turn:turn+length] == [-v for v in reversed(outward)]
            assert feeds[turn+length:turn+2*length] == outward
            advance += sum(outward)
            pos += 3 * length
        assert pos == len(feeds) and sum(feeds) == advance


def independent(nxt, cost, jobs):
    result = []
    for pc, remaining in jobs:
        advance = retreat = 0
        while remaining:
            old = pc
            pc = nxt[old]
            if cost[old] > 0:
                advance += cost[old]
            else:
                retreat -= cost[old]
            remaining -= 1
        result.append((pc, advance - retreat))
    return tuple(result)


def example():
    # The two-interval repeat visits addresses 0, 3, 4, 1, 2, 5.
    # Its first four moves cancel. The last two add 20 + 25.
    # Entry 6 adds 14 + 18 before instruction 0.
    data = ((3, 2, 5, 4, 1, 0, 7, 0), (20, -20, 20, 25, -25, 25, 14, 18),
            ((6, 4), (4, 2), (0, 4), (0, 6), (0, 8), (7, 0), (6, 4)))
    expected = ((4, 77), (2, -45), (2, 0), (0, 45), (4, 90), (7, 0), (4, 77))
    assert direct(*data) == independent(*data) == expected
    check_passes(*data[:2])


def invariant(a, b):
    assert a[:2] == b[:2]
    assert tuple(job[0] for job in a[2]) == tuple(job[0] for job in b[2])


def main():
    example()
    for i in range(240):
        n = 1 + i
        seed = 347*i - 313
        m = (7*i + 3) % 20
        h = (0, 1, 2, 3, 12, 35, 60, 109, 172)[i % 9]
        data = generate(seed, n, m, h)
        schema(data, n, m, h)
        assert data == generate(seed, n, m, h)
        check_passes(*data[:2])
        other = generate(seed, n, m, h+41)
        schema(other, n, m, h+41)
        invariant(data, other)
        actual = direct(*data)
        assert type(actual) is tuple and len(actual) == m
        for pair in actual:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int for v in pair)
        assert actual == independent(*data)
    # Only generate and examine the inputs at the large horizon.
    data = generate(184, 4096, 1024, 10**15)
    schema(data, 4096, 1024, 10**15)
    invariant(data, generate(184, 4096, 1024, 0))
    assert data[:2] != generate(185, 4096, 0, 0)[:2]
    assert min(data[1]) < 0 < max(data[1])
    assert len(set(data[0])) < 4096
    assert len({pc for pc, _ in data[2]}) > 1
    assert len({steps for _, steps in data[2]}) > 1
    print("OK, hand example, 240 short tapes and large-horizon generation")


if __name__ == "__main__":
    main()

"""Check immutable workflow inputs and command-by-command traffic totals."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def pairs(rows, count):
    assert type(rows) is tuple and len(rows) == count
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int


def validate(data, n, m, horizon):
    assert 1 <= n <= 200_000 and 0 <= m <= 200_000 and 0 <= horizon <= 10**15
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is type(cost) is tuple
    assert len(nxt) == len(cost) == n
    assert all(type(y) is int and 0 <= y < n for y in nxt)
    assert all(type(c) is int and 4 <= c <= 1_000_000 for c in cost)
    for pc, target in enumerate(nxt):
        if target != pc+1:
            assert target <= pc and cost[pc] == 4
    pairs(queries, m)
    if m:
        assert queries[0][1] == horizon
    for pc, steps in queries:
        assert 0 <= pc < n and horizon//2 <= steps <= horizon


def replay(data):
    nxt, cost, queries = data
    instructions = tuple(zip(cost, nxt))
    expected = []
    for pc, remaining in queries:
        charges = []
        while remaining:
            amount, pc = instructions[pc]
            charges.append(amount)
            remaining -= 1
        expected.append((pc, sum(charges)))
    got = direct(*data)
    pairs(got, len(queries))
    assert got == tuple(expected)


def hand_checked():
    # A two-command loop costs 772 + 4 bytes. Starting at address 2
    # adds one 20-byte update, another blend and a yield to address 0.
    nxt = (1, 0, 3, 4, 0)
    cost = (772, 4, 20, 772, 4)
    queries = ((2, 0), (2, 1), (2, 3), (2, 5), (1, 3), (0, 2), (2, 3))
    answers = ((2, 0), (3, 20), (0, 796), (0, 1572), (0, 780), (0, 776), (0, 796))
    assert direct(nxt, cost, queries) == answers
    assert direct((1, 1), (5, -3), ((0, 4), (1, 0))) == ((1, -4), (1, 0))


def fixed_part(data):
    return data[0], data[1], tuple(pc for pc, _ in data[2])


def check():
    hand_checked()
    sizes = (1, 2, 3, 4, 5, 8, 11, 16, 33, 61, 97, 135, 190, 257, 393, 588)
    counts = (0, 1, 2, 7, 13, 29)
    horizons = (0, 1, 2, 3, 6, 11, 23, 44, 77)
    tested = 0
    for j, n in enumerate(sizes):
        for k in range(15):
            seed = 0 if k == 0 else (-1)**k * (k*101 + j)
            m = counts[(j+k) % len(counts)]
            horizon = horizons[(3*j+k) % len(horizons)]
            data = generate(seed, n, m, horizon)
            validate(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            alt = generate(seed, n, m, 79-horizon)
            validate(alt, n, m, 79-horizon)
            assert fixed_part(alt) == fixed_part(data)
            replay(data)
            replay(alt)
            tested += 1
    assert tested >= 180

    # Large horizons exercise generation alone.
    n, m = 4093, 233
    for seed in (1, -27, 2**80+39):
        data = generate(seed, n, m, 10**15)
        validate(data, n, m, 10**15)
        assert data == generate(seed, n, m, 10**15)
        assert fixed_part(data) == fixed_part(generate(seed, n, m, 0))
        assert fixed_part(data) != fixed_part(generate(seed+1, n, m, 0))
        assert len(set(data[1])) > 5
        assert len(set(steps for _, steps in data[2])) > m//2
    print("Checks passed")


if __name__ == "__main__":
    check()

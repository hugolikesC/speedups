"""Check deterministic station tables, forecast scenarios and delivered volumes."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(part) is tuple for part in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    for state, (target, amount) in enumerate(zip(nxt, cost)):
        assert type(target) is int and 0 <= target < n
        assert type(amount) is int and 0 <= amount <= 1000000
        # Waiting for a pulse increases the stored volume at the same valve.
        if amount == 0:
            assert target > state
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, ticks = query
        assert type(start) is int and 0 <= start < n
        assert type(ticks) is int and horizon // 2 <= ticks <= horizon
    if queries:
        assert queries[0][1] == horizon
    for i in range(0, m - 2, 3):
        actual, low, high = queries[i:i + 3]
        assert low[0] <= actual[0] <= high[0]
        assert low[1] == actual[1] == high[1]


def reference(nxt, cost, queries):
    transitions = tuple(zip(nxt, cost))
    results = []
    for start, count in queries:
        pos = start
        volumes = []
        while len(volumes) < count:
            pos, volume = transitions[pos]
            volumes.append(volume)
        results.append((pos, sum(volumes)))
    return tuple(results)


def example():
    # A 20 litre tank receives up to 20 litres per slot, with pulses of 30
    # and 10 litres. States alternate valves at levels 0, 10 and 20 litres.
    nxt = (4, 2, 1, 4, 3, 4)
    cost = (0, 10, 30, 10, 30, 10)
    queries = ((0, 0), (0, 1), (0, 2), (0, 5), (5, 3), (2, 4), (0, 2))
    # From empty the first slot stores water. The next four deliver
    # 30 + 10 + 30 + 10 litres and return to the full tank at valve zero.
    expected = ((0, 0), (4, 0), (3, 30), (4, 80), (4, 50), (2, 80), (3, 30))
    assert direct(nxt, cost, queries) == expected
    assert reference(nxt, cost, queries) == expected


def check_small(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    assert generate(seed, n, m, horizon) == data
    validate(data, n, m, horizon)
    result = direct(*data)
    assert type(result) is tuple and len(result) == m
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
    assert result == reference(*data)
    extended = generate(seed, n, m, 10**15)
    validate(extended, n, m, 10**15)
    assert data[:2] == extended[:2]
    assert tuple(q[0] for q in data[2]) == tuple(q[0] for q in extended[2])


if __name__ == "__main__":
    example()
    count = 0
    for seed in (-57, 0, 1, 34, 67, 2**70 + 13):
        for n in (1, 2, 6, 11, 24, 37, 96, 213, 523):
            for m, horizon in ((0, 3), (1, 0), (2, 1), (8, 2), (15, 23), (29, 144)):
                check_small(seed, n, m, horizon)
                count += 1
    left = generate(47, 4096, 512, 10**15)
    right = generate(48, 4096, 512, 10**15)
    for data in (left, right):
        validate(data, 4096, 512, 10**15)
        assert min(data[1]) == 0 and max(data[1]) > 0
        assert min(t for _, t in data[2]) < 10**15
    assert all(a != b for a, b in zip(left, right))
    assert left[:2] == generate(47, 4096, 0, 1)[:2]
    print(count, "small cases, hand example and long-horizon generation passed")

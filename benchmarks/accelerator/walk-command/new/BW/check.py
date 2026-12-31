"""Small independent checks of the assignment lists and their replay."""

from collections import deque
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_pairs(items, length):
    assert type(items) is tuple and len(items) == length
    for item in items:
        assert type(item) is tuple and len(item) == 2
        assert all(type(v) is int for v in item)


def validate(inputs, n, m, horizon):
    assert type(inputs) is tuple and len(inputs) == 3
    nxt, cost, queries = inputs
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(v) is int and -10**6 <= v <= 10**6 for v in cost)
    check_pairs(queries, m)
    if queries:
        assert queries[0][1] == horizon
    assert all(0 <= v < n and horizon//2 <= k <= horizon for v, k in queries)


def audit_rotations(nxt, cost):
    # Remove temporary chains. Check the surviving rotations against a
    # separately constructed order starting at the shortest walk.
    incoming = [0] * len(nxt)
    for dest in nxt:
        incoming[dest] += 1
    queue = deque(i for i, degree in enumerate(incoming) if degree == 0)
    depth = [0] * len(nxt)
    while queue:
        bay = queue.popleft()
        dest = nxt[bay]
        depth[dest] = max(depth[dest], depth[bay]+1)
        incoming[dest] -= 1
        if incoming[dest] == 0:
            queue.append(dest)
    assert max(depth) <= 10
    for start in range(len(nxt)):
        if not incoming[start]:
            continue
        cycle = []
        bay = start
        while incoming[bay]:
            incoming[bay] = 0
            cycle.append((cost[bay], bay))
            bay = nxt[bay]
        assert bay == start
        choices = deque(sorted(cycle))
        prev = choices[0][1]
        for i in range(len(cycle)):
            current = choices.pop() if i % 2 else choices.popleft()
            assert prev == current[1]
            prev = nxt[prev]
        assert prev == min(cycle)[1]


def replay(inputs):
    nxt, cost, queries = inputs
    lookup = dict(enumerate(zip(nxt, cost)))
    expected = []
    for start, count in queries:
        current = start
        charged = []
        while count:
            current, distance = lookup[current]
            charged.append(distance)
            count -= 1
        expected.append((current, sum(charged)))
    actual = direct(*inputs)
    check_pairs(actual, len(queries))
    assert actual == tuple(expected)


def manual():
    # The four permanent bays rotate 0, 3, 1, 2. The two temporary
    # assignments at 4 and 5 add 850 before the first saving of 700.
    nxt = (3, 2, 0, 1, 5, 0)
    cost = (-700, -300, 100, 500, 400, 450)
    queries = ((0, 0), (0, 1), (0, 4), (4, 3), (5, 2), (4, 3))
    answers = ((0, 0), (3, -700), (0, -400), (3, 150), (3, -250), (3, 150))
    assert direct(nxt, cost, queries) == answers
    assert direct((0,), (19,), ()) == ()


def stable_part(data):
    return data[0], data[1], tuple(request[0] for request in data[2])


def main():
    manual()
    sizes = (1, 2, 3, 4, 5, 6, 7, 13, 27, 28, 29, 47, 58, 79, 118, 181, 327, 679)
    horizons = (0, 1, 2, 5, 9, 13, 20, 37, 61, 85, 106)
    counts = (0, 1, 4, 11, 23, 30)
    attempts = 0
    for i, n in enumerate(sizes):
        for j, horizon in enumerate(horizons):
            seed = (i*17+j) * (-1)**j
            m = counts[(i+j) % len(counts)]
            data = generate(seed, n, m, horizon)
            validate(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            audit_rotations(*data[:2])
            replay(data)
            changed = generate(seed, n, m, 109-horizon)
            validate(changed, n, m, 109-horizon)
            assert stable_part(data) == stable_part(changed)
            replay(changed)
            attempts += 1
    assert attempts >= 180

    # Long schedules are generated only.
    for seed in (0, 1, -400, 2**77+9):
        n, m, horizon = 3517, 173, 10**15
        sample = generate(seed, n, m, horizon)
        validate(sample, n, m, horizon)
        assert sample == generate(seed, n, m, horizon)
        assert stable_part(sample) == stable_part(generate(seed, n, m, 0))
        assert sample[:2] != generate(seed+1, n, m, horizon)[:2]
        assert min(sample[1]) < 0 < max(sample[1])
        assert len(set(q[1] for q in sample[2])) > m//2
    print("Checks passed")


if __name__ == "__main__":
    main()

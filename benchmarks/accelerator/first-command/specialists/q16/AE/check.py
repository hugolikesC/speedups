"""Small direct checks, shared tails and an independent long-window oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def verify(data, expected):
    result = solve(*data)
    assert type(result) is tuple and result == expected
    assert all(type(row) is tuple and len(row) == 2 and
               type(row[0]) is int and type(row[1]) is int for row in result)
    assert solve(data[0], data[1], data[2][::-1]) == expected[::-1]


def doubled(nxt, cost, queries):
    states = [s for s, _ in queries]
    totals = [0] * len(states)
    bit = 1
    longest = max(k for _, k in queries)
    while bit <= longest:
        for i, (_, steps) in enumerate(queries):
            if steps & bit:
                totals[i] += cost[states[i]]
                states[i] = nxt[states[i]]
        bit *= 2
        if bit <= longest:
            cost = tuple(c + cost[j] for c, j in zip(cost, nxt))
            nxt = tuple(nxt[j] for j in nxt)
    return tuple(zip(states, totals))


def check_joins(direct):
    # Each slot adds three units. The valves draw one, three and two.
    # Request later readings first to split one long tail into short pieces.
    nxt, costs = [], []
    for tank in range(32):
        for valve, demand in enumerate((1, 3, 2)):
            stored = min(31, tank + 3 - demand)
            nxt.append(3 * stored + (valve + 1) % 3)
            costs.append(10 * demand)
    path = [0]
    for _ in range(32):
        path.append(nxt[path[-1]])
    queries = [(path[i], 9) for i in (26, 21, 17, 10, 4, 0)]
    queries.extend((0, k) for k in range(38))
    queries.extend((state, 13) for state in range(len(nxt)))
    data = (tuple(nxt), tuple(costs), tuple(queries))
    verify(data, direct(*data))


def main(path):
    spec = spec_from_file_location("irrigation_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for i, size in enumerate((1, 2, 4, 7, 8, 15, 24, 35, 63, 97, 125, 171)):
        for j, horizon in enumerate((0, 1, 4, 8, 9, 10, 17, 31, 54, 81, 145)):
            data = workload.generate(137*i + j, size, 1 + (5*i + j) % 23, horizon)
            verify(data, workload.direct(*data))
    verify(workload.generate(42, 67, 0, 10**15), ())
    check_joins(workload.direct)

    # A single valve waits two slots, delivers fifty litres, then repeats.
    queries = tuple((0, k) for k in (0, 1, 2, 3, 8, 9, 10, 10**15, 10**15))
    expected = tuple(((0, 2, 3)[k % 3], 50 * (k // 3)) for _, k in queries)
    verify(((2, 3, 3, 0), (0, 0, 0, 50), queries), expected)

    for n, m in ((1, 7), (32, 15), (183, 42), (641, 84), (1400, 3)):
        data = workload.generate(129 + n, n, m, 10**15)
        verify(data, doubled(*data))
        nxt, cost, queries = data
        first = solve(nxt, cost, tuple((s, k // 3) for s, k in queries))
        second = solve(nxt, cost, tuple((u, k - k // 3)
                                        for (u, _), (_, k) in zip(first, queries)))
        joined = tuple((end, a + b) for (_, a), (end, b) in zip(first, second))
        assert joined == solve(*data)
    print("All checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    main(sys.argv[1])

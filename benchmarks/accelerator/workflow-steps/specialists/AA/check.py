"""Check conveyor totals against literal steps and independent orbit sums."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("inspection_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def compare(nxt, cost, queries, expected):
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(expected) == len(queries)
    for i, reply in enumerate(actual):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is int and type(reply[1]) is int
        assert reply == expected[i], (len(nxt), queries[i], reply, expected[i])


def orbit(nxt, cost, start, steps):
    # No assumptions about marker numbering, component size or belt layout.
    order = []
    seen = {}
    x = start
    while x not in seen:
        seen[x] = len(order)
        order.append(x)
        x = nxt[x]
    head = seen[x]
    if steps < head:
        return order[steps], sum(cost[u] for u in order[:steps])
    circuit = order[head:]
    laps, rest = divmod(steps - head, len(circuit))
    total = sum(cost[u] for u in order[:head])
    total += laps * sum(cost[u] for u in circuit)
    total += sum(cost[u] for u in circuit[:rest])
    return circuit[rest], total


def generated(app):
    horizons = (0, 1, 2, 7, 8, 9, 12, 15, 23, 55, 89, 137)
    sizes = (1, 2, 4, 9, 10, 11, 12, 20, 35, 36, 45, 72, 126, 135, 136, 225, 513, 1061)
    for i, size in enumerate(sizes):
        for j, horizon in enumerate(horizons):
            m = (1, 2, 4, 17, 31)[(i + j) % 5]
            data = app.generate(i * 37 + j - 12, size, m, horizon)
            compare(*data, app.direct(*data))
    empty = app.generate(17, 83, 0, 91)
    compare(*empty, ())


def boundaries(app):
    # Fully cover starts. Stop just before, on and after each of the
    # first three backward edges, including the arm-to-feeder transfer.
    for n in (1, 9, 10, 33, 146):
        nxt, cost, _ = app.generate(91 + n, n, 0, 0)
        queries = [(0, 140)]
        for start in range(n):
            queries.append((start, 0))
            state = start
            turns = 0
            for step in range(1, 141):
                dest = nxt[state]
                if dest <= state:
                    queries.extend(((start, step - 1), (start, step), (start, step + 1)))
                    turns += 1
                    if turns == 3:
                        break
                state = dest
        queries = tuple(queries)
        expected = app.direct(nxt, cost, queries)
        compare(nxt, cost, queries, expected)
        for request, reply in zip(queries, expected):
            compare(nxt, cost, (request,), (reply,))


def huge(app):
    for n, m in ((1, 3), (9, 11), (13, 20), (4099, 5), (4099, 192)):
        nxt, cost, requests = app.generate(8013 + n, n, m, 10**15)
        queries = requests + (requests[0], (n - 1, 10**15 - 1), (0, 0), requests[0])
        expected = tuple(orbit(nxt, cost, s, k) for s, k in queries)
        compare(nxt, cost, queries, expected)


if __name__ == "__main__":
    application = load_application(sys.argv[1])
    generated(application)
    boundaries(application)
    huge(application)
    print("Checked 216 small trials, empty input, transfer boundaries and five huge batches.")

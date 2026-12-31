"""Verify the four planning calculations without executing source strings."""

import ast
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import RANGES, SUM, direct, generate


KINDS = {"sum", "ranges", "step", "walk"}


def source_check():
    tree = ast.parse(inspect.getsource(direct))
    expressions = [
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name) and node.value.func.id == "sum"
    ]
    assert len(expressions) == 2
    for source, expected in zip((SUM, RANGES), expressions):
        assert source == source.strip() and len(source.encode("ascii")) <= 280
        assert all(32 <= ord(c) <= 126 for c in source) and ";" not in source
        statement, = ast.parse(source).body
        assert ast.dump(statement.value) == ast.dump(expected)


def integers(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(v) is int and -10000 <= v <= 10000 for v in values)


def hardware(data):
    assert type(data) is dict and set(data) == {"orders", "fittings"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            integers(row, 4)
    unit_cost = {}
    for model, pieces, price, _ in data["fittings"]:
        unit_cost[model] = unit_cost.get(model, 0) + pieces * price
    return sum(units * unit_cost[model] for model, units, _, _ in data["orders"])


def tape(data):
    assert type(data) is dict and set(data) == {"n", "copies", "span", "gain", "depth", "taper"}
    integers(tuple(data.values()), 6)
    n = data["n"]
    assert 0 <= n <= 18 and data["depth"] > (n - 1) * data["taper"]
    # Sum of col+1 and sum of col*(col+1) across all columns.
    panels = n * (n + 1) // 2
    increments = (n - 1) * n * (n + 1) // 3
    base = data["span"] + 2 * data["depth"]
    return data["copies"] * (panels * base + increments * (data["gain"] - data["taper"]))


def stock(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    assert 2 <= d <= 5 and type(ticks) is int and 0 <= ticks <= 120
    integers(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    shifts = []
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            integers(row, d + 1)
        destinations = []
        for station in range(d):
            column = [row[station] for row in matrix]
            assert column.count(1) == 1 and column.count(0) == d - 1
            destination = column.index(1)
            assert station <= destination <= station + 1
            destinations.append(destination)
        shifts.append((destinations, [row[-1] for row in matrix]))
    # Dispatch whole batches from each old station using the routing
    # interpretation, independently of the direct matrix products.
    for turn in range(ticks):
        destinations, offsets = shifts[turn % len(shifts)]
        following = offsets.copy()
        for slot, kits in zip(destinations, state):
            following[slot] += kits
        assert sum(following) == sum(state) + sum(offsets)
        assert all(abs(v) <= 10**12 for v in following)
        state = tuple(following)
    return state


def tours(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, requests = data
    n = len(nxt)
    assert 2 <= n <= 40
    integers(nxt, n)
    integers(cost, n)
    assert all(0 <= v < n for v in nxt)
    assert type(requests) is tuple and 1 <= len(requests) <= 16
    length = nxt.index(0) + 1
    assert nxt[:length] == tuple(range(1, length)) + (0,)
    assert all(nxt[i] < i for i in range(length, n))
    prefix = [0]
    for seconds in cost[:length]:
        prefix.append(prefix[-1] + seconds)
    answers = []
    for request in requests:
        integers(request, 2)
        x, steps = request
        assert 0 <= x < n and 0 <= steps <= 200
        elapsed = 0
        while x >= length and steps:
            elapsed += cost[x]
            steps -= 1
            x = nxt[x]
        if x < length:
            rounds, dest = divmod(x + steps, length)
            elapsed += rounds * prefix[-1] + prefix[dest] - prefix[x]
            x = dest
        answers.append((x, elapsed))
    return tuple(answers)


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(right) is tuple:
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def hand_checks():
    parts = {
        "orders": ((2, 3, 71, 2), (5, 4, 72, 1), (2, 1, 73, 4)),
        "fittings": ((2, 6, 10, 1), (2, 2, 45, 2), (5, 4, 8, 3)),
    }
    assert direct("sum", SUM, parts) == 4 * 150 + 4 * 32
    sizes = dict(n=2, copies=2, span=400, gain=10, depth=300, taper=5)
    assert direct("ranges", RANGES, sizes) == 2 * (1000 + 1010 + 1000)
    first = ((0, 0, 0, 4), (1, 0, 0, 0), (0, 1, 1, -2))
    second = ((0, 0, 0, 1), (1, 1, 0, 0), (0, 0, 1, -3))
    # Successive states are (4, 2, 0), (1, 6, -3), then (4, 1, 1).
    assert direct("step", "", ((2, 3, -1), (first, second), 3)) == (4, 1, 1)
    route = ((1, 2, 0, 1), (8, 2, 3, 5), ((0, 3), (3, 5), (3, 0), (3, 5)))
    assert direct("walk", "", route) == ((0, 13), (2, 20), (3, 0), (2, 20))


def plan_check(block):
    jobs = {kind: data for kind, _, data in block}
    assert set(jobs) == KINDS
    orders, fittings = jobs["sum"]["orders"], jobs["sum"]["fittings"]
    assert jobs["ranges"]["copies"] == orders[0][1]
    assert {order[0] for order in orders} == {part[0] for part in fittings}
    _, costs, trips = jobs["walk"]
    assert trips[0] == (0, 1 + len(fittings))
    for model, pieces, _, location in fittings:
        needed = sum(units * pieces for key, units, _, _ in orders if key == model)
        handling = 2 * ((needed + 7) // 8)
        assert 6 <= costs[location] - handling <= 18


def main():
    source_check()
    hand_checks()
    controls = {"sum": hardware, "ranges": tape, "step": stock, "walk": tours}
    sources = {"sum": SUM, "ranges": RANGES, "step": "", "walk": ""}
    checked = 0
    for seed in (0, 1, -511, 2**93 + 19):
        batch = generate(seed, 128)
        assert type(batch) is tuple and len(batch) == 128 and batch == generate(seed, 128)
        counts = range(128) if seed == 0 else (0, 1, 7, 8, 17, 65, 127)
        for count in counts:
            assert generate(seed, count) == batch[:count]
        for start in range(0, len(batch), 4):
            plan_check(batch[start:start + 4])
        for start in range(len(batch) - 7):
            assert {job[0] for job in batch[start:start + 8]} == KINDS
        for job in batch:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is type(source) is str and source == sources[kind]
            encoding = json.dumps(job, separators=(",", ":"))
            assert len(encoding.encode("ascii")) <= 4096
            expected = controls[kind](data)
            assert exact(direct(*job), expected), (seed, kind, data)
            assert json.dumps(job, separators=(",", ":")) == encoding
            checked += 1
    print(f"Verified {checked} mixed jobs, four hand examples and both syntax trees")


if __name__ == "__main__":
    main()

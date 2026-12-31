"""Independent arithmetic and schema checks for dispatch sheets."""

import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import workload
finally:
    sys.path.pop(0)


KINDS = {"sum", "ranges", "step", "walk"}


def sources():
    tree = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    actual = [ast.dump(node) for node in ast.walk(direct)
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id == "sum"]
    assert len(actual) == 2
    for text in (workload.MASS, workload.TRAY_TIME):
        assert text.isascii() and text.strip() == text and len(text) <= 280
        assert text.splitlines() == [text] and ";" not in text
        assert ast.dump(ast.parse(text, mode="eval").body) in actual


def numbers(item):
    if type(item) is int:
        assert -10000 <= item <= 10000
    else:
        assert type(item) is tuple
        for part in item:
            numbers(part)


def weighing(data):
    assert type(data) is dict and data.keys() == {"orders", "packs"}
    for table in data.values():
        numbers(table)
        assert type(table) is tuple and 1 <= len(table) <= 18
        assert all(len(row) == 4 and all(type(v) is int for v in row) for row in table)
    catalog = {k: (size, piece, tare) for k, size, piece, tare in data["packs"]}
    assert len(catalog) == len(data["packs"])
    mass = 0
    for sku, trays, loose, wrap in data["orders"]:
        size, piece, tare = catalog[sku]
        assert 0 <= loose < size
        mass += trays * (size * piece + tare) + loose * piece + wrap
    return mass


def exposure(plan):
    assert type(plan) is dict and plan.keys() == {"n", "trays", "drive", "drift"}
    assert all(type(v) is int and abs(v) <= 10000 for v in plan.values())
    n = plan["n"]
    assert 0 <= n <= 18
    # Each leg carries the remaining orders.
    aboard = n * plan["trays"] + n * (n - 1) // 2
    total = 0
    for leg in range(n):
        seconds = plan["drive"] + leg * plan["drift"]
        assert seconds > 0
        total += aboard * seconds
        aboard -= plan["trays"] + leg
    assert aboard == 0
    return total


def inventory(data):
    numbers(data)
    state, schedule, ticks = data
    d = len(state)
    assert 2 <= d <= 5 and 1 <= len(schedule) <= 4 and 0 <= ticks <= 120
    pool = sum(state)
    cycle = []
    for mat in schedule:
        assert len(mat) == d and all(len(row) == d + 1 for row in mat)
        assert [sum(col) for col in zip(*mat)] == [1] * d + [0]
        assert mat[1][-1] == -mat[0][-1] > 0
        cycle.append(mat[1][-1])
    # No more than d-1 batches are outstanding. Even before returns the
    # pool covers one more dispatch. All counts stay between zero and pool.
    assert d * max(cycle + list(state[1:])) <= pool <= 10**12
    history = list(reversed(state[1:]))
    history.extend(cycle[i % len(cycle)] for i in range(ticks))
    out = tuple(reversed(history[-(d - 1):]))
    return (pool - sum(out),) + out


def route(data):
    numbers(data)
    nxt, cost, queries = data
    size = len(nxt)
    assert 2 <= size <= 40 and len(cost) == size and all(0 <= v < size for v in nxt)
    assert 1 <= len(queries) <= 16
    result = []
    for site, steps in queries:
        assert 0 <= site < size and 0 <= steps <= 200
        seen, path, prefix = {}, [], [0]
        while site not in seen:
            seen[site] = len(path)
            path.append(site)
            prefix.append(prefix[-1] + cost[site])
            site = nxt[site]
        start = seen[site]
        if steps < start:
            result.append((path[steps], prefix[steps]))
        else:
            laps, offset = divmod(steps - start, len(path) - start)
            drift = prefix[start + offset] + laps * (prefix[-1] - prefix[start])
            result.append((path[start + offset], drift))
    return tuple(result)


def hand_examples():
    direct = workload.direct
    order = {"orders": ((12, 2, 3, 50),), "packs": ((12, 6, 100, 400),)}
    assert direct("sum", workload.MASS, order) == 2350
    plan = {"n": 3, "trays": 2, "drive": 300, "drift": 10}
    assert direct("ranges", workload.TRAY_TIME, plan) == 6150
    matrices = (((1, 1, -5), (0, 0, 5)), ((1, 1, -2), (0, 0, 2)))
    assert direct("step", "", ((8, 3), matrices, 3)) == (6, 5)
    trip = ((1, 0), (15, -5), ((0, 0), (0, 3), (1, 2)))
    assert direct("walk", "", trip) == ((0, 0), (1, 25), (1, 10))


def encoded(job):
    return json.dumps(job, separators=(",", ":")).encode("ascii")


def generated():
    checks = {"sum": weighing, "ranges": exposure, "step": inventory, "walk": route}
    texts = {"sum": workload.MASS, "ranges": workload.TRAY_TIME, "step": "", "walk": ""}
    orders = set()
    for seed in (-10**40, 0, 29, 2**130 + 7):
        jobs = workload.generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        counts_to_check = range(129) if seed == 0 else (0, 1, 3, 7, 8, 9, 63, 127, 128)
        for count in counts_to_check:
            prefix = workload.generate(seed, count)
            assert type(prefix) is tuple and prefix == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {kind for kind, _, _ in jobs[i:i + 8]} == KINDS
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, text, data = job
            assert type(kind) is str and type(text) is str and text == texts[kind]
            raw = encoded(job)
            assert len(raw) <= 4096
            result = workload.direct(*job)
            assert type(result) is (int if text else tuple)
            if kind == "step":
                assert all(type(v) is int and 0 <= v <= 10**12 for v in result)
            if kind == "walk":
                assert all(type(row) is tuple and len(row) == 2 for row in result)
                assert all(type(v) is int for row in result for v in row)
            assert result == checks[kind](data)
            assert encoded(job) == raw
        for i in range(0, len(jobs), 4):
            sheet = {kind: data for kind, _, data in jobs[i:i + 4]}
            assert sheet.keys() == KINDS
            orders.add(tuple(sheet))
            counts = sorted(row[1] for row in sheet["sum"]["orders"])
            plan = sheet["ranges"]
            assert counts == [plan["trays"] + j for j in range(plan["n"])]
            assert sum(counts) == sheet["step"][1][0][1][-1]
            nxt, cost, _ = sheet["walk"]
            visited = set()
            site = 0
            for leg in range(plan["n"] + 1):
                assert site not in visited
                visited.add(site)
                assert plan["drive"] + leg * plan["drift"] + cost[site] > 0
                site = nxt[site]
            assert site == 0 and visited == set(range(plan["n"] + 1))
            assert all(destination in visited for destination in nxt)
    assert len(orders) > 1


if __name__ == "__main__":
    sources()
    hand_examples()
    generated()
    print("ok")

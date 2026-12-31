"""Schema checks and independent archive calculations."""

import ast
import builtins
import json
import keyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_sources():
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    sums = [c for c in ast.walk(direct) if isinstance(c, ast.Call)
            and isinstance(c.func, ast.Name) and c.func.id == "sum"]
    assert len(sums) == 2
    for source in (workload.PULL_SOURCE, workload.SPAN_SOURCE):
        assert source == source.strip() and len(source.encode("ascii")) <= 280
        assert source.splitlines() == [source] and ";" not in source
        stmt, = ast.parse(source).body
        assert sum(ast.dump(c) == ast.dump(stmt.value) for c in sums) == 1
        expr, = stmt.value.args
        assert isinstance(expr, ast.GeneratorExp) and len(expr.generators) == 2
        names = [g.target.id for g in expr.generators]
        assert names[0] != names[1]
        for node in ast.walk(expr):
            if isinstance(node, ast.Name) and node.id != "range":
                name = node.id
                assert name.isascii() and name[0].isalpha() and name.isidentifier()
                assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            if isinstance(node, ast.Subscript):
                assert node.value.id in names and 0 <= node.slice.value < 4
            if isinstance(node, ast.BinOp):
                assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))


def integers(obj):
    if type(obj) is tuple:
        for value in obj:
            integers(value)
    elif type(obj) is dict:
        for name, value in obj.items():
            assert type(name) is str
            integers(value)
    else:
        assert type(obj) is int and -10_000 <= obj <= 10_000


def grouped_pulls(data):
    assert type(data) is dict and set(data) == {"pulls", "racks"}
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= 18
        assert all(type(row) is tuple and len(row) == 4 for row in rows)
    quantities = {}
    for code, trips, folders, boxes in data["pulls"]:
        totals = quantities.setdefault(code, [0, 0, 0])
        totals[0] += trips
        totals[1] += trips * folders
        totals[2] += trips * boxes
    result = 0
    for code, locate, thin, bulky in data["racks"]:
        trips, folders, boxes = quantities.get(code, (0, 0, 0))
        result += locate * trips + thin * folders + bulky * boxes
    return result


def span_total(data):
    assert type(data) is dict and set(data) == {"n", "setup", "stride", "scan"}
    n = data["n"]
    assert 0 <= n <= 18
    # Count spans, drawers strictly before a span, and included drawers.
    return (comb(n + 1, 2) * data["setup"] + comb(n + 1, 3) * data["stride"]
            + comb(n + 2, 3) * data["scan"])


def loan_queue(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    assert type(state) is tuple and 3 <= d <= 5
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4 and 0 <= ticks <= 120
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        assert all(type(row) is tuple and len(row) == d + 1 for row in matrix)
        # Check the affine rule on zero and the coordinate unit vectors.
        issued = matrix[-2][-1]
        assert 0 <= issued <= 18
        for index in range(-1, d):
            sample = tuple(int(i == index) for i in range(d))
            actual = tuple(row[-1] + (row[index] if index >= 0 else 0) for row in matrix)
            expected = (sample[0] + sample[1] - issued, *sample[2:-1], issued,
                        sum(sample[1:]))
            assert actual == expected
    stock = sum(state[:-1])
    due = list(state[1:-1])
    usage = state[-1]
    for hour in range(ticks):
        usage += sum(due)
        due.pop(0)
        due.append(schedule[hour % len(schedule)][-2][-1])
        assert 0 <= stock - sum(due) <= 10**12
        assert 0 <= usage <= 10**12 and all(0 <= v <= 10**12 for v in due)
    return (stock - sum(due), *due, usage)


def routes(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(items) is tuple for items in data)
    n = len(nxt)
    assert 2 <= n <= 40 and len(cost) == n and 1 <= len(queries) <= 16
    assert all(0 <= target < n for target in nxt)
    paths = []
    for origin in range(n):
        here = origin
        path = [(here, 0)]
        while nxt[here] != here:
            assert len(path) < n and cost[here] > 0
            path.append((nxt[here], path[-1][1] + cost[here]))
            here = nxt[here]
        assert cost[here] == 0
        paths.append(path)
    results = []
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, ticks = query
        assert 0 <= start < n and 0 <= ticks <= 200
        path = paths[start]
        results.append(path[min(ticks, len(path) - 1)])
    return tuple(results)


def same_answer(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for actual, expected in zip(got, want):
            same_answer(actual, expected)
    else:
        assert type(got) is int and got == want


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    encoded = json.dumps(job, separators=(",", ":"))
    assert len(encoded.encode("ascii")) <= 4096
    integers(data)
    readers = {"sum": grouped_pulls, "ranges": span_total, "step": loan_queue, "walk": routes}
    assert kind in readers
    sources = {"sum": workload.PULL_SOURCE, "ranges": workload.SPAN_SOURCE}
    assert source == sources.get(kind, "")
    expected = readers[kind](data)
    same_answer(workload.direct(*job), expected)
    assert json.dumps(job, separators=(",", ":")) == encoded


def examples():
    pulls = {"pulls": ((3, 2, 1, 2), (4, 1, 2, 0)),
             "racks": ((3, 5, 2, 4), (3, 1, 5, 7), (4, 3, 2, 6))}
    spans = {"n": 3, "setup": 10, "stride": 2, "scan": 3}
    first = ((1, 1, 0, 0, -4), (0, 0, 1, 0, 0), (0, 0, 0, 0, 4), (0, 1, 1, 1, 0))
    second = ((1, 1, 0, 0, -1), (0, 0, 1, 0, 0), (0, 0, 0, 0, 1), (0, 1, 1, 1, 0))
    schedule = ((120, 2, 3, 0), (first, second), 3)
    routing = ((1, 2, 2, 0), (3, 7, 0, 5), ((3, 0), (0, 1), (3, 2), (3, 8), (1, 1), (3, 2)))
    # Two pulls cost 15 + 20 seconds each, then another costs seven.
    # The six spans need 60 setup, eight approach and 30 scanning seconds.
    for job, expected in (
        (("sum", workload.PULL_SOURCE, pulls), 77),
        (("ranges", workload.SPAN_SOURCE, spans), 98),
        (("step", "", schedule), (120, 1, 4, 17)),
        (("walk", "", routing), ((3, 0), (1, 3), (1, 8), (2, 15), (2, 7), (1, 8))),
    ):
        check_job(job)
        same_answer(workload.direct(*job), expected)


def main():
    check_sources()
    examples()
    kinds = {"sum", "ranges", "step", "walk"}
    for seed in (0, 91, -17, -(10**70), 2**200 + 3):
        full = workload.generate(seed, 128)
        assert type(full) is tuple and len(full) == 128
        assert full == workload.generate(seed, 128)
        for size in (0, 1, 3, 4, 7, 8, 9, 19, 67, 127):
            assert workload.generate(seed, size) == full[:size]
        for start in range(len(full) - 7):
            assert {job[0] for job in full[start:start + 8]} == kinds
        for job in full:
            check_job(job)


if __name__ == "__main__":
    main()

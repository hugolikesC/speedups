"""Check serialized inputs and independently calculate each type of result."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def source_check():
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returns = {ast.dump(node.value) for node in ast.walk(direct) if isinstance(node, ast.Return)}
    for source in (workload.INVOICES, workload.QUOTES):
        assert source.strip() == source and len(source.splitlines()) == 1
        assert len(source.encode("ascii")) <= 280
        assert ast.dump(ast.parse(source, mode="eval").body) in returns


def bounded(value):
    if type(value) is tuple:
        for field in value:
            bounded(field)
    else:
        assert type(value) is int and -10000 <= value <= 10000


def invoice(data):
    assert type(data) is dict and set(data) == {"bookings", "tariffs"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            assert type(row) is tuple and len(row) == 4
            bounded(row)
    charges = {key: (price, hire, discount) for key, price, hire, discount in data["tariffs"]}
    assert len(charges) == len(data["tariffs"])
    total = 0
    for key, skaters, rentals, reduced in data["bookings"]:
        assert 0 <= rentals <= skaters and 0 <= reduced <= skaters
        price, hire, discount = charges[key]
        total += price * (skaters - reduced) + (price - discount) * reduced + hire * rentals
    return total


def quotes(data):
    assert type(data) is dict and set(data) == {"n", "ice", "coach"}
    for value in data.values():
        bounded(value)
    n = data["n"]
    assert 0 <= n <= 18
    # For each length there are that many different guided prefixes.
    return sum((n - length + 1) * (data["ice"] * length**2
               + data["coach"] * (length * (length + 1) // 2))
               for length in range(1, n + 1))


def sessions(data):
    assert type(data) is tuple and len(data) == 3
    bounded(data)
    state, schedule, ticks = data
    assert type(state) is tuple and 3 <= len(state) <= 5
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4 and 0 <= ticks <= 120
    for phase in schedule:
        assert type(phase) is tuple and len(phase) == len(state)
        assert all(type(row) is tuple and len(row) == len(state) + 1 for row in phase)
    queue = list(state[:-2])
    entered, spare = state[-2:]
    for i in range(ticks):
        phase = schedule[i % len(schedule)]
        arrivals = phase[-2][-1]
        capacity = phase[-1][-1] + arrivals
        actual = queue.pop(0) + arrivals
        assert 0 <= actual <= capacity
        entered += actual
        spare += capacity - actual
        queue.append(0)
        for j, entry in enumerate(phase[:-2]):
            queue[j] += entry[-1]
        assert max(map(abs, (*queue, entered, spare))) <= 10**12
    return (*queue, entered, spare)


def changes(data):
    assert type(data) is tuple and len(data) == 3
    bounded(data)
    nxt, costs, queries = data
    assert all(type(a) is tuple for a in data)
    assert 2 <= len(nxt) == len(costs) <= 40 and 1 <= len(queries) <= 16
    assert all(0 <= dest < len(nxt) for dest in nxt)
    answers = []
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, ticks = query
        assert 0 <= start < len(nxt) and 0 <= ticks <= 200
        # Identify the cycle once, then price whole rotations together.
        seen, path, sums = {}, [], [0]
        at = start
        while at not in seen:
            seen[at] = len(path)
            path.append(at)
            sums.append(sums[-1] + costs[at])
            at = nxt[at]
        head = seen[at]
        if ticks < head:
            answers.append((path[ticks], sums[ticks]))
        else:
            laps, tail = divmod(ticks - head, len(path) - head)
            answers.append((path[head + tail], sums[head + tail] + laps * (sums[-1] - sums[head])))
    return tuple(answers)


def exact(result, expected):
    assert type(result) is type(expected) and result == expected
    if type(result) is tuple:
        for got, want in zip(result, expected):
            exact(got, want)


def main():
    source_check()
    controls = {"sum": (workload.INVOICES, invoice), "ranges": (workload.QUOTES, quotes),
                "step": ("", sessions), "walk": ("", changes)}
    for seed in (0, -91, (1 << 127) + 504):
        jobs = workload.generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for count in (0, 1, 3, 4, 7, 8, 21, 63, 127, 128):
            assert workload.generate(seed, count) == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {job[0] for job in jobs[i:i + 8]} == set(controls)
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is str and type(source) is str
            required, reference = controls[kind]
            assert source == required
            wire = json.dumps(job, separators=(",", ":"))
            assert len(wire.encode("ascii")) <= 4096
            expected = reference(data)
            exact(workload.direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")) == wire

    # Two slots have two one-slot offers and two full-length offers.
    exact(workload.direct("ranges", workload.QUOTES, dict(n=2, ice=1800, coach=800)), 14800)
    exact(workload.direct("sum", workload.INVOICES, {
        "bookings": ((3, 4, 2, 1), (1, 3, 0, 1)),
        "tariffs": ((1, 800, 200, 100), (3, 1100, 300, 150))}), 7150)
    phase = ((0, 0, 0, 6), (1, 1, 0, 3), (-1, 0, 1, 77))
    exact(workload.direct("step", "", ((4, 0, 0), (phase,), 2)), (6, 16, 144))
    exact(workload.direct("walk", "", ((1, 0, 1), (100, 0, -10),
                                        ((2, 3), (0, 4), (1, 0)))), ((1, 90), (0, 200), (1, 0)))
    print("Mixed job checks passed.")


if __name__ == "__main__":
    main()

"""Independent checks of the four pottery calculations and their input shapes."""

import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import CLAY, PAPER, direct, generate


def numbers(items, length):
    assert type(items) is tuple and len(items) == length
    assert all(type(x) is int and abs(x) <= 10000 for x in items)


def check_sources():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned = {
        ast.dump(node.value) for node in ast.walk(function)
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name) and node.value.func.id == "sum"
    }
    for text in (CLAY, PAPER):
        assert type(text) is str and text.isascii() and text.isprintable()
        assert text == text.strip() and len(text) <= 280 and ";" not in text
    assert returned == {ast.dump(ast.parse(text).body[0].value) for text in (CLAY, PAPER)}


def clay(data):
    assert type(data) is dict and data.keys() == {"orders", "catalogue"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            numbers(row, 4)
    stock = {code: (body, trim, handle) for code, body, trim, handle in data["catalogue"]}
    assert len(stock) == len(data["catalogue"])
    grams = 0
    for code, count, spare, handles in data["orders"]:
        body, trim, handle = stock[code]
        for _ in range(count + spare):
            grams += body + trim
            for _ in range(handles):
                grams += handle
    return grams


def paper(data):
    assert type(data) is dict and data.keys() == {"n", "copies", "edge"}
    numbers(tuple(data.values()), 3)
    n = data["n"]
    assert 0 <= n <= 18
    # Each separator size is used by all stacks taller than its gap.
    return data["copies"] * sum(
        (n - k - 1) * (data["edge"] + 12 * k) ** 2 for k in range(n - 1)
    )


def kiln(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    numbers(state, 4)
    assert type(ticks) is int and 0 <= ticks <= 120
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    for step in schedule:
        assert type(step) is tuple and len(step) == 4
        for row in step:
            numbers(row, 5)
        assert sum((step[1][0], step[2][1], int(step[3][2] > 0))) == 1

    # Move whole batches between named queues without applying matrices.
    dry, fired, ready, cents = state
    received = dry + fired + ready
    shipped = 0
    for day in range(ticks):
        step = schedule[day % len(schedule)]
        if step[1][0]:
            fired += dry
            dry = 0
        elif step[2][1]:
            ready += fired
            fired = 0
        else:
            cents += ready * step[3][2]
            shipped += ready
            ready = 0
        dry += step[0][-1]
        received += step[0][-1]
        assert shipped + dry + fired + ready == received
        assert all(0 <= x <= 10**12 for x in (dry, fired, ready, cents))
    return dry, fired, ready, cents


def picking(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    numbers(nxt, n)
    numbers(cost, n)
    assert all(0 <= destination < n for destination in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    for query in queries:
        numbers(query, 2)
        assert 0 <= query[0] < n and 0 <= query[1] <= 200

    # Double the number of visits represented by each jump.
    jump = tuple(zip(nxt, cost))
    paths = [(start, 0) for start, _ in queries]
    for bit in range(8):
        for i, (_, size) in enumerate(queries):
            if size & (1 << bit):
                place, total = paths[i]
                dest, delay = jump[place]
                paths[i] = dest, total + delay
        jump = tuple((jump[node][0], elapsed + jump[node][1]) for node, elapsed in jump)
    return tuple(paths)


def exact(value, expected):
    assert type(value) is type(expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for v, ref in zip(value, expected):
            exact(v, ref)
    else:
        assert value == expected


def check():
    check_sources()
    # Four handled pieces at 290 g and two plain ones at 330 g.
    sample = {"orders": ((107, 3, 1, 2), (108, 2, 0, 0)),
              "catalogue": ((107, 200, 20, 35), (108, 300, 30, 25))}
    assert direct("sum", CLAY, sample) == 1820
    # Each kit uses two 80 mm squares and one 92 mm square.
    assert direct("ranges", PAPER, {"n": 3, "copies": 2, "edge": 80}) == 42528
    checks = {"sum": clay, "ranges": paper, "step": kiln, "walk": picking}
    texts = {"sum": CLAY, "ranges": PAPER, "step": "", "walk": ""}
    for seed in (0, -7, 42, 2**95 + 937):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        assert jobs == generate(seed, 128)
        for length in (0, 1, 2, 3, 5, 7, 8, 19, 63, 127):
            assert generate(seed, length) == jobs[:length]
        for start in range(len(jobs) - 7):
            assert {row[0] for row in jobs[start:start + 8]} == checks.keys()
        for start in range(0, len(jobs), 4):
            batch = {k: d for k, _, d in jobs[start:start + 4]}
            assert batch.keys() == checks.keys()
            quantities = tuple(order[1] for order in batch["sum"]["orders"])
            assert quantities == tuple(t for _, t in batch["walk"][2])
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            assert len(json.dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
            kind, source, data = job
            assert type(kind) is str and type(source) is str and source == texts[kind]
            expected = checks[kind](data)
            exact(direct(*job), expected)
        assert jobs == generate(seed, 128)


if __name__ == "__main__":
    check()

"""Independent checks for mixed ferry planning batches."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def number(x, lo=-10000, hi=10000):
    assert type(x) is int and lo <= x <= hi


def vector(xs, size):
    assert type(xs) is tuple and len(xs) == size
    for x in xs:
        number(x)


def waiting(data):
    assert type(data) is dict and data.keys() == {"bookings", "sailings"}
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= 18
        for row in rows:
            vector(row, 4)
    offsets = {key: delay - opening - walk
               for key, opening, delay, walk in data["sailings"]}
    assert len(offsets) == len(data["sailings"])
    result = 0
    for key, adults, children, lead in data["bookings"]:
        wait = lead + offsets[key]
        assert wait >= 0
        result += adults * wait + children * wait
    return result


def rides(data):
    assert type(data) is dict and data.keys() == {"n", "first", "minutes", "change"}
    for value in data.values():
        number(value)
    n = data["n"]
    number(n, 0, 18)
    # Follow each party to the terminus using an arithmetic progression.
    total = 0
    for j in range(n):
        twice_duration = (n - j) * (2 * data["minutes"] + (j + n - 1) * data["change"])
        assert twice_duration > 0 and twice_duration % 2 == 0
        total += (data["first"] + j) * (twice_duration // 2)
    return total


def boarding(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    assert 3 <= d <= 5
    vector(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    number(ticks, 0, 120)
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            vector(row, d + 1)
    # Track cohorts independently from their entry time to their exit.
    stations = d - 2
    line = [0] * stations
    done, spent = state[-2:]
    groups = [(amount, i, ticks) for i, amount in enumerate(state[:-2])]
    for i in range(ticks):
        groups.append((schedule[i % len(schedule)][0][-1], 0, ticks - i - 1))
    for amount, start, elapsed in groups:
        spent += amount * min(stations - start, elapsed)
        if start + elapsed >= stations:
            done += amount
        else:
            line[start + elapsed] += amount
    assert all(0 <= value <= 9 for value in line)
    assert 0 <= done <= 10**12 and 0 <= spent <= 10**12
    return (*line, done, spent)


def connections(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    vector(nxt, n)
    vector(cost, n)
    assert all(0 <= v < n for v in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    # Compose routes covering powers of two hops, adding both segment costs.
    powers = [tuple(zip(nxt, cost))]
    for _ in range(7):
        last = powers[-1]
        powers.append(tuple((last[v][0], minutes + last[v][1]) for v, minutes in last))
    results = []
    for pair in queries:
        vector(pair, 2)
        stop, hops = pair
        number(stop, 0, n - 1)
        number(hops, 0, 200)
        elapsed = 0
        for bit, table in enumerate(powers):
            if hops & (1 << bit):
                stop, added = table[stop]
                elapsed += added
        results.append((stop, elapsed))
    return tuple(results)


def same(got, expected):
    assert type(got) is type(expected) and got == expected
    if isinstance(expected, tuple):
        for x, y in zip(got, expected):
            same(x, y)


def hand_checks():
    direct = workload.direct
    same(direct("sum", workload._WAIT, {
        "bookings": ((77, 2, 1, 24), (77, 1, 0, 30)),
        "sailings": ((77, 10, 4, 3),),
    }), 66)
    same(direct("ranges", workload._RIDES, {
        "n": 3, "first": 2, "minutes": 4, "change": 1,
    }), 87)
    matrix = ((0, 0, 0, 3), (1, 1, 0, 0), (1, 0, 1, 0))
    same(direct("step", "", ((2, 0, 0), (matrix,), 2)), (3, 5, 5))
    same(direct("walk", "", ((1, 0, 1), (7, 9, 3), ((2, 0), (2, 3), (1, 2)))),
         ((2, 0), (1, 19), (1, 16)))


def check():
    hand_checks()
    functions = {"sum": waiting, "ranges": rides, "step": boarding, "walk": connections}
    sources = {"sum": workload._WAIT, "ranges": workload._RIDES, "step": "", "walk": ""}
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (node for node in tree.body if isinstance(node, ast.FunctionDef)
               and node.name == "direct")
    literal = {ast.dump(node) for node in ast.walk(direct) if isinstance(node, ast.Call)
               and isinstance(node.func, ast.Name) and node.func.id == "sum"}
    for kind in ("sum", "ranges"):
        text = sources[kind]
        assert text.isascii() and len(text) <= 280 and text == text.strip()
        assert "\n" not in text and ";" not in text
        assert ast.dump(ast.parse(text, mode="eval").body) in literal

    for seed in (0, 1, -37, 10**80 + 157):
        batch = workload.generate(seed, 128)
        assert type(batch) is tuple and len(batch) == 128
        assert batch == workload.generate(seed, 128)
        for length in (0, 1, 2, 3, 4, 7, 8, 9, 28, 99, 127):
            assert workload.generate(seed, length) == batch[:length]
        for i in range(len(batch) - 7):
            assert {job[0] for job in batch[i:i + 8]} == functions.keys()
        for job in batch:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is str and type(source) is str and source == sources[kind]
            packed = json.dumps(job, separators=(",", ":"))
            assert len(packed.encode("ascii")) <= 4096
            expected = functions[kind](data)
            same(workload.direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")) == packed
    print("All mixed cases passed")


if __name__ == "__main__":
    check()

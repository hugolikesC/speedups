"""Check the four calculations without evaluating their source strings."""

import ast
import json
import sys
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import direct, generate


def integer(x, low=-10000, high=10000):
    assert type(x) is int and low <= x <= high


def array(items, low, high):
    assert type(items) is tuple and low <= len(items) <= high


def vector(row, size):
    array(row, size, size)
    for x in row:
        integer(x)


def pieces(data):
    assert type(data) is dict and set(data) == {"orders", "trays"}
    for table in data.values():
        array(table, 1, 18)
        for row in table:
            vector(row, 4)
    # Count copies by edition before processing the tray designs.
    quantities = {}
    for edition, cartons, size, samples in data["orders"]:
        quantities[edition] = quantities.get(edition, 0) + cartons * size + samples
    total = 0
    for edition, discs, cubes, pawns in data["trays"]:
        games = quantities.get(edition, 0)
        total += games * discs + games * cubes + games * pawns
    return total


def pips(data):
    assert type(data) is dict and set(data) == {"n", "copies"}
    n = data["n"]
    integer(n, 0, 18)
    integer(data["copies"])
    # Every face occurs once against each other value and twice on its double.
    return data["copies"] * (n + 1) * (n * (n - 1) // 2)


def line(data):
    array(data, 3, 3)
    state, schedule, ticks = data
    array(state, 2, 5)
    d = len(state)
    vector(state, d)
    array(schedule, 1, 4)
    integer(ticks, 0, 120)
    rates = []
    # Each existing game either stays put or advances one station.
    destinations = (0,) + tuple(range(2, d)) + (d - 1,)
    for matrix in schedule:
        array(matrix, d, d)
        rate = -matrix[0][-1]
        assert rate >= 0
        rates.append(rate)
        for i, row in enumerate(matrix):
            vector(row, d + 1)
            assert row[:-1] == tuple(int(j == i) for j in destinations)
            assert row[-1] == (-rate if i == 0 else rate if i == 1 else 0)
    # Read the waiting batches oldest first and append all arrivals.
    cycles, tail = divmod(ticks, len(rates))
    arrivals = tuple(rates * cycles + rates[:tail])
    waiting = state[-2:0:-1] + arrivals
    remaining = state[0] - sum(arrivals)
    # Conservation plus nonnegative stock bounds every intermediate field.
    assert min(state) >= 0 and remaining >= 0 and sum(state) <= 10**12
    return (remaining, *reversed(waiting[ticks:]), state[-1] + sum(waiting[:ticks]))


def labels(data):
    array(data, 3, 3)
    nxt, cost, queries = data
    array(nxt, 2, 40)
    size = len(nxt)
    for x in nxt:
        integer(x, 0, size - 1)
    assert nxt[:-1] == tuple(range(1, size))
    vector(cost, size)
    array(queries, 1, 16)
    first = nxt[-1]
    prefix = tuple(accumulate(cost, initial=0))
    answers = []
    for query in queries:
        array(query, 2, 2)
        start, length = query
        integer(start, 0, size - 1)
        integer(length, 0, 200)
        end = start + length
        if end < size:
            answers.append((end, prefix[end] - prefix[start]))
        else:
            turns, rest = divmod(end - size, size - first)
            drift = prefix[size] - prefix[start] + turns * (prefix[size] - prefix[first])
            answers.append((first + rest, drift + prefix[first + rest] - prefix[first]))
    return tuple(answers)


CHECKS = {"sum": pieces, "ranges": pips, "step": line, "walk": labels}


def check_sources(sources):
    assert set(sources) == set(CHECKS)
    assert sources["walk"] == sources["step"] == ""
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    func = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returns = {ast.dump(r.value) for r in ast.walk(func) if isinstance(r, ast.Return)}
    for kind in ("sum", "ranges"):
        s = sources[kind]
        assert 0 < len(s.encode("ascii")) <= 280 and s.strip() == s
        assert s.isprintable() and ";" not in s
        assert ast.dump(ast.parse(s, mode="eval").body) in returns


def check_job(job, sources):
    array(job, 3, 3)
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source == sources[kind]
    encoded = json.dumps(job, separators=(",", ":")).encode("ascii")
    assert len(encoded) <= 4096
    expected = CHECKS[kind](data)
    value = direct(*job)
    assert value == expected and type(value) is type(expected)
    if kind == "walk":
        for pair in value:
            array(pair, 2, 2)
            for x in pair:
                assert type(x) is int
    elif kind == "step":
        for x in value:
            integer(x, -(10**12), 10**12)
    assert json.dumps(job, separators=(",", ":")).encode("ascii") == encoded
    return value


def hand_checks(sources):
    orders = ((1, 2, 4, 1), (2, 1, 6, 0))
    trays = ((1, 2, 1, 1), (1, 2, 3, 0), (2, 1, 2, 0))
    # Nine games use nine pieces each and six games use three each.
    assert check_job(("sum", sources["sum"], {"orders": orders, "trays": trays}), sources) == 99
    assert check_job(("ranges", sources["ranges"], {"n": 3, "copies": 15}), sources) == 180
    two = ((1, 0, 0, -2), (0, 0, 0, 2), (0, 1, 1, 0))
    one = ((1, 0, 0, -1), (0, 0, 0, 1), (0, 1, 1, 0))
    assert check_job(("step", "", ((12, 1, 2), (two, one), 3)), sources) == (7, 2, 6)
    reel = ((1, 2, 1), (5, -2, 1), ((0, 4), (2, 0), (1, 3)))
    assert check_job(("walk", "", reel), sources) == ((2, 2), (2, 0), (2, -3))


def tiny_checks(sources):
    # Separate fixtures exercise small and empty runs independently of the sampler.
    transfer = ((1, 0, -1), (0, 1, 1))
    for k in range(32):
        orders = ((1, 1, 4, k % 3), (2, 1, 6, 0))
        trays = ((1, k, 1, 0), (1, 2, 0, 1), (3, 0, 4, 0))
        check_job(("sum", sources["sum"], {"orders": orders, "trays": trays}), sources)
        limits = {"n": k % 5, "copies": k + 1}
        check_job(("ranges", sources["ranges"], limits), sources)
        check_job(("step", "", ((k, 1), (transfer,), k)), sources)
        queries = ((0, 0), (1, k), (0, 2), (1, k))
        check_job(("walk", "", ((1, 0), (k, -k), queries)), sources)
    check_job(("step", "", ((120, 0), (transfer,), 120)), sources)
    check_job(("walk", "", ((1, 0), (8, -7), ((1, 200),) * 16)), sources)


def main():
    sources = {kind: source for kind, source, _ in generate(0, 4)}
    check_sources(sources)
    hand_checks(sources)
    tiny_checks(sources)
    for seed in (0, 1, -1, 73, 517, -951, 2**521 + 9, -(2**8192)):
        jobs = generate(seed, 128)
        array(jobs, 128, 128)
        assert generate(seed, 128) == jobs
        for offset in range(121):
            assert {job[0] for job in jobs[offset:offset + 8]} == set(CHECKS)
        for job in jobs:
            check_job(job, sources)
        for i in range(0, len(jobs), 4):
            lot = {k: data for k, _, data in jobs[i:i + 4]}
            copies = sum(a * b + c for _, a, b, c in lot["sum"]["orders"])
            assert copies == lot["ranges"]["copies"] == sum(lot["step"][0])
        counts = range(129) if seed == 0 else (0, 1, 3, 4, 7, 8, 9, 63, 127)
        for count in counts:
            batch = generate(seed, count)
            array(batch, count, count)
            assert batch == jobs[:count]


if __name__ == "__main__":
    main()

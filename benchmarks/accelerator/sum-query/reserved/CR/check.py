"""Check the irrigation query by metering two complete watering plans."""

import ast
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def expression_size(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.slice, ast.Constant) and node.slice.value in range(4)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, depth, terms = expression_size(node.left)
    m, height, count = expression_size(node.right)
    expansion = terms * count if isinstance(node.op, ast.Mult) else terms + count
    return n + m + 1, 1 + max(depth, height), expansion


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    call, = (s.value for s in function.body if isinstance(s, ast.Return))
    assert ast.dump(call) == ast.dump(statement.value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp)
    assert [c.iter.id for c in query.generators] == ["runs", "overrides", "beds", "audits", "days"]
    assert [len(c.ifs) for c in query.generators] == [0, 1, 1, 1, 1]
    nodes, depth, terms = expression_size(query.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(data, n):
    assert type(data) is dict and set(data) == {"runs", "overrides", "beds", "audits", "days"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert len({row[0] for row in table}) == n
    assert all(0 <= start < stop <= 1440 for _, _, start, stop in data["runs"])
    assert all(0 <= start <= stop <= 1440 for _, _, start, stop in data["overrides"])
    assert all(rain >= 0 and low <= high for _, rain, low, high in data["days"])
    starts = Counter(row[1] for row in data["runs"])
    beds = Counter(row[1] for row in data["beds"])
    assert starts.keys() == beds.keys()
    if n >= 16:
        assert any(starts[k] > 1 and beds[k] > 1 for k in starts)


def metered_saving(data):
    # Work from the hardware survey to a complete circuit flow rate.
    audits = {bid: (capped, clogged, rate) for bid, capped, clogged, rate in data["audits"]}
    flow = Counter()
    for bed, valve, lines, outlets in data["beds"]:
        capped, clogged, rate = audits[bed]
        capacity = lines * outlets * rate
        unusable = capped * rate + clogged * rate
        assert 0 <= unusable <= capacity
        flow[valve] += capacity - unusable

    wet = {run: (cutoff, begin, end) for run, cutoff, begin, end in data["overrides"]}
    normal = actual = 0
    for _, rain, _, _ in data["days"]:
        for run, valve, start, stop in data["runs"]:
            threshold, begin, end = wet[run]
            assert start <= begin <= end <= stop
            normal += flow[valve] * (stop - start)
            if rain < threshold:
                begin, end = start, stop
            actual += flow[valve] * (end - begin)
    return normal - actual


def main():
    check_source()
    for seed in (0, -17, 1, 39, 913, 2**49 + 9):
        for n in (1, 2, 3, 4, 5, 7, 9, 12, 16, 17):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == metered_saving(data) > 0

    # One circuit supplies 36 ml per minute. Rain at exactly 12 saves
    # six minutes, then rain at 21 saves a further 26 minutes.
    sample = {
        "runs": ((41, 7, 300, 310), (52, 7, 450, 470)),
        "overrides": ((52, 20, 450, 450), (41, 12, 301, 305)),
        "beds": ((1, 7, 2, 5), (2, 7, 2, 3)),
        "audits": ((2, 0, 1, 4), (1, 1, 1, 2)),
        "days": ((0, 12, 73, 122), (1, 21, 81, 143)),
    }
    assert direct(sample) == metered_saving(sample) == 36 * 32
    sample["days"] = ((0, 0, 81, 119), (1, 11, 79, 153))
    assert direct(sample) == metered_saving(sample) == 0

    schema(generate(417, 8192), 8192)


if __name__ == "__main__":
    main()

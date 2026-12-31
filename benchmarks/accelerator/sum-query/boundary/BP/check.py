"""Check table shapes and compare with a separate full-power accounting."""

import ast
from collections import Counter
import inspect
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("rails", "banks", "parts", "readings", "runs")


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and 0 < len(SOURCE) <= 800
    statements = ast.parse(SOURCE).body
    assert len(statements) == 1 and type(statements[0]) is ast.Expr
    query = statements[0].value
    fn = ast.parse(inspect.getsource(direct)).body[0]
    assert type(fn.body[-1]) is ast.Return
    assert ast.dump(query) == ast.dump(fn.body[-1].value)
    assert query.func.id == "sum" and len(query.args) == 1
    loops = query.args[0].generators
    assert tuple(clause.iter.id for clause in loops) == TABLES
    assert [len(clause.ifs) for clause in loops] == [0, 1, 1, 1, 1]
    assert type(loops[3].ifs[0].ops[0]) is ast.Lt


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        indices = range(n) if n <= 16 else (0, n // 3, n // 2, n - 1)
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def excess(data):
    # First assemble each model. Then simulate each open day and account
    # for both lit and unlit banks, subtracting a complete standby bill.
    thresholds = {rail: setting for rail, setting, _, _ in data["rails"]}
    active, standby = Counter(), Counter()
    for model, _, on, idle in data["parts"]:
        active[model] += on
        standby[model] += idle
    used = baseline = 0
    for profile, weekdays, weekends, _ in data["runs"]:
        for _ in range(weekdays + weekends):
            for trace, lux, seconds, _ in data["readings"]:
                if trace != profile:
                    continue
                for rail, model, quantity, _ in data["banks"]:
                    draw = standby if lux >= thresholds[rail] else active
                    used += draw[model] * seconds * quantity
                    baseline += standby[model] * seconds * quantity
    return used - baseline


def check_threshold():
    # At 200 lux only the first rail switches on. At 300 none do.
    # Four open days times 30 seconds times two 11000 mW heads.
    data = {
        "rails": ((51, 300, 0, 0), (52, 200, 0, 1), (53, 150, 0, 2)),
        "banks": ((51, 1, 2, 1), (52, 2, 1, 2), (53, 2, 4, 3)),
        "parts": ((1, 0, 10000, 0), (1, 1, 1100, 100), (2, 0, 8000, 0)),
        "readings": ((8, 300, 60, 0), (8, 200, 30, 1), (9, 480, 120, 2)),
        "runs": ((8, 2, 0, 0), (8, 1, 1, 1), (9, 2, 2, 2)),
    }
    assert direct(data) == excess(data) == 2640000


def main():
    check_source()
    check_threshold()
    varied = False
    for seed in (0, 1, 2, 7, 43, -91, 87341):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 11, 16):
            data = generate(seed, n)
            schema(data, n)
            assert generate(seed, n) == data
            answer = direct(data)
            assert type(answer) is int and answer == excess(data) and answer > 0
            if n == 16:
                readings = Counter(row[0] for row in data["readings"])
                runs = Counter(row[0] for row in data["runs"])
                assert any(readings[key] > 1 and runs[key] > 1 for key in runs)
                varied |= len(set(runs.values())) > 1
    assert varied and generate(1, 16) != generate(2, 16)
    for n in (31, 257, 8192):
        schema(generate(11, n), n)


if __name__ == "__main__":
    main()

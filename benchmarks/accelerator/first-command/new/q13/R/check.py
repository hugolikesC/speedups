"""Validate the stored expression and reconstruct small toll invoices."""

import ast
import inspect
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def expression_check():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert all(32 <= ord(c) <= 126 for c in SOURCE)
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    assert isinstance(statement, ast.Expr)
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    expression = statement.value
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert len(generator.generators) == 4
    assert [len(loop.ifs) for loop in generator.generators] == [0, 1, 1, 1]
    for loop, relation in zip(generator.generators[1:], (ast.Eq, ast.LtE, ast.Eq)):
        condition, = loop.ifs
        assert isinstance(condition, ast.Compare)
        assert len(condition.ops) == 1 and isinstance(condition.ops[0], relation)


def invoice(data):
    # Bill one operating date at a time. Look up the full daytime and
    # overnight prices before calculating the charge for each vehicle.
    total = 0
    for card, _, daylight, overnight in data["days"]:
        for route, kg, regular, late in data["loads"]:
            day_rate = night_rate = 0
            for tariff, minimum, day_add, night_add in data["bands"]:
                if tariff == card and kg >= minimum:
                    day_rate += day_add
                    night_rate += night_add
            distance = 0
            for road, _, km, crossings in data["legs"]:
                if road == route:
                    distance += km * crossings
            for _ in range(daylight * regular):
                total += distance * day_rate
            for _ in range(overnight * late):
                total += distance * night_rate
    return total


def boundary_check():
    # Route 3 bills 18 km, route 4 bills 5 km. The 7500 kg service
    # pays the extra rate on card 0, while the 7499 kg service does not.
    data = {
        "loads": ((3, 7500, 2, 1), (4, 7499, 1, 0), (3, 12000, 1, 2)),
        "legs": ((3, 1, 7, 2), (3, 2, 4, 1), (4, 3, 5, 1)),
        "bands": ((0, 0, 5, 3), (0, 7500, 2, 1), (1, 0, 6, 4)),
        "days": ((0, 1, 2, 1), (0, 2, 1, 0), (1, 3, 1, 1)),
    }
    assert direct(data) == invoice(data) == 1425 + 570


def schema(data, n, positions):
    assert type(data) is dict and set(data) == {"loads", "legs", "bands", "days"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def main():
    expression_check()
    boundary_check()
    count = 0
    for n in (1, 2, 3, 4, 5, 7, 8, 9, 11, 13, 16, 19, 23, 32):
        for seed in (-215, 0, 5, 3297, 2**67 + 3):
            data = generate(seed, n)
            schema(data, n, range(n))
            assert data == generate(seed, n)
            if n >= 16:
                for left, right in (("loads", "legs"), ("bands", "days")):
                    a = Counter(row[0] for row in data[left])
                    b = Counter(row[0] for row in data[right])
                    assert a.keys() == b.keys()
                    assert any(a[key] > 1 and b[key] > 1 for key in a)
            actual = direct(data)
            assert type(actual) is int and actual > 0
            assert actual == invoice(data), (seed, n)
            count += 1
    assert generate(0, 16) != generate(1, 16)
    # Larger inputs exercise generation only. Inspect a few rows per table.
    for n in (389, 8192):
        schema(generate(83, n), n, (0, 1, n // 3, n // 2, n - 1))
    print(f"Checked {count} small invoices, a threshold example and generation through 8192")


if __name__ == "__main__":
    main()

"""Test the two depth bindings independently, including duplicate rows."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_syntax():
    path = Path(__file__).with_name("workload.py")
    module = ast.parse(path.read_text(encoding="utf8"))
    func, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    source, = [s.value for s in module.body if isinstance(s, ast.Assign)
               and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(source, ast.Constant) and source.value == SOURCE
    assert len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    stmt, = ast.parse(SOURCE).body
    assert isinstance(stmt, ast.Expr) and isinstance(func.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(func.body[-1].value)
    assert isinstance(stmt.value, ast.Call) and stmt.value.func.id == "sum"
    gen, = stmt.value.args
    first, second = gen.generators
    assert (first.iter.id, second.iter.id) == ("layout", "layout2")
    assert not first.ifs
    test, = second.ifs
    assert len(test.ops) == 1 and isinstance(test.ops[0], ast.Gt)
    left, right = test.left, test.comparators[0]
    assert left.value.id == first.target.id and right.value.id == second.target.id
    assert left.slice.value == right.slice.value == 2


def compare(origins, targets):
    data = {"layout": origins, "layout2": targets}
    expected = direct(data)
    result = specialist(data)
    assert type(result) is int and result == expected, (data, result, expected)
    assert data["layout"] is origins and data["layout2"] is targets
    return result


def hand_checks():
    deep = (41, 25, 5, 80)
    shallow = (41, 33, 2, 42)
    middle = (90121, 17, 4, 80)
    origins = (deep, shallow, deep)
    targets = (middle, shallow, middle)
    # Twice the gaps 1, 3, 1. Reversing roles leaves two gaps of 2.
    assert compare(origins, targets) == 30
    assert compare(targets, origins) == 12
    assert compare(origins, origins) == 18
    assert compare(origins, tuple(reversed(origins))) == 18
    assert compare((deep,), (deep, deep)) == 0
    assert compare((), targets) == compare(origins, ()) == compare((), ()) == 0
    assert compare(((0, 0, 1000000, 0),), ((0, 0, -1000000, 0),)) == 6000000


def random_checks():
    rng = Random(845709)
    depths = (-1000000, -8, -2, 0, 0, 1, 3, 6, 1000000)

    def table(size):
        rows = []
        for i in range(size):
            if i and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                key = rng.choice((0, 13, 13, 34007, -1234))
                depth = rng.choice(depths) if rng.randrange(3) else rng.randint(-1000000, 1000000)
                rows.append((key, rng.randint(-1000000, 1000000), depth, rng.randint(-90, 90)))
        rng.shuffle(rows)
        return tuple(rows)

    for _ in range(320):
        a = table(rng.randrange(16))
        b = table(rng.randrange(16))
        forward = compare(a, b)
        backward = compare(b, a)
        # Subtracting both directions keeps the signed gap for every pair.
        signed = len(b) * sum(r[2] for r in a) - len(a) * sum(r[2] for r in b)
        assert forward - backward == 3 * signed
        compare(a, a)


if __name__ == "__main__":
    check_syntax()
    hand_checks()
    random_checks()
    print("Syntax, hand totals and 320 random pairs passed in both directions and with shared input.")

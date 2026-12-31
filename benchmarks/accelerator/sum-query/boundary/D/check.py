"""Check the static expression, table shapes and fitted liner area."""

import ast
import inspect
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(expression) == ast.dump(result.value)
    generator = expression.args[0]
    assert [g.iter.id for g in generator.generators] == ["counters", "zones"]
    assert len(list(ast.walk(generator.elt))) <= 64


def schema(data, n):
    assert type(data) is dict and set(data) == {"zones", "counters"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def from_full_sheets(data):
    # Start with the entire rectangular surface. Remove the rear channel,
    # the full-depth divider gaps in front of it and the remaining front strips.
    layouts = {}
    for design, left, right, setback in data["zones"]:
        span, gaps, strips = layouts.get(design, (0, 0, 0))
        assert left == (span + 6 if span else 0)
        assert right > left and 10 <= setback <= 50
        layouts[design] = (right, gaps + left - span, strips + (right - left) * setback)

    total = 0
    for design, copies, depth, rear in data["counters"]:
        assert copies > 0 and depth - rear > 50
        width, gaps, front = layouts[design]
        uncovered = width * rear + gaps * (depth - rear) + front
        total += copies * (width * depth - uncovered)
    return total


def main():
    syntax()
    sample = {
        "counters": ((101, 2, 500, 50), (101, 1, 450, 25), (102, 4, 600, 75)),
        "zones": ((101, 0, 300, 10), (101, 306, 900, 30), (102, 0, 1000, 20)),
    }
    assert direct(sample) == from_full_sheets(sample) == 3_142_090
    for seed in (-21, 0, 4, 17, 81):
        for n in range(1, 33):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            a = Counter(r[0] for r in data["counters"])
            b = Counter(r[0] for r in data["zones"])
            assert a.keys() == b.keys()
            if n >= 16:
                assert len(a) >= 2
                assert any(a[k] > 1 and b[k] > 1 for k in a)
            answer = direct(data)
            assert type(answer) is int and answer == from_full_sheets(data)
    assert generate(17, 23) != generate(18, 23)
    schema(generate(123, 8192), 8192)
    print("Expression matched. Passed the hand example, 160 small cases and large generation.")


if __name__ == "__main__":
    main()

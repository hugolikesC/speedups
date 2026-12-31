"""Check the catalogue against explicit out-and-back runner itineraries."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def shape(node):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1000000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        assert node.value.id in ("plan", "bay", "wave")
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = shape(node.left)
    d, e, f = shape(node.right)
    return a+d+1, max(b, e)+1, c*f if isinstance(node.op, ast.Mult) else c+f


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    statement, = ast.parse(SOURCE).body
    expression = statement.value
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(expression) == ast.dump(function.body[-1].value)
    assert expression.func.id == "sum" and not expression.keywords
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [(g.target.id, g.iter.id, len(g.ifs)) for g in generator.generators] == [
        ("plan", "plans", 0), ("bay", "bays", 1), ("wave", "waves", 0)]
    condition, = generator.generators[1].ifs
    assert ast.dump(condition) == ast.dump(ast.parse("bay[0] >= plan[0]").body[0].value)
    nodes, depth, terms = shape(generator.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def validate(data, n):
    assert type(data) is dict and set(data) == {"plans", "bays", "waves"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    for required, near, far, reserve in data["plans"]:
        assert 0 < near < far and required == far + reserve and reserve > 0
    for table in ("bays", "waves"):
        assert all(min(row) > 0 for row in data[table])
    if n >= 16:
        # Two long bays must each fit at least two short plans. Some
        # compact bays must also exclude the longest target.
        needs = [row[0] for row in data["plans"]]
        depths = [row[0] for row in data["bays"]]
        assert sum(key <= 16 for key in needs) >= 2
        assert sum(key >= 18 for key in depths) >= 2
        assert min(depths) < max(needs)


def itineraries(data):
    answer = 0
    for runners, short, long, rounds in data["waves"]:
        for _, near, far, reserve in data["plans"]:
            stops = ([near, 0] * short + [far, 0] * long) * rounds
            place = walked = 0
            for marker in stops:
                walked += abs(marker-place)
                place = marker
            for depth, lanes, entry, leave in data["bays"]:
                if depth - far < reserve:
                    continue
                for _ in range(lanes):
                    for _ in range(runners):
                        answer += entry + walked + leave
    return answer


def main():
    syntax()
    # Only the exactly fitting bay works. Four runners each cover 157
    # metres. Repeated plans and waves give four copies of the visit.
    sample = {"plans": ((13, 5, 10, 3),)*2, "bays": ((12, 6, 11, 17), (13, 2, 3, 4)),
              "waves": ((2, 1, 2, 3),)*2}
    assert direct(sample) == itineraries(sample) == 2512
    for n in range(1, 7):
        for seed in range(-4, 8):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            amount = direct(data)
            assert type(amount) is int and amount == itineraries(data)
    for n in (16, 31, 127, 512, 1025, 8192):
        data = generate(81, n)
        validate(data, n)
        assert data == generate(81, n)
    assert generate(0, 31) != generate(1, 31)
    print("Checks passed")


if __name__ == "__main__":
    main()

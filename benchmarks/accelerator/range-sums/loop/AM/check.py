"""Check the literal query and count the same trips by road segment."""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    literal, = (item for item in function.body if isinstance(item, ast.Return))
    assert ast.dump(statement.value) == ast.dump(literal.value)


def by_segment(params):
    # All lines use the trunk. For frequencies f, twice the number of
    # cross-line pairs is the square of their sum minus the sum of squares.
    n = params["n"]
    r = params["runs"]
    b = params["extra"]
    u = n * (n - 1)
    s1 = u // 2
    s2 = u * (2*n - 1) // 6
    s3 = s1**2
    s4 = u * (2*n - 1) * (3*u - 1) // 30
    departures = n*r + b*s1
    squares = n*r*r + 2*r*b*s1 + b*b*s2
    trunk_pairs = (departures**2 - squares) // 2

    # Each further segment is covered by the last m lines, once for each
    # m between 1 and n-1. Their frequencies in reverse start at last.
    # Summing the squares of their totals uses power sums through m^4.
    last = r + b * (n - 1)
    p = 2*last + b
    total_squared = (p*p*s2 - 2*p*b*s3 + b*b*s4) // 4
    individual_squared = (last*last*s1 - last*b*(s2 - s1)
                          + b*b*(2*s3 - 3*s2 + s1) // 6)
    extension_pairs = (total_squared - individual_squared) // 2
    return params["trunk"] * trunk_pairs + params["extension"] * extension_pairs


def check_inputs(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "trunk", "extension", "runs", "extra"}
    assert all(type(x) is int for x in params.values())
    assert params["n"] == n
    assert all(0 <= x <= 1000000 for name, x in params.items() if name != "n")
    assert params["extension"] > 0 and params["trunk"] > 0
    return params


def main():
    check_source()
    sample = dict(n=3, trunk=800, extension=150, runs=4, extra=1)
    assert direct(sample) == specialist(sample) == by_segment(sample) == 63700
    seen = set()
    for seed in range(30):
        for n in range(11):
            params = check_inputs(seed, n)
            seen.add(params["extra"])
            before = params.copy()
            literal = direct(params)
            fast = specialist(params)
            assert type(literal) is int and type(fast) is int
            assert literal == fast == by_segment(params)
            assert params == before
    assert seen == {0, 1, 2, 3}
    for n in (10**12 - 1, 10**12):
        for seed in range(30):
            params = check_inputs(seed, n)
            result = specialist(params)
            assert type(result) is int and result == by_segment(params)
    print("Verified syntax, worked example, 330 small and 60 large schedules")


if __name__ == "__main__":
    main()

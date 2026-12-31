"""Check the literal three loops against two independent counting methods."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    assert isinstance(statement, ast.Expr)
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    call = statement.value
    assert call.func.id == "sum" and not call.keywords
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    assert len(generator.generators) == 3
    for clause, name, stop in zip(generator.generators, ("last", "middle", "first"),
                                  ("n", "last", "middle")):
        assert clause.target.id == name and not clause.ifs and not clause.is_async
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        bound, = clause.iter.args
        assert bound.id == stop
    assert len(list(ast.walk(generator.elt))) <= 50


def by_span(n, stride):
    # For endpoints d positions apart, the middle ticket has offsets
    # t = 1..d-1. Summing (d-2*t)**2 gives d*(d-1)*(d-2)/3.
    # There are n-d placements. Sum the expanded polynomial up to n-1.
    m = n - 1
    p1 = m * (m + 1) // 2
    p2 = m * (m + 1) * (2 * m + 1) // 6
    p3 = p1 * p1
    p4 = m * (m + 1) * (2 * m + 1) * (3 * m * m + 3 * m - 1) // 30
    value = n * (p3 - 3 * p2 + 2 * p1) - (p4 - 3 * p3 + 2 * p2)
    return value * stride**2 // 3


def check_case(seed, n, small):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "stride"} and all(type(v) is int for v in params.values())
    assert params["n"] == n and 1 <= params["stride"] <= 12
    result = specialist(params)
    assert type(result) is int and result == by_span(**params), (seed, n)
    if small:
        literal = direct(params)
        assert type(literal) is int and literal == result, (seed, n)


def main():
    check_source()
    # Serials 1, 4, 7, 10 give two evenly spaced and two uneven triples.
    assert direct(generate(2, 4)) == 0 + 9 + 9 + 0
    for seed in range(12):
        for n in range(18):
            check_case(seed, n, True)
    for seed, n in ((0, 10**12), (11, 10**12 - 1), (508, 2**39 + 31)):
        check_case(seed, n, False)
    print("Checked the source, 216 small rolls and three large rolls.")


if __name__ == "__main__":
    main()

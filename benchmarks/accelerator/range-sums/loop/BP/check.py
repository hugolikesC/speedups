"""Check the literal program and an independent count by excerpt length."""

import ast
import inspect
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    statements = ast.parse(SOURCE).body
    assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
    query = statements[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    assert len(query.args) == 1 and isinstance(query.args[0], ast.GeneratorExp)
    loops = query.args[0].generators
    assert len(loops) == 4
    assert all(loop.iter.func.id == "range" and not loop.ifs for loop in loops)
    indices = {loop.target.id for loop in loops}
    assert len(indices) == 4
    names = {node.id for node in ast.walk(query) if isinstance(node, ast.Name)}
    assert names - indices == {"sum", "range", "n", "header", "detail", "thumb"}


def by_length(params):
    # For each length k there are n+1-k placements. The weighted powers
    # below sum (n+1-k) * k**j over k from 1 to n, for j from 1 to 3.
    n = params["n"]
    s1 = n * (n + 1) // 2
    s2 = n * (n + 1) * (2 * n + 1) // 6
    s3 = s1 * s1
    s4 = n * (n + 1) * (2 * n + 1) * (3 * n * n + 3 * n - 1) // 30
    w1 = (n + 1) * s1 - s2
    w2 = (n + 1) * s2 - s3
    w3 = (n + 1) * s3 - s4

    # Each placement has k(k+1)/2 focus spans. Their lengths add up to
    # k(k+1)(k+2)/6, since a span of length r occurs k+1-r times.
    proofs = (w2 + w1) // 2
    all_pages = (w3 + w2) // 2
    focused = (w3 + 3 * w2 + 2 * w1) // 6
    context = all_pages - focused
    assert 0 <= context <= all_pages
    return proofs * params["header"] + focused * params["detail"] + context * params["thumb"]


def checked_params(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "header", "detail", "thumb"}
    assert all(type(x) is int for x in params.values())
    assert params["n"] == n and 0 <= n <= 10**12
    assert 0 < params["header"] <= 1000000
    assert 0 < params["thumb"] < params["detail"] <= 1000000
    assert params["detail"] in (16 * params["thumb"], 64 * params["thumb"])
    return params


def main():
    check_source()
    distinct = set()
    for seed in (None, -103, *range(30)):
        for n in range(9):
            params = checked_params(seed, n)
            original = params.copy()
            expected = direct(params)
            answer = specialist(params)
            assert params == original
            assert type(expected) is int and type(answer) is int
            assert answer == expected == by_length(params), (seed, n)
            if n == 0:
                assert answer == 0
            if n == 1:
                assert answer == params["header"] + params["detail"]
            if n == 2:
                assert answer == 5 * params["header"] + 6 * params["detail"] + 2 * params["thumb"]
            distinct.add(tuple(sorted(params.items())))
    assert len(distinct) >= 180
    for seed, n in ((79, 10**12), (203, 10**12 - 1), (-9, 10**11 + 321)):
        params = checked_params(seed, n)
        answer = specialist(params)
        assert type(answer) is int and answer == by_length(params) and answer > 2**63


if __name__ == "__main__":
    main()

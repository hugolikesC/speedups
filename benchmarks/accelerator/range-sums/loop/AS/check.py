"""Compare literal selections with two independent ways of counting bytes."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert all(" " <= ch <= "~" for ch in SOURCE)
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node for node in function.body if isinstance(node, ast.Return))
    assert ast.dump(returned.value) == ast.dump(statement.value)
    generator, = statement.value.args
    assert len(generator.generators) == 4
    assert sum(1 for node in ast.walk(generator.elt)) <= 50
    indices = {clause.target.id for clause in generator.generators}
    names = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    return names - indices - {"range"}


def by_window_length(params):
    # A window of length m+2 has m+1-g placements for a gap of length
    # g from 1 through m. Each placement contributes 1 header, g rows
    # and g*(m+2-g) scores. Sum over g first, then over window sizes.
    n = params["n"]
    limit = n - 2
    if limit < 1:
        return 0

    # Ordinary power sums of m from 1 through limit.
    a = limit * (limit + 1)
    b = 2 * limit + 1
    p1 = a // 2
    p2 = a * b // 6
    p3 = p1 * p1
    p4 = a * b * (3 * a - 1) // 30
    p5 = a * a * (2 * a - 1) // 12

    # Each window size can start at n-1-m different frames.
    w1 = (n - 1) * p1 - p2
    w2 = (n - 1) * p2 - p3
    w3 = (n - 1) * p3 - p4
    w4 = (n - 1) * p4 - p5
    headers = (w2 + w1) // 2
    rows = (w3 + 3 * w2 + 2 * w1) // 6
    scores = (w4 + 6 * w3 + 11 * w2 + 6 * w1) // 12
    return (headers * params["header_bytes"] + rows * params["row_bytes"]
            + scores * params["score_bytes"])


def main():
    parameter_names = check_source()
    # Two three-frame windows admit one gap each. The whole four-frame
    # clip admits either interior frame alone, or both as a single gap.
    example = generate(19, 4)
    exact = (5 * example["header_bytes"] + 6 * example["row_bytes"]
             + 14 * example["score_bytes"])
    assert direct(example) == specialist(example) == exact

    seen = set()
    for seed in range(48):
        for n in range(11):
            params = generate(seed, n)
            assert type(params) is dict and set(params) == parameter_names
            assert params["n"] == n and params == generate(seed, n)
            assert all(type(x) is int and 0 <= x <= 1000000 for x in params.values())
            seen.add(tuple(sorted(params.items())))
            expected = direct(params)
            got = specialist(params)
            assert type(expected) is int and type(got) is int
            assert got == expected == by_window_length(params), (params, got, expected)
            assert params == generate(seed, n)
    assert len(seen) >= 180

    for seed, n in ((37, 10**12), (152, 10**12 - 1), (219, 10**11 + 17)):
        params = generate(seed, n)
        assert params["n"] == n and type(params["n"]) is int
        got = specialist(params)
        assert type(got) is int and got == by_window_length(params), (params, got)


if __name__ == "__main__":
    main()

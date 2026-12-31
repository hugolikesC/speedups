"""Check the published loop against raw sample visits and exact differences."""

import ast
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_source():
    source = workload.SOURCE
    assert type(source) is str and source.isascii() and source.isprintable()
    assert 0 < len(source) <= 800
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = [node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct"]
    returned, = [node for node in direct.body if isinstance(node, ast.Return)]
    assert ast.dump(statement.value) == ast.dump(returned.value)
    generator, = statement.value.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 4
    loops = {clause.target.id for clause in generator.generators}
    names = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    assert len(loops) == 4 and names - loops - {"range"} == {"n", "initial", "growth"}


def checked_parameters(seed, n):
    params = workload.generate(seed, n)
    assert type(params) is dict and set(params) == {"n", "initial", "growth"}
    assert params == workload.generate(seed, n) and params["n"] == n
    assert all(type(v) is int for v in params.values())
    assert 0 <= n <= 10**12
    assert 1 <= params["initial"] <= 48 and 0 <= params["growth"] <= 4
    return params


def raw_reads(params):
    # Choose widths independently and walk the actual tick history of
    # each tap. Both windows must be full before an output is eligible.
    n = params["n"]
    readings = [2 * (params["initial"] + t * params["growth"]) for t in range(n)]
    total = 0
    for inner_width in range(1, n + 1):
        for outer_width in range(1, n + 2 - inner_width):
            for endpoint in range(inner_width + outer_width - 2, n):
                for last in range(endpoint - outer_width + 1, endpoint + 1):
                    for tick in range(last - inner_width + 1, last + 1):
                        total += readings[tick]
    return total


def extrapolate(params):
    # Five affine sums of a linear count have degree at most six in n.
    # Use seven raw totals for Newton interpolation and an eighth to
    # check that the seventh difference vanishes.
    row = [raw_reads(dict(params, n=k)) for k in range(8)]
    total = 0
    for order in range(7):
        total += row[0] * comb(params["n"], order)
        row = [right - left for left, right in zip(row, row[1:])]
    assert row == [0]
    return total


def main():
    check_source()
    # Two ticks with four and six readings give 4 + 6 + 10 + 10 visits.
    assert raw_reads(workload.generate(6, 2)) == 30
    policies = set()
    for seed in range(-120, 120):
        for n in (0, 1, 2 + seed % 7):
            params = checked_parameters(seed, n)
            policies.add((params["initial"], params["growth"]))
            want = raw_reads(params)
            direct = workload.direct(params)
            fast = workload.specialist(params)
            assert type(direct) is int and type(fast) is int
            assert direct == fast == want, (seed, n, direct, fast, want)
    assert len(policies) == 240

    for seed, n in ((239, 10**12), (0, 10**12 - 1), (-17, 123456789012)):
        params = checked_parameters(seed, n)
        expected = extrapolate(params)
        actual = workload.specialist(params)
        assert type(actual) is int and actual == expected, (seed, n, actual, expected)


if __name__ == "__main__":
    main()

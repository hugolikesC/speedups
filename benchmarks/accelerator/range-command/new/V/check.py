"""Verify the fixed comprehension and compare two exact ways to sum it."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    source = workload.SOURCE
    assert type(source) is str and len(source.encode("ascii")) <= 800
    assert "\n" not in source and "\r" not in source
    expression, = ast.parse(source).body
    assert isinstance(expression, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(expression.value) == ast.dump(result.value)
    generator, = expression.value.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 4
    assert len(list(ast.walk(generator.elt))) <= 50


def check_large():
    # Each of four sums raises the total degree by at most one because
    # its stop is affine. A linear cost therefore needs six samples.
    params = workload.generate(97, 10**12)
    assert type(params["n"]) is int and params["n"] == 10**12
    values = [workload.direct(dict(params, n=k)) for k in range(8)]
    expected = 0
    for order in range(6):
        expected += values[0] * comb(params["n"], order)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    answer = workload.specialist(params)
    assert type(answer) is int and answer == expected


def check():
    check_source()
    for seed in range(-8, 24):
        for n in range(7):
            params = workload.generate(seed, n)
            assert params == workload.generate(seed, n)
            assert type(params) is dict and params.keys() == {
                "n", "tail_mm", "pitch_x", "pitch_y", "pitch_z",
            }
            assert params["n"] == n
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in params.values())
            literal = workload.direct(params)
            formula = workload.specialist(params)
            assert type(literal) is int and type(formula) is int
            assert literal == formula, (params, literal, formula)
    check_large()


if __name__ == "__main__":
    check()

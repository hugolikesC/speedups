"""Verify the literal query and compare two counts of the ribbon used."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert 0 < len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(result.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def by_backing(params):
    # A backing at index k appears k times, giving k squared as its total
    # index. Its overlays contribute indices 0 through k-1, summing to
    # C(k, 2). Summing the latter over all k counts triples of indices.
    n = params["n"]
    strips = 2 * comb(n, 2)
    backing_indices = (n - 1) * n * (2 * n - 1) // 6
    overlay_indices = comb(n, 3)
    return (
        strips * params["base_mm"]
        + strips * params["trim_mm"]
        + (backing_indices + overlay_indices) * params["step_mm"]
    )


def check_params(params, n):
    assert type(params) is dict and set(params) == {"n", "base_mm", "step_mm", "trim_mm"}
    assert all(type(value) is int for value in params.values())
    assert params["n"] == n and 0 <= n <= 10**12
    assert 0 < params["base_mm"] <= 1000000
    assert 0 < params["step_mm"] <= 1000000
    assert 0 <= params["trim_mm"] <= 1000000


def main():
    check_source()
    # The three possible pairs consume 82+87, 82+92 and 87+92 mm.
    example = generate(2, 3)
    assert direct(example) == specialist(example) == 522
    for seed in range(-120, 120):
        for n in (0, 1, 2, 3, 8, 13, 16):
            params = generate(seed, n)
            check_params(params, n)
            assert params == generate(seed, n)
            got = specialist(params)
            assert type(got) is int and got == direct(params) == by_backing(params), params
    for seed, n in ((0, 10**12), (-1, 10**12 - 1), (93872, 10**11 + 21)):
        params = generate(seed, n)
        check_params(params, n)
        got = specialist(params)
        assert type(got) is int and got == by_backing(params), params


if __name__ == "__main__":
    main()

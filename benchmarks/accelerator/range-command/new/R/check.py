"""Compare literal crops, power sums and independent binomial counts."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and "\n" not in SOURCE
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    routine, = (node for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    expression = routine.body[-1].value
    assert ast.dump(expression) == ast.dump(ast.parse(SOURCE, mode="eval").body)
    rows = expression.args[0]
    assert len(rows.generators) == 3
    assert sum(1 for _ in ast.walk(rows.elt)) <= 50


def binomial_total(p):
    # Sum C(left + right + offset, k) by telescoping twice.
    n = p["n"]

    def total(offset, k):
        return (comb(2 * n + offset, k + 2) - 2 * comb(n + offset, k + 2)
                + comb(offset, k + 2))

    windows = total(1, 1)
    lines = total(2, 2)
    # For width w, w C(w+1, 2) = C(w+1, 2) + 3 C(w+1, 3).
    pixels = lines + 3 * total(2, 3)
    return p["header"] * windows + p["row_tag"] * lines + p["pixel_bytes"] * pixels


def main():
    check_source()
    for seed in range(24):
        for n in range(10):
            p = generate(seed, n)
            assert p == generate(seed, n) and p["n"] == n
            assert set(p) == {"n", "header", "row_tag", "pixel_bytes"}
            assert all(type(x) is int for x in p.values())
            expected = direct(p)
            actual = specialist(p)
            assert type(expected) is type(actual) is int
            assert expected == actual == binomial_total(p), p

    for n in (10**12 - 1, 10**12):
        for seed in range(12):
            p = generate(seed, n)
            assert specialist(p) == binomial_total(p), p
    print("Passed source identity, 240 literal cases and 24 large binomial checks.")


if __name__ == "__main__":
    main()

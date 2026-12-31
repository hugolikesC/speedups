"""Check the literal expression and independently price groups of parcels."""

import ast
import builtins
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def source_names():
    text = workload.SOURCE
    assert len(text.encode("ascii")) <= 1024 and len(text.splitlines()) == 1
    expression = ast.parse(text, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result, = (node for node in ast.walk(direct) if isinstance(node, ast.Return))
    assert ast.dump(result.value) == ast.dump(expression)
    names = {node.id for node in ast.walk(expression) if isinstance(node, ast.Name)}
    names -= {"x", "sum", "range"}
    assert "n" in names and len(names) <= 64
    assert all(name[0].isalpha() and not iskeyword(name) and not hasattr(builtins, name)
               for name in names)
    assert sum(isinstance(node, ast.IfExp) for node in ast.walk(expression)) == 3
    return names


def roots(p, prefix):
    # Both monic polynomials have integral roots by construction.
    assert p[prefix + "_a"] == 1
    b, c = p[prefix + "_b"], p[prefix + "_c"]
    disc = b*b - 4*c
    scale = isqrt(disc)
    assert scale*scale == disc and (scale - b) % 2 == 0
    return (-b - scale) // 2, (-b + scale) // 2


def grouped(p):
    n = p["n"]
    left, right = roots(p, "fragile")
    before, after = roots(p, "gift")
    assert (p["tier_a"], p["tier_b"]) == (0, 1)
    split = -p["tier_c"]
    assert 0 <= split <= n
    if n:
        assert 0 <= left <= right < n and -1 <= before < after <= n
    if n >= 100:
        assert 0 < left < split <= right < n - 1
        assert left < before + 1 <= right < after - 1 < n

    # Count extra sheets before and after the price change separately.
    def sheets(start, stop):
        overlap = max(0, min(right + 1, stop) - max(left, start))
        return (stop - start) * p["standard"] + overlap * (p["reinforced"] - p["standard"])

    gifts = max(0, min(n, after) - max(0, before + 1))
    return (n * p["carton"] + gifts * p["sleeve"]
            + sheets(0, split) * p["first_rate"] + sheets(split, n) * p["bulk_rate"])


def main():
    names = source_names()
    coefficients = {f"{family}_{term}" for family in ("fragile", "tier", "gift")
                    for term in "abc"}
    assert coefficients <= names

    def checked(seed, n):
        p = workload.generate(seed, n)
        assert type(p) is dict and set(p) == names and p["n"] == n
        assert p == workload.generate(seed, n)
        for name, value in p.items():
            assert type(name) is str and type(value) is int
            if name != "n":
                assert abs(value) <= (10**30 if name in coefficients else 10**6)
        assert p["reinforced"] > p["standard"] > 0
        assert p["first_rate"] > p["bulk_rate"] > 0
        return p

    for i in range(300):
        p = checked(i - 157, (83 * i) % 251)
        expected = grouped(p)
        result = workload.direct(p)
        assert type(result) is int and result == expected, (i, result, expected)

    # Six parcels. Fragile indices 1..3, gift indices 2..5, cheaper sheets from 3.
    hand = dict(n=6, carton=30, standard=1, reinforced=3, first_rate=6,
                bulk_rate=4, sleeve=12, fragile_a=1, fragile_b=-4, fragile_c=3,
                tier_a=0, tier_b=1, tier_c=-3, gift_a=1, gift_b=-7, gift_c=6)
    assert grouped(hand) == workload.direct(hand) == 36 + 48 + 60 + 54 + 46 + 46
    totals = {grouped(checked(seed, 10**15)) for seed in range(-10, 11)}
    assert len(totals) > 1
    print("Literal syntax, packing prices and parameter limits verified.")


if __name__ == "__main__":
    main()

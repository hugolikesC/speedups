"""Check the expression against the physical path and an arithmetic sum."""

import ast
from inspect import getsource
from math import isqrt
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, generate


def schema():
    assert SOURCE.isascii() and len(SOURCE.splitlines()) == 1 and len(SOURCE) <= 1024
    parsed = ast.parse(SOURCE).body[0].value
    definition = getsource(direct)
    literal = ast.parse(definition).body[0].body[-1].value
    assert ast.dump(parsed) == ast.dump(literal)
    assert ast.get_source_segment(definition, literal) == SOURCE
    tests = [node.test for node in ast.walk(parsed) if isinstance(node, ast.IfExp)]
    assert len(tests) == 2
    coefficients = set()
    for test in tests:
        names = {v.id for v in ast.walk(test) if isinstance(v, ast.Name)} - {"x"}
        assert len(names) == 3
        coefficients.update(names)
    fields = {v.id for v in ast.walk(parsed) if isinstance(v, ast.Name)}
    return fields - {"sum", "x", "range"}, coefficients


def dimensions(p):
    assert p["quad"] == 1 and p["linear"] % 2 == 0
    center = -p["linear"] // 2
    k = isqrt((p["long_c"] - p["short_c"]) // 7)
    assert k >= 1
    assert p["short_c"] == center**2 - (4*k)**2
    assert p["long_c"] == center**2 - (3*k)**2
    return center, k


def path(p, center, k, row):
    # Try each slit against the ellipse itself using squared distances.
    a, b = 5 * p["unit"], 5 * k
    axis = p["origin"] + row * p["drift"]
    for reach in (4 * p["unit"], 3 * p["unit"]):
        if (reach * b)**2 + ((row - center) * a)**2 <= (a * b)**2:
            left, right = axis - reach, axis + reach
            assert left > 0
            return left + (right - left) + right
    return 0


def formula(p, center, k):
    # Charge short passes across the full band, then add the extra travel
    # for each row that takes the wider slit.
    def span(radius):
        lo = max(0, center - radius)
        hi = min(p["n"] - 1, center + radius)
        count = max(0, hi - lo + 1)
        return count, (lo + hi) * count // 2

    active, index_sum = span(4 * k)
    wider, _ = span(3 * k)
    reach = (active * 3 + wider) * p["unit"]
    return 2 * (active * p["origin"] + index_sum * p["drift"] + reach)


def main():
    fields, coefficients = schema()
    sizes = (0, 1, 2, 4, 7, 9, 10, 11, 15, 16, 27, 38, 48, 99, 167, 10**15)
    for n in sizes:
        for seed in range(16):
            p = generate(seed, n)
            assert type(p) is dict and p.keys() == fields and p["n"] == n
            assert p == generate(seed, n)
            for key, value in p.items():
                assert type(key) is str and type(value) is int
                bound = 10**15 if key == "n" else 10**30 if key in coefficients else 10**6
                assert abs(value) <= bound
            center, k = dimensions(p)
            expected = formula(p, center, k)
            if n <= 167:
                traveled = sum(path(p, center, k, row) for row in range(n))
                result = direct(p)
                assert type(result) is int and result == traveled == expected
            else:
                assert 0 < center - 4*k < center + 4*k < n - 1
                for direction in (-1, 1):
                    for offset, factor in ((3*k, 4), (3*k+1, 3), (4*k, 3), (4*k+1, 0)):
                        row = center + direction * offset
                        axis = p["origin"] + row * p["drift"]
                        wanted = 2 * (axis + factor * p["unit"]) if factor else 0
                        assert path(p, center, k, row) == wanted
                assert expected > 0
    print("All checks passed.")


if __name__ == "__main__":
    main()

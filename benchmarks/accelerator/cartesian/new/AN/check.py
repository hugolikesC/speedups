"""Verify the formula against component volumes measured in litres."""

from fractions import Fraction
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_expr(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    size_a, depth_a, terms_a = inspect_expr(a)
    size_b, depth_b, terms_b = inspect_expr(b)
    terms = terms_a * terms_b if op == "*" else terms_a + terms_b
    return 1 + size_a + size_b, 1 + max(depth_a, depth_b), terms


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return choice[a][b]
    x, y = evaluate(a, choice), evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def direct_grams(bed, batch, samples):
    length, width, target, old = bed
    capacity = Fraction(length * width * target, 1000)
    reusable = Fraction(length * width * old, 1000)
    settled = capacity - reusable
    loose = settled + settled * Fraction(batch[3], 50)
    scoops = (20 - sum(batch[:3]),) + batch[:3]
    litres = (loose * Fraction(quantity, 20) for quantity in scoops)
    return sum(volume * density for volume, density in zip(litres, samples))


def validate(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 2 and case == generate(seed, n)
    tables, expr = case
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 7) // 8)
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert all(
        length >= width > 0 and 0 <= old < depth
        for length, width, depth, old in tables[0]
    )
    for compost, bark, grit, extra in tables[1]:
        assert 0 < compost + bark + grit < 20
        assert 0 < extra and -3 <= extra - compost - bark <= 1
    assert all(min(sample) > 0 for sample in tables[2])
    size, depth, terms = inspect_expr(expr)
    assert size <= 127 and depth <= 32 and terms == 28
    return tables, expr


def main():
    scenarios = set()
    for seed in (0, 1, 23, 147):
        for n in (1, 4, 17, 25):
            tables, expr = validate(seed, n)
            total = 0
            grams = Fraction(0)
            for choice in product(*tables):
                actual = evaluate(expr, choice)
                expected = direct_grams(*choice)
                assert type(actual) is int and actual == expected * 1_000_000
                total += actual
                grams += expected
            assert total == grams * 1_000_000
        scenarios.add(tables)
    assert len(scenarios) == 4

    large, expr = validate(23, 8192)
    small, _ = generate(23, 25)
    assert all(full[:len(part)] == part for full, part in zip(large, small))
    # A 100-litre top-up needs 110 loose litres at 970 grams per litre.
    hand = ((100, 100, 30, 20), (5, 2, 3, 5), (1200, 500, 200, 1500))
    assert evaluate(expr, hand) == 106_700_000_000
    assert direct_grams(*hand) == 106_700
    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("Generator and unit checks passed")


if __name__ == "__main__":
    main()

"""Independent loop semantics and a physical fit check for small layouts."""

from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _layout, direct, generate


def exhaustive(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def evaluate(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operations[op](evaluate(left, point), evaluate(right, point))

    def visit(point):
        if len(point) == len(bounds):
            return evaluate(expr, point)
        row = bounds[len(point)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], point))
        assert 0 <= stop <= 8
        return sum(visit(point + (x,)) for x in range(stop))

    return visit(())


def physical(sizes, expr):
    # Try every flap on every square, checking the folded clearance directly.
    assert 0 <= sizes <= 8
    height = expr[1]
    flap = expr[2][2][2]
    base, pitch = flap[1], flap[2][1]
    gap = height[1][1] - 2 * base
    bleed = height[2] // 2
    assert 35 <= base <= 55 and 1 <= pitch <= 4
    assert 2 <= gap <= 6 and 2 <= bleed <= 4
    count = area = 0
    for i in range(sizes):
        square = 2 * (base + i * pitch) + gap
        for j in range(sizes):
            wing = base + j * pitch
            if square - 2 * wing >= gap:
                count += 1
                area += (square + 2 * bleed) * (square + 2 * wing + 2 * bleed)
    assert count == sizes * (sizes + 1) // 2
    return area


def main():
    example = ((2,), (1, 1)), _layout(35, 2, 2, 3)
    expected = 78 * 148 + 82 * 152 + 82 * 156
    assert expected == 36800
    assert direct(*example) == exhaustive(*example) == physical(2, example[1]) == expected

    expressions = set()
    for seed in (*range(20), -127, 2**85 + 37):
        initial = generate(seed, 0)[1]
        expressions.add(initial)
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n)
            assert bounds == ((n,), (1, 1)) and expr == initial
            answer = direct(bounds, expr)
            assert type(answer) is int
            assert answer == exhaustive(bounds, expr) == physical(n, expr), (seed, n)
    assert len(expressions) > 1
    # Only generate the large instance. No loop executes on it.
    bounds, expr = generate(0, 10**12)
    assert bounds == ((10**12,), (1, 1)) and expr == generate(0, 0)[1]
    print("Passed hand calculation, 198 small layouts and large generation check")


if __name__ == "__main__":
    main()

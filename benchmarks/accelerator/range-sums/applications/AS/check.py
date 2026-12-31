"""Check the literal loops and count tiles by independent grid coordinates."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def measure(node, dimensions):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < dimensions
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    a, b, c = measure(left, dimensions)
    x, y, z = measure(right, dimensions)
    return 1 + a + x, 1 + max(b, y), c + z if op == "*" else max(c, z)


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, a, b = expr
    x, y = evaluate(a, positions), evaluate(b, positions)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def literal(bounds, expr):
    remaining = 64

    def loop(prefix):
        nonlocal remaining
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(v * c for v, c in zip(prefix, row[1:]))
        remaining -= stop
        if remaining < 0:
            raise ValueError("Tiny evaluator exhausted its work bound")
        return sum(loop(prefix + (i,)) for i in range(stop))

    return loop(())


def grid(n, expr, paint=False):
    """Count all four quadrants separately on a square grid around the origin."""
    assert 0 <= n <= 8 and (not paint or n <= 3)
    width, height = expr[2][1:]
    w0, dw = width[1], width[2][1]
    h0, dh = height[1], height[2][1]
    pitch = 2 + max(w0 + n * dw, h0 + n * dh)
    counts = [0] * (n + 1)
    areas = [0] * (n + 1)
    colored = set()
    for x in range(-n, n + 1):
        for y in range(-n, n + 1):
            radius = abs(x) + abs(y)
            if not 1 <= radius <= n:
                continue
            u, v = x, y
            for turns in range(4):
                if u > 0 and v >= 0:
                    break
                u, v = v, -u
            assert u > 0 and v >= 0
            w, h = w0 + v * dw, h0 + (u - 1) * dh
            if turns % 2:
                w, h = h, w
            assert 0 < w < pitch and 0 < h < pitch
            counts[radius] += 1
            areas[radius] += w * h
            if paint:
                for px in range(w):
                    for py in range(h):
                        colored.add((x * pitch + px, y * pitch + py))
    assert counts == [4 * r for r in range(n + 1)]
    if paint:
        assert len(colored) == sum(areas)
    return areas


def hand_example():
    # Width grows by three pixels per slot and height falls by one.
    # The first quadrant contributes 3*4, then 3*5 + 6*4, then
    # 3*6 + 6*5 + 9*4. The four copies give 4*(12 + 39 + 84) = 540.
    bounds, expr = generate(1, 3)
    assert grid(3, expr, paint=True) == [0, 48, 156, 336]
    assert direct(bounds, expr) == literal(bounds, expr) == 540


def main():
    hand_example()
    seeds = list(range(22)) + [-403, 1 << 96, -(1 << 113) - 7]
    styles = set()
    for seed in seeds:
        reference = generate(seed, 0)[1]
        styles.add(reference)
        for n in range(9):
            args = generate(seed, n)
            assert type(args) is tuple and args == generate(seed, n)
            bounds, expr = args
            assert type(bounds) is tuple and bounds == ((n,), (1, 1))
            for row in bounds:
                assert type(row) is tuple and all(type(v) is int for v in row)
            assert expr == reference
            nodes, depth, degree = measure(expr, len(bounds))
            assert nodes <= 63 and depth <= 24 and degree == 2
            actual = direct(bounds, expr)
            assert type(actual) is int
            assert actual == literal(bounds, expr) == sum(grid(n, expr)), (seed, n)
    assert len(styles) >= 10
    # Check generation only at the largest supported size.
    big_bounds, big_expr = generate(1, 10**12)
    assert big_bounds == ((10**12,), (1, 1)) and big_expr == generate(1, 0)[1]
    print("Passed 225 small examples, the hand-painted example and maximum-size generation.")


if __name__ == "__main__":
    main()

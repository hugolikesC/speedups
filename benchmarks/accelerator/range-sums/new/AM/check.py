"""Tiny expression interpreter and independent checks of the stencil geometry."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(bounds, expr):
    positions = []

    def read(node):
        if type(node) is int:
            return node
        if node[0] == 'var':
            return positions[node[1]]
        op, a, b = node
        x = read(a)
        y = read(b)
        if op == '+':
            return x + y
        if op == '-':
            return x - y
        assert op == '*'
        return x * y

    def walk(level):
        if level == len(bounds):
            return read(expr)
        row = bounds[level]
        stop = row[0]
        for i in range(level):
            stop += positions[i] * row[i + 1]
        assert 0 <= stop <= 8
        answer = 0
        for index in range(stop):
            positions.append(index)
            answer += walk(level + 1)
            positions.pop()
        return answer

    return walk(0)


def validate(case, size):
    assert type(case) is tuple and len(case) == 2
    bounds, expr = case
    assert type(bounds) is tuple and bounds == ((size,), (1, 1), (1, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(c) is int for c in row)

    def audit(node):
        if type(node) is int:
            assert -10**6 <= node <= 10**6
            return 1, 1, 0, set()
        assert type(node) is tuple and type(node[0]) is str
        if node[0] == 'var':
            assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
            return 1, 1, 1, {node[1]}
        op, a, b = node
        assert op in ('+', '-', '*')
        p, h, e, u = audit(a)
        q, k, f, v = audit(b)
        return 1+p+q, 1+max(h, k), e+f if op == '*' else max(e, f), u | v

    nodes, depth, degree, indices = audit(expr)
    assert nodes <= 63 and depth <= 24 and degree == 3 and indices == {0, 1, 2}
    assert expr[0] == '+' and expr[2][0] == '*'
    assert 1 <= expr[1] <= 5 and 1 <= expr[2][1] <= 8


def verify(case, size):
    assert 0 <= size <= 8
    validate(case, size)
    bounds, expr = case
    result = direct(bounds, expr)
    assert type(result) is int and result == evaluate(bounds, expr)
    # Distances minus one form a triple of nonnegative integers summing
    # to the layer index. Each distance counts ways to split that integer
    # in two. Three such splits count sextuples with sum below size.
    assert result == expr[1] * comb(size + 2, 3) + expr[2][1] * comb(size + 5, 6)
    return result


def main():
    # Layer three has three corner weights of 7 and three other weights of 9.
    base = generate(0, 3)
    manual = (base[0], ('+', 1, ('*', 2, base[1][2][2])))
    assert verify(manual, 3) == 3 + 3*5 + 3*7 + 3*9 == 66

    floors = set()
    gains = set()
    for seed in range(24):
        expected_expr = generate(seed, 0)[1]
        floors.add(expected_expr[1])
        gains.add(expected_expr[2][1])
        for size in range(9):
            case = generate(seed, size)
            assert case == generate(seed, size) and case[1] == expected_expr
            verify(case, size)
    assert len(floors) > 1 and len(gains) > 1
    large = generate(4, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(4, 1)[1]
    print('Passed 216 small cases, the worked example and the large shape check')


if __name__ == '__main__':
    main()

"""Independent small-domain enumeration and exact large-domain identities."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve, _moment, _shift, _terms


class TooLarge(Exception):
    pass


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(c) is int for c in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])

    def walk(node):
        if type(node) is int:
            assert -10**6 <= node <= 10**6
            return 1, 1, 0
        assert type(node) is tuple
        if node[0] == 'var':
            assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < len(bounds)
            return 1, 1, 1
        op, left, right = node
        assert op in ('+', '-', '*')
        a, h, p = walk(left)
        b, k, q = walk(right)
        return a+b+1, max(h, k)+1, p+q if op == '*' else max(p, q)

    size, depth, degree = walk(expr)
    assert size <= 63 and depth <= 24 and degree + len(bounds) <= 10


def oracle(bounds, expr):
    prefix = []
    budget = 1536

    def evaluate(node):
        if type(node) is int:
            return node
        if node[0] == 'var':
            return prefix[node[1]]
        a = evaluate(node[1])
        b = evaluate(node[2])
        if node[0] == '+':
            return a + b
        if node[0] == '-':
            return a - b
        return a * b

    def visit(i):
        nonlocal budget
        if i == len(bounds):
            return evaluate(expr)
        row = bounds[i]
        count = row[0] + sum(a*x for a, x in zip(row[1:], prefix))
        if count > budget:
            raise TooLarge
        budget -= count
        total = 0
        for x in range(count):
            prefix.append(x)
            total += visit(i+1)
            prefix.pop()
        return total

    return visit(0)


def verify(bounds, expr, expected=None):
    validate(bounds, expr)
    if expected is None:
        expected = oracle(bounds, expr)
    got = solve(bounds, expr)
    assert type(got) is int and got == expected, (bounds, expr, got, expected)


def power(node, exponent):
    result = node
    for _ in range(1, exponent):
        result = ('*', result, node)
    return result


def check_polynomials():
    def at(terms, x):
        return sum(v * x**j for j, v in terms)

    for e in range(10):
        terms = _terms(e)
        assert max(j for j, _ in terms) == e + 1 and at(terms, 0) == 0
        for n in range(13):
            assert at(terms, n + 1) - at(terms, n) == 2520 * n**e
            assert _moment(n, e) == sum(x**e for x in range(n))
        assert at(terms, 10**15) == 2520 * _moment(10**15, e)
        for c in (0, 1, 2, 7, 10**15):
            for a in (1, 3, 8):
                shifted = _shift(e, c, a)
                for t in range(e + 2):
                    assert at(shifted, t) == at(terms, c + a*t)


def random_checks():
    rng = Random(41207)

    def make(d, depth, degree):
        if not depth or rng.randrange(5) == 0:
            if degree and rng.randrange(3):
                return ('var', rng.randrange(d))
            return rng.choice((-10**6, -7, -1, 0, 1, 3, 5, 10**6))
        op = rng.choice(('+', '-', '*', '*'))
        a = b = degree
        if op == '*':
            a = rng.randrange(degree+1)
            b = degree-a
        return op, make(d, depth-1, a), make(d, depth-1, b)

    accepted = 0
    for _ in range(1600):
        d = rng.randrange(1, 6)
        independent = rng.randrange(5) == 0
        bounds = tuple(
            (rng.choice((0, 1, 2, 2, 3, 4)),) +
            tuple(0 if independent else rng.choice((0, 0, 0, 1, 1, 2, 3, 8))
                  for _ in range(i))
            for i in range(d)
        )
        expr = make(d, 5, 10-d)
        try:
            verify(bounds, expr)
        except TooLarge:
            continue
        accepted += 1
        if accepted == 960:
            return accepted
    raise AssertionError(accepted)


def edge_checks():
    x, y, z, w, u = (('var', i) for i in range(5))
    depth_limit = x
    for _ in range(23):
        depth_limit = ('-', -2, depth_limit)
    node_limit = ('+', x, -10**6)
    for _ in range(3):
        node_limit = ('*', node_limit, node_limit)
    node_limit = ('+', node_limit, node_limit)
    all_vars = ('+', ('+', x, y), ('+', z, ('+', w, u)))
    cases = [
        (((0,),), -1),
        (((1,),), x),
        (((8,),), depth_limit),
        (((7,),), node_limit),
        (((3,), (0, 0)), -1),
        (((1,), (1, 8), (0, 8, 8)), z),
        (((2,), (0, 1), (0, 0, 8)), 17),
        (((5,), (1, 1)), ('-', ('*', 2, y), x)),
        (((5,), (4, 0)), ('*', x, ('-', ('*', 2, y), 3))),
        (((5,), (1, 0), (2, 0, 7)), ('*', ('+', z, x), ('-', z, y))),
        (((5,), (0, 1)), ('-', ('*', x, y), ('*', y, x))),
        (((4,), (2, 1)), ('+', ('-', x, y), ('*', x, x))),
        (((4,), (0, 2), (2, 1, 1)), power(('-', z, y), 7)),
        (((3,), (3, 0), (3, 0, 0)), ('*', power(x, 4), power(y, 3))),
        (((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (0, 8, 8, 8, 8)), power(all_vars, 5)),
        (((2,), (1, 1), (1, 1, 1), (1, 1, 1, 1), (1, 1, 1, 1, 1)), power(all_vars, 5)),
        (((3,), (2, 0), (0, 2, 1), (0, 1, 0, 1), (1, 0, 1, 0, 0)), power(all_vars, 5)),
        (((3,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1)), power(u, 5)),
        (((2,), (2, 0), (2, 1, 1)), ('*', ('-', z, z), y)),
    ]
    for e in range(1, 9):
        cases.append((((4,), (2, 3)), power(y, e)))
    for bounds, expr in cases:
        verify(bounds, expr)
    return len(cases)


def huge_checks():
    n = 10**15
    x, y, z, w, u = (('var', i) for i in range(5))
    s1 = comb(n, 2)
    s2 = 2*comb(n, 3) + s1
    decreasing = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    cube = tuple((n,) + (0,)*i for i in range(5))
    growing = tuple((1,) + (8,)*i for i in range(1, 5))
    outer_sum = ('+', ('+', x, y), ('+', z, w))
    cases = [
        (((n,),), ('-', power(('+', x, 1), 9), power(x, 9)), n**9),
        (((n,), (0, 1)), 1, s1),
        (((n,), (1, 1)), ('-', x, y), comb(n+1, 3)),
        (decreasing, -7, -7*comb(n, 5)),
        (decreasing, u, comb(n, 6)),
        (((n,), (n, 0), (0, 1, 1)), z, n*s2 + s1*s1 - n*s1),
        (((n,), (n, 0), (n, 8, 8)), 1, n**3 + 16*n*s1),
        (((n,), (1, 0), (0, 0, 8)), -1000000, 0),
        (cube, ('*', ('*', x, y), ('*', z, ('*', w, u))), s1**5),
        (((n,), (n, 8)), ('-', power(('+', y, 1), 2), power(y, 2)),
         n**3 + 16*n*s1 + 64*s2),
        (cube[:4] + ((n, 8, 8, 8, 8),), ('+', ('*', 2, u), 1),
         n**6 + 64*n**4*s1 + 64*(4*n**3*s2 + 12*n**2*s1**2)),
        (((n,),) + growing, ('*', power(outer_sum, 4),
                              ('-', ('*', 2, u), ('*', 8, outer_sum))), 0),
    ]
    for bounds, expr, expected in cases:
        verify(bounds, expr, expected)
    return len(cases)


if __name__ == '__main__':
    check_polynomials()
    print('Passed power identities and shifts,', random_checks(), 'random,',
          edge_checks(), 'edge and', huge_checks(), 'huge cases')

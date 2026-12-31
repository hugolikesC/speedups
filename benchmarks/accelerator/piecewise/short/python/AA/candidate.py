"""Exact conditional totals over at most sixteen positions."""

from itertools import repeat
from operator import add, mul, sub


def _point(node, x):
    """Evaluate just one of positions zero and one."""
    while type(node) is tuple:
        op = node[0]
        if op == "if":
            _, test, a, b, c, yes, no = node
            v = a + b + c if x else c
            if v < 0:
                take = test in ("<", "<=", "!=")
            elif v:
                take = test in (">", ">=", "!=")
            else:
                take = test in ("==", "<=", ">=")
            node = yes if take else no
            continue
        left = _point(node[1], x)
        if op == "*" and not left:
            return 0
        right = _point(node[2], x)
        return left * right if op == "*" else left + right if op == "+" else left - right
    return node if type(node) is int else x


def _terms(node, n):
    """Produce two values as a pair or a longer sequence for one pass."""
    while type(node) is tuple:
        op = node[0]
        if op != "if":
            left = _terms(node[1], n)
            right = _terms(node[2], n)
            if n == 2:
                a, b = left
                c, d = right
                if op == "*":
                    return a * c, b * d
                if op == "+":
                    return a + c, b + d
                return a - c, b - d
            return map(mul if op == "*" else add if op == "+" else sub, left, right)

        _, test, a, b, c, yes, no = node
        neg = yes if test in ("<", "<=", "!=") else no
        zero = yes if test in ("==", "<=", ">=") else no
        pos = yes if test in (">", ">=", "!=") else no
        first = neg if c < 0 else pos if c else zero
        if not a and not b:
            node = first
            continue
        delta = a + b
        value = c + delta
        second = neg if value < 0 else pos if value else zero
        if n == 2:
            if type(yes) is int and type(no) is int:
                return first, second
            if first is second:
                node = first
                continue
            return _point(first, 0), _point(second, 1)

        # Quadratics have constant second difference 2a.
        choices = [first, second]
        change = a + a
        for _ in range(2, n):
            delta += change
            value += delta
            choices.append(neg if value < 0 else pos if value else zero)
        if type(yes) is int and type(no) is int:
            return choices
        if choices.count(first) == n:
            node = first
            continue
        # Each slot still holds the original child object until replaced
        # by its integer value. No expression tree is mutated.
        for child in (yes, no):
            if type(child) is not int:
                for i, result in enumerate(_terms(child, n)):
                    if choices[i] is child:
                        choices[i] = result
        return choices

    if type(node) is int:
        return (node, node) if n == 2 else repeat(node, n)
    return (0, 1) if n == 2 else range(n)


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        return n * (n - 1) // 2
    if n == 1:
        return _point(expr, 0)
    if n == 2:
        first, second = _terms(expr, 2)
        return first + second
    return sum(_terms(expr, n))

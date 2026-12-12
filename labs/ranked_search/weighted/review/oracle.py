"""Exact finite minimax oracle, independent of any prefix or midpoint formula."""

from fractions import Fraction as F
from itertools import permutations
from math import gcd
from typing import NamedTuple


class Certificate(NamedTuple):
    ratio: F
    lottery: dict
    adversary: tuple
    pivots: int


def completion(p, order):
    finish = [0] * len(p)
    time = 0
    for i in order:
        time += p[i]
        finish[i] = time
    return tuple(finish)


def check_input(p, d):
    if len(p) != len(d) or not p:
        raise ValueError("Need equally many positive costs and deadlines")
    if any(type(x) is not int or x < 1 for x in (*p, *d)):
        raise ValueError("Use positive integers")


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def solve(p, d):
    """Enumerate n! orders. Return both a primal lottery and a dual adversary.

    Maximize z = sum(y) subject to C y <= d, y >= 0. Here C[i,j] is job
    i's completion under order j. Normalizing y gives ratio 1/z. Integer
    row operations avoid rounding. Switch to Bland's rule for long runs.
    """
    check_input(p, d)
    n = len(p)
    if n > 7:
        raise ValueError("This exhaustive oracle is for at most seven items")
    orders = list(permutations(range(n)))
    columns = [completion(p, order) for order in orders]
    m = len(orders)
    # Columns: order variables, slack variables, z, constant.
    rows = [[c[i] for c in columns] + [int(i == j) for j in range(n)] + [0, d[i]]
            for i in range(n)]
    rows.append([-1] * m + [0] * n + [1, 0])
    basis = list(range(m, m + n))
    pivots = 0
    while True:
        obj = rows[-1]
        if pivots < 4 * n:
            j = min(range(m+n), key=obj.__getitem__)
            if obj[j] >= 0:
                break
        else:
            j = next((j for j in range(m+n) if obj[j] < 0), None)
            if j is None:
                break
        _, _, leave = min((F(rows[i][-1], rows[i][j]), basis[i], i)
                          for i in range(n) if rows[i][j] > 0)
        pivot = rows[leave]
        a = pivot[j]
        for i, row in enumerate(rows):
            b = row[j]
            if i != leave and b:
                factor = gcd(a, b)
                left, right = a // factor, b // factor
                new = [left * u - right * v for u, v in zip(row, pivot)]
                divisor = gcd(*new)
                rows[i] = [x // divisor for x in new] if divisor > 1 else new
        basis[leave] = j
        pivots += 1

    z = F(obj[-1], obj[-2])
    y = {j: F(rows[i][-1], rows[i][j]) for i, j in enumerate(basis)
         if j < m and rows[i][-1]}
    h = tuple(F(obj[m+i], obj[-2]) for i in range(n))
    # Independent certificate checks, even with optimized Python.
    if z <= 0 or min(h) < 0 or any(yj <= 0 for yj in y.values()):
        raise ArithmeticError("Invalid certificate signs")
    if sum(y.values()) != z or dot(h, d) != z:
        raise ArithmeticError("Duality gap")
    if any(sum(yj * columns[j][i] for j, yj in y.items()) > d[i] for i in range(n)):
        raise ArithmeticError("Primal inequality failed")
    if any(dot(obj[m:m+n], c) < obj[-2] for c in columns):
        raise ArithmeticError("Dual inequality failed")
    return Certificate(1 / z, {orders[j]: yj / z for j, yj in y.items()},
                       tuple(v * x / z for v, x in zip(h, d)), pivots)

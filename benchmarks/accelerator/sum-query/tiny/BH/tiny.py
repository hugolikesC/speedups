"""One-call exact scalar sums for small trees of integer rows."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from math import prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _one(tables, expr):
    """Evaluate a constant expression or the only possible selection."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == 'col':
        return tables[a][0][b]
    x = _one(tables, a)
    y = _one(tables, b)
    return x * y if op == '*' else x + y if op == '+' else x - y


def _owner(expr):
    """Return the supplying table, -1 for a constant or -2 for a mixture."""
    if type(expr) is int:
        return -1
    op, a, b = expr
    if op == 'col':
        return a
    left = _owner(a)
    if left == -2:
        return -2
    right = _owner(b)
    if left == -1:
        return right
    return left if right == -1 or right == left else -2


def _vector(expr, rows):
    """A scalar or one lazy stream in selection order for the whole expression."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == 'col':
        return map(itemgetter(b), rows[a])
    x = _vector(a, rows)
    y = _vector(b, rows)
    fn = mul if op == '*' else add if op == '+' else sub
    if type(x) is int:
        if type(y) is int:
            return fn(x, y)
        return map(fn, repeat(x), y)
    if type(y) is int:
        return map(fn, x, repeat(y))
    return map(fn, x, y)


def _aligned(rows, count, expr):
    if type(expr) is int:
        return count * expr
    op, a, b = expr
    if op == 'col':
        return sum(map(itemgetter(b), rows[a]))
    if op != '*':
        if a == b:
            return 0 if op == '-' else 2 * _aligned(rows, count, a)
        left = _aligned(rows, count, a)
        right = _aligned(rows, count, b)
        return left + right if op == '+' else left - right
    if type(a) is int:
        return a * _aligned(rows, count, b)
    if type(b) is int:
        return b * _aligned(rows, count, a)
    values = _vector(expr, rows)
    return count * values if type(values) is int else sum(values)


def _matches(parent, a, op, child, b, weights):
    """Give each parent row the sum of weights of its matching children."""
    if weights is None:
        keys = list(map(itemgetter(b), child))
        if op == '==':
            return map(keys.count, map(itemgetter(a), parent))
        if op == '!=':
            return map(sub, repeat(len(child)), map(keys.count, map(itemgetter(a), parent)))
        keys.sort()
    else:
        grouped = {}
        for row, weight in zip(child, weights):
            k = row[b]
            grouped[k] = grouped.get(k, 0) + weight
        if op == '==':
            return [grouped.get(row[a], 0) for row in parent]
        if op == '!=':
            total = sum(grouped.values())
            return [total - grouped.get(row[a], 0) for row in parent]
        keys = sorted(grouped)

    # Parent > child and parent <= child both split just before equal keys.
    boundary = bisect_left if op == '>' or op == '<=' else bisect_right
    cuts = map(boundary, repeat(keys), map(itemgetter(a), parent))
    if weights is None:
        total = len(keys)
        prefix = cuts
    else:
        partial = list(accumulate(map(grouped.__getitem__, keys), initial=0))
        total = partial[-1]
        prefix = map(partial.__getitem__, cuts)
    if op == '<' or op == '<=':
        return map(sub, repeat(total), prefix)
    return prefix


def _fold(tables, edges, weights):
    """Contract a product with at most one weight stream for each table."""
    scale = 1
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        child = weights[i]
        if op == '*':
            scale *= len(tables[i]) if child is None else sum(child)
            if not scale:
                return 0
            continue
        contributions = _matches(tables[p], a, op, tables[i], b, child)
        parent = weights[p]
        weights[p] = contributions if parent is None else map(mul, parent, contributions)
    root = weights[0]
    return scale * (len(tables[0]) if root is None else sum(root))


def _predicate(op):
    if op == '==':
        return eq
    if op == '!=':
        return ne
    if op == '<':
        return lt
    if op == '<=':
        return le
    if op == '>':
        return gt
    if op == '>=':
        return ge
    return None


def _visit(i, tables, edges, tests, current, rows):
    p, a, _, b = edges[i - 1]
    test = tests[i - 1]
    key = current[p][a]
    for row in tables[i]:
        if test is not None and not test(key, row[b]):
            continue
        current[i] = row
        if i + 1 < len(tables):
            _visit(i + 1, tables, edges, tests, current, rows)
        else:
            for k in range(i + 1):
                rows[k].append(current[k])


def _project(tables, edges, expr):
    # Keep parallel row references only for successful selections.
    tests = [_predicate(edge[2]) for edge in edges]
    rows = [[] for _ in tables]
    current = [None] * len(tables)
    for root in tables[0]:
        current[0] = root
        _visit(1, tables, edges, tests, current, rows)
    count = len(rows[0])
    return _aligned(rows, count, expr) if count else 0


def _local(tables, edges, i, expr):
    """Only table i supplies values. Other rows still determine multiplicity."""
    if len(edges) == 1:
        _, a, op, b = edges[0]
        if op == '*':
            return len(tables[1 - i]) * _aligned(tables, len(tables[i]), expr)
        if i:
            a, b = b, a
            if op == '<':
                op = '>'
            elif op == '>':
                op = '<'
            elif op == '<=':
                op = '>='
            elif op == '>=':
                op = '<='
        counts = _matches(tables[i], a, op, tables[1 - i], b, None)
        return sum(map(mul, counts, _vector(expr, tables)))
    weights = [None] * len(tables)
    weights[i] = _vector(expr, tables)
    return _fold(tables, edges, weights)


def solve(tables, edges, expr):
    if expr == 0:
        return 0
    if not edges:
        size = len(tables[0])
        if size == 0:
            return 0
        if size == 1:
            return _one(tables, expr)
        return _aligned(tables, size, expr)

    size = prod(map(len, tables))
    if size == 0:
        return 0
    if size == 1:
        for i, (p, a, join, b) in enumerate(edges, 1):
            if join != '*' and not _predicate(join)(tables[p][0][a], tables[i][0][b]):
                return 0
        return _one(tables, expr)

    width = len(tables)
    if type(expr) is int:
        if width == 2:
            _, a, op, b = edges[0]
            if op == '*':
                return expr * size
            return expr * sum(_matches(tables[0], a, op, tables[1], b, None))
        return expr * _fold(tables, edges, [None] * width)

    op, left, right = expr
    if op == 'col':
        return _local(tables, edges, left, expr)
    if op == '-' and left == right:
        return 0
    if op == '*' and (left == 0 or right == 0):
        return 0

    # A product of two row-local formulas can use one weighted sweep. Stop
    # looking for a single owner as soon as an operand mixes tables.
    i = _owner(left)
    if i == -2:
        return _project(tables, edges, expr)
    j = _owner(right)
    if j == -2:
        return _project(tables, edges, expr)
    if i == -1 and j == -1:
        return solve(tables, edges, _one(tables, expr))
    if i == j:
        return _local(tables, edges, i, expr)
    if i == -1 or j == -1:
        if op == '*':
            if i == -1:
                return _one(tables, left) * _local(tables, edges, j, right)
            return _local(tables, edges, i, left) * _one(tables, right)
        return _local(tables, edges, j if i == -1 else i, expr)

    if op == '*':
        x = _vector(left, tables)
        y = _vector(right, tables)
        if width == 2 and edges[0][2] == '*':
            return sum(x) * sum(y)
        weights = [None] * width
        weights[i], weights[j] = x, y
        return _fold(tables, edges, weights)
    if width > 2 and size <= 64:
        return _project(tables, edges, expr)
    x = _local(tables, edges, i, left)
    y = _local(tables, edges, j, right)
    return x + y if op == '+' else x - y

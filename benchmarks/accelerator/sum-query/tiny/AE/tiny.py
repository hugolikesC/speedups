"""One-shot scalar sums for small products of row tables."""

from math import prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _comparison(op):
    if op == "==":
        return eq
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    if op == ">=":
        return ge
    return ne


def _once(expr, tables):
    """A single possible selection needs no instruction storage."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    left = _once(a, tables)
    right = _once(b, tables)
    if op == "*":
        return left * right
    if op == "+":
        return left + right
    return left - right


def _leaf_sum(leaf, tables):
    if type(leaf) is int:
        return leaf, 1
    _, i, k = leaf
    table = tables[i]
    return sum(map(itemgetter(k), table)), len(table)


def _prepare(expr, tables, rows, instructions):
    """Return a row, field and bit mask of varying inputs. Row -1 is scratch."""
    stack = rows[-1]
    if type(expr) is int:
        stack.append(expr)
        return -1, len(stack) - 1, 0
    op, a, b = expr
    if op == "col":
        return a, b, 1 << a if len(tables[a]) > 1 else 0

    i, x, left = _prepare(a, tables, rows, instructions)
    j, y, right = _prepare(b, tables, rows, instructions)
    used = left | right
    fn = mul if op == "*" else add if op == "+" else sub
    slot = len(stack)
    if used:
        stack.append(0)
        instructions[used.bit_length() - 1].append((slot, fn, i, x, j, y))
    else:
        stack.append(fn(rows[i][x], rows[j][y]))
    return -1, slot, used


def _scan(levels, depth, rows, result, field):
    pos, table, tests, instructions = levels[depth]
    stack = rows[-1]
    following = depth + 1
    last = following == len(levels)
    total = 0
    for row in table:
        rows[pos] = row
        for p, a, compare, c, b in tests:
            if not compare(rows[p][a], rows[c][b]):
                break
        else:
            for slot, fn, i, x, j, y in instructions:
                stack[slot] = fn(rows[i][x], rows[j][y])
            if last:
                total += rows[result][field]
            else:
                total += _scan(levels, following, rows, result, field)
    return total


def solve(tables, edges, expr):
    """Return the exact sum for at most 4096 candidate selections."""
    size = prod(map(len, tables))
    if not size or not expr:
        return 0
    if size == 1:
        for c, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _comparison(op)(tables[p][0][a], tables[c][0][b]):
                return 0
        return _once(expr, tables)

    tests = [()] * len(tables)
    linked = 0
    for c, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            continue
        compare = _comparison(op)
        # Singleton rows are already known, even if their table comes later.
        if len(tables[c]) > 1:
            level = c
        elif len(tables[p]) > 1:
            level = p
        else:
            if not compare(tables[p][0][a], tables[c][0][b]):
                return 0
            continue
        tests[level] += ((p, a, compare, c, b),)
        linked |= (1 << p) | (1 << c)

    if not linked:
        if type(expr) is int:
            return size * expr
        op, a, b = expr
        if op == "col":
            return (size // len(tables[a])) * sum(map(itemgetter(b), tables[a]))
        if (type(a) is int or a[0] == "col") and (type(b) is int or b[0] == "col"):
            if op == "*" and type(a) is tuple and type(b) is tuple and a[1] == b[1]:
                # Match columns row by row, including when both are the same.
                table = tables[a[1]]
                products = map(mul, map(itemgetter(a[2]), table), map(itemgetter(b[2]), table))
                return (size // len(table)) * sum(products)
            x, m = _leaf_sum(a, tables)
            y, n = _leaf_sum(b, tables)
            if op == "*":
                return (size // (m * n)) * x * y
            lhs = (size // m) * x
            rhs = (size // n) * y
            return lhs + rhs if op == "+" else lhs - rhs

    rows = [table[0] for table in tables]
    rows.append([])
    instructions = [[] for _ in tables]
    result, field, used = _prepare(expr, tables, rows, instructions)
    active = used | linked
    levels = []
    scale = 1
    for i, table in enumerate(tables):
        if len(table) > 1:
            if active & (1 << i):
                levels.append((i, table, tests[i], instructions[i]))
            else:
                scale *= len(table)
    if not levels:
        return scale * rows[result][field]
    return scale * _scan(levels, 0, rows, result, field)

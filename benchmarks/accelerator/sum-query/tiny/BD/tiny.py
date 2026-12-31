"""Small exact sums with direct join loops and lazy column arithmetic."""

from itertools import repeat
from math import prod
from operator import add, itemgetter, mul, sub


def _select(rows, column, op, key, reverse=False):
    # Choose the inner loop once. Normally key is the parent operand.
    if op == "==":
        return [r for r in rows if r[column] == key]
    if op == "!=":
        return [r for r in rows if r[column] != key]
    if op == ("<" if reverse else ">"):
        return [r for r in rows if r[column] < key]
    if op == ("<=" if reverse else ">="):
        return [r for r in rows if r[column] <= key]
    if op == (">" if reverse else "<"):
        return [r for r in rows if r[column] > key]
    return [r for r in rows if r[column] >= key]


def _formula(expr, tables, columns):
    """Return an integer or a finite stream, without pulling any rows."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            return tables[x][0][y]
        rows = columns[x]
        if rows is None:
            # All references to this table share one list. Its iterators
            # are first advanced by sum, after the join fills the list.
            rows = columns[x] = []
        return map(itemgetter(y), rows)
    left = _formula(x, tables, columns)
    right = _formula(y, tables, columns)
    operation = add if op == "+" else sub if op == "-" else mul
    if type(left) is int:
        if type(right) is int:
            return operation(left, right)
        left = repeat(left)
    elif type(right) is int:
        right = repeat(right)
    return map(operation, left, right)


def _walk(i, tables, children, allowed, columns):
    """Return the number of valid suffixes and align requested row references."""
    target = columns[i]
    j = i + 1
    last = j + 1 == len(tables)
    total = 0
    for row in allowed[i]:
        # Each child has one parent. Its filtered rows stay valid through
        # intervening loops and are replaced only when that parent changes.
        for child, a, op, b in children[i]:
            matches = _select(tables[child], b, op, row[a])
            if not matches:
                break
            allowed[child] = matches
        else:
            if last:
                batch = allowed[j]
                count = len(batch)
                if columns[j] is not None:
                    columns[j].extend(batch)
            else:
                count = _walk(j, tables, children, allowed, columns)
            if count and target is not None:
                if count == 1:
                    target.append(row)
                else:
                    target.extend([row] * count)
            total += count
    return total


def _independent(tables, columns, stream):
    # Unused choices multiply the answer. Repeat only the projected rows
    # needed to line up the other columns in common Cartesian order.
    copies = size = 1
    for i, table in enumerate(tables):
        if columns[i] is None:
            copies *= len(table)
        else:
            size *= len(table)
    if type(stream) is int:
        return stream * copies
    stride = 1
    for i in range(len(tables) - 1, -1, -1):
        target = columns[i]
        if target is not None:
            if stride == 1:
                target.extend(tables[i])
            else:
                for row in tables[i]:
                    target.extend([row] * stride)
            stride *= len(tables[i])
            target *= size // stride
    return copies * sum(stream)


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    n = len(tables)
    if n == 1:
        value = _formula(expr, tables, tables)
        return value * len(tables[0]) if type(value) is int else sum(value)

    # A fixed endpoint makes an edge a filter on just the other table.
    # A later filter may shrink either side of an earlier pending join.
    rows = list(tables)
    children = None
    for i, edge in enumerate(edges, 1):
        p, a, op, b = edge
        if op == "*":
            continue
        if len(rows[p]) == len(rows[i]) == 1:
            x, y = rows[p][0][a], rows[i][0][b]
            if ((op == "==" and x != y) or (op == "!=" and x == y)
                    or (op == "<" and x >= y) or (op == "<=" and x > y)
                    or (op == ">" and x <= y) or (op == ">=" and x < y)):
                return 0
            continue
        if len(rows[p]) == 1:
            filtered = _select(rows[i], b, op, rows[p][0][a])
            rows[i] = filtered
        elif len(rows[i]) == 1:
            filtered = _select(rows[p], a, op, rows[i][0][b], True)
            rows[p] = filtered
        else:
            if children is None:
                children = [[] for _ in rows]
            children[p].append((i, a, op, b))
            continue
        if not filtered:
            return 0

    if children is None:
        count = prod(map(len, rows))
        if type(expr) is int:
            return count * expr
        if count == 1:
            return _formula(expr, rows, rows)
        if expr[0] == "col":
            table = rows[expr[1]]
            return (count // len(table)) * sum(map(itemgetter(expr[2]), table))
        # Direct sums suffice for two independent columns. Columns from
        # the same row must still be paired before multiplying.
        op, x, y = expr
        if (type(x) is tuple and type(y) is tuple
                and x[0] == y[0] == "col" and x[1] != y[1]):
            left, right = rows[x[1]], rows[y[1]]
            a = sum(map(itemgetter(x[2]), left))
            b = sum(map(itemgetter(y[2]), right))
            if op == "*":
                return a * b * (count // (len(left) * len(right)))
            a *= count // len(left)
            b *= count // len(right)
            return a + b if op == "+" else a - b
        if max(map(len, rows)) == count:
            value = _formula(expr, rows, rows)
            return count * value if type(value) is int else sum(value)
        columns = [None] * n
        stream = _formula(expr, rows, columns)
        return _independent(rows, columns, stream)
    columns = [None] * n
    stream = _formula(expr, rows, columns)
    count = _walk(0, rows, children, rows.copy(), columns)
    return stream * count if type(stream) is int else sum(stream)

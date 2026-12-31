"""Single-call scalar sums for at most 4096 unfiltered selections."""

from itertools import chain, cycle, islice, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _comparison(op):
    if op == "==":
        return eq
    if op == "<=":
        return le
    if op == ">=":
        return ge
    if op == "<":
        return lt
    if op == ">":
        return gt
    return ne


def _expand(axis, values, rows, owners, total):
    """Broadcast one independent axis with lower numbered axes varying first."""
    if axis == -1:
        return values
    run = 1
    for i in range(axis):
        if owners[i] == i:
            run *= len(rows[i])
    if run > 1:
        values = chain.from_iterable(map(repeat, values, repeat(run)))
    if run * len(rows[axis]) < total:
        values = islice(cycle(values), total)
    return values


def _fold(expr, rows, owners, total, final=False):
    """Intermediate results are integers or an axis paired with a lazy vector."""
    if type(expr) is int:
        return expr * total if final else expr
    op, left, right = expr
    if op == "col":
        table = rows[left]
        if len(table) == 1:
            value = table[0][right]
            return value * total if final else value
        values = map(itemgetter(right), table)
        if final:
            return sum(values) * (total // len(table))
        return owners[left], values

    fn = mul if op == "*" else add if op == "+" else sub
    # Push a final sum through addition or subtraction. This also keeps
    # separate products on separate axes and removes one map per operator.
    if final and op != "*":
        return fn(_fold(left, rows, owners, total, True),
                  _fold(right, rows, owners, total, True))
    if op == "*" and type(right) is int:
        if not right:
            return 0
        if final:
            return right * _fold(left, rows, owners, total, True)

    x = _fold(left, rows, owners, total)
    if op == "*" and type(x) is int:
        if not x:
            return 0
        if final:
            return x * _fold(right, rows, owners, total, True)
    y = _fold(right, rows, owners, total)
    if type(x) is int:
        if type(y) is int:
            return fn(x, y)
        axis, ys = y
        xs = repeat(x)
    elif type(y) is int:
        axis, xs = x
        if final:
            return sum(xs) * y * (1 if axis == -1 else total // len(rows[axis]))
        ys = repeat(y)
    else:
        axis, xs = x
        other, ys = y
        if axis != other:
            if final and axis != -1 and other != -1:
                # Two independent components. No need to visit their product.
                return sum(xs) * sum(ys) * (total // (len(rows[axis]) * len(rows[other])))
            xs = _expand(axis, xs, rows, owners, total)
            ys = _expand(other, ys, rows, owners, total)
            axis = -1
    values = map(fn, xs, ys)
    if final:
        return sum(values) * (1 if axis == -1 else total // len(rows[axis]))
    return axis, values


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        return _fold(expr, tables, range(1), len(tables[0]), True)

    # Tables with the same owner have one aligned position per surviving
    # partial selection. Independent components need no common row array.
    rows = list(tables)
    owners = list(range(len(rows)))
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            continue
        test = _comparison(op)
        parents = rows[p]
        children = rows[i]
        if len(parents) == 1:
            key = parents[0][a]
            if len(children) == 1:
                if not test(key, children[0][b]):
                    return 0
            else:
                rows[i] = [row for row in children if test(key, row[b])]
                if not rows[i]:
                    return 0
            continue

        owner = owners[p]
        if len(children) == 1:
            key = children[0][b]
            indices = [j for j, row in enumerate(parents) if test(row[a], key)]
            if len(indices) == len(parents):
                continue
        else:
            indices = []
            matched = []
            for j, parent in enumerate(parents):
                key = parent[a]
                for child in children:
                    if test(key, child[b]):
                        indices.append(j)
                        matched.append(child)
            # A universally true edge leaves the two choices independent.
            if len(indices) == len(parents) * len(children):
                continue
            owners[i] = owner
            rows[i] = matched
        if not indices:
            return 0
        for j in range(i):
            if owners[j] == owner:
                rows[j] = list(map(rows[j].__getitem__, indices))

    total = 1
    for i, owner in enumerate(owners):
        if i == owner:
            total *= len(rows[i])
    return _fold(expr, rows, owners, total, True)

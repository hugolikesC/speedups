"""Sum products of table-local expressions over a Cartesian product."""

from itertools import repeat
from operator import add, itemgetter, mul, sub


def _terms(owner, value, blank):
    # None denotes an existing expansion, -1 a scalar, otherwise a table.
    if owner is None:
        return value
    if owner == -1:
        return {blank: value} if value else {}
    return {blank[:owner] + (value,) + blank[owner + 1:]: 1}


def _accumulate(terms, key, coefficient):
    total = terms.get(key, 0) + coefficient
    if total:
        terms[key] = total
    else:
        terms.pop(key, None)


def _separate(expr, blank):
    if type(expr) is int:
        return -1, expr
    op, x, y = expr
    if op == "col":
        return x, expr
    if op == "-" and x == y:
        return -1, 0

    i, a = _separate(x, blank)
    j, b = _separate(y, blank)
    fn = mul if op == "*" else add if op == "+" else sub
    if i == j == -1:
        return -1, fn(a, b)
    if fn is mul:
        if (i == -1 and a == 0) or (j == -1 and b == 0):
            return -1, 0
        if i == -1 and a == 1:
            return j, b
        if j == -1 and b == 1:
            return i, a
    elif j == -1 and b == 0:
        return i, a
    elif fn is add and i == -1 and a == 0:
        return j, b
    if i is not None and j is not None and (i == j or i == -1 or j == -1):
        # All fields belong to the same row. Keep the formula intact.
        return max(i, j), (fn, a, b)

    left = _terms(i, a, blank)
    right = _terms(j, b, blank)
    if fn is not mul:
        for key, coefficient in right.items():
            _accumulate(left, key, coefficient if fn is add else -coefficient)
        return (None, left) if left else (-1, 0)

    result = {}
    for p, u in left.items():
        for q, v in right.items():
            key = tuple(y if x is None else x if y is None else (mul, x, y)
                        for x, y in zip(p, q))
            _accumulate(result, key, u * v)
    return (None, result) if result else (-1, 0)


def _slot(node, slots, plan):
    """Record dependencies before users and count every use of each stream."""
    index = slots.get(node)
    if index is not None:
        plan[index][3] += 1
        return index

    if type(node) is int:
        step = [None, node, None, 1]
    elif node[0] == "col":
        step = [itemgetter(node[2]), None, None, 1]
    else:
        fn, x, y = node
        step = [fn, _slot(x, slots, plan), _slot(y, slots, plan), 1]
    index = len(plan)
    slots[node] = index
    plan.append(step)
    return index


def _sum_local(rows, totals):
    if len(totals) == 1:
        node = next(iter(totals))
        if node[0] == "col":
            totals[node] = sum(map(itemgetter(node[2]), rows))
            return

    slots, plan = {}, []
    outputs = [(node, _slot(node, slots, plan)) for node in totals]
    shared = sum(uses > 1 for _, _, _, uses in plan)
    # Bound storage for reusable vectors. Single-use streams stay lazy.
    size = max(1, 32768 // shared) if shared else len(rows)
    for start in range(0, len(rows), size):
        block = rows[start:start + size]
        streams = []
        for fn, a, b, uses in plan:
            if fn is None:
                values = repeat(a, len(block))
            elif b is None:
                values = map(fn, block)
            else:
                values = map(fn, streams[a], streams[b])
            streams.append(tuple(values) if uses > 1 else values)
        for node, index in outputs:
            totals[node] += sum(streams[index])


def solve(tables, expr):
    """Sum expr exactly, retaining physical multiplicities and correlations."""
    if not all(tables):
        return 0
    blank = (None,) * len(tables)
    owner, value = _separate(expr, blank)
    scale = 1
    if owner is not None:
        for i, rows in enumerate(tables):
            if i != owner:
                scale *= len(rows)
        if owner == -1:
            return scale * value
        totals = {value: 0}
        _sum_local(tables[owner], totals)
        return scale * totals[value]

    terms = value
    # Early cancellation on a small input can remove work on larger ones.
    for i in sorted(range(len(tables)), key=lambda k: len(tables[k])):
        if not terms:
            return 0
        rows = tables[i]
        totals = {key[i]: 0 for key in terms if key[i] is not None}
        if not totals:
            scale *= len(rows)
            continue
        _sum_local(rows, totals)
        totals[None] = len(rows)
        reduced = {}
        for key, coefficient in terms.items():
            rest = key[:i] + (None,) + key[i + 1:]
            _accumulate(reduced, rest, coefficient * totals[key[i]])
        terms = reduced
    return scale * terms.get(blank, 0)

"""Grouped counts and weighted sums for a tree of equality joins."""


def _intersect(left, right):
    """Multiply two independent factors whose keys must agree."""
    if len(left) > len(right):
        left, right = right, left
    lookup = right.get
    result = {}
    for key, (count, total) in left.items():
        other = lookup(key)
        if other is not None:
            result[key] = (count * other[0], total * other[1])
    return result


def _collapse(rows, key, children, siblings=None):
    """Consume child factors and group this table by its outgoing key."""
    # The preceding siblings on this parent column also use our outgoing
    # key. Both they and children on that key are constant within a group.
    fixed = children.pop(key, None)
    if siblings is not None:
        if fixed is None:
            fixed = siblings
        else:
            fixed = _intersect(fixed, siblings)
            if not fixed:
                return {}

    groups = {}
    find = groups.get
    if not children:
        # Leaves and tables with only fixed factors need no row products.
        for row in rows:
            k = row[key]
            acc = find(k)
            if acc is None:
                if fixed is None or k in fixed:
                    groups[k] = [1, row[0]]
            else:
                acc[0] += 1
                acc[1] += row[0]
    elif len(children) == 1:
        # Chain step or a star sharing a single non-grouping column.
        col, factor = children.popitem()
        lookup = factor.get
        for row in rows:
            part = lookup(row[col])
            if part is None:
                continue
            k = row[key]
            acc = find(k)
            if acc is None:
                if fixed is None or k in fixed:
                    groups[k] = [part[0], row[0] * part[1]]
            else:
                acc[0] += part[0]
                acc[1] += row[0] * part[1]
    else:
        # Only two of the three key columns can differ from the output key.
        a, left = children.popitem()
        b, right = children.popitem()
        if len(left) > len(right):
            a, b, left, right = b, a, right, left
        first, second = left.get, right.get
        for row in rows:
            x = first(row[a])
            if x is None:
                continue
            y = second(row[b])
            if y is None:
                continue
            k = row[key]
            acc = find(k)
            if acc is None:
                if fixed is None or k in fixed:
                    groups[k] = [x[0] * y[0], row[0] * x[1] * y[1]]
            else:
                acc[0] += x[0] * y[0]
                acc[1] += row[0] * x[1] * y[1]

    if fixed is not None:
        for k, acc in groups.items():
            count, total = fixed[k]
            acc[0] *= count
            acc[1] *= total
    return groups


def solve(tables, edges, group):
    """Return exact (label, count, weighted total) triples in label order."""
    if not all(tables):
        return ()
    # Each parent holds at most one accumulated factor per join column.
    pending = [{} for _ in tables]
    for child in range(len(tables) - 1, 0, -1):
        parent, col, key = edges[child - 1]
        slots = pending[parent]
        message = _collapse(tables[child], key, pending[child], slots.get(col))
        if not message:
            return ()
        slots[col] = message
    groups = _collapse(tables[0], group, pending[0])
    return tuple((k, count, total) for k, (count, total) in sorted(groups.items()))

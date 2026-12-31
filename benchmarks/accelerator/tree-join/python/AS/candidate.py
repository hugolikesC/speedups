"""Project and aggregate a tree of equijoins with exact integer weights."""

from operator import itemgetter


def _plan(tables, edges, group):
    # Each new edge introduces a fresh child column. The parent column
    # either starts an equality class or already belongs to one.
    classes = []
    owner = {}
    output = [group]
    for child, (parent, a, b) in enumerate(edges, 1):
        output.append(b)
        sites = owner.get((parent, a))
        if sites is None:
            sites = [(parent, a)]
            owner[parent, a] = sites
            classes.append(sites)
        sites.append((child, b))
        owner[child, b] = sites

    limits = [[] for _ in tables]
    for sites in classes:
        low, high = -(1 << 31), (1 << 31) - 1
        bounds = []
        for i, col in sites:
            values = tuple(map(itemgetter(col), tables[i]))
            first, last = min(values), max(values)
            low, high = max(low, first), min(high, last)
            if low > high:
                return None
            bounds.append((i, col, first, last))
        for i, col, first, last in bounds:
            if first < low or last > high:
                limits[i].append((col, low, high))
        if low == high:
            # After filtering, these edges cannot exclude any pair.
            # Each site except the first is the child end of one edge.
            for i, _ in sites[1:]:
                output[i] = None
    return output, limits


def _within(rows, col, low, high):
    if low == high:
        return (row for row in rows if row[col] == low)
    return (row for row in rows if low <= row[col] <= high)


def _project(rows, columns):
    key = itemgetter(*columns)
    groups = {}
    find = groups.get
    for row in rows:
        signature = key(row)
        pair = find(signature)
        if pair is None:
            groups[signature] = [1, row[0]]
        else:
            pair[0] += 1
            pair[1] += row[0]
    return groups


def _product(parts):
    """Intersect messages on one column, multiplying independent choices."""
    if len(parts) == 1:
        return parts[0]
    base, *others = sorted(parts, key=len)
    result = {}
    for key, (count, total) in base.items():
        for other in others:
            pair = other.get(key)
            if pair is None:
                break
            count *= pair[0]
            total *= pair[1]
        else:
            result[key] = count, total
    return result


def _fold(projected, factors):
    # Apart from the output key, at most two distinct columns remain.
    first = factors[0].get
    second = factors[1].get if len(factors) == 2 else None
    result = {}
    for keys, (count, total) in projected.items():
        x = first(keys[1])
        if x is None:
            continue
        if second is not None:
            y = second(keys[2])
            if y is None:
                continue
            count *= y[0]
            total *= y[1]
        label = keys[0]
        n, w = result.get(label, (0, 0))
        result[label] = n + count * x[0], w + total * x[1]
    return result


def _message(rows, limits, output, children):
    for col, low, high in limits:
        rows = _within(rows, col, low, high)

    # An independent component may temporarily group by any live column.
    if output is None:
        output = next(iter(children), None)
        if output is None:
            if limits:
                rows = tuple(rows)
            if not rows:
                return {}
            return {None: (len(rows), sum(map(itemgetter(0), rows)))}

    same = children.pop(output, [])
    projected = _project(rows, (output, *children))
    if not projected:
        return {}
    if children:
        factors = tuple(_product(parts) for parts in children.values())
        if not all(factors):
            return {}
        projected = _fold(projected, factors)
    # Factors depending only on the output key distribute over the sum.
    if same:
        same.append(projected)
        return _product(same)
    return projected


def solve(tables, edges, group):
    if not all(tables):
        return ()
    plan = _plan(tables, edges, group)
    if plan is None:
        return ()
    output, limits = plan
    pending = [{} for _ in tables]
    count_factor = weight_factor = 1
    for i in reversed(range(len(tables))):
        message = _message(tables[i], limits[i], output[i], pending.pop())
        if not message:
            return ()
        if i == 0:
            return tuple(
                (label, count * count_factor, total * weight_factor)
                for label, (count, total) in sorted(message.items())
            )
        if output[i] is None:
            count = total = 0
            for n, w in message.values():
                count += n
                total += w
            count_factor *= count
            weight_factor *= total
        else:
            parent, col, _ = edges[i - 1]
            pending[parent].setdefault(col, []).append(message)

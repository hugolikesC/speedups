"""Exact counts and weighted sums for equality joins on a tree."""


def _plain(rows, out):
    result = {}
    lookup = result.get
    for row in rows:
        key = row[out]
        count, total = lookup(key, (0, 0))
        result[key] = count + 1, total + row[0]
    return result


def _one(rows, out, a, left):
    result = {}
    lookup = result.get
    probe = left.get
    for row in rows:
        match = probe(row[a])
        if match is not None:
            key = row[out]
            count, total = lookup(key, (0, 0))
            result[key] = count + match[0], total + row[0] * match[1]
    return result


def _two(rows, out, a, left, b, right):
    result = {}
    lookup = result.get
    first, second = left.get, right.get
    for row in rows:
        x = first(row[a])
        if x is None:
            continue
        y = second(row[b])
        if y is not None:
            key = row[out]
            count, total = lookup(key, (0, 0))
            result[key] = count + x[0] * y[0], total + row[0] * x[1] * y[1]
    return result


def _product(parts, rows=None, column=None, sample=()):
    """Intersect equal-key factors, multiplying each surviving pair once."""
    parts.sort(key=len)
    result = parts[0]
    if rows is not None:
        # A parent can use far fewer distinct keys than the smallest child.
        # Estimate whether a pass to collect those keys is worthwhile.
        estimate = len(rows)
        if sample:
            estimate = estimate * len({row[column] for row in sample}) // len(sample)
        if estimate < len(result):
            needed = {row[column] for row in rows}
            if len(needed) < len(result):
                probe = result.get
                result = {key: hit for key in needed if (hit := probe(key)) is not None}
    for other in parts[1:]:
        probe = other.get
        result = {
            key: (count * pair[0], total * pair[1])
            for key, (count, total) in result.items()
            if (pair := probe(key)) is not None
        }
        if not result:
            break
    return result


def _contract(rows, out, children):
    if not children:
        return _plain(rows, out)
    if len(children) == 1 and children[0][0] != out:
        return _one(rows, out, *children[0])

    # Estimate rejection rates only for larger inputs. A sample changes
    # probe order and optional filtering, never eligibility.
    sample = ()
    if len(rows) >= 128:
        sample = rows[::len(rows) // 16]
        order = sorted((sum(row[a] in table for row in sample), len(table), i)
                       for i, (a, table) in enumerate(children))
        children = [children[i] for _, _, i in order]
        if order[0][0] * 4 <= len(sample):
            a, anchor = children[0]
            rows = [row for row in rows if row[a] in anchor]
            if not rows:
                return {}
    elif len(children) > 1:
        children.sort(key=lambda item: len(item[1]))
    if len(children) == 1:
        return _product([_plain(rows, out), children[0][1]])

    # Preserve the first appearance of each column in probe order.
    columns = {}
    for a, table in children:
        columns.setdefault(a, []).append(table)
    common = columns.pop(out, None)
    sides = []
    for a, parts in columns.items():
        if len(parts) == 1:
            factor = parts[0]
        else:
            factor = _product(parts, rows, a, sample)
            if not factor:
                return {}
        sides.append((a, factor))

    # Only two columns can differ from the outgoing key.
    if not sides:
        result = _plain(rows, out)
    elif len(sides) == 1:
        result = _one(rows, out, *sides[0])
    else:
        result = _two(rows, out, *sides[0], *sides[1])

    # Every row with this output key shares the same remaining multipliers.
    if common and result:
        common.append(result)
        return _product(common)
    return result


def solve(tables, edges, group):
    if len(tables) == 1:
        result = _plain(tables[0], group)
    else:
        if not all(tables):
            return ()
        pending = [[] for _ in tables]
        for i in range(len(tables) - 1, 0, -1):
            parent, column, out = edges[i - 1]
            factor = _contract(tables[i], out, pending[i])
            if not factor:
                return ()
            pending[i] = None
            pending[parent].append((column, factor))
        result = _contract(tables[0], group, pending[0])
    return tuple((label, *result[label]) for label in sorted(result))

"""Projected key sets and exact count/weight summaries for a tree join."""


def _extend(tables, children, links, live, *, has_totals):
    """Intersect sibling supports, multiplying independent contributions."""
    for child, key_col in links:
        part = _subtree(tables, children, child, key_col, live)
        if not part:
            return part
        if has_totals:
            # The child only returned keys in live. Its pairs are private.
            for key, pair in part.items():
                count, weight = live[key]
                pair[0] *= count
                pair[1] *= weight
        live = part
        has_totals = True
    return live


def _subtree(tables, children, node, out, allowed):
    """Summarize matching choices by the key observed by the parent."""
    rows = tables[node]
    groups = children[node]
    other_columns = len(groups) - int(out in groups)
    sums = {}
    lookup = sums.get

    if not other_columns:
        # Leaves and chains of equal keys need no intermediate row list.
        for row in rows:
            key = row[out]
            if allowed is not None and key not in allowed:
                continue
            pair = lookup(key)
            if pair is None:
                sums[key] = [1, row[0]]
            else:
                pair[0] += 1
                pair[1] += row[0]
    else:
        if allowed is not None:
            rows = [row for row in rows if row[out] in allowed]
            if not rows:
                return {}

        # With three key columns, at most two other columns need lookups.
        factors = []
        for col, links in groups.items():
            if col == out:
                continue
            keys = {row[col] for row in rows}
            product = _extend(tables, children, links, keys, has_totals=False)
            if not product:
                return {}
            factors.append((col, product.get))
            if len(factors) < other_columns and len(product) < len(keys):
                rows = [row for row in rows if row[col] in product]

        a, first = factors[0]
        if other_columns == 2:
            b, second = factors[1]
        else:
            second = None
        for row in rows:
            left = first(row[a])
            if left is None:
                continue
            count, weight = left
            if second is not None:
                right = second(row[b])
                if right is None:
                    continue
                count *= right[0]
                weight *= right[1]
            key = row[out]
            weight *= row[0]
            pair = lookup(key)
            if pair is None:
                sums[key] = [count, weight]
            else:
                pair[0] += count
                pair[1] += weight

    # Children keyed by out act identically on every row in a group.
    if sums and out in groups:
        return _extend(tables, children, groups[out], sums, has_totals=True)
    return sums


def solve(tables, edges, group):
    """Return sorted (root label, count, sum of weight products) triples."""
    if not all(tables):
        return ()
    children = [{} for _ in tables]
    for child, (parent, a, b) in enumerate(edges, 1):
        children[parent].setdefault(a, []).append((child, b))
    for groups in children:
        for links in groups.values():
            if len(links) > 1:
                links.sort(key=lambda link: len(tables[link[0]]))

    result = _subtree(tables, children, 0, group, None)
    return tuple((key, *result[key]) for key in sorted(result))

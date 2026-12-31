"""Bottom-up tree join with implicit unit multiplicities."""


def _index(rows, key, children):
    # A distinct leaf key certifies exactly one choice for that key.
    if not children:
        direct = {row[key]: row[0] for row in rows}
        if len(direct) == len(rows):
            return direct, {}
        if len(direct) == 1:
            label = rows[0][key]
            return {label: sum(row[0] for row in rows)}, {label: len(rows)}
        del direct

    totals = {}
    counts = {}
    previous = totals.get
    if len(children) == 1 and not children[0][2]:
        # Each matching row extends in exactly one way, even for a zero weight.
        column, weights, _ = children[0]
        lookup = weights.get
        for row in rows:
            factor = lookup(row[column])
            if factor is None:
                continue
            label = row[key]
            weight = row[0] * factor
            old = previous(label)
            if old is None:
                totals[label] = weight
            else:
                totals[label] = old + weight
                counts[label] = counts.get(label, 1) + 1
        return totals, counts

    # Multiplicities greater than one may occur for only some child keys.
    lookups = tuple((col, sums.get, many.get if many else None)
                    for col, sums, many in children)
    for row in rows:
        ways = 1
        weight = row[0]
        for column, find, multiplicity in lookups:
            foreign = row[column]
            factor = find(foreign)
            if factor is None:
                break
            weight *= factor
            if multiplicity is not None:
                ways *= multiplicity(foreign, 1)
        else:
            label = row[key]
            old = previous(label)
            if old is not None:
                weight += old
                ways += counts.get(label, 1)
            totals[label] = weight
            if ways > 1:
                counts[label] = ways
    return totals, counts


def solve(tables, edges, group):
    if not all(tables):
        return ()
    pending = [[] for _ in tables]
    for child in range(len(tables) - 1, 0, -1):
        parent, a, b = edges[child - 1]
        totals, counts = _index(tables[child], b, pending.pop())
        if not totals:
            return ()
        pending[parent].append((a, totals, counts))

    totals, counts = _index(tables[0], group, pending.pop())
    return tuple((key, counts.get(key, 1), totals[key]) for key in sorted(totals))

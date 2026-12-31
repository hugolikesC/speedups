"""Count and sum weighted matches by root label in a tree of equijoins."""


def _summarize(rows, key, children):
    totals = {}
    previous = totals.get
    if not children:
        for row in rows:
            k = row[key]
            old = previous(k)
            if old is None:
                totals[k] = 1, row[0]
            else:
                totals[k] = old[0] + 1, old[1] + row[0]
    elif len(children) == 1:
        column, child = children[0]
        probe = child.get
        for row in rows:
            match = probe(row[column])
            if match is not None:
                k = row[key]
                count, weight = previous(k, (0, 0))
                totals[k] = count + match[0], weight + row[0] * match[1]
    else:
        # Probe smaller key sets first. A miss rules out the whole row.
        children.sort(key=lambda item: len(item[1]))
        probes = tuple((column, child.get) for column, child in children)
        for row in rows:
            ways, product = 1, row[0]
            for column, probe in probes:
                match = probe(row[column])
                if match is None:
                    break
                ways *= match[0]
                product *= match[1]
            else:
                k = row[key]
                count, weight = previous(k, (0, 0))
                totals[k] = count + ways, weight + product
    return totals


def solve(tables, edges, group):
    if not all(tables):
        return ()
    # A parent always precedes its children. Pop each inbox at its last use.
    pending = [[] for _ in tables]
    for i in range(len(tables) - 1, 0, -1):
        parent, a, b = edges[i - 1]
        message = _summarize(tables[i], b, pending.pop())
        if not message:
            return ()
        pending[parent].append((a, message))
    totals = _summarize(tables[0], group, pending.pop())
    return tuple((key,) + totals[key] for key in sorted(totals))

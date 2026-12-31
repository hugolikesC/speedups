"""Exact count and weight summaries on a tree of equijoins."""


def _group(rows, key, wanted):
    result = {}
    get = result.get
    for row in rows:
        k = row[key]
        if wanted is not None and k not in wanted:
            continue
        count, total = get(k, (0, 0))
        result[k] = count + 1, total + row[0]
    return result


def _multiply(subset, previous):
    # Every key in the subset passed a semijoin against the previous map.
    for k, (count, total) in subset.items():
        copies, weight = previous[k]
        subset[k] = count * copies, total * weight


def _hits(rows, column, index):
    # At most 16 probes. Only the plan depends on the sample.
    step = (len(rows) + 15) // 16
    sample = rows[::step]
    return sum(row[column] in index for row in sample), len(sample)


def _attach(rows, key, factors):
    # With the output column handled separately, at most two keys remain.
    if not factors:
        return _group(rows, key, None)
    result = {}
    get = result.get
    if len(factors) == 1:
        ((a, left),) = factors.items()
        find = left.get
        for row in rows:
            match = find(row[a])
            if match is None:
                continue
            k = row[key]
            count, total = get(k, (0, 0))
            result[k] = count + match[0], total + row[0] * match[1]
    else:
        (a, left), (b, right) = factors.items()
        if _hits(rows, b, right) < _hits(rows, a, left):
            a, left, b, right = b, right, a, left
        first, second = left.get, right.get
        for row in rows:
            x = first(row[a])
            if x is None:
                continue
            y = second(row[b])
            if y is None:
                continue
            k = row[key]
            count, total = get(k, (0, 0))
            result[k] = count + x[0] * y[0], total + row[0] * x[1] * y[1]
    return result


class _Node:
    def __init__(self, rows, key):
        self.rows = rows
        self.key = key
        self.work = len(rows)
        self.branches = []
        self.aligned = []

    def plan(self):
        # Smaller subtrees go first. Delay a trailing group-key join if
        # grouping local rows first is at least as cheap by row count.
        if len(self.branches) > 1:
            self.branches.sort(key=lambda link: (link[1].work, link[0] == self.key))
        while self.branches:
            column, child = self.branches[-1]
            if column != self.key or child.work < len(self.rows):
                break
            self.aligned.append(child)
            self.branches.pop()
        self.aligned.reverse()

    def _reduce_branches(self, rows):
        factors = {}
        for i, (column, child) in enumerate(self.branches):
            previous = factors.get(column)
            wanted = previous
            if previous is None and len(child.rows) > 4 * len(rows):
                wanted = {row[column] for row in rows}
            matches = child.reduce(wanted)
            if not matches:
                return {}
            if previous is not None:
                _multiply(matches, previous)
            factors[column] = matches

            # Shrinking the parent may also shrink demand on a different key.
            prune = column == self.key
            if not prune and i + 1 < len(self.branches):
                hits, probes = _hits(rows, column, matches)
                prune = 2 * hits <= probes
            if prune:
                rows = [row for row in rows if row[column] in matches]
                if not rows:
                    return {}
        scale = factors.pop(self.key, None)
        groups = _attach(rows, self.key, factors)
        if scale is not None:
            _multiply(groups, scale)
        return groups

    def reduce(self, wanted):
        rows = self.rows
        if self.branches:
            if wanted is not None:
                rows = [row for row in rows if row[self.key] in wanted]
                if not rows:
                    return {}
            groups = self._reduce_branches(rows)
        else:
            groups = _group(rows, self.key, wanted)

        # These factors depend only on the grouped key. Multiply once per key.
        for child in self.aligned:
            if not groups:
                break
            matches = child.reduce(groups)
            _multiply(matches, groups)
            groups = matches
        return groups


def solve(tables, edges, group):
    if not all(tables):
        return ()
    nodes = [_Node(tables[0], group)]
    for i, (_, _, b) in enumerate(edges, 1):
        nodes.append(_Node(tables[i], b))

    # Parent indices are smaller, so subtree row counts are ready bottom up.
    for i in range(len(nodes) - 1, 0, -1):
        p, a, _ = edges[i - 1]
        parent, child = nodes[p], nodes[i]
        parent.work += child.work
        parent.branches.append((a, child))
    for node in nodes:
        node.plan()

    groups = nodes[0].reduce(None)
    return tuple((label, *groups[label]) for label in sorted(groups))

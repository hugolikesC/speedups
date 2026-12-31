"""Demand-driven aggregation for equality joins on a rooted tree."""

from collections import defaultdict


class _Child:
    __slots__ = ("table", "column", "children", "index")

    def __init__(self, table, column, children):
        self.table = table
        self.column = column
        self.children = children
        self.index = None

    def build(self):
        buckets = defaultdict(list)
        column = self.column
        if self.children:
            for row in self.table:
                buckets[row[column]].append(row)
        else:
            # A leaf's remaining columns are irrelevant once the key is known.
            for row in self.table:
                buckets[row[column]].append(row[0])
        self.index = buckets
        return buckets


def _fold(rows, children, group=0):
    """Return a subtree pair, or the sorted groups when called at the root."""
    if group:
        groups = {}
    count = total = 0
    for row in rows:
        ways, weight = 1, row[0]
        for column, child in children:
            index = child.index
            if index is None:
                index = child.build()
            key = row[column]
            entry = index.get(key)
            if entry is None:
                break
            # Replace the raw bucket in place, including unsuccessful joins.
            if type(entry) is list:
                if child.children:
                    entry = _fold(entry, child.children)
                else:
                    entry = len(entry), sum(entry)
                index[key] = entry
            copies, subtotal = entry
            if not copies:
                break
            ways *= copies
            weight *= subtotal
        else:
            if group:
                label = row[group]
                prior, weighted = groups.get(label, (0, 0))
                groups[label] = prior + ways, weighted + weight
            else:
                count += ways
                total += weight
    if group:
        return tuple((label, *groups[label]) for label in sorted(groups))
    return count, total


def solve(tables, edges, group):
    if not all(tables):
        return ()
    children = [[] for _ in tables]
    for child, (parent, a, b) in enumerate(edges, 1):
        children[parent].append((a, _Child(tables[child], b, children[child])))
    # Give smaller tables a chance to reject a row before indexing siblings.
    for branches in children:
        if len(branches) > 1:
            branches.sort(key=lambda edge: len(edge[1].table))
    return _fold(tables[0], children[0], group)

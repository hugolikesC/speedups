"""Scalar contraction of integer products over a forest of row comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_FLIP = {"==": "==", "!=": "!=", ">": "<", ">=": "<=", "<": ">", "<=": ">="}
_TEST = {"==": eq, "!=": ne, ">": gt, ">=": ge, "<": lt, "<=": le}


def _collect(poly, key, weight):
    weight += poly.get(key, 0)
    if weight:
        poly[key] = weight
    else:
        poly.pop(key, None)


def _expand(expr, rows, aliases):
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, x, y = expr
    if op == "col":
        if len(rows[x]) == 1:
            value = rows[x][0][y]
            return {(): value} if value else {}
        return {(aliases[4 * x + y],): 1}
    left = _expand(x, rows, aliases)
    if op == "*" and not left:
        return left
    right = _expand(y, rows, aliases)
    if op == "*":
        result = {}
        for a, u in left.items():
            for b, v in right.items():
                _collect(result, tuple(sorted(a + b)), u * v)
        return result
    for key, c in right.items():
        _collect(left, key, c if op == "+" else -c)
    return left


def _peel(tables, edges):
    """A fixed endpoint turns a join into a filter on just one table."""
    rows = list(tables)
    links = list(edges)
    changed = True
    while changed:
        changed = False
        for i, (p, a, op, b) in enumerate(links, 1):
            if op == "*":
                continue
            if len(rows[p]) == 1:
                value = rows[p][0][a]
                j, k, test = i, b, _TEST[_FLIP[op]]
            elif len(rows[i]) == 1:
                value = rows[i][0][b]
                j, k, test = p, a, _TEST[op]
            else:
                continue
            kept = tuple(r for r in rows[j] if test(r[k], value))
            if not kept:
                return (), ()
            if len(kept) == 1 and len(rows[j]) > 1:
                changed = True
            rows[j] = kept
            links[i - 1] = (0, 0, "*", 0)
    return rows, links


def _order(tables, edges):
    """Place the largest table of each component at its ungrouped root."""
    graph = [[] for _ in tables]
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op != "*":
            graph[p].append((i, a, op, b))
            graph[i].append((p, b, _FLIP[op], a))

    free = [i for i, links in enumerate(graph) if not links and len(tables[i]) > 1]
    seen = set()
    forest = []
    for root in sorted(range(len(tables)), key=lambda i: -len(tables[i])):
        if not graph[root] or root in seen:
            continue
        tree = [(root, -1, 0, "*", 0)]
        for i, parent, _, _, _ in tree:
            seen.add(i)
            for j, a, op, b in graph[i]:
                if j != parent:
                    tree.append((j, i, a, op, b))
        forest.append(tree)
    # Fold independent small components before paying for large joins.
    forest.sort(key=lambda tree: (len(tree), len(tables[tree[0][0]])))
    return free, [step for tree in forest for step in reversed(tree)]


def _local(rows, fields):
    if not fields:
        return None
    if len(fields) == 1:
        return map(itemgetter(fields[0]), rows)
    if len(fields) == 2:
        a, b = fields
        return (r[a] * r[b] for r in rows)
    if len(fields) == 3:
        a, b, c = fields
        return (r[a] * r[b] * r[c] for r in rows)
    if fields[0] == fields[-1]:
        a, n = fields[0], len(fields)
        return (r[a] ** n for r in rows)
    if len(fields) == 4:
        a, b, c, d = fields
        return (r[a] * r[b] * r[c] * r[d] for r in rows)
    i, j, k, l = (fields.count(s) for s in range(4))
    return (a**i * b**j * c**k * d**l for a, b, c, d in rows)


def _scan(totals, op):
    if op == "==":
        totals.append(0)
    elif op == "!=":
        whole = sum(totals)
        totals = [whole - t for t in totals]
        totals.append(whole)
    elif op in (">", ">="):
        totals = list(accumulate(totals, initial=0))
    else:
        totals = list(accumulate(reversed(totals), initial=0))
        totals.reverse()
    return totals


def _once(rows, key, op, parent, field, values):
    """Stream one projection directly, without constructing row-to-slot arrays."""
    if values is None:
        by_key = Counter(map(itemgetter(key), rows))
    else:
        by_key = {}
        get = by_key.get
        for row, v in zip(rows, values):
            k = row[key]
            by_key[k] = get(k, 0) + v
        if not any(by_key.values()):
            return 0
    queries = map(itemgetter(field), parent)
    if op in ("==", "!="):
        hits = map(by_key.get, queries, repeat(0))
        if op == "==":
            return hits
        return map(sub, repeat(sum(by_key.values())), hits)
    keys = sorted(by_key)
    values = _scan(list(map(by_key.__getitem__, keys)), op)
    cut = bisect_left if op in (">", "<=") else bisect_right
    return map(values.__getitem__, map(cut, repeat(keys), queries))


def _single(tables, order, term, weight):
    """One surviving product needs neither slot assignments nor route arrays."""
    inputs = [None] * len(tables)
    for i, p, a, op, b in order:
        rows = tables[i]
        values = _local(rows, term[i][0])
        other = inputs[i]
        inputs[i] = None
        if other is not None:
            values = other if values is None else map(mul, values, other)
        if p < 0:
            weight *= len(rows) if values is None else sum(values)
            if not weight:
                return 0
        else:
            stream = _once(rows, b, op, tables[p], a, values)
            if type(stream) is int:
                return 0
            sibling = inputs[p]
            inputs[p] = stream if sibling is None else map(mul, sibling, stream)
    return weight


class _Index:
    """Share row positions and cuts across several projections of the same edge."""

    def __init__(self, rows, key, op, parent, field):
        self.op = op
        queries = map(itemgetter(field), parent)
        if op in ("==", "!="):
            ids = {}
            buckets = [ids.setdefault(r[key], len(ids)) for r in rows]
            self.buckets = None if len(ids) == len(rows) else buckets
            self.route = list(map(ids.get, queries, repeat(-1)))
        else:
            keys = list(map(itemgetter(key), rows))
            ordered = sorted(set(keys))
            ids = {k: i for i, k in enumerate(ordered)}
            self.buckets = list(map(ids.__getitem__, keys))
            cut = bisect_left if op in (">", "<=") else bisect_right
            self.route = list(map(cut, repeat(ordered), queries))
        self.size = len(ids)
        route = self.route
        if route[0] == route[-1] and route.count(route[0]) == len(route):
            self.route = route[0]

    def coverage(self):
        """Count qualifying key buckets when all parent cuts coincide."""
        if self.op == "==":
            return int(self.route >= 0)
        if self.op == "!=":
            return self.size - (self.route >= 0)
        if self.op in (">", ">="):
            return self.route
        return self.size - self.route

    def fold(self, values):
        if self.buckets is None:
            totals = [1] * self.size if values is None else list(values)
        else:
            totals = [0] * self.size
            if values is None:
                for j in self.buckets:
                    totals[j] += 1
            else:
                for j, v in zip(self.buckets, values):
                    totals[j] += v
        return totals

    def project(self, totals):
        if not any(totals):
            return 0
        totals = _scan(totals, self.op)
        if type(self.route) is int:
            return totals[self.route]
        return map(totals.__getitem__, self.route)


def _stream(rows, pattern, incoming, products):
    values = products.get(pattern[0])
    if values is None:
        values = _local(rows, pattern[0])
    for slot in pattern[1:]:
        other = incoming[slot]
        values = other if values is None else map(mul, values, other)
    return values


def _combine(poly, i, needed):
    """Combine terms that differ only on this subtree and have no other users."""
    groups = {}
    for term, weight in poly.items():
        if needed[term[i]] == 1:
            outside = term[:i] + term[i + 1:]
            groups.setdefault(outside, []).append((term, weight))
    merged = {}
    for group in groups.values():
        if len(group) > 1:
            first = group[0][0]
            merged[first[i]] = [(t[i], w) for t, w in group]
            poly[first] = 1
            for t, _ in group[1:]:
                del needed[t[i]]
                del poly[t]
    return merged


def _contract(tables, order, poly, indexes):
    # A local pattern contains the raw field tuple followed by child slots.
    inputs = [[] for _ in tables]
    for i, p, a, op, b in order:
        rows = tables[i]
        needed = Counter(key[i] for key in poly)
        incoming = inputs[i]
        index = indexes[i]
        if p >= 0 and index is None and len(needed) > 1:
            index = indexes[i] = _Index(rows, b, op, tables[p], a)
        independent = p < 0
        if index is not None and type(index.route) is int:
            count = index.coverage()
            if count == 0:
                return 0
            # If every pair qualifies, sum the child as a separate root.
            independent = count == index.size

        products = {}
        if incoming and len(needed) > 1:
            used = Counter(pattern[0] for pattern in needed)
            for raw, uses in used.items():
                if raw and uses > 1:
                    products[raw] = list(_local(rows, raw))

        merged = {}
        if (index is not None and type(index.route) is list
                and len(needed) > 1 and 2 * index.size < len(tables[p])):
            merged = _combine(poly, i, needed)
        replacements = {}
        for pattern, demand in needed.items():
            if pattern in merged:
                totals = [0] * index.size
                for part, weight in merged[pattern]:
                    column = index.fold(_stream(rows, part, incoming, products))
                    for j, v in enumerate(column):
                        totals[j] += v * weight
                result = index.project(totals)
            else:
                values = _stream(rows, pattern, incoming, products)
                if independent:
                    result = len(rows) if values is None else sum(values)
                elif index is not None:
                    result = index.project(index.fold(values))
                else:
                    result = _once(rows, b, op, tables[p], a, values)

            if type(result) is not int and demand > 1:
                # Only streams referenced more than once require storage.
                result = list(result)
                if result[0] == result[-1] and result.count(result[0]) == len(result):
                    result = result[0]
            if type(result) is int:
                replacements[pattern] = result
            else:
                replacements[pattern] = (len(inputs[p]),)
                inputs[p].append(result)

        inputs[i] = None
        if p < 0 and i == order[-1][0]:
            return sum(weight * replacements[t[i]] for t, weight in poly.items())
        reduced = {}
        for t, weight in poly.items():
            factor = replacements[t[i]]
            if not factor:
                continue
            key = list(t)
            key[i] = ()
            if type(factor) is int:
                weight *= factor
            else:
                key[p] += factor
            _collect(reduced, tuple(key), weight)
        if not reduced:
            return 0
        poly = reduced


def solve(tables, edges, expr):
    """Return the exact scalar sum over physical matching rows."""
    if not all(tables) or expr == 0:
        return 0
    if any(len(t) == 1 for t in tables):
        tables, edges = _peel(tables, edges)
        if not tables:
            return 0

    aliases = list(range(4 * len(tables)))
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "==":
            aliases[4 * i + b] = aliases[4 * p + a]
    poly = _expand(expr, tables, aliases)
    if not poly:
        return 0
    free, order = _order(tables, edges)
    moments = {i: {(): len(tables[i])} for i in free}
    terms = {}
    for monomial, coefficient in poly.items():
        fields = [[] for _ in tables]
        for col in monomial:
            fields[col // 4].append(col % 4)
        for i, cache in moments.items():
            local = tuple(fields[i])
            if local not in cache:
                cache[local] = sum(_local(tables[i], local))
            coefficient *= cache[local]
            if not coefficient:
                break
            fields[i] = ()
        if coefficient:
            key = tuple((tuple(cols),) for cols in fields)
            _collect(terms, key, coefficient)
    if not terms:
        return 0
    if not order:
        return sum(terms.values())
    if len(terms) == 1:
        term, weight = next(iter(terms.items()))
        return _single(tables, order, term, weight)
    indexes = [None] * len(tables)
    width = max(1, 524288 // sum(len(tables[i]) for i, *_ in order))
    if len(terms) <= width:
        return _contract(tables, order, terms, indexes)
    pairs = list(terms.items())
    return sum(_contract(tables, order, dict(pairs[k:k + width]), indexes)
               for k in range(0, len(pairs), width))

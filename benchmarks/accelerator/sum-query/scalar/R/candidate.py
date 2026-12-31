"""Exact scalar sums over a tree of integer tables. Adapted from BO."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import repeat
from math import gcd, prod
from operator import add, itemgetter, mul, sub


# Column symbols run from 0 to 31. Local child summaries start above them.
_CHILD = 32


def _expand(expr, aliases):
    """Collect signed coefficients, using one symbol for equal join fields."""
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {(aliases[4 * x + y],): 1}
    left = _expand(x, aliases)
    if op == "*" and not left:
        return {}
    right = _expand(y, aliases)
    if op == "*":
        out = {}
        for a, u in left.items():
            for b, v in right.items():
                term = tuple(sorted(a + b)) if a and b else a or b
                out[term] = out.get(term, 0) + u * v
    else:
        out = left
        for term, value in right.items():
            out[term] = out.get(term, 0) + (value if op == "+" else -value)
    return {term: c for term, c in out.items() if c}


def _project(polys, inside):
    """Request only the child polynomials used by surviving outer terms."""
    if not inside:
        # An unused subtree still multiplies every term by its matching count.
        return [{(): 1}], [[(m, c, 0) for m, c in poly.items()] for poly in polys]
    if len(polys) == 1 and len(polys[0]) == 1:
        term, c = next(iter(polys[0].items()))
        inner = tuple(x for x in term if x in inside)
        outer = tuple(x for x in term if x not in inside)
        return [{inner: 1}], [[(outer, c, 0)]]

    requests, rewrites, slots = [], [], {}
    for poly in polys:
        grouped = {}
        for term, c in poly.items():
            outer, inner = [], []
            for x in term:
                (inner if x in inside else outer).append(x)
            grouped.setdefault(tuple(outer), []).append((tuple(inner), c))

        terms = []
        for outer, parts in grouped.items():
            if len(parts) == 1:
                inner, scale = parts[0]
                signature = ((inner, 1),)
            else:
                parts.sort()
                scale = gcd(*(c for _, c in parts))
                if parts[0][1] < 0:
                    scale = -scale
                signature = tuple((m, c // scale) for m, c in parts)
            pos = slots.get(signature)
            if pos is None:
                pos = slots[signature] = len(requests)
                requests.append(dict(signature))
            terms.append((outer, scale, pos))
        rewrites.append(terms)
    return requests, rewrites


def _ordered(bins, op, domain, single):
    """Map distinct parent thresholds to strict or inclusive weighted sums."""
    forward = op[0] == ">"
    before = op == ">" or op == "<="
    answer = {}
    running = None
    if len(domain) < len(bins):
        # Each child lands at the boundary between eligible and ineligible parents.
        keys = sorted(domain)
        locate = bisect_right if before else bisect_left
        buckets = [None] * (len(keys) + 1)
        for key, value in bins.items():
            j = locate(keys, key)
            old = buckets[j]
            if old is None:
                buckets[j] = value
            elif single:
                buckets[j] = old + value
            else:
                buckets[j] = tuple(map(add, old, value))
        order = range(len(keys)) if forward else range(len(keys) - 1, -1, -1)
        for j in order:
            value = buckets[j if forward else j + 1]
            if value is not None:
                if running is None:
                    running = value
                elif single:
                    running += value
                else:
                    running = tuple(map(add, running, value))
            if running is not None:
                answer[keys[j]] = running
    else:
        keys = sorted(bins)
        cut = bisect_left if before else bisect_right
        sums = [None] * (len(keys) + 1)
        if forward:
            order = range(cut(keys, max(domain)))
        else:
            order = range(len(keys) - 1, cut(keys, min(domain)) - 1, -1)
        for j in order:
            value = bins.pop(keys[j])
            if running is None:
                running = value
            elif single:
                running += value
            else:
                running = tuple(map(add, running, value))
            sums[j + 1 if forward else j] = running
        for k in domain:
            value = sums[cut(keys, k)]
            if value is not None:
                answer[k] = value
    return answer


def _compress(rows, key, base, uses, links):
    """Count duplicates on all fields observable at this node."""
    fields = {s - base for s in uses if s < _CHILD}
    fields.update(a for a, _, _, _ in links)
    if key is not None:
        fields.add(key)
    if not fields:
        return None
    fields = tuple(sorted(fields))
    if len(fields) == 4:
        if len(set(rows[:64])) > 32:
            return None
        counts = Counter(rows)
    else:
        read = itemgetter(*fields)
        if len(set(map(read, rows[:64]))) > 32:
            return None
        counts = Counter(map(read, rows))
    if 3 * len(counts) > len(rows):
        return None
    if len(fields) == 1:
        columns = {fields[0]: counts.keys()}
    else:
        columns = dict(zip(fields, zip(*counts)))
    return columns, counts.values()


def _product(term, columns, size):
    if not term:
        return repeat(1, size)
    values = columns[term[0]]
    for symbol in term[1:]:
        values = map(mul, values, columns[symbol])
    return values


def _values(poly, columns, size, weights):
    """Evaluate a polynomial along rows, without distributing field values."""
    result = None
    for term, c in poly.items():
        if not term:
            part = repeat(c, size)
        else:
            part = _product(term, columns, size)
            if c != 1:
                part = map(mul, repeat(c), part)
        result = part if result is None else map(add, result, part)
    if result is None:
        return repeat(0, size)
    return result if weights is None else map(mul, weights, result)


def _reduce(rows, key, base, polys, links):
    """Return totals for an independent node, or a map keyed by its parent edge."""
    single = len(polys) == 1
    if single and not links and len(polys[0]) == 1:
        term, c = next(iter(polys[0].items()))
        if not term:
            if key is None:
                return (len(rows) * c,)
            counts = Counter(map(itemgetter(key), rows))
            return counts if c == 1 else {k: n * c for k, n in counts.items()}
        if len(term) == 1:
            col = term[0] - base
            if key is None:
                return (c * sum(map(itemgetter(col), rows)),)
            sums = {}
            get = sums.get
            for row in rows:
                k = row[key]
                sums[k] = get(k, 0) + row[col]
            return sums if c == 1 else {k: v * c for k, v in sums.items()}

    # The common one-term scalar sink has no need for a column plan.
    if key is None and single and len(polys[0]) == 1:
        term, c = next(iter(polys[0].items()))
        if 0 < len(term) <= 3 and all(link[3] == 1 for link in links):
            result = None
            for symbol in term:
                if symbol < _CHILD:
                    part = map(itemgetter(symbol - base), rows)
                else:
                    a, get, default, _ = links[symbol - _CHILD]
                    part = map(get, map(itemgetter(a), rows), repeat(default))
                result = part if result is None else map(mul, result, part)
            return (c * sum(result),)

    uses = Counter(s for poly in polys for term in poly for s in term)
    compressed = None
    if len(rows) >= 256 and (links or sum(uses.values()) >= 3):
        compressed = _compress(rows, key, base, uses, links)
    if compressed is None:
        weights = None
        size = len(rows)
        def read(j):
            return map(itemgetter(j), rows)
    else:
        fields, weights = compressed
        size = len(weights)
        read = fields.__getitem__

    # A symbol used only once can pass a lazy stream directly to its consumer.
    columns = {}
    for s, n in uses.items():
        if s < _CHILD:
            vals = read(s - base)
            columns[s] = list(vals) if n > 1 and weights is None else vals
    offset = _CHILD
    for a, lookup, default, width in links:
        matched = map(lookup, read(a), repeat(default))
        if width == 1:
            if uses[offset] > 1:
                matched = list(matched)
                if not any(matched):
                    return None
            columns[offset] = matched
        else:
            attached = list(matched)
            if not any(map(any, attached)):
                return None
            for j in range(width):
                n = uses[offset + j]
                if n:
                    values = map(itemgetter(j), attached)
                    columns[offset + j] = list(values) if n > 1 else values
        offset += width

    if key is None:
        # At the root, sum each monomial once and apply coefficients afterward.
        moments = {(): len(rows)}
        totals = []
        for poly in polys:
            value = 0
            for term, c in poly.items():
                if term not in moments:
                    part = _product(term, columns, size)
                    moments[term] = sum(part if weights is None else map(mul, part, weights))
                value += c * moments[term]
            totals.append(value)
        return tuple(totals)

    bins = {}
    get = bins.get
    if single:
        for k, value in zip(read(key), _values(polys[0], columns, size, weights)):
            bins[k] = get(k, 0) + value
    else:
        streams = [_values(poly, columns, size, weights) for poly in polys]
        if len(streams) == 2:
            for k, x, y in zip(read(key), *streams):
                old = get(k)
                bins[k] = (x, y) if old is None else (old[0] + x, old[1] + y)
        else:
            for k, vector in zip(read(key), zip(*streams)):
                prev = get(k)
                bins[k] = vector if prev is None else tuple(map(add, prev, vector))
    return bins


def _visit(tables, children, columns, i, key, polys):
    rows = tables[i]
    links = []
    domains = {}
    offset = _CHILD
    for child, a, op, b in children[i]:
        needed, rewrites = _project(polys, columns[child])
        bins = _visit(tables, children, columns, child, None if op == "*" else b, needed)
        if not bins:
            return None
        width = len(needed)
        single = width == 1
        fixed = None
        if op == "*":
            fixed = bins
        else:
            default = 0 if single else (0,) * width
            if not (any(bins.values()) if single else any(map(any, bins.values()))):
                return None
            if op == "!=":
                # A zero total can hide nonzero complements at individual keys.
                if single:
                    default = sum(bins.values())
                else:
                    default = tuple(map(sum, zip(*bins.values())))
                if len(rows) * 2 < len(bins):
                    if a not in domains:
                        domains[a] = set(map(itemgetter(a), rows))
                    keys = domains[a] & bins.keys()
                    if not keys:
                        fixed = (default,) if single else default
                else:
                    keys = bins
                if single:
                    bins = {k: default - bins[k] for k in keys}
                else:
                    bins = {k: tuple(map(sub, default, bins[k])) for k in keys}
                del keys
            elif op != "==":
                if a not in domains:
                    domains[a] = set(map(itemgetter(a), rows))
                domain = domains[a]
                bins = _ordered(bins, op, domain, single)
                if not bins:
                    return None
                if len(bins) == len(domain):
                    first = next(iter(bins.values()))
                    if all(v is first for v in bins.values()):
                        fixed = (first,) if single else first

        if fixed is not None:
            polys = [{outer: c * fixed[pos] for outer, c, pos in terms if fixed[pos]}
                     for terms in rewrites]
            if not any(polys):
                return None
        else:
            links.append((a, bins.get, default, width))
            polys = [{outer + (offset + pos,): c for outer, c, pos in terms}
                     for terms in rewrites]
            offset += width
    return _reduce(rows, key, 4 * i, polys, links)


def solve(tables, edges, expr):
    """Return the exact integer sum over matching physical row selections."""
    if not expr or not all(tables):
        return 0
    if type(expr) is int and all(link[2] == "*" for link in edges):
        return expr * prod(map(len, tables))
    if not edges and expr[0] == "col":
        return sum(map(itemgetter(expr[2]), tables[0]))
    aliases = list(range(4 * len(tables)))
    children = [[] for _ in tables]
    for i, (p, a, op, b) in enumerate(edges, 1):
        link = (i, a, op, b)
        if op == "*":
            children[p].insert(0, link)
        else:
            children[p].append(link)
        if op == "==":
            aliases[4 * i + b] = aliases[4 * p + a]
    terms = _expand(expr, aliases)
    if not terms:
        return 0
    # Only raw columns that survive expansion can require subtree projections.
    columns = [set() for _ in tables]
    for symbol in set().union(*terms):
        columns[symbol // 4].add(symbol)
    for i in range(len(edges), 0, -1):
        columns[edges[i - 1][0]].update(columns[i])
    result = _visit(tables, children, columns, 0, None, [terms])
    return result[0] if result else 0

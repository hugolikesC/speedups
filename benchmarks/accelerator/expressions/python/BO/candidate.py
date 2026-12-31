"""Exact grouped sums on a tree of joined tables."""

from bisect import bisect_left, bisect_right
from collections import Counter
from math import gcd
from operator import add, itemgetter, sub


# Symbols 0..31 name columns. Larger symbols identify child summary entries.
_CHILD = 32


def _expand(expr, aliases):
    """Map sorted tuples of column symbols to nonzero signed coefficients."""
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {(aliases[4 * x + y],): 1}
    a, b = _expand(x, aliases), _expand(y, aliases)
    if op == "*":
        out = {}
        for m, u in a.items():
            for n, v in b.items():
                key = tuple(sorted(m + n))
                out[key] = out.get(key, 0) + u * v
    else:
        sign = 1 if op == "+" else -1
        out = a
        for key, c in b.items():
            out[key] = out.get(key, 0) + sign * c
    return {m: c for m, c in out.items() if c}


def _split(polys, inside):
    """Collect terms with identical factors outside this child's subtree."""
    needed = [{(): 1}]
    index = {(((), 1),): 0}
    projections = []
    for poly in polys:
        groups = {}
        for term, coef in poly.items():
            local, remote = [], []
            for symbol in term:
                (remote if symbol in inside else local).append(symbol)
            groups.setdefault(tuple(local), []).append((tuple(remote), coef))

        slots = []
        for local, parts in groups.items():
            # Proportional polynomials use the same slot, even with opposite signs.
            if len(parts) == 1:
                monomial, factor = parts[0]
                signature = ((monomial, 1),)
            else:
                parts.sort()
                factor = gcd(*(c for _, c in parts))
                if parts[0][1] < 0:
                    factor = -factor
                signature = tuple((m, c // factor) for m, c in parts)
            slot = index.get(signature)
            if slot is None:
                slot = len(needed)
                index[signature] = slot
                needed.append(dict(signature))
            slots.append((local, factor, slot))
        projections.append(slots)
    return needed, projections


def _answers(bins, op, domain):
    """Give each distinct parent value its matching child vector."""
    if op == "!=":
        total = tuple(map(sum, zip(*bins.values())))
        out = dict.fromkeys(domain, total)
        for key in domain.intersection(bins):
            same = bins[key]
            if same[0] == total[0]:
                del out[key]
            else:
                out[key] = tuple(map(sub, total, same))
        return out

    # A larger parent needs a prefix of the children. When parents have
    # fewer distinct values, bucket child vectors at their first eligible
    # parent instead. Each intervening interval can be added in one step.
    forward = op[0] == ">"
    if len(domain) < len(bins):
        keys = sorted(domain)
        locate = bisect_right if op in (">", "<=") else bisect_left
        blocks = [[] for _ in range(len(keys) + 1)]
        for k, v in bins.items():
            blocks[locate(keys, k)].append(v)
        out = {}
        running = None
        order = range(len(keys)) if forward else range(len(keys) - 1, -1, -1)
        for j in order:
            block = blocks[j if forward else j + 1]
            if block:
                if running is not None:
                    block.append(running)
                running = block[0] if len(block) == 1 else tuple(map(sum, zip(*block)))
            if running is not None:
                out[keys[j]] = running
        return out

    # Otherwise sort child keys and stop at the last requested threshold.
    keys = sorted(bins)
    cut = bisect_left if op in (">", "<=") else bisect_right
    sums = [None] * (len(keys) + 1)
    if forward:
        order = range(cut(keys, max(domain)))
    else:
        order = range(len(keys) - 1, cut(keys, min(domain)) - 1, -1)
    running = None
    for j in order:
        v = bins.pop(keys[j])
        running = v if running is None else tuple(map(add, running, v))
        sums[j + 1 if forward else j] = running
    return {p: v for p in domain if (v := sums[cut(keys, p)]) is not None}


def _attach(rows, links):
    """Attach one immutable vector per live child, dropping failed joins."""
    if len(links) == 1:
        a, get = links[0]
        for row in rows:
            x = get(row[a])
            if x is not None:
                yield row + x
    elif len(links) == 2:
        (a, first), (b, second) = links
        for row in rows:
            x = first(row[a])
            if x is not None:
                y = second(row[b])
                if y is not None:
                    yield row + x + y
    else:
        for row in rows:
            values = row
            for field, get in links:
                child = get(row[field])
                if child is None:
                    break
                values += child
            else:
                yield values


def _weighted(counts, fields):
    """Restore the observed fields and append the physical row multiplicity."""
    row = [0] * 5
    for signature, count in counts.items():
        if len(fields) == 1:
            row[fields[0]] = signature
        else:
            for k, value in zip(fields, signature):
                row[k] = value
        row[4] = count
        yield tuple(row)


def _compress(rows, key, base, polys, links):
    # Include everything the row scan can observe, even a lookup used only
    # for a count. The sample decides whether to try grouping, never equality.
    fields = {s - base for poly in polys for m in poly for s in m if s < _CHILD}
    fields.update(a for a, _ in links)
    if key is not None:
        fields.add(key)
    if len(fields) == 4:
        if len(set(rows[:64])) > 32:
            return None
        counts = Counter(rows)
        if 3 * len(counts) <= len(rows):
            return (r + (n,) for r, n in counts.items())
    else:
        fields = tuple(sorted(fields))
        read = itemgetter(*fields)
        if len(set(map(read, rows[:64]))) > 32:
            return None
        counts = Counter(map(read, rows))
        if 3 * len(counts) <= len(rows):
            return _weighted(counts, fields)
    return None


def _reduce(rows, key, table, polys, links):
    """Accumulate the requested coordinates together for each surviving key."""
    width = len(polys)
    if not links and width == 1:
        scale = polys[0][()]
        if key is None:
            return {None: (len(rows) * scale,)}
        counts = Counter(map(itemgetter(key), rows))
        return {k: (scale * n,) for k, n in counts.items()}

    base = 4 * table
    if key is None and not links and all(len(m) <= 1 for p in polys for m in p):
        # Unconditional affine totals need at most four built-in column sums.
        moments = {(): len(rows)}
        vector = []
        for poly in polys:
            value = 0
            for monomial, c in poly.items():
                if monomial not in moments:
                    read = itemgetter(monomial[0] - base)
                    moments[monomial] = sum(map(read, rows))
                value += c * moments[monomial]
            vector.append(value)
        return {None: tuple(vector)}

    # A fifth field, when present, scales every term including the count.
    start = 4
    if len(rows) >= 256:
        weighted = _compress(rows, key, base, polys, links)
        if weighted is not None:
            start = 5
            rows = weighted
    constants, linear, pairs, triples, longer = [], [], [], [], []
    by_arity = (constants, linear, pairs, triples)
    for slot, poly in enumerate(polys):
        for monomial, c in poly.items():
            pos = tuple(x - base if x < _CHILD else x - _CHILD + start for x in monomial)
            if start == 5:
                pos += (4,)
            if len(pos) <= 3:
                by_arity[len(pos)].append((slot, c, *pos))
            else:
                longer.append((slot, c, pos))

    bins = {}
    get = bins.get
    if start == 4 and not links and width == 2 and len(polys[1]) == 1 and linear:
        # The frequent leaf summary consisting of a count and one column sum.
        _, c, a = linear[0]
        for row in rows:
            k = row[key]
            dst = get(k)
            if dst is None:
                bins[k] = [1, row[a]]
            else:
                dst[0] += 1
                dst[1] += row[a]
        scale = constants[0][1]
        return {k: (scale * n, c * s) for k, (n, s) in bins.items()}

    blank = [0] * width
    if links:
        rows = _attach(rows, links)
    for row in rows:
        k = row[key] if key is not None else None
        dst = get(k)
        if dst is None:
            bins[k] = dst = blank.copy()
        for slot, c in constants:
            dst[slot] += c
        for slot, c, a in linear:
            dst[slot] += c * row[a]
        for slot, c, a, b in pairs:
            dst[slot] += c * row[a] * row[b]
        for slot, c, a, b, d in triples:
            dst[slot] += c * row[a] * row[b] * row[d]
        for slot, c, indices in longer:
            for a in indices:
                c *= row[a]
            dst[slot] += c
    return {k: tuple(v) for k, v in bins.items()}


def _visit(plan, i, key, polys):
    tables, children, columns = plan
    links = []
    domains = {}
    offset = _CHILD
    rows = tables[i]
    # Resolve unconditional choices before building the other messages.
    for child, a, op, b in children[i]:
        needed, projections = _split(polys, columns[child])
        bins = _visit(plan, child, None if op == "*" else b, needed)
        if not bins:
            return {}

        fixed = None
        if op == "*":
            fixed = bins[None]
        elif op != "==":
            if a not in domains:
                domains[a] = set(map(itemgetter(a), rows))
            domain = domains[a]
            bins = _answers(bins, op, domain)
            if not bins:
                return {}
            if len(bins) == len(domain):
                first = next(iter(bins.values()))
                if all(v is first for v in bins.values()):
                    fixed = first

        if fixed is not None:
            polys = [{m: c * fixed[s] for m, c, s in terms if fixed[s]}
                     for terms in projections]
        else:
            links.append((a, bins.get))
            polys = [{m + (offset + s,): c for m, c, s in terms}
                     for terms in projections]
            offset += len(needed)
    return _reduce(rows, key, i, polys, links)


def solve(tables, edges, group, expr):
    """Return exact (label, count, sum) triples for nonempty groups."""
    if not all(tables):
        return ()
    children = [[] for _ in tables]
    columns = [set(range(4 * i, 4 * i + 4)) for i in range(len(tables))]
    aliases = list(range(4 * len(tables)))
    for child, (parent, a, op, b) in enumerate(edges, 1):
        link = (child, a, op, b)
        if op == "*":
            children[parent].insert(0, link)
        else:
            children[parent].append(link)
        if op == "==":
            # Every surviving selection equates these fields, transitively.
            aliases[4 * child + b] = aliases[4 * parent + a]
    for child in range(len(edges), 0, -1):
        columns[edges[child - 1][0]].update(columns[child])

    terms = _expand(expr, aliases)
    constant = terms.pop((), 0)
    requests = [{(): 1}]
    if terms:
        requests.append(terms)
    totals = _visit((tables, children, columns), 0, group, requests)
    if not terms:
        return tuple((k, n, constant * n) for k, (n,) in sorted(totals.items()))
    return tuple((k, n, value + constant * n)
                 for k, (n, value) in sorted(totals.items()))

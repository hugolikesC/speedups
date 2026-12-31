"""Scalar sums over a tree of integer tables, adapted from grouped method BD."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne


_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
# At most 48 leaves can contribute to a power. Six bits per field suffice.
_MASK = (1 << 24) - 1


def _single(rows, expr):
    """One physical selection needs no polynomial or lookup plan."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][0][y]
    a = _single(rows, x)
    b = _single(rows, y)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def _fixed(tables, edges):
    """Pull out identical copies. A fixed endpoint leaves a unary filter."""
    rows = list(tables)
    links = list(edges)
    copies = 1
    fixed = False
    for i, table in enumerate(rows):
        n = len(table)
        if n == 1:
            fixed = True
        elif table[0] == table[-1] == table[n // 2] and table.count(table[0]) == n:
            rows[i] = table[:1]
            copies *= n
            fixed = True
    while fixed:
        fixed = False
        for i, (p, a, op, b) in enumerate(links, 1):
            if op == "*":
                continue
            if len(rows[p]) == 1:
                test = _TEST[op]
                key = rows[p][0][a]
                target = i
                keep = tuple(r for r in rows[i] if test(key, r[b]))
            elif len(rows[i]) == 1:
                test = _TEST[op]
                key = rows[i][0][b]
                target = p
                keep = tuple(r for r in rows[p] if test(r[a], key))
            else:
                continue
            if not keep:
                return rows, links, 0
            if len(keep) == 1 and len(rows[target]) > 1:
                fixed = True
            rows[target] = keep
            links[i - 1] = (p, a, "*", b)
    return rows, links, copies


def _expand(expr, rows, aliases):
    """Collect signed coefficients. Adding packed exponents multiplies terms."""
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        if len(rows[x]) == 1:
            value = rows[x][0][y]
            return {0: value} if value else {}
        field = 4 * x + y
        return {1 << (6 * aliases.get(field, field)): 1}
    if op == "-" and x == y:
        return {}
    left = _expand(x, rows, aliases)
    if op == "*" and not left:
        return {}
    right = _expand(y, rows, aliases)
    if op == "*":
        result = {}
        for a, u in left.items():
            for b, v in right.items():
                key = a + b
                result[key] = result.get(key, 0) + u * v
        return {key: value for key, value in result.items() if value}
    sign = 1 if op == "+" else -1
    for code, value in right.items():
        total = left.get(code, 0) + sign * value
        if total:
            left[code] = total
        else:
            left.pop(code, None)
    return left


def _scatter(slots, size, weights):
    # The extra slot is a missing key or a child accepted by no parent.
    sums = [0] * (size + 1)
    if weights is None:
        for slot in slots:
            sums[slot] += 1
    else:
        for slot, value in zip(slots, weights):
            sums[slot] += value
    return sums


def _equality(keys, parents, exclude, width):
    """A single sum uses a dictionary directly. Multiple sums share row slots."""
    if width == 1:
        def simple(weights):
            sums = {}
            get = sums.get
            if weights is None:
                for key in keys:
                    sums[key] = get(key, 0) + 1
            else:
                for key, value in zip(keys, weights):
                    sums[key] = get(key, 0) + value
            if exclude:
                total = sum(sums.values())
                return [total - get(key, 0) for key in parents]
            return [get(key, 0) for key in parents]
        return simple

    groups = {}
    slots = [groups.setdefault(key, len(groups)) for key in keys]
    size = len(groups)
    targets = [groups.get(key, size) for key in parents]
    unique = size == len(keys)

    def send(weights):
        # One extra zero slot also handles absent parent keys in a complement.
        if unique:
            sums = [1] * size if weights is None else list(weights)
            sums.append(0)
        else:
            sums = _scatter(slots, size, weights)
        if exclude:
            total = sum(sums)
            sums = [total - value for value in sums]
        return list(map(sums.__getitem__, targets))
    return send


def _parent_ranks(keys, parents, op):
    """Put each child into the first parent bucket that accepts it."""
    levels = sorted(set(parents))
    size = len(levels)
    cut = bisect_left if op in ("<", ">=") else bisect_right
    first = map(cut, repeat(levels), keys)
    if op[0] == "<":
        slots = [size - i for i in first]
        levels.reverse()
    else:
        slots = list(first)
    positions = dict(zip(levels, range(size)))
    targets = list(map(positions.__getitem__, parents))

    def send(weights):
        prefix = list(accumulate(_scatter(slots, size, weights)))
        return list(map(prefix.__getitem__, targets))
    return send


def _ordered(keys, parents, op, count_only):
    """Compute ranks once and reuse them for every moment."""
    # When parents are sparse, avoid a child-sized permutation and prefix.
    if len(keys) > 4 * len(parents):
        return _parent_ranks(keys, parents, op)
    suffix = op[0] == "<"
    cut = bisect_right if op in ("<", ">=") else bisect_left
    if count_only:
        ordered = sorted(keys)
        if suffix:
            return lambda _: [len(keys) - cut(ordered, key) for key in parents]
        return lambda _: list(map(cut, repeat(ordered), parents))

    order = sorted(range(len(keys)), key=keys.__getitem__)
    ordered = list(map(keys.__getitem__, order))
    ranks = list(map(cut, repeat(ordered), parents))
    if suffix:
        order.reverse()
        ranks = [len(keys) - rank for rank in ranks]

    def send(weights):
        if weights is None:
            return ranks
        if type(weights) is not list:
            weights = list(weights)
        prefix = list(accumulate(map(weights.__getitem__, order), initial=0))
        return list(map(prefix.__getitem__, ranks))
    return send


def _plan(rows, links, masks, node, uses, incoming=None):
    """Request a subtree sum by its monomial, sharing only repeated requests."""
    table = rows[node]
    shift = 24 * node
    columns = [None] * 4

    def column(k):
        found = columns[k]
        if found is None:
            found = columns[k] = list(map(itemgetter(k), table))
        return found

    children = []
    for child, a, op, b in links[node]:
        mask = masks[child]
        requests = {}
        for code in uses:
            part = code & mask
            requests[part] = requests.get(part, 0) + 1
        edge = column, a, op, b
        fetch = _plan(rows, links, masks, child, requests, edge)
        children.append((mask, fetch))

    send = None
    cache = {}

    def moment(code):
        nonlocal send
        saved = cache.get(code)
        if saved is not None:
            uses[code] -= 1
            if not uses[code]:
                del cache[code]
            return saved

        # None denotes unit weights. An empty child vector denotes all zeros.
        weights = None
        for mask, fetch in children:
            child_weights = fetch(code & mask)
            if not child_weights:
                if incoming is None:
                    return 0
                if uses[code] > 1:
                    cache[code] = ()
                    uses[code] -= 1
                return ()
            weights = child_weights if weights is None else map(mul, weights, child_weights)
        bits = (code >> shift) & _MASK
        while bits:
            k = (bits.bit_length() - 1) // 6
            power = bits >> (6 * k)
            bits ^= power << (6 * k)
            if (power == 1 and len(uses) == 1 and columns[k] is None
                    and (incoming is None or incoming[3] != k)):
                values = map(itemgetter(k), table)
            else:
                values = column(k)
            if power == 2:
                values = map(mul, values, values)
            elif power > 2:
                values = map(pow, values, repeat(power))
            weights = values if weights is None else map(mul, weights, values)

        if incoming is None:
            return len(table) if weights is None else sum(weights)
        # A zero sibling may prevent this edge from ever needing an index.
        if send is None:
            parent_column, a, op, b = incoming
            keys = column(b)
            parents = parent_column(a)
            if op == "==" or op == "!=":
                send = _equality(keys, parents, op == "!=", len(uses))
            else:
                count_only = not children and len(uses) == 1 and 0 in uses
                send = _ordered(keys, parents, op, count_only)
        result = send(weights)
        if not any(result):
            result = ()
        if uses[code] > 1:
            cache[code] = result
            uses[code] -= 1
        return result

    return moment


def solve(tables, edges, expr):
    """Return the exact scalar sum over all matching selections."""
    if expr == 0 or not all(tables):
        return 0
    if len(tables[0]) == 1 and all(len(table) == 1 for table in tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _TEST[op](tables[p][0][a], tables[child][0][b]):
                return 0
        return _single(tables, expr)
    rows, edges, copies = _fixed(tables, edges)
    if not copies:
        return 0

    links = [[] for _ in rows]
    masks = [_MASK << (24 * i) for i in range(len(rows))]
    aliases = {}
    roots = [0]
    for child, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            roots.append(child)
        else:
            links[p].append((child, a, op, b))
            if op == "==":
                key = 4 * p + a
                aliases[4 * child + b] = aliases.get(key, key)

    terms = _expand(expr, rows, aliases)
    if not terms:
        return 0
    for child in range(len(edges), 0, -1):
        p, _, op, _ = edges[child - 1]
        if op != "*":
            masks[p] |= masks[child]

    # Free components reduce coefficients. Isolated unused rows only multiply.
    for node in roots:
        mask = masks[node]
        if len(rows[node]) == 1:
            continue
        if node == roots[-1]:
            moment = _plan(rows, links, masks, node, terms)
            return copies * sum(c * moment(k) for k, c in terms.items())
        need = dict.fromkeys((code & mask for code in terms), 1)
        if not links[node] and len(need) == 1 and 0 in need:
            copies *= len(rows[node])
            continue
        moment = _plan(rows, links, masks, node, need)
        sums = {part: moment(part) for part in need}
        remaining = {}
        for code, coeff in terms.items():
            key = code & ~mask
            remaining[key] = remaining.get(key, 0) + coeff * sums[code & mask]
        terms = {key: c for key, c in remaining.items() if c}
        if not terms:
            return 0
    return copies * terms.get(0, 0)

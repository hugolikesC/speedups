"""Exact grouped polynomial sums over a tree of row choices."""

from bisect import bisect_left, bisect_right
from operator import eq, ge, gt, le, lt, ne

# Up to 48 leaves, so adding six-bit exponents cannot carry between fields.
_BLOCK = 24
_MASK = (1 << _BLOCK) - 1


def _simplify(tables, edges):
    """Factor identical copies out of a source and discharge unary joins."""
    rows = list(tables)
    copies = 1
    fixed = False
    for i, table in enumerate(tables):
        if len(table) == 1:
            fixed = True
        elif (table[0] == table[-1] == table[len(table) // 2]
              and table.count(table[0]) == len(table)):
            copies *= len(table)
            rows[i] = table[:1]
            fixed = True
    if not fixed:
        return rows, edges, copies

    tests = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
    links = list(edges)
    # Once one endpoint is fixed, its incident constraint filters only
    # the opposite table. A filter may in turn leave a single choice.
    while fixed:
        fixed = False
        for i, (p, a, op, b) in enumerate(links, 1):
            if op == "*":
                continue
            if len(rows[p]) == 1:
                test = tests[op]
                key = rows[p][0][a]
                target = i
                keep = tuple(r for r in rows[i] if test(key, r[b]))
            elif len(rows[i]) == 1:
                test = tests[op]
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


def _expand(expr, fields):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        code, value = fields[4 * x + y]
        return {code: value} if value else {}
    a = _expand(x, fields)
    if op == "*":
        if not a:
            return {}
        b = _expand(y, fields)
        product = {}
        for left, u in a.items():
            for right, v in b.items():
                key = left + right
                product[key] = product.get(key, 0) + u * v
        return {k: v for k, v in product.items() if v}
    sign = 1 if op == "+" else -1
    for key, coeff in _expand(y, fields).items():
        value = a.get(key, 0) + sign * coeff
        if value:
            a[key] = value
        else:
            a.pop(key, None)
    return a


def _index(buckets, op, domain):
    """Map a parent field to a vector of child sums and supply a default."""
    if op == "==":
        return buckets, None
    width = len(next(iter(buckets.values())))
    axes = range(width)
    if op == "!=":
        total = [0] * width
        for v in buckets.values():
            for j in axes:
                total[j] += v[j]
        for key, v in buckets.items():
            if v[0] == total[0]:
                buckets[key] = None
            else:
                for j in axes:
                    v[j] = total[j] - v[j]
        return buckets, total

    # Sort the smaller domain. If it is the parents, send each child
    # bucket to the first parent that accepts it in accumulation order.
    suffix = op[0] == "<"
    on_parent = len(domain) < len(buckets)
    if on_parent:
        keys = sorted(domain)
        acc = [None] * len(keys)
        cut = bisect_left if op in ("<", ">=") else bisect_right
        offset = -1 if suffix else 0
        for key, v in buckets.items():
            i = cut(keys, key) + offset
            if 0 <= i < len(keys):
                base = acc[i]
                if base is None:
                    acc[i] = v
                else:
                    for j in axes:
                        base[j] += v[j]
    else:
        keys = sorted(buckets)
        acc = [buckets[k] for k in keys]

    order = range(len(keys) - 1, -1, -1) if suffix else range(len(keys))
    previous = None
    for i in order:
        v = acc[i]
        if v is None:
            acc[i] = previous
            continue
        if previous is not None:
            for j in axes:
                v[j] += previous[j]
        previous = v
    if on_parent:
        return {k: v for k, v in zip(keys, acc) if v is not None}, None
    # One sentinel serves both the empty suffix and the empty prefix.
    acc.append(None)
    cut = bisect_right if op in ("<", ">=") else bisect_left
    offset = 0 if suffix else -1
    return {k: v for k in domain if (v := acc[cut(keys, k) + offset]) is not None}, None


def _plan(local, children):
    """Build a shared multiplication graph. Operands name a vector and slot."""
    # Vector zero is the physical row. Vector one begins with constant one.
    one = (1, 0)
    steps = []
    known = {}

    def multiply(x, y):
        if x == one:
            return y
        if y == one:
            return x
        key = (x, y) if x <= y else (y, x)
        result = known.get(key)
        if result is None:
            result = (1, len(steps) + 1)
            known[key] = result
            steps.append((*x, *y))
        return result

    outputs = []
    for term, code in enumerate(local):
        value = one
        for source, (_, _, _, positions) in enumerate(children, 2):
            value = multiply(value, (source, positions[term]))
        fields = one
        while code:
            column = (code.bit_length() - 1) // 6
            power = code >> (6 * column)
            code -= power << (6 * column)
            factor = (0, column)
            while power:
                if power & 1:
                    fields = multiply(fields, factor)
                power >>= 1
                if power:
                    factor = multiply(factor, factor)
        outputs.append(multiply(value, fields))

    # Only intermediates need scratch storage. Fuse terminal products
    # directly into the additions for their requested output slots.
    used = {(s, j) for a, b, c, d in steps for s, j in ((a, b), (c, d))}
    shared = tuple((i, *args) for i, args in enumerate(steps, 1) if (1, i) in used)
    additions, products = [], []
    for i, (s, j) in enumerate(outputs):
        if s != 1 or not j or (s, j) in used:
            additions.append((i, s, j))
        else:
            products.append((i, *steps[j - 1]))
    return shared, additions, products, len(steps) + 1


def _scan(rows, out, local, children):
    """Accumulate count and all requested products in a single row scan."""
    width = len(local)
    result = {}
    get = result.get
    if not children:
        if width == 1:
            if out is None:
                return {None: [len(rows)]}
            for row in rows:
                label = row[out]
                slot = get(label)
                if slot is None:
                    result[label] = [1]
                else:
                    slot[0] += 1
            return result
        if width == 2 and local[1] in (1, 64, 4096, 262144):
            col = (local[1].bit_length() - 1) // 6
            if out is None:
                return {None: [len(rows), sum(row[col] for row in rows)]}
            for row in rows:
                label = row[out]
                slot = get(label)
                if slot is None:
                    result[label] = [1, row[col]]
                else:
                    slot[0] += 1
                    slot[1] += row[col]
            return result

    shared, additions, products, size = _plan(local, children)
    if not children and not shared:
        # Directly accumulate linear and quadratic row statistics.
        fields = tuple((j, b) for j, _, b in additions if j)
        pairs = tuple((j, b, d) for j, _, b, _, d in products)
        slot = [0] * width
        if out is None:
            result[None] = slot
        for row in rows:
            if out is not None:
                label = row[out]
                slot = get(label)
                if slot is None:
                    slot = result[label] = [0] * width
            slot[0] += 1
            for j, a in fields:
                slot[j] += row[a]
            for j, a, b in pairs:
                slot[j] += row[a] * row[b]
        return result
    scratch = [1] * size
    vectors = [None, scratch] + [None] * len(children)
    probes = tuple((i, a, index.get, default)
                   for i, (a, index, default, _) in enumerate(children, 2))
    for row in rows:
        for source, col, probe, default in probes:
            hit = probe(row[col], default)
            if hit is None:
                break
            vectors[source] = hit
        else:
            label = row[out] if out is not None else None
            slot = get(label)
            if slot is None:
                slot = result[label] = [0] * width
            vectors[0] = row
            for j, a, b, c, d in shared:
                scratch[j] = vectors[a][b] * vectors[c][d]
            for j, a, b in additions:
                slot[j] += vectors[a][b]
            for j, a, b, c, d in products:
                slot[j] += vectors[a][b] * vectors[c][d]
    return result


def _project(codes, mask):
    """Deduplicate monomials restricted to one part of the tree."""
    positions = {}
    indices = []
    for code in codes:
        indices.append(positions.setdefault(code & mask, len(positions)))
    return tuple(positions), tuple(indices)


def _node(tables, links, masks, node, out, codes):
    rows = tables[node]
    # A child using the outgoing key has identical factors throughout a
    # group. Defer its products until after combining all rows in that group.
    mask = masks[node]
    for child, a, _, _ in links[node]:
        if a == out:
            mask ^= masks[child]
    if mask == masks[node]:
        scan_codes = codes
    else:
        scan_codes, expand = _project(codes, mask)

    domains = {}
    lookups = []
    deferred = []
    for child, a, op, b in links[node]:
        need, positions = _project(codes if a == out else scan_codes, masks[child])
        buckets = _node(tables, links, masks, child, b, need)
        if not buckets:
            return {}
        if op not in ("==", "!=") and a not in domains:
            domains[a] = {row[a] for row in rows}
        index, default = _index(buckets, op, domains.get(a))
        if not index:
            return {}
        if a == out:
            deferred.append((index.get, default, positions))
        else:
            lookups.append((a, index, default, positions))

    local = tuple((code >> (_BLOCK * node)) & _MASK for code in scan_codes)
    groups = _scan(rows, out, local, lookups)
    if not deferred:
        return groups

    result = {}
    for key, vector in groups.items():
        values = [vector[j] for j in expand]
        for probe, default, positions in deferred:
            match = probe(key, default)
            if match is None:
                break
            for j, slot in enumerate(positions):
                values[j] *= match[slot]
        else:
            result[key] = values
    return result


def solve(tables, edges, group, expr):
    """Return (group, matching count, sum) triples in ascending key order."""
    if not all(tables):
        return ()
    tables, edges, copies = _simplify(tables, edges)
    if not copies:
        return ()
    n = len(tables)
    links = [[] for _ in tables]
    masks = [_MASK << (_BLOCK * i) for i in range(n)]
    fields = [(1 << (6 * i), 1) for i in range(4 * n)]
    free = []
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            free.append(i)
        else:
            links[p].append((i, a, op, b))
    for i, rows in enumerate(tables):
        # Parents have lower indices. A matching equality lets us use the
        # parent's field for both operands. The join itself is still checked.
        if len(rows) == 1:
            fields[4 * i:4 * i + 4] = [(0, x) for x in rows[0]]
        elif i:
            p, a, op, b = edges[i - 1]
            if op == "==":
                fields[4 * i + b] = fields[4 * p + a]
    for i in range(n - 1, 0, -1):
        p, _, op, _ = edges[i - 1]
        if op != "*":
            masks[p] |= masks[i]

    terms = _expand(expr, fields)
    if all(len(table) == 1 for table in tables):
        return ((tables[0][0][group], copies, copies * terms.get(0, 0)),)
    multiplicity = copies
    # Unconstrained edges split the tree into independent components.
    # Fold each component's moments into the coefficients before the next.
    for node in free:
        mask = masks[node]
        need = tuple(dict.fromkeys([0] + [key & mask for key in terms]))
        result = _node(tables, links, masks, node, None, need)
        if not result:
            return ()
        vector = result[None]
        multiplicity *= vector[0]
        moments = dict(zip(need, vector))
        rest = {}
        for code, coeff in terms.items():
            key = code & ~mask
            rest[key] = rest.get(key, 0) + coeff * moments[code & mask]
        terms = {key: coeff for key, coeff in rest.items() if coeff}

    # A power of the grouping field is constant within the final group.
    # Terms differing only by such a power can share one accumulator.
    shift = 6 * group
    remove_group = ~(63 << shift)
    slots = {0: 0}
    by_power = {}
    for code, coeff in terms.items():
        slot = slots.setdefault(code & remove_group, len(slots))
        power = (code >> shift) & 63
        by_power.setdefault(power, []).append((slot, copies * coeff))
    weights = by_power.pop(0, ())
    powers = tuple(by_power.items())
    groups = _node(tables, links, masks, 0, group, tuple(slots))
    answers = []
    for key in sorted(groups):
        vector = groups[key]
        total = 0
        for j, coeff in weights:
            total += coeff * vector[j]
        for power, factors in powers:
            subtotal = 0
            for j, coeff in factors:
                subtotal += coeff * vector[j]
            total += subtotal * (key if power == 1 else key ** power)
        answers.append((key, multiplicity * vector[0], total))
    return tuple(answers)

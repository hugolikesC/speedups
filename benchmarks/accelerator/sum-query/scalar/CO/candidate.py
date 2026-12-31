"""Scalar sums over join forests, adapted from the AY grouped implementation."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_COMPARE = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge}
_WORD = 0xFFFFFFFF


def _expand(expr, tables):
    # At most 48 leaves, so no field exponent can carry into its neighbour.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (32 * a + 8 * b): 1}
    if op == "-" and a == b:
        return {}
    left = _expand(a, tables)
    if not left and op == "*":
        return {}
    right = left if op == "*" and a == b else _expand(b, tables)
    if op == "*":
        out = {}
        for u, x in left.items():
            for v, y in right.items():
                code = u + v
                value = out.get(code, 0) + x * y
                if value:
                    out[code] = value
                else:
                    del out[code]
        return out
    sign = 1 if op == "+" else -1
    for code, coeff in right.items():
        value = left.get(code, 0) + sign * coeff
        if value:
            left[code] = value
        else:
            del left[code]
    return left


def _local(rows, code):
    """Stream the product of fields that refer to one physical row."""
    if code in (1, 256, 65536, 16777216):
        return map(itemgetter((code.bit_length() - 1) >> 3), rows)
    powers = code.to_bytes(4, "little")
    a, b, c, d = powers
    degree = a + b + c + d
    if degree <= 3:
        indices = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        if degree == 2:
            i, j = indices
            return (row[i] * row[j] for row in rows)
        i, j, k = indices
        return (row[i] * row[j] * row[k] for row in rows)
    if degree in powers:
        i = powers.index(degree)
        return (row[i] ** degree for row in rows)
    return (x ** a * y ** b * z ** c * w ** d for x, y, z, w in rows)


def _weighted(keys, values):
    sums = {}
    get = sums.get
    for key, value in zip(keys, values):
        if value:
            sums[key] = get(key, 0) + value
    return sums


def _once(rows, parent, edge, values):
    """A single projected term needs no reusable permutation or gather plan."""
    _, a, op, b = edge
    child_keys = map(itemgetter(b), rows)
    thresholds = tuple(map(itemgetter(a), parent))
    first = thresholds[0]
    if thresholds[-1] == first and thresholds.count(first) == len(thresholds):
        keep = map(_COMPARE[op], repeat(first), child_keys)
        return sum(keep) if values is None else sum(compress(values, keep))

    if op in ("==", "!="):
        sums = Counter(child_keys) if values is None else _weighted(child_keys, values)
        if not sums:
            return 0
        equal = map(sums.get, thresholds, repeat(0))
        if op == "!=":
            total = len(rows) if values is None else sum(sums.values())
            return tuple(map(sub, repeat(total), equal))
        return tuple(equal)

    suffix = op in ("<", "<=")
    unique = dict.fromkeys(thresholds)
    if 4 * len(unique) <= len(rows):
        # Each child is eligible for a prefix or suffix of parent thresholds.
        order = sorted(unique)
        cut = bisect_left if op in ("<", ">=") else bisect_right
        bins = [0] * (len(order) + 1)
        locations = map(cut, repeat(order), child_keys)
        if values is None:
            for index in locations:
                bins[index] += 1
        else:
            for index, value in zip(locations, values):
                bins[index] += value
        if suffix:
            bins.reverse()
            order.reverse()
        answers = dict(zip(order, accumulate(bins)))
        return tuple(map(answers.__getitem__, thresholds))

    # Repeated child keys share one weighted prefix entry. For counts alone
    # the cut in a sorted list of unmerged keys already gives the answer.
    if values is None:
        ordered = sorted(child_keys)
    else:
        sums = _weighted(child_keys, values)
        if not sums:
            return 0
        ordered = sorted(sums)
        prefix = tuple(accumulate(map(sums.__getitem__, ordered), initial=0))
    cut = bisect_right if op in ("<", ">=") else bisect_left
    reuse = 2 * len(unique) <= len(thresholds)
    answers = map(cut, repeat(ordered), unique if reuse else thresholds)
    if values is not None:
        answers = map(prefix.__getitem__, answers)
    if suffix:
        total = len(ordered) if values is None else prefix[-1]
        answers = map(sub, repeat(total), answers)
    if reuse:
        answers = map(dict(zip(unique, answers)).__getitem__, thresholds)
    return tuple(answers)


# Repeated projections use AY's compiled row selections and prefix boundaries.
def _gather(positions):
    # itemgetter returns an int for one index. A constant result can be
    # pulled through every remaining sum without expanding a parent column.
    first = positions[0]
    if positions[-1] == first and positions.count(first) == len(positions):
        return itemgetter(first)
    return itemgetter(*positions)


def _buckets(keys, labels):
    """Compile groups once when at least four rows share a key on average."""
    groups = {key: [] for key in labels}
    for i, key in enumerate(keys):
        groups[key].append(i)
    return _reducers(groups.values())


def _reducers(groups):
    picks = tuple((len(g), itemgetter(*g)) for g in groups)

    def reduce(values):
        if values is None:
            return [size for size, _ in picks]
        return [sum(get(values)) if size > 1 else get(values) for size, get in picks]

    return reduce


def _equality(keys, parent, exclude):
    n = len(keys)
    # In the sparse case the last occurrence represents the entire group.
    index = dict(zip(keys, range(n)))
    if index.keys().isdisjoint(parent):
        return _all_rows(n) if exclude else _empty
    distinct = len(index)
    dense = 4 * distinct <= n
    if dense:
        reduce = _buckets(keys, index)
        index = dict(zip(index, range(distinct)))
        missing = distinct
    else:
        duplicates = () if distinct == n else tuple(
            (index[k], i) for i, k in enumerate(keys) if index[k] != i
        )
        missing = n

        def reduce(values):
            out = [1] * n if values is None else list(values)
            for dest, src in duplicates:
                out[dest] += out[src]
            return out

    positions = tuple(index.get(k, missing) for k in parent)
    pad = missing in positions
    select = _gather(positions)
    direct = distinct == n and not pad

    def send(values):
        if direct:
            equal = 1 if values is None else select(values)
        else:
            bins = reduce(values)
            if pad:
                bins.append(0)
            if exclude and dense and len(bins) <= len(positions):
                # Complement once per child key before broadcasting to parents.
                return select(tuple(map(sub, repeat(sum(bins)), bins)))
            equal = select(bins)
        if not exclude:
            return equal
        total = n if values is None else sum(values)
        if type(equal) is int:
            return total - equal
        return tuple(map(sub, repeat(total), equal))

    return send


def _empty(_):
    return 0


def _all_rows(n):
    return lambda v: n if v is None else sum(v)


def _subset(n, keep):
    if not keep:
        return _empty
    if len(keep) == n:
        return _all_rows(n)
    get = itemgetter(*keep)
    if len(keep) == 1:
        return lambda v: 1 if v is None else get(v)
    return lambda v: len(keep) if v is None else sum(get(v))


def _few_thresholds(keys, parent, thresholds, op):
    """Sort only the parent thresholds and bucket child rows between them."""
    # For < and <= the boundary is the number of eligible parents on the
    # left. For > and >= it is the first eligible parent on the right.
    boundary = bisect_left if op in ("<", ">=") else bisect_right
    buckets = [[] for _ in range(len(thresholds) + 1)]
    for i, key in enumerate(keys):
        buckets[boundary(thresholds, key)].append(i)
    if op in ("<", "<="):
        thresholds.reverse()
        buckets.reverse()

    # The last bucket matches no parent. Empty buckets share the previous cut.
    groups = []
    cuts = {}
    for key, bucket in zip(thresholds, buckets):
        if bucket:
            groups.append(bucket)
        cuts[key] = len(groups)
    if not groups:
        return _empty
    reduce = _reducers(groups)
    select = _gather(tuple(map(cuts.__getitem__, parent)))
    return lambda v: select(tuple(accumulate(reduce(v), initial=0)))


def _ordered(keys, parent, op):
    unique = set(keys)
    queries = dict.fromkeys(parent)
    if len(queries) < len(unique) and 4 * len(queries) <= len(keys):
        return _few_thresholds(keys, parent, sorted(queries), op)

    # Parent < child and parent <= child select suffixes of child keys.
    reverse = op in ("<", "<=")
    raw = len(keys) > 1 and 4 * len(unique) > len(keys)
    if raw:
        order = sorted(range(len(keys)), key=keys.__getitem__)
        ordered = tuple(map(keys.__getitem__, order))
        if reverse:
            order.reverse()
        reduce = itemgetter(*order)
    else:
        ordered = sorted(unique)
        reduce = _buckets(keys, reversed(ordered) if reverse else ordered)

    # One binary search per distinct parent key when repetition warrants it.
    bisect = bisect_right if op in ("<", ">=") else bisect_left
    if len(queries) * 2 <= len(parent):
        boundaries = {k: bisect(ordered, k) for k in queries}
        cuts = tuple(map(boundaries.__getitem__, parent))
    else:
        cuts = tuple(map(bisect, repeat(ordered), parent))
    if reverse:
        cuts = tuple(map(sub, repeat(len(ordered)), cuts))

    first = cuts[0]
    if first == cuts[-1] and cuts.count(first) == len(cuts):
        if not first:
            return _empty
        if first == len(ordered):
            return _all_rows(len(keys))
        if raw:
            return _subset(len(keys), order[:first])
        select = itemgetter(first)
    else:
        select = itemgetter(*cuts)

    def send(values):
        if raw and values is None:
            return cuts
        return select(tuple(accumulate(reduce(values), initial=0)))

    return send


def _route(child, parent, edge):
    _, a, op, b = edge
    n = len(child)
    queries = tuple(map(itemgetter(a), parent))
    keys = tuple(map(itemgetter(b), child))
    if queries[-1] == queries[0] and queries.count(queries[0]) == len(queries):
        test = _COMPARE[op]
        x = queries[0]
        return _subset(n, tuple(i for i, k in enumerate(keys) if test(x, k)))
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        gate = tuple(map(_COMPARE[op], queries, repeat(keys[0])))
        if not any(gate):
            return _empty
        if all(gate):
            return _all_rows(n)
        return lambda v: tuple(map(mul, gate, repeat(n if v is None else sum(v))))
    if op in ("==", "!="):
        return _equality(keys, queries, op == "!=")
    return _ordered(keys, queries, op)


def _lift(scale, message):
    # A scalar applies identically to each parent. None denotes all ones.
    if type(message) is int:
        return scale * message, None
    if not any(message):
        return 0, None
    return scale, message


def _one(i, key, context):
    """Stream one monomial through a subtree, avoiding all cache setup."""
    tables, edges, children, _ = context
    scale = 1
    values = None
    for child in children[i]:
        factor, vector = _one(child, key, context)
        if not factor:
            return 0, None
        scale *= factor
        if vector is not None:
            values = vector if values is None else map(mul, values, vector)
    rows = tables[i]
    code = (key >> (32 * i)) & _WORD
    if code:
        local = _local(rows, code)
        values = local if values is None else map(mul, values, local)
    if not i or edges[i - 1][2] == "*":
        return scale * (len(rows) if values is None else sum(values)), None
    edge = edges[i - 1]
    return _lift(scale, _once(rows, tables[edge[0]], edge, values))


def _prepare(i, requests, context):
    """Memoize only projections reused by multiple distinct parent terms."""
    tables, edges, children, masks = context
    edge = edges[i - 1] if i else None
    root = edge is None or edge[2] == "*"
    mask = masks[i]
    # A component root is called exactly once per distinct projection.
    needed = requests if root else Counter(key & mask for key in requests)
    if len(needed) == 1:
        projection = next(iter(needed))
        result = None

        def common(_):
            nonlocal result
            if result is None:
                result = _one(i, projection, context)
            return result

        return common

    rows = tables[i]
    shift = 32 * i
    descendants = mask ^ (_WORD << shift)
    cache = {} if root else {k: None for k, n in needed.items() if n > 1}
    local_cache = {}
    products = {}
    if children[i]:
        uses = Counter((k >> shift) & _WORD for k in needed)
        local_cache = {k: None for k, n in uses.items() if n > 1 and k}
        if len(children[i]) > 1 and len(uses) > 1:
            uses = Counter(k & descendants for k in needed)
            products = {k: None for k, n in uses.items() if n > 1}
    sources = tuple(_prepare(child, needed, context) for child in children[i])
    route = None

    def column(key):
        nonlocal route
        if not root:
            if route is None:
                route = _route(rows, tables[edge[0]], edge)
            if route is _empty:
                return 0, None
        key &= mask
        cached = cache.get(key)
        if cached is not None:
            return cached

        part = key & descendants
        saved = products.get(part)
        if saved is None:
            scale = 1
            values = None
            for source in sources:
                factor, vector = source(key)
                if not factor:
                    scale = 0
                    values = None
                    break
                scale *= factor
                if vector is not None:
                    values = vector if values is None else map(mul, values, vector)
            if part in products:
                if values is not None:
                    values = tuple(values)
                products[part] = scale, values
        else:
            scale, values = saved

        code = (key >> shift) & _WORD
        if scale and code:
            local = local_cache.get(code)
            if local is None:
                local = _local(rows, code)
                if code in local_cache:
                    local = local_cache[code] = tuple(local)
            values = local if values is None else map(mul, values, local)

        if not scale:
            result = (0, None)
        elif root:
            result = (scale * (len(rows) if values is None else sum(values)), None)
        else:
            message = route(None if values is None else tuple(values))
            result = _lift(scale, message)
        if key in cache:
            cache[key] = result
        return result

    return column


def _singleton(expr, tables):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x = _singleton(a, tables)
    y = _singleton(b, tables)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def solve(tables, edges, expr):
    """Sum the expression over the matching selections, retaining multiplicity."""
    sizes = list(map(len, tables))
    if 0 in sizes:
        return 0
    if len(tables) == 1:
        if type(expr) is int:
            return expr * len(tables[0])
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    if max(sizes) == 1:
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _COMPARE[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return _singleton(expr, tables)

    terms = _expand(expr, tables)
    if not terms:
        return 0

    # An unrestricted choice disconnects the entire subtree. Its scalar
    # moments can be substituted into the polynomial before the next tree.
    children = [[] for _ in tables]
    masks = [_WORD << (32 * i) for i in range(len(tables))]
    roots = []
    for i in range(len(edges), 0, -1):
        parent, _, op, _ = edges[i - 1]
        if op == "*":
            roots.append(i)
        else:
            children[parent].append(i)
            masks[parent] |= masks[i]
            sizes[parent] += sizes[i]
    roots.append(0)
    if len(roots) > 1:
        # Smaller trees can merge or cancel terms before the largest scan.
        roots.sort(key=sizes.__getitem__)
    context = tables, edges, children, masks

    for position, root in enumerate(roots):
        if len(terms) == 1:
            key, scalar = next(iter(terms.items()))
            for i in roots[position:]:
                scalar *= _one(i, key, context)[0]
                if not scalar:
                    return 0
            return scalar

        if position == len(roots) - 1:
            if not children[root]:
                rows = tables[root]
                shift = 32 * root
                return sum(c * (sum(_local(rows, k >> shift)) if k else len(rows))
                           for k, c in terms.items())
            column = _prepare(root, terms, context)
            return sum(c * column(k)[0] for k, c in terms.items())

        mask = masks[root]
        keys = dict.fromkeys(key & mask for key in terms)
        if not children[root]:
            rows = tables[root]
            shift = 32 * root
            moments = {k: sum(_local(rows, k >> shift)) if k else len(rows) for k in keys}
        else:
            column = _prepare(root, keys, context)
            moments = {k: column(k)[0] for k in keys}
            del column

        rest = {}
        for k, coefficient in terms.items():
            part = k & mask
            outside = k ^ part
            rest[outside] = rest.get(outside, 0) + coefficient * moments[part]
        terms = {k: v for k, v in rest.items() if v}
        if not terms:
            return 0

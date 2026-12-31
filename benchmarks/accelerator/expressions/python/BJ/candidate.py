"""Group exact polynomial sums over an acyclic set of pairwise comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import add, eq, itemgetter, mul, ne, sub


# Six bits per exponent suffice because a 95-node tree has at most 48 leaves.
_FIELDS = (1 << 24) - 1


def _term(out, code, coefficient):
    value = out.get(code, 0) + coefficient
    if value:
        out[code] = value
    else:
        out.pop(code, None)


def _expand(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, left, right = expr
    if op == "col":
        if len(tables[left]) == 1:
            value = tables[left][0][right]
            return {0: value} if value else {}
        return {1 << (24 * left + 6 * right): 1}
    a = _expand(left, tables)
    b = _expand(right, tables)
    if op == "*":
        result = {}
        for x, c in a.items():
            for y, d in b.items():
                _term(result, x + y, c * d)
        return result
    for y, d in b.items():
        _term(a, y, d if op == "+" else -d)
    return a


def _powers(rows, code):
    # Consume corresponding fields from the same row in lockstep.
    stream = None
    for k in range(4):
        power = code & 63
        if power:
            values = map(itemgetter(k), rows)
            if power > 1:
                values = map(pow, values, repeat(power))
            stream = values if stream is None else map(mul, stream, values)
        code >>= 6
        if not code:
            break
    return stream


# A route records the reduction, its width, child slots and parent probes.
# A fixed subset uses a temporary mask instead of numbered slots.
_CROSS = ("*", 1, None, None)


def _route(parent, child, op):
    xs, px = parent
    ys, cy = child
    if op == "==" or op == "!=":
        common = px & cy
        if not common:
            return _CROSS if op == "!=" else None
        if len(px) == len(cy) == 1:
            return _CROSS if op == "==" else None
        if len(px) == 1:
            test = eq if op == "==" else ne
            keep = list(map(test, repeat(xs[0]), ys))
            return "filter", 0, keep, None
        if len(cy) == 1:
            test = eq if op == "==" else ne
            return "step", 2, None, list(map(test, xs, repeat(ys[0])))
        index = {v: i for i, v in enumerate(common, 1)}
        # Slot zero combines unmatched children. No parent can match that slot.
        bins = [index.get(y, 0) for y in ys]
        probes = [index.get(x, 0) for x in xs]
        return op, len(common) + 1, bins, probes

    # Parents on the smaller side receive prefix sums at their distinct thresholds.
    # Otherwise index child keys and look up one prefix length per distinct parent.
    by_parent = len(px) <= len(cy)
    indexed, searched = (px, cy) if by_parent else (cy, px)
    keys = sorted(indexed)
    size = len(keys)
    if by_parent:
        # First accepting parent, possibly one past the final key.
        cut = bisect_left if op in (">=", "<") else bisect_right
    else:
        # Number of accepted child keys, possibly zero.
        cut = bisect_right if op in (">=", "<") else bisect_left

    if op[0] == "<":
        offsets = {k: size - cut(keys, k) for k in searched}
        keys.reverse()
    else:
        offsets = {k: cut(keys, k) for k in searched}
    lo, hi = min(offsets.values()), max(offsets.values())
    min_bin, max_bin = (lo, hi) if by_parent else (1, size)
    min_probe, max_probe = (0, size - 1) if by_parent else (lo, hi)
    if min_bin > max_probe:
        return None
    if max_bin <= min_probe:
        return _CROSS
    ranks = {k: i for i, k in enumerate(keys, 0 if by_parent else 1)}
    dest, probe = (offsets, ranks) if by_parent else (ranks, offsets)
    # Several distinct keys can fall into a single gap in the other domain.
    if min_probe == max_probe:
        keep = [dest[y] <= min_probe for y in ys]
        return "filter", 0, keep, None
    if min_bin == max_bin:
        return "step", 2, None, [min_bin <= probe[x] for x in xs]
    bins = list(map(dest.__getitem__, ys))
    probes = list(map(probe.__getitem__, xs))
    return "prefix", size + 1, bins, probes


def _collect(route, length, stream, scale):
    mode, width, bins, _ = route
    if bins is None:
        total = scale * (length if stream is None else sum(stream))
        if mode == "*":
            return total
        return [0, total] if mode == "step" else [total]

    sums = [0] * width
    if stream is None:
        for slot in bins:
            sums[slot] += 1
    else:
        for slot, value in zip(bins, stream):
            sums[slot] += value
    if mode == "prefix":
        sums = list(accumulate(sums))
    elif mode == "==":
        sums[0] = 0
    elif mode == "!=":
        total = sum(sums)
        sums[0] = 0
        sums = list(map(sub, repeat(total), sums))

    if scale != 1:
        sums = list(map(mul, repeat(scale), sums))
    return sums


class _Source:
    def __init__(self, i, rows, route):
        self.shift = 24 * i
        self.mask = _FIELDS << self.shift
        self.rows = rows
        self.route = route
        self.children = []
        self.cache = {}

    def prepare(self, codes):
        # Cache a projected result only if two different parent terms need it.
        for child in self.children:
            demand = Counter(code & child.mask for code in codes)
            child.reused = {key for key, uses in demand.items() if uses > 1}
            child.prepare(demand)

    def reduce(self, code):
        factor = 1
        local = (code >> self.shift) & _FIELDS
        stream = _powers(self.rows, local) if local else None
        for child in self.children:
            key = code & child.mask
            values = child.cache.get(key)
            if values is None:
                values = child.reduce(key)
                if key in child.reused:
                    child.cache[key] = values
            if type(values) is int:
                if not values:
                    return 0
                factor *= values
            else:
                incoming = map(values.__getitem__, child.route[3])
                stream = incoming if stream is None else map(mul, stream, incoming)
        return _collect(self.route, len(self.rows), stream, factor)


def _plan(tables, edges, group):
    columns = {}

    def column(i, k):
        if (i, k) not in columns:
            values = tuple(map(itemgetter(k), tables[i]))
            columns[i, k] = values, set(values)
        return columns[i, k]

    groups, keys = column(0, group)
    labels = sorted(keys)
    bins = None
    if len(labels) > 1:
        idx = {v: i for i, v in enumerate(labels)}
        bins = list(map(idx.__getitem__, groups))
    root = ("group", len(labels), bins, None)
    sources = [_Source(0, tables[0], root)]
    for i, (p, a, op, b) in enumerate(edges, 1):
        route = _CROSS if op == "*" else _route(column(p, a), column(i, b), op)
        if route is None:
            return None, None
        if route[0] == "filter":
            # All parents accept exactly this subset. Restrict it before
            # planning any descendants, and discard the original key column.
            tables[i] = tuple(compress(tables[i], route[2]))
            del columns[i, b]
            route = _CROSS
        node = _Source(i, tables[i], route)
        sources.append(node)
        sources[p].children.append(node)
    for i in range(len(edges), 0, -1):
        sources[edges[i - 1][0]].mask |= sources[i].mask
    return sources[0], labels


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    tables = list(tables)  # Only this local row selection may be replaced.
    root, labels = _plan(tables, edges, group)
    if root is None:
        return ()
    terms = _expand(expr, tables)
    constant = terms.pop(0, 0)
    root.prepare((0, *terms))
    counts = root.reduce(0)
    if not counts or not any(counts):
        return ()
    totals = [constant * count for count in counts]
    for code, coefficient in terms.items():
        values = root.reduce(code)
        if not values:
            continue
        if coefficient == 1:
            totals = list(map(add, totals, values))
        elif coefficient == -1:
            totals = list(map(sub, totals, values))
        else:
            totals = [v + coefficient * x for v, x in zip(totals, values)]
    return tuple((k, c, t) for k, c, t in zip(labels, counts, totals) if c)

"""Scalar integer sums on a tree of comparisons, with projected monomials."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, islice, repeat
from operator import itemgetter, mul, sub


# Four six-bit exponents per table. At most 48 leaves contribute to a power.
_FIELDS = (1 << 24) - 1
_ZERO = ()  # An identically zero message. All physical tables are nonempty.


def _add(poly, key, value):
    value += poly.get(key, 0)
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _expand(expr, aliases):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        bit = 1 << (24 * a + 6 * b)
        return {aliases.get(bit, bit): 1}
    left = _expand(a, aliases)
    if op == "*":
        if not left:
            return left
        right = _expand(b, aliases)
        if not right:
            return right
        if len(right) == 1:
            (key, scale), = right.items()
            if len(left) == 1:
                (k, v), = left.items()
                return {k + key: v * scale}
            return {k + key: v * scale for k, v in left.items()}
        if len(left) == 1:
            (key, scale), = left.items()
            return {k + key: v * scale for k, v in right.items()}
        result = {}
        for k, v in left.items():
            for j, w in right.items():
                _add(result, k + j, v * w)
        return result
    right = _expand(b, aliases)
    sign = 1 if op == "+" else -1
    for key, value in right.items():
        _add(left, key, sign * value)
    return left


def _values(rows, code, weights):
    """Apply row-local factors without separating columns of one row."""
    if weights is _ZERO:
        return _ZERO
    while code:
        field = ((code & -code).bit_length() - 1) // 6
        power = (code >> (6 * field)) & 63
        code ^= power << (6 * field)
        lane = map(itemgetter(field), rows)
        if power != 1:
            lane = map(pow, lane, repeat(power))
        weights = lane if weights is None else map(mul, weights, lane)
    return weights


def _total(rows, code, weights):
    values = _values(rows, code, weights)
    return len(rows) if values is None else sum(values)


class _Node:
    __slots__ = ("rows", "shift", "mask", "below", "children", "edge")

    def __init__(self, i, rows, edge):
        self.rows = rows
        self.shift = 24 * i
        self.mask = _FIELDS << self.shift
        self.below = 0
        self.children = []
        self.edge = edge


def _single_weights(node, rows, key):
    weights = None
    for child in node.children:
        other = _once(child, rows, key)
        if other is _ZERO:
            return _ZERO
        weights = other if weights is None else map(mul, weights, other)
    return weights


def _once(node, parent, key):
    """One required message needs no slots, replay plan or row-count channel."""
    _, a, op, b = node.edge
    rows = node.rows
    queries = map(itemgetter(a), parent)
    field = itemgetter(b)
    code = (key >> node.shift) & _FIELDS
    equality = op in ("==", "!=")
    reverse = op in ("<", "<=")
    if not equality and (code or node.children):
        rows = sorted(rows, key=field, reverse=reverse)

    weights = _single_weights(node, rows, key) if node.children else None
    if weights is _ZERO:
        return _ZERO
    values = _values(rows, code, weights)
    if equality:
        keys = map(field, rows)
        if values is None:
            sums = Counter(keys)
        else:
            sums = {}
            lookup = sums.get
            for label, value in zip(keys, values):
                sums[label] = lookup(label, 0) + value
            if not any(sums.values()):
                return _ZERO
        matched = map(sums.get, queries, repeat(0))
        if op == "==":
            return matched
        total = len(rows) if values is None else sum(sums.values())
        return map(sub, repeat(total), matched)

    cut = bisect_left if op in (">", "<=") else bisect_right
    if values is None:
        ordered = sorted(map(field, rows))
        stops = map(cut, repeat(ordered), queries)
        return map(sub, repeat(len(rows)), stops) if reverse else stops
    ordered = list(map(field, reversed(rows) if reverse else rows))
    sums = list(accumulate(values, initial=0))
    if reverse:
        sums.reverse()
    return map(sums.__getitem__, map(cut, repeat(ordered), queries))


def _uniform(limit, parent_size):
    """Every parent selects the same prefix of the ordered physical rows."""
    def match(values):
        total = limit if values is None else sum(islice(values, limit))
        return repeat(total, parent_size) if total else _ZERO

    return match


def _link(rows, parent, edge):
    """Reuse the same equality slots or order boundaries for multiple powers."""
    _, a, op, b = edge
    queries = map(itemgetter(a), parent)
    if op in ("==", "!="):
        index = {}
        slots = [index.setdefault(k, len(index)) for k in map(itemgetter(b), rows)]
        size = len(index)
        picks = list(map(index.get, queries, repeat(size)))
        missed = picks.count(size)
        if missed == len(picks):
            return None if op == "==" else _uniform(len(rows), len(parent))
        if size == 1 and not missed:
            return None if op == "!=" else _uniform(len(rows), len(parent))
        if size == len(rows):
            slots = None

        def match(values):
            if slots is None:
                sums = [1] * size if values is None else list(values)
                sums.append(0)
            else:
                sums = [0] * (size + 1)
                if values is None:
                    for j in slots:
                        sums[j] += 1
                else:
                    for j, value in zip(slots, values):
                        sums[j] += value
            if not any(sums):
                return _ZERO
            picked = map(sums.__getitem__, picks)
            return picked if op == "==" else map(sub, repeat(sum(sums)), picked)

        return match

    reverse = op in ("<", "<=")
    ordered = list(map(itemgetter(b), reversed(rows) if reverse else rows))
    cut = bisect_left if op in (">", "<=") else bisect_right
    stops = list(map(cut, repeat(ordered), queries))
    if reverse:
        n = len(rows)
        stops = [n - stop for stop in stops]
    if stops[0] == stops[-1] and stops.count(stops[0]) == len(stops):
        return _uniform(stops[0], len(parent)) if stops[0] else None

    def match(values):
        if values is None:
            return stops
        sums = list(accumulate(values, initial=0))
        return map(sums.__getitem__, stops)

    return match


def _project(keys, mask):
    # The dictionary preserves first-use order and records last-use positions.
    sequence = [key & mask for key in keys]
    last = {key: i for i, key in enumerate(sequence)}
    if len(last) == len(sequence):
        return sequence, None
    return tuple(last), (sequence, last)


def _save(lane):
    if lane is _ZERO or type(lane) is list:
        return lane
    values = list(lane)
    return values if any(values) else _ZERO


def _replay(stream, plan):
    sequence, last = plan
    live = {}
    for i, key in enumerate(sequence):
        if key in live:
            lane = live.pop(key) if i == last[key] else live[key]
        else:
            lane = next(stream)
            if i != last[key]:
                lane = _save(lane)
                live[key] = lane
        yield lane


def _combine(streams):
    for lanes in zip(*streams):
        product = lanes[0]
        for lane in lanes[1:]:
            if lane is _ZERO or product is _ZERO:
                product = _ZERO
                break
            product = map(mul, product, lane)
        yield product


def _weights(node, rows, keys):
    if not node.children:
        return repeat(None)
    if len(node.children) == 1:
        return _branch(node.children[0], rows, keys)
    codes, plan = _project(keys, node.below)
    if len(codes) == 1:
        return repeat(_save(_single_weights(node, rows, codes[0])), len(keys))
    streams = [_branch(child, rows, codes) for child in node.children]
    products = _combine(streams)
    return products if plan is None else _replay(products, plan)


def _many(node, parent, keys):
    rows = node.rows
    _, _, op, field = node.edge
    if op not in ("==", "!="):
        rows = sorted(rows, key=itemgetter(field), reverse=op in ("<", "<="))
    send = _link(rows, parent, node.edge)
    if send is None:
        yield from repeat(_ZERO, len(keys))
        return
    for key, weights in zip(keys, _weights(node, rows, keys)):
        if weights is _ZERO:
            yield _ZERO
        else:
            code = (key >> node.shift) & _FIELDS
            yield send(_values(rows, code, weights))


def _branch(node, parent, keys):
    codes, plan = _project(keys, node.mask)
    if len(codes) == 1:
        return repeat(_save(_once(node, parent, codes[0])), len(keys))
    stream = _many(node, parent, codes)
    return stream if plan is None else _replay(stream, plan)


def _moment(node, key):
    weights = _single_weights(node, node.rows, key) if node.children else None
    return _total(node.rows, (key >> node.shift) & _FIELDS, weights)


def _moments(node, keys):
    rows = node.rows
    for key, weights in zip(keys, _weights(node, rows, keys)):
        yield _total(rows, (key >> node.shift) & _FIELDS, weights)


def solve(tables, edges, expr):
    if not all(tables):
        return 0

    # Equality fields are interchangeable on every valid selection. Replace
    # them before expansion so that even cross-table cancellation is visible.
    aliases = {}
    independent = True
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            continue
        independent = False
        if op == "==":
            bit = 1 << (24 * p + 6 * a)
            aliases[1 << (24 * i + 6 * b)] = aliases.get(bit, bit)
    poly = _expand(expr, aliases)
    if not poly:
        return 0
    if independent and len(poly) == 1:
        (key, result), = poly.items()
        for rows in tables:
            code = key & _FIELDS
            result *= _total(rows, code, None) if code else len(rows)
            if not result:
                return 0
            key >>= 24
        return result
    if len(tables) == 1:
        rows = tables[0]
        return sum(c * _total(rows, k, None) for k, c in poly.items())

    nodes = [_Node(0, tables[0], None)]
    nodes.extend(_Node(i, tables[i], edge) for i, edge in enumerate(edges, 1))
    components = []
    for i in range(len(nodes) - 1, 0, -1):
        node = nodes[i]
        p, _, op, _ = node.edge
        if op == "*":
            components.append(node)
        else:
            parent = nodes[p]
            parent.children.append(node)
            parent.mask |= node.mask
            parent.below |= node.mask

    # Fold only powers actually requested. A component count is needed
    # precisely when some remaining term has no factors in that component.
    factor = 1
    for node in components:
        if len(poly) == 1:
            factor *= _moment(node, next(iter(poly)))
            if not factor:
                return 0
            continue
        keys = tuple(dict.fromkeys(k & node.mask for k in poly))
        if len(keys) == 1:
            # A common projection factors out. Its identical bits cannot
            # affect key equality and all remaining components mask them out.
            factor *= _moment(node, keys[0])
            if not factor:
                return 0
            continue
        moments = dict(zip(keys, _moments(node, keys)))
        reduced = {}
        for k, coefficient in poly.items():
            projection = k & node.mask
            value = moments[projection]
            if value:
                _add(reduced, k ^ projection, coefficient * value)
        if not reduced:
            return 0
        poly = reduced

    if len(poly) == 1:
        (key, coefficient), = poly.items()
        return factor * coefficient * _moment(nodes[0], key)
    values = _moments(nodes[0], poly)
    return factor * sum(map(mul, poly.values(), values))

"""Grouped arithmetic over a tree of comparisons, using projected row sums."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, sub


def _annotate(expr, fields):
    """Leave expressions on a single source intact, including correlations."""
    if type(expr) is int:
        return 0, expr
    op, x, y = expr
    if op == "col":
        fields[x].add(y)
        return 1 << x, expr
    left = _annotate(x, fields)
    right = _annotate(y, fields)
    mask = left[0] | right[0]
    fn = mul if op == "*" else add if op == "+" else sub
    if not mask:
        return 0, fn(left[1], right[1])
    if fn is mul:
        if left == (0, 0) or right == (0, 0):
            return 0, 0
        if left == (0, 1):
            return right
        if right == (0, 1):
            return left
    else:
        if right == (0, 0):
            return left
        if fn is add and left == (0, 0):
            return right
        if fn is sub and left == right:
            return 0, 0
    if mask & (mask - 1):
        return mask, (fn, left, right)
    return mask, (fn, left[1], right[1])


def _expand(node, atoms):
    """A monomial is a sorted sequence of local expression IDs."""
    mask, body = node
    if not mask:
        return {(): body} if body else {}
    if mask.bit_count() == 1:
        key = (mask.bit_length() - 1, body)
        return {(atoms.setdefault(key, len(atoms)),): 1}
    op, a, b = body
    left = _expand(a, atoms)
    right = _expand(b, atoms)
    if op is mul:
        result = {}
        for k, c in left.items():
            for h, d in right.items():
                term = tuple(sorted(k + h))
                result[term] = result.get(term, 0) + c * d
    else:
        result = left
        for k, c in right.items():
            result[k] = op(result.get(k, 0), c)
    return {k: c for k, c in result.items() if c}


def _stream(local, rows):
    if type(local) is int:
        return repeat(local, len(rows))
    op, a, b = local
    if op == "col":
        return map(itemgetter(b), rows)
    if op is mul and a == b:
        return map(pow, _stream(a, rows), repeat(2))
    return map(op, _stream(a, rows), _stream(b, rows))


def _product_stream(key, atoms, rows):
    # Repeated factors from mixed products share one stream of row values.
    if len(key) == 1:
        return _stream(atoms[key[0]][1], rows)
    result = None
    start = 0
    while start < len(key):
        atom = key[start]
        end = start + 1
        while end < len(key) and key[end] == atom:
            end += 1
        part = _stream(atoms[atom][1], rows)
        if end > start + 1:
            part = map(pow, part, repeat(end - start))
        result = part if result is None else map(mul, result, part)
        start = end
    return result


def _partition(keys):
    """Map keys to compact positions. Unique keys need no later scatter."""
    ids = {}
    put = ids.setdefault
    positions = [put(k, len(ids)) for k in keys]
    if len(ids) == len(positions):
        return ids, None
    return ids, (len(ids), positions)


def _compact(rows, visible):
    # Only the decision to try compression uses a sample. Equality is always
    # checked on the full set of relevant fields before combining two rows.
    if len(rows) < 64:
        return rows, None
    if len(visible) == 4:
        if len(set(rows[:64])) > 16:
            return rows, None
        counts = Counter(rows)
        return tuple(counts), list(counts.values())
    project = itemgetter(*sorted(visible))
    if len(set(map(project, rows[:64]))) > 16:
        return rows, None
    seen = {}
    representatives = []
    copies = []
    for row in rows:
        pos = seen.setdefault(project(row), len(copies))
        if pos == len(copies):
            representatives.append(row)
            copies.append(1)
        else:
            copies[pos] += 1
    return representatives, copies


def _layout(rows, outgoing, columns):
    # First reduce equal projections on all visible join and group fields.
    # A final reduction can then discard the child fields.
    fields = sorted(columns)
    if not fields:
        return {None: 0}, (1, ()), 1, {}, None
    if len(fields) == 1:
        col = fields[0]
        ids, before = _partition(map(itemgetter(col), rows))
        views = {col: ids}
        if outgoing is None:
            return {None: 0}, before, len(ids), views, (1, ())
        return ids, before, len(ids), views, None

    project = itemgetter(*fields)
    sample = rows[:64]
    if 4 * len(set(map(project, sample))) <= 3 * len(sample):
        ids, before = _partition(map(project, rows))
        views = {k: list(map(itemgetter(i), ids)) for i, k in enumerate(fields)}
        width = len(ids)
    else:
        before = None
        views = {k: list(map(itemgetter(k), rows)) for k in fields}
        width = len(rows)
    if outgoing is None:
        return {None: 0}, before, width, views, (1, ())
    ids, after = _partition(views[outgoing])
    return ids, before, width, views, after


def _reduce(values, partition, width):
    # An integer represents a uniform vector. Most often it is a count of one.
    if partition is None:
        return values
    size, positions = partition
    if size == 1:
        return [width * values if type(values) is int else sum(values)]
    totals = [0] * size
    if type(values) is int:
        for i in positions:
            totals[i] += values
    else:
        for i, v in zip(positions, values):
            totals[i] += v
    return totals


def _reuse(source, requests):
    """Keep only vectors needed more than once, until their final consumer."""
    if len(requests) < 2:
        return source
    uses = Counter(requests)
    if len(uses) == len(requests):
        return source
    saved = {}

    def read(key):
        if uses[key] == 1:
            if key in saved:
                return saved.pop(key)
            return source(key)
        uses[key] -= 1
        if key not in saved:
            value = source(key)
            saved[key] = list(value) if type(value) is map else value
        return saved[key]

    return read


def _bands(child, op, column, cuts):
    # Sort the parent thresholds. Each child key contributes from its first
    # matching threshold through the end. The last bin never matches.
    index, _, emit, after = child
    locate = bisect_left if op in (">=", "<") else bisect_right
    starts = list(map(locate, repeat(cuts), index))
    if op in ("<", "<="):
        starts = list(map(sub, repeat(len(cuts)), starts))
        cuts.reverse()
    rank = {key: i for i, key in enumerate(cuts)}
    positions = list(map(rank.__getitem__, column))
    if after is not None:
        starts = list(map(starts.__getitem__, after[1]))
    target = (len(cuts) + 1, starts)

    def ranged(channel):
        sums = list(accumulate(emit(channel, target)))
        return map(sums.__getitem__, positions)

    return ranged


def _link(child, op, column):
    """Translate parent keys to child positions once for all projected terms."""
    index, _, emit, _ = child
    if op == "*":
        return lambda channel: emit(channel)[0]
    if op in ("==", "!="):
        positions = list(map(index.get, column, repeat(-1)))
        missing = -1 in positions

        def exact(channel):
            data = emit(channel)
            if op == "!=":
                total = sum(data)
                data = [total - v for v in data] + [total]
            elif missing:
                data = data + [0]
            return map(data.__getitem__, positions)

        return exact

    reused = isinstance(column, list) and len(column) >= 64 and len(set(column[:64])) <= 16
    if 4 * len(column) <= len(index) or reused:
        cuts = sorted(set(column))
        if 4 * len(cuts) <= len(index):
            return _bands(child, op, column, cuts)

    # Parent > child uses a strict prefix. Parent < child uses a strict suffix.
    keys = sorted(index)
    locate = bisect_left if op in (">", "<=") else bisect_right
    if reused:
        stops = {v: locate(keys, v) for v in cuts}
        positions = list(map(stops.__getitem__, column))
    else:
        positions = list(map(locate, repeat(keys), column))
    if op in ("<", "<="):
        keys.reverse()
        positions = list(map(sub, repeat(len(keys)), positions))
    order = list(map(index.__getitem__, keys))

    def ranged(channel):
        data = emit(channel)
        partial = list(accumulate(map(data.__getitem__, order), initial=0))
        return map(partial.__getitem__, positions)

    return ranged


def _build(rows, outgoing, children, factors, atoms, referenced):
    fields = {a for a, op, _ in children if op != "*"}
    if outgoing is not None:
        fields.add(outgoing)
    copies = None
    if referenced and any(factors):
        rows, copies = _compact(rows, fields | referenced)
    index, before, width, views, after = _layout(rows, outgoing, fields)

    # A subtree sends just one vector for all terms with identical factors
    # inside it. Projection zero is the empty product, hence the count.
    recipes = {}
    channels = []
    for sig in zip(factors, *(child[1] for _, _, child in children)):
        channels.append(recipes.setdefault(sig, len(recipes)))
    recipes = tuple(recipes)

    def local(key):
        if not key:
            return _reduce(1 if copies is None else copies, before, len(rows))
        stream = _product_stream(key, atoms, rows)
        if copies is not None:
            stream = map(mul, stream, copies)
        return _reduce(stream, before, len(rows))

    sources = [local]
    for a, op, child in children:
        sources.append(_link(child, op, views.get(a)))
    readers = tuple(_reuse(fn, keys) for fn, keys in zip(sources, zip(*recipes)))

    def emit(channel, target=after):
        scale = 1
        values = None
        for read, key in zip(readers, recipes[channel]):
            part = read(key)
            if type(part) is int:
                scale *= part
            else:
                values = part if values is None else map(mul, values, part)
        if values is None:
            values = _reduce(scale, target, width)
            return [values] * width if type(values) is int else values
        values = _reduce(values, target, width)
        if scale != 1:
            return list(map(mul, repeat(scale), values))
        return values if type(values) is list else list(values)

    return index, channels, emit, after


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    atoms = {}
    referenced = [set() for _ in tables]
    terms = _expand(_annotate(expr, referenced), atoms)
    atoms = tuple(atoms)
    constant = terms.pop((), 0)
    factors = [[()] for _ in tables]
    for term in terms:
        local = [()] * len(tables)
        for k in term:
            local[atoms[k][0]] += (k,)
        for parts, key in zip(factors, local):
            parts.append(key)

    pending = [[] for _ in tables]
    for i in reversed(range(1, len(tables))):
        p, a, op, b = edges[i - 1]
        child = _build(tables[i], None if op == "*" else b, pending.pop(),
                       factors[i], atoms, referenced[i])
        pending[p].append((a, op, child))
    index, channels, emit, _ = _build(tables[0], group, pending.pop(),
                                      factors[0], atoms, referenced[0])
    counts = emit(0)
    if not terms:
        return tuple(sorted((k, c, constant * c) for k, c in zip(index, counts) if c))
    if not any(counts):
        return ()
    totals = list(map(mul, repeat(constant), counts)) if constant else None
    for channel, coefficient in zip(channels[1:], terms.values()):
        values = emit(channel)
        if totals is None:
            totals = values if coefficient == 1 else list(map(mul, repeat(coefficient), values))
        elif coefficient == 1:
            totals = list(map(add, totals, values))
        elif coefficient == -1:
            totals = list(map(sub, totals, values))
        else:
            totals = list(map(add, totals, map(mul, repeat(coefficient), values)))
    return tuple(sorted((k, c, v) for k, c, v in zip(index, counts, totals) if c))

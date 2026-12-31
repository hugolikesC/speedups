"""Scalar sum of integer expressions over comparison trees."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, sub


def _annotate(expr):
    """Retain whole formulas local to one row. Mark mixed operands for expansion."""
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        return 1 << a, expr
    left = _annotate(a)
    right = _annotate(b)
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
    """Collect equal products by sorted local factor IDs, including multiplicities."""
    mask, body = node
    if not mask:
        return {(): body} if body else {}
    if not mask & (mask - 1):
        k = atoms.setdefault((mask.bit_length() - 1, body), len(atoms))
        return {(k,): 1}
    op, a, b = body
    left = _expand(a, atoms)
    if op is mul and not left:
        return {}
    right = _expand(b, atoms)
    if op is mul:
        out = {}
        for u, x in left.items():
            for v, y in right.items():
                key = tuple(sorted(u + v))
                out[key] = out.get(key, 0) + x * y
    else:
        out = left
        for key, value in right.items():
            out[key] = op(out.get(key, 0), value)
    return {key: value for key, value in out.items() if value}


def _stream(body, rows):
    if type(body) is int:
        return repeat(body, len(rows))
    op, a, b = body
    if op == "col":
        return map(itemgetter(b), rows)
    if op is mul and a == b:
        return map(pow, _stream(a, rows), repeat(2))
    return map(op, _stream(a, rows), _stream(b, rows))


def _product(key, atoms, rows):
    if len(key) == 1:
        return _stream(atoms[key[0]][1], rows)
    out = None
    i = 0
    while i < len(key):
        j = i + 1
        while j < len(key) and key[j] == key[i]:
            j += 1
        part = _stream(atoms[key[i]][1], rows)
        if j > i + 1:
            part = map(pow, part, repeat(j - i))
        out = part if out is None else map(mul, out, part)
        i = j
    return out


def _fields(body, fields):
    if type(body) is int:
        return
    op, a, b = body
    if op == "col":
        fields.add(b)
    else:
        _fields(a, fields)
        _fields(b, fields)


def _compact(rows, fields, local, atoms):
    """Collapse only fully equal projections. Sampling merely selects the path."""
    if len(rows) < 64:
        return rows, None
    for atom in {k for key in local for k in key}:
        _fields(atoms[atom][1], fields)
    if len(fields) == 4:
        if len(set(rows[:64])) > 16:
            return rows, None
        counts = Counter(rows)
        return tuple(counts), list(counts.values())
    project = itemgetter(*sorted(fields))
    if len(set(map(project, rows[:64]))) > 16:
        return rows, None
    ids, reps, copies = {}, [], []
    for row in rows:
        pos = ids.setdefault(project(row), len(reps))
        if pos == len(reps):
            reps.append(row)
            copies.append(1)
        else:
            copies[pos] += 1
    return reps, copies


def _reuse(read, requests):
    """Materialize only a repeated stream. Retire it on the final read."""
    if len(requests) < 2 or len(set(requests)) == len(requests):
        return read
    uses = Counter(requests)
    saved = {}

    def get(key):
        if uses[key] == 1:
            if key in saved:
                return saved.pop(key)
            return read(key)
        uses[key] -= 1
        if key not in saved:
            values = read(key)
            saved[key] = values if type(values) in (int, list) else list(values)
        return saved[key]

    return get


def _group(values, size, positions):
    if positions is None:
        return list(values)
    if size == 1:
        return [sum(values)]
    sums = [0] * size
    for i, v in zip(positions, values):
        sums[i] += v
    return sums


def _lookup(op, column, keys, sums):
    """One channel with child keys already ordered. None means unit weights."""
    boundary = bisect_left if op in (">", "<=") else bisect_right
    stops = map(boundary, repeat(keys), column)
    if sums is None:
        prefix = stops
        total = len(keys)
    else:
        prefix = map(sums.__getitem__, stops)
        total = sums[-1]
    if op in ("<", "<="):
        return map(sub, repeat(total), prefix)
    return prefix


def _single(op, column, rows, b, emit):
    """Bypass position arrays for one child projection."""
    def read(channel):
        values = emit(channel)
        if type(values) is int:
            if not values:
                return 0
            keys = map(itemgetter(b), rows)
            if op not in ("==", "!="):
                hits = _lookup(op, column, sorted(keys), None)
                return hits if values == 1 else map(mul, repeat(values), hits)
            if len(column) <= 3:
                hits = map(list(keys).count, column)
                if op == "!=":
                    hits = map(sub, repeat(len(rows)), hits)
                return hits if values == 1 else map(mul, repeat(values), hits)
            sums = Counter(keys)
            if values != 1:
                sums = {key: v * values for key, v in sums.items()}
        else:
            sums = {}
            for row, weight in zip(rows, values):
                if weight:
                    k = row[b]
                    sums[k] = sums.get(k, 0) + weight
            if not sums:
                return 0
        if op == "==":
            return map(sums.get, column, repeat(0))
        if op == "!=":
            return map(sub, repeat(sum(sums.values())), map(sums.get, column, repeat(0)))
        keys = sorted(sums)
        prefix = list(accumulate(map(sums.__getitem__, keys), initial=0))
        return _lookup(op, column, keys, prefix)
    return read


def _bands(op, column, cuts, rows, b, emit):
    """Bin a wide child table by the first parent threshold it satisfies."""
    locate = bisect_left if op in (">=", "<") else bisect_right
    starts = list(map(locate, repeat(cuts), map(itemgetter(b), rows)))
    size = len(cuts)
    if op in ("<", "<="):
        starts = list(map(sub, repeat(size), starts))
        cuts.reverse()
    if min(starts) == size:
        return None
    rank = {key: i for i, key in enumerate(cuts)}
    positions = list(map(rank.__getitem__, column))

    def read(channel):
        values = emit(channel)
        if type(values) is int:
            if not values:
                return 0
            values = repeat(values)
        # The final slot holds keys that satisfy no threshold.
        partial = list(accumulate(_group(values, size + 1, starts)))
        return map(partial.__getitem__, positions)
    return read


def _link(op, column, b, child):
    """Make one comparison plan shared by all requested child projections."""
    rows, channels, width, emit = child
    if op not in ("==", "!="):
        if 4 * len(column) <= len(rows) or (len(column) >= 64 and len(set(column[:64])) <= 16):
            cuts = sorted(set(column))
            if 4 * len(cuts) <= len(rows):
                return _bands(op, column, cuts, rows, b, emit)
    if width == 1:
        return _single(op, column, rows, b, emit)

    index = {}
    scatter = [index.setdefault(row[b], len(index)) for row in rows]
    size = len(index)
    if size == len(rows):
        scatter = None

    def data(channel):
        values = emit(channel)
        if type(values) is int:
            if not values:
                return None
            values = repeat(values, len(rows))
        return _group(values, size, scatter)

    if op in ("==", "!="):
        positions = list(map(index.get, column, repeat(-1)))
        if op == "==" and max(positions) < 0:
            return None

        def exact(channel):
            grouped = data(channel)
            if grouped is None:
                return 0
            grouped.append(0)
            aligned = map(grouped.__getitem__, positions)
            if op == "!=":
                return map(sub, repeat(sum(grouped)), aligned)
            return aligned
        return exact

    keys = sorted(index)
    order = list(map(index.__getitem__, keys))
    boundary = bisect_left if op in (">", "<=") else bisect_right
    stops = list(map(boundary, repeat(keys), column))
    if op in ("<", "<="):
        order.reverse()
        stops = list(map(sub, repeat(size), stops))
    if max(stops) == 0:
        return None

    def ordered(channel):
        grouped = data(channel)
        if grouped is None:
            return 0
        partial = list(accumulate(map(grouped.__getitem__, order), initial=0))
        return map(partial.__getitem__, stops)
    return ordered


def _node(rows, incoming, children, factors, atoms):
    """Assign the same channel to products with the same subtree factors."""
    copies = None
    if len(rows) >= 64 and (children or any(factors)):
        fields = {a for a, _, _, _ in children}
        if incoming is not None:
            fields.add(incoming)
        rows, copies = _compact(rows, fields, factors, atoms)

    def local(key):
        if not key:
            return 1 if copies is None else copies
        part = _product(key, atoms, rows)
        return part if copies is None else map(mul, part, copies)

    if len(factors) == 1:
        # There is exactly one term left in the entire query. Its vectors
        # have one consumer each, so they may flow through without IDs.
        values = local(factors[0])
        columns = {}
        for a, op, b, child in children:
            if a not in columns:
                columns[a] = list(map(itemgetter(a), rows))
            read = _link(op, columns[a], b, child)
            if read is None:
                return None
            part = read(0)
            if type(part) is int:
                if not part:
                    return None
                values = values * part if type(values) is int else map(mul, values, repeat(part))
            elif type(values) is int:
                values = part if values == 1 else map(mul, repeat(values), part)
            else:
                values = map(mul, values, part)
        return rows, (0,), 1, lambda channel: values

    if not children:
        ids = {}
        channels = [ids.setdefault(key, len(ids)) for key in factors]
        keys = tuple(ids)

        def leaf(channel):
            return local(keys[channel])
        return rows, channels, len(keys), leaf

    ids = {}
    channels = []
    for recipe in zip(factors, *(child[1] for _, _, _, child in children)):
        channels.append(ids.setdefault(recipe, len(ids)))
    recipes = tuple(ids)
    columns = {}
    sources = [local]
    for a, op, b, child in children:
        if a not in columns:
            columns[a] = list(map(itemgetter(a), rows))
        read = _link(op, columns[a], b, child)
        if read is None:
            return None
        sources.append(read)
    if len(recipes) > 1:
        sources = [_reuse(read, keys) for read, keys in zip(sources, zip(*recipes))]

    def emit(channel):
        scale = 1
        values = None
        for read, key in zip(sources, recipes[channel]):
            part = read(key)
            if type(part) is int:
                if part == 0:
                    return 0
                scale *= part
            else:
                values = part if values is None else map(mul, values, part)
        if values is None:
            return scale
        return values if scale == 1 else map(mul, repeat(scale), values)

    return rows, channels, len(recipes), emit


_REVERSE = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}


def _path(nodes, edges, factors):
    """Move the scalar root to the lowest ancestor of all varying factors."""
    root = nodes[0]
    if len(factors[root]) == 1:
        active = {i for i in nodes if factors[i][0]}
    else:
        active = {i for i, keys in factors.items() if keys.count(keys[0]) != len(keys)}
    if not active or root in active:
        return None
    # Parents have smaller original indices. At a merge, identical ancestors
    # occupy one set entry, so a sole remaining entry identifies the ancestor.
    for i in reversed(nodes):
        if i in active:
            if len(active) == 1:
                break
            active.remove(i)
            active.add(edges[i - 1][0])
    if i == root:
        return None

    # Along this path the old root side has one projection per edge. Each
    # reversal must swap both columns and the direction of its comparison.
    path = {i: None}
    while i != root:
        p, a, op, b = edges[i - 1]
        path[p] = (i, b, _REVERSE[op], a)
        i = p
    return path


def _component(tables, edges, nodes, terms, atoms):
    """One scalar per distinct projection. No grouping key at the root."""
    root = nodes[0]
    if len(nodes) == 1:
        rows = tables[root]
        answers = {}
        for term in terms:
            k = term[root]
            if k not in answers:
                answers[k] = len(rows) if not k else sum(_product(k, atoms, rows))
        return [answers[term[root]] for term in terms]

    factors = {i: tuple(key[i] for key in terms) for i in nodes}
    path = _path(nodes, edges, factors) if len(tables[root]) >= 64 else None
    if path:
        root = next(iter(path))
        nodes = [*path, *(i for i in nodes if i not in path)]
    pending = {i: [] for i in nodes}
    for i in reversed(nodes):
        if i != root:
            p, a, op, b = path[i] if path and i in path else edges[i - 1]
        child = _node(tables[i], None if i == root else b, pending.pop(i),
                      factors[i], atoms)
        if child is None:
            return None
        if i != root:
            pending[p].append((a, op, b, child))
    rows, channels, width, emit = child
    answers = []
    for k in range(width):
        values = emit(k)
        answers.append(values * len(rows) if type(values) is int else sum(values))
    return [answers[k] for k in channels]


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    tree = _annotate(expr)
    if not edges:
        if not tree[0]:
            return len(tables[0]) * tree[1]
        return sum(_stream(tree[1], tables[0]))

    atoms = {}
    polynomial = _expand(tree, atoms)
    if not polynomial:
        return 0
    atoms = tuple(atoms)
    terms = {}
    for key, coefficient in polynomial.items():
        parts = [()] * len(tables)
        for k in key:
            parts[atoms[k][0]] += (k,)
        terms[tuple(parts)] = coefficient

    # A wildcard separates independent components, even when the formula
    # references rows from both. Each monomial factors across this cut.
    components = [[0]]
    membership = [0]
    for i, (parent, _, op, _) in enumerate(edges, 1):
        if op == "*":
            membership.append(len(components))
            components.append([i])
        else:
            group = membership[parent]
            membership.append(group)
            components[group].append(i)
    if len(components) > 1:
        components.sort(key=lambda nodes: sum(len(tables[i]) for i in nodes))

    for j, nodes in enumerate(components):
        answers = _component(tables, edges, nodes, terms, atoms)
        if answers is None:
            return 0
        if j + 1 == len(components):
            return sum(map(mul, terms.values(), answers))

        # Erase the solved factors and merge equal remaining monomials. A
        # zero scalar can remove a term before later components are planned.
        reduced = {}
        for (key, coefficient), value in zip(terms.items(), answers):
            if value:
                remaining = list(key)
                for i in nodes:
                    remaining[i] = ()
                rest = tuple(remaining)
                reduced[rest] = reduced.get(rest, 0) + coefficient * value
        terms = {k: v for k, v in reduced.items() if v}
        if not terms:
            return 0

"""Scalar sums of integer polynomials on tree-shaped joins."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_FIELD = {1: 0, 256: 1, 65536: 2, 16777216: 3}
_BLOCK = 0xFFFFFFFF


class _Empty(Exception):
    """A required branch has no matches or contributes zero to every term."""


def _add(terms, key, value):
    value += terms.get(key, 0)
    if value:
        terms[key] = value
    else:
        terms.pop(key, None)


def _polynomial(expr, aliases):
    # A byte per exponent suffices for at most 48 leaves. Equality joins
    # let both sides of a key refer to the same field on every valid match.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        field = 4 * a + b
        return {1 << (8 * aliases.get(field, field)): 1}
    left = _polynomial(a, aliases)
    if op == "*" and not left:
        return {}
    right = _polynomial(b, aliases)
    if op == "*":
        result = {}
        for k, x in left.items():
            for j, y in right.items():
                _add(result, k + j, x * y)
        return result
    sign = 1 if op == "+" else -1
    for k, y in right.items():
        _add(left, k, sign * y)
    return left


def _times(values, other):
    # None denotes a factor of one per physical row.
    if values is None:
        return other
    if other is None:
        return values
    return map(mul, values, other)


def _local(rows, powers, values=None):
    if not powers:
        return values
    single = _FIELD.get(powers)
    if single is not None:
        return _times(values, map(itemgetter(single), rows))
    for field, exponent in enumerate(powers.to_bytes(4, "little")):
        if exponent:
            column = map(itemgetter(field), rows)
            if exponent > 1:
                column = map(pow, column, repeat(exponent))
            values = _times(values, column)
    return values


def _broadcast(size, count):
    def fold(values):
        total = count if values is None else sum(values)
        return None if total == 1 else [total] * size
    return fold


def _stops(keys, ordered, op):
    """Count the compatible prefix, reversing the child for a suffix."""
    cut = bisect_right if op in ("<", ">=") else bisect_left
    compact = len(keys) >= 64 and len(set(keys[:32])) <= 16
    queries = dict.fromkeys(keys) if compact else keys
    ranks = map(cut, repeat(ordered), queries)
    if op in ("<", "<="):
        ranks = map(sub, repeat(len(ordered)), ranks)
    if compact:
        ranks = map(dict(zip(queries, ranks)).__getitem__, keys)
    return list(ranks)


def _lookup(totals, keys, complement):
    values = map(totals.get, keys, repeat(0))
    if complement:
        return map(sub, repeat(sum(totals.values())), values)
    return values


def _by_key(keys, rows, b, complement):
    """One reduction needs no reusable slot numbers or alignment arrays."""
    def fold(values):
        if values is None:
            totals = Counter(map(itemgetter(b), rows))
        else:
            totals = {}
            for row, value in zip(rows, values):
                key = row[b]
                totals[key] = totals.get(key, 0) + value
        return _lookup(totals, keys, complement)
    return fold


def _indexed(keys, rows, b, complement):
    """Several reductions reuse a compact mapping into parent buckets."""
    ids = {}
    picks = [ids.setdefault(key, len(ids)) for key in keys]
    size = len(ids)
    if complement:
        slots = [ids.get(row[b], size) for row in rows]
        if slots[0] == size and slots.count(size) == len(slots):
            return rows, _broadcast(len(keys), len(rows))
        size += 1
    else:
        live, slots = [], []
        for row in rows:
            slot = ids.get(row[b])
            if slot is not None:
                live.append(row)
                slots.append(slot)
        if not live:
            raise _Empty
        if len(slots) == size and len(set(slots)) == size:
            # Every parent key has exactly one row. Restore key order once
            # so each subsequent projection can omit its bucket additions.
            aligned = [None] * size
            for slot, row in zip(slots, live):
                aligned[slot] = row

            def unique(values):
                if values is None or len(picks) == size:
                    return values
                if type(values) is not list:
                    values = list(values)
                return map(values.__getitem__, picks)
            return aligned, unique
        rows = live

    def fold(values):
        totals = [0] * size
        if values is None:
            for slot in slots:
                totals[slot] += 1
        else:
            for slot, value in zip(slots, values):
                totals[slot] += value
        if complement:
            whole = sum(totals)
            totals = [whole - value for value in totals]
        return map(totals.__getitem__, picks)
    return rows, fold


def _route(keys, rows, op, b, once, count_only):
    """Plan a projection from this child's records onto its parent's rows."""
    if keys[0] == keys[-1] and keys.count(keys[0]) == len(keys):
        test, bound = _TEST[op], keys[0]
        live = [row for row in rows if test(bound, row[b])]
        if not live:
            raise _Empty
        return live, _broadcast(len(keys), len(live))
    if op in ("==", "!="):
        if once:
            return rows, _by_key(keys, rows, b, op == "!=")
        return _indexed(keys, rows, b, op == "!=")

    column = itemgetter(b)
    if count_only:
        stops = _stops(keys, sorted(map(column, rows)), op)
        if not any(stops):
            raise _Empty
        return rows, lambda values: stops
    live = sorted(rows, key=column)
    stops = _stops(keys, tuple(map(column, live)), op)
    last = max(stops)
    if not last:
        raise _Empty
    if op in ("<", "<="):
        live.reverse()
    del live[last:]
    if stops[0] == last and stops.count(last) == len(stops):
        return live, _broadcast(len(keys), last)

    def fold(values):
        if values is None:
            return stops
        prefix = list(accumulate(values, initial=0))
        return map(prefix.__getitem__, stops)
    return live, fold


def _shared(mask, uses, evaluate, fold):
    """Cache a row vector only between its first and last consumer."""
    saved = {}

    def project(key):
        part = key & mask
        uses[part] -= 1
        if part in saved:
            return saved[part] if uses[part] else saved.pop(part)
        values = fold(evaluate(part))
        if uses[part]:
            if values is not None and type(values) is not list:
                values = list(values)
            saved[part] = values
        return values
    return project


def _prepare(i, rows, keys, tables, children, masks):
    """Each distinct key reaches this function's evaluator exactly once."""
    shift = 32 * i
    fixed = None
    varying = []
    columns = {}
    first = next(iter(keys))
    common = (first >> shift) & _BLOCK
    if len(keys) == 1 or not common or any((k >> shift) & _BLOCK != common for k in keys):
        common = 0
    else:
        fixed = _local(rows, common)
    for j, a, op, b in children[i]:
        mask = masks[j]
        if len(keys) == 1:
            parts = (first & mask,)
        else:
            parts = Counter(key & mask for key in keys)
        once = len(parts) == 1
        count_only = once and not children[j] and not next(iter(parts))
        if a not in columns:
            columns[a] = tuple(map(itemgetter(a), rows))
        live, fold = _route(columns[a], tables[j], op, b, once, count_only)
        if count_only:
            fixed = _times(fixed, fold(None))
        else:
            evaluate = _prepare(j, live, parts, tables, children, masks)
            if once:
                fixed = _times(fixed, fold(evaluate(next(iter(parts)))))
            else:
                varying.append(_shared(mask, parts, evaluate, fold))

    # Local and child factors common to all terms are combined once. A zero
    # here must hold on every row, not merely after summing signed values.
    if len(keys) > 1 and fixed is not None:
        if type(fixed) is not list:
            fixed = list(fixed)
        if not any(fixed):
            raise _Empty

    def evaluate(key):
        values = fixed
        for project in varying:
            values = _times(values, project(key))
        return values if common else _local(rows, (key >> shift) & _BLOCK, values)
    return evaluate


def _moment(i, rows, evaluate, key):
    values = evaluate(key) if evaluate else _local(rows, key >> (32 * i))
    return len(rows) if values is None else sum(values)


def _run(tables, children, masks, roots, terms):
    for pos, root in enumerate(roots):
        # A single remaining monomial needs only a running product.
        if len(terms) == 1:
            key, total = next(iter(terms.items()))
            for i in roots[pos:]:
                part = key & masks[i]
                rows = tables[i]
                if children[i]:
                    evaluate = _prepare(i, rows, (part,), tables, children, masks)
                else:
                    evaluate = None
                total *= _moment(i, rows, evaluate, part)
                if not total:
                    return 0
            return total
        rows = tables[root]
        mask = masks[root]
        last = root == roots[-1]
        keys = terms if last else {key & mask for key in terms}
        if children[root]:
            evaluate = _prepare(root, rows, keys, tables, children, masks)
        else:
            evaluate = None
        if last:
            return sum(coeff * _moment(root, rows, evaluate, key) for key, coeff in terms.items())
        sums = {key: _moment(root, rows, evaluate, key) for key in keys}
        reduced = {}
        for key, coeff in terms.items():
            part = key & mask
            _add(reduced, key ^ part, coeff * sums[part])
        if not reduced:
            return 0
        terms = reduced


def solve(tables, edges, expr):
    """Sum the expression over all compatible selections of physical rows."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        if type(expr) is int:
            return expr * len(tables[0])
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    aliases = {}
    children = [[] for _ in tables]
    roots = [0]
    masks = [_BLOCK << (32 * i) for i in range(len(tables))]
    costs = list(map(len, tables))
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            roots.append(i)
        else:
            children[p].append((i, a, op, b))
            if op == "==":
                field = 4 * p + a
                aliases[4 * i + b] = aliases.get(field, field)
    terms = _polynomial(expr, aliases)
    if not terms:
        return 0
    for i in range(len(edges), 0, -1):
        p, _, op, _ = edges[i - 1]
        if op != "*":
            masks[p] |= masks[i]
            costs[p] += costs[i]
    if len(roots) > 1:
        roots.sort(key=lambda i: (bool(children[i]), costs[i]))
    try:
        return _run(tables, children, masks, roots, terms)
    except _Empty:
        return 0

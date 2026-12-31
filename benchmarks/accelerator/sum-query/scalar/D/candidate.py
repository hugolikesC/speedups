"""Demand-driven scalar sums on comparison trees, adapted from BH."""

from bisect import bisect_left, bisect_right
from collections import Counter
from functools import lru_cache
from itertools import accumulate, compress, repeat
from math import prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_OP = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_WORD = (1 << 32) - 1


def _terms(expr, tables):
    # One byte per exponent. A 95-node expression has at most 48 leaves,
    # so adding codes for a product cannot carry into another exponent.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            n = tables[a][0][b]
            return {0: n} if n else {}
        return {1 << (32 * a + 8 * b): 1}
    lhs = _terms(a, tables)
    if op == "*":
        if not lhs:
            return {}
        rhs = _terms(b, tables)
        if len(lhs) == 1:
            (x, c), = lhs.items()
            return {x + y: c * d for y, d in rhs.items()}
        out = {}
        for y, d in rhs.items():
            for x, c in lhs.items():
                key = x + y
                out[key] = out.get(key, 0) + c * d
        return {k: v for k, v in out.items() if v}
    sign = 1 if op == "+" else -1
    for key, c in _terms(b, tables).items():
        value = lhs.get(key, 0) + sign * c
        if value:
            lhs[key] = value
        else:
            del lhs[key]
    return lhs


def _fields(rows, local, weight=None):
    # None stands for one per physical row. Each iterator uses the same order.
    while local:
        col = ((local & -local).bit_length() - 1) // 8
        power = (local >> (8 * col)) & 255
        local -= power << (8 * col)
        field = map(itemgetter(col), rows)
        if power > 1:
            field = map(pow, field, repeat(power))
        weight = field if weight is None else map(mul, weight, field)
    return weight


def _polynomial_column(rows, parts):
    """Combine terms from one table into a stream of row weights."""
    result = None
    for power, coefficient in parts:
        if not power:
            term = repeat(coefficient, len(rows))
        else:
            term = _fields(rows, power)
            if coefficient == -1 and result is not None:
                result = map(sub, result, term)
                continue
            if coefficient != 1:
                term = map(mul, term, repeat(coefficient))
        result = term if result is None else map(add, result, term)
    return result


def _by_key(rows, parents, a, op, b, values):
    # One use does not justify building a second map of numerical slots.
    if values is None:
        bins = Counter(map(itemgetter(b), rows))
    else:
        bins = {}
        for row, value in zip(rows, values):
            key = row[b]
            bins[key] = bins.get(key, 0) + value
    get = bins.get
    if op == "==":
        return [get(row[a], 0) for row in parents]
    total = sum(bins.values())
    return [total - get(row[a], 0) for row in parents]


def _indexed(rows, parents, a, op, b):
    # Share the indexing pass when different powers use the same edge.
    bins = {}
    slots = [bins.setdefault(row[b], len(bins)) for row in rows]
    width = len(bins)
    index = [bins.get(row[a], width) for row in parents]
    n = len(rows)
    if width == n:
        slots = None

    def project(values):
        if slots is None:
            totals = list(values) if values is not None else [1] * n
        else:
            totals = [0] * width
            if values is None:
                values = repeat(1, n)
            for k, value in zip(slots, values):
                totals[k] += value
        totals.append(0)
        if op == "!=":
            totals = list(map(sub, repeat(sum(totals)), totals))
        return list(map(totals.__getitem__, index))

    return project


def _cuts(keys, parents, a, op):
    # keys are ascending. Smaller parents need suffixes, so the corresponding
    # rows will run in reverse order when accumulating those messages.
    find = bisect_right if op in ("<", ">=") else bisect_left
    if op in ("<", "<="):
        n = len(keys)
        return [n - find(keys, row[a]) for row in parents]
    return [find(keys, row[a]) for row in parents]


def _prefix(cuts, values):
    if values is None:
        return cuts
    sums = list(accumulate(values, initial=0))
    return list(map(sums.__getitem__, cuts))


def _collapse(rows, fields, edges, children, op, b):
    # Only merge rows identical in all predicate fields and live columns.
    live = {j for j in range(4) if (fields >> (8 * j)) & 255}
    live.update(edges[j][1] for j in children)
    if op != "*":
        live.add(b)
    if not live:
        return rows, None
    first = min(live)
    pick = itemgetter(*(j if j in live else first for j in range(4)))
    probe = rows[::len(rows) // 48][:48]
    if len(set(map(pick, probe))) > 24:
        return rows, None
    counts = Counter(rows if len(live) == 4 else map(pick, rows))
    if 2 * len(counts) > len(rows):
        return rows, None
    return tuple(counts), counts


def _build(i, codes, parents, tables, edges, children, masks, folded=None):
    """Return a single message, or a function of the requested subtree code.

    None here means a factor common to all requested terms vanishes.
    """
    rows = tables[i]
    kids = children[i]
    _, a, op, b = edges[i]
    one = len(codes) == 1
    shift = 32 * i
    local = (next(iter(codes)) >> shift) & _WORD
    ordered = op not in ("*", "==", "!=")
    if one and not kids and not local:
        if op == "*":
            return len(rows)
        if ordered:
            return _cuts(sorted(map(itemgetter(b), rows)), parents, a, op)
        return _by_key(rows, parents, a, op, b, None)

    if op == "==" and len(rows) > 8 * len(parents) and (kids or not one):
        possible = set(map(itemgetter(a), parents))
        rows = [r for r in rows if r[b] in possible]
        if not rows:
            return None
    counts = None
    if len(rows) >= 256 and (kids or not one):
        fields = local
        for code in codes:
            fields |= (code >> shift) & _WORD
        rows, counts = _collapse(rows, fields, edges, kids, op, b)

    if ordered:
        rowkey = itemgetter(b)
        rows = sorted(rows, key=rowkey)
        cuts = _cuts(list(map(rowkey, rows)), parents, a, op)
        limit = max(cuts)
        if not limit:
            return None
        if op in ("<", "<="):
            rows.reverse()
        if limit < len(rows):
            del rows[limit:]

    fixed = None if counts is None else list(map(counts.__getitem__, rows))
    pending = []
    for j in kids:
        mask = masks[j]
        wanted = {code & mask for code in codes}
        if len(wanted) > 1:
            pending.append((j, mask, wanted))
            continue
        # The same signed factor occurs in every term. No count pass.
        child = _build(j, wanted, rows, tables, edges, children, masks, folded)
        if child is None or not any(child):
            return None
        fixed = child if fixed is None else map(mul, fixed, child)

    if one:
        if folded is not None and i == folded[0]:
            values = _polynomial_column(rows, folded[1])
            if fixed is not None:
                values = map(mul, fixed, values)
        else:
            values = _fields(rows, local, fixed)
        if op == "*":
            return len(rows) if values is None else sum(values)
        if ordered:
            return _prefix(cuts, values)
        return _by_key(rows, parents, a, op, b, values)

    # Reuse an identical local factor once, even when child powers vary.
    shared = local and all((code >> shift) & _WORD == local for code in codes)
    if shared:
        fixed = _fields(rows, local, fixed)
    if fixed is not None:
        if type(fixed) is not list:
            fixed = list(fixed)
        dead = fixed.count(0)
        if dead == len(rows):
            return None
        if 4 * dead >= len(rows):
            # All monomials vanish on these rows. For sorted comparisons,
            # each old cut becomes the number of survivors in that prefix.
            if ordered:
                offsets = list(accumulate(map(bool, fixed), initial=0))
                cuts = list(map(offsets.__getitem__, cuts))
            rows = list(compress(rows, fixed))
            fixed = list(filter(None, fixed))

    varying = []
    for j, mask, wanted in pending:
        child = _build(j, wanted, rows, tables, edges, children, masks)
        if child is None:
            return None
        if len(wanted) < len(codes):
            child = lru_cache(maxsize=2)(child)
        varying.append((mask, child))
    if op in ("==", "!="):
        project = _indexed(rows, parents, a, op, b)

    def moment(code):
        values = fixed
        if not shared:
            values = _fields(rows, (code >> shift) & _WORD, values)
        for mask, get in varying:
            vector = get(code & mask)
            values = vector if values is None else map(mul, values, vector)
        if op == "*":
            return len(rows) if values is None else sum(values)
        if ordered:
            return _prefix(cuts, values)
        return project(values)

    return moment


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    if (type(expr) is int or expr[0] == "col") and all(e[2] == "*" for e in edges):
        count = prod(map(len, tables))
        if type(expr) is int:
            return count * expr
        rows = tables[expr[1]]
        return (count // len(rows)) * sum(map(itemgetter(expr[2]), rows))

    incoming = [(0, 0, "*", 0), *edges]
    children = [[] for _ in tables]
    roots = [0]
    sizes = list(map(len, tables))
    if 1 in sizes:
        # A fixed endpoint turns a binary condition into a unary filter.
        tables = list(tables)
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op == "*" or (sizes[p] != 1 and sizes[i] != 1):
                continue
            test = _OP[op]
            if sizes[p] == 1:
                key = tables[p][0][a]
                j = i
                rows = [r for r in tables[i] if test(key, r[b])]
            else:
                key = tables[i][0][b]
                j = p
                rows = [r for r in tables[p] if test(r[a], key)]
            if not rows:
                return 0
            tables[j] = rows
            sizes[j] = len(rows)
            incoming[i] = incoming[0]

    terms = _terms(expr, tables)
    if not terms:
        return 0
    masks = [_WORD << (32 * i) for i in range(len(tables))]
    for i in range(len(tables) - 1, 0, -1):
        p, _, op, _ = incoming[i]
        if op == "*":
            roots.append(i)
        else:
            children[p].append(i)
            masks[p] |= masks[i]
            sizes[p] += sizes[i]

    # Each disconnected tree is a scalar functional on its local powers.
    # Combine terms as soon as their remaining powers agree.
    roots.sort(key=sizes.__getitem__)
    scale = 1
    for i in roots:
        mask = masks[i]
        codes = {k & mask for k in terms}
        single = len(codes) == 1
        if not children[i]:
            rows = tables[i]
            if single:
                power = next(iter(codes)) >> (32 * i)
                value = sum(_fields(rows, power)) if power else len(rows)
            else:
                sums = {k: sum(_fields(rows, k >> (32 * i))) if k else len(rows)
                        for k in codes}
        else:
            if not single and i == roots[-1]:
                # When just one table varies across terms, sum its signed
                # factors before joining. The union marks all live fields.
                first = next(iter(codes))
                diff = 0
                for code in codes:
                    diff |= first ^ code
                source = (diff.bit_length() - 1) // 32
                shift = 32 * source
                if diff & ((1 << shift) - 1) == 0:
                    parts = tuple(((key >> shift) & _WORD, c) for key, c in terms.items())
                    value = _build(i, (first | diff,), (), tables, incoming, children,
                                   masks, (source, parts))
                    return 0 if value is None else scale * value
            message = _build(i, codes, (), tables, incoming, children, masks)
            if message is None:
                return 0
            if single:
                value = message
            else:
                sums = {k: message(k) for k in sorted(codes)}
            del message

        if single:
            if not value:
                return 0
            # This component is identical in every surviving term. Its bits
            # are ignored by every remaining component mask.
            scale *= value
            continue
        if i == roots[-1]:
            return scale * sum(c * sums[k & mask] for k, c in terms.items())
        rest = {}
        for key, coefficient in terms.items():
            local = key & mask
            other = key ^ local
            rest[other] = rest.get(other, 0) + coefficient * sums[local]
        terms = {k: v for k, v in rest.items() if v}
        if not terms:
            return 0
    return scale * sum(terms.values())

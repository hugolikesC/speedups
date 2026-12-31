"""Sum integer formulas using table-local moments and optional projection counts."""

from collections import Counter
from itertools import repeat
from operator import itemgetter, mul


def _expand(expr):
    # One byte per exponent. At most 64 leaves means adding exponent
    # vectors cannot carry into the next byte.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {1 << (32 * x + 8 * y): 1}

    left = _expand(x)
    if op == "*" and not left:
        return {}
    right = _expand(y)
    if op == "*":
        out = {}
        for a, c in left.items():
            for b, d in right.items():
                key = a + b
                out[key] = out.get(key, 0) + c * d
        return {k: c for k, c in out.items() if c}

    sign = 1 if op == "+" else -1
    for key, value in right.items():
        c = left.get(key, 0) + sign * value
        if c:
            left[key] = c
        else:
            del left[key]
    return left


def _counts(rows, columns):
    """Attempt compression only when several short samples suggest repeats."""
    n = len(rows)
    pick = itemgetter(*columns) if len(columns) < 4 else None
    a, b = n // 3, 2 * n // 3
    sample = rows[:16] + rows[a:a + 16] + rows[b:b + 16] + rows[-16:]
    if len(set(map(pick, sample) if pick else sample)) > 56:
        return None

    # A misleading sample may send a nearly unique table here. Abandon
    # the attempt as soon as a twofold reduction becomes impossible.
    freq = Counter()
    for start in range(0, n, 1024):
        piece = rows[start:start + 1024]
        freq.update(map(pick, piece) if pick else piece)
        if len(freq) * 2 > n:
            return None
    return freq


def _moments(rows, needed):
    # Different powers with the same active fields share one projection.
    groups = {}
    uses = [0] * 4
    for key in needed:
        degrees = key.to_bytes(4, "little")
        columns = tuple(i for i, degree in enumerate(degrees) if degree)
        if len(needed) == 1 and len(columns) == 1 and degrees[columns[0]] == 1:
            return {0: len(rows), key: sum(map(itemgetter(columns[0]), rows))}
        for i in columns:
            uses[i] += 1
        groups.setdefault(columns, []).append((key, tuple(degrees[i] for i in columns)))

    # A monomial with no field from this table contributes once per row.
    sums = {0: len(rows)}
    cached = {}
    for columns, specs in groups.items():
        freq = None
        if len(rows) >= 128 and (len(specs) > 1 or sum(specs[0][1]) > 2):
            freq = _counts(rows, columns)

        if freq is None:
            # A field needed once can flow straight into the reduction.
            vectors = []
            for i in columns:
                if uses[i] == 1:
                    vectors.append(map(itemgetter(i), rows))
                else:
                    if i not in cached:
                        cached[i] = tuple(map(itemgetter(i), rows))
                    vectors.append(cached[i])
        elif len(columns) == 1:
            vectors = (tuple(freq),)
        else:
            vectors = tuple(tuple(map(itemgetter(i), freq)) for i in range(len(columns)))

        for key, degrees in specs:
            # Frequency values and projected columns follow the same key order.
            product = freq.values() if freq is not None else None
            for vector, degree in zip(vectors, degrees):
                if degree == 1:
                    factor = vector
                elif degree == 2 and type(vector) is tuple:
                    factor = map(mul, vector, vector)
                else:
                    factor = map(pow, vector, repeat(degree))
                product = factor if product is None else map(mul, product, factor)
            sums[key] = sum(product)
    return sums


def solve(tables, expr):
    """Integrate one table at a time, combining equal remaining monomials."""
    if not all(tables):
        return 0
    terms = _expand(expr)
    scale = 1
    for i in sorted(range(len(tables)), key=lambda j: len(tables[j])):
        if not terms:
            return 0
        shift = 32 * i
        needed = {(key >> shift) & 0xFFFFFFFF for key in terms}
        needed.discard(0)
        if not needed:
            scale *= len(tables[i])
            continue

        sums = _moments(tables[i], needed)
        reduced = {}
        for key, coefficient in terms.items():
            local = (key >> shift) & 0xFFFFFFFF
            rest = key - (local << shift)
            reduced[rest] = reduced.get(rest, 0) + coefficient * sums[local]
        terms = {k: c for k, c in reduced.items() if c}
    return scale * terms.get(0, 0)

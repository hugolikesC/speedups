"""Exact polynomial sums with table elimination and streamed prefix tries."""

from itertools import repeat
from math import prod
from operator import itemgetter, mul

try:
    from math import sumprod
except ImportError:
    def sumprod(left, right):
        return sum(map(mul, left, right))


def _only_choice(node, tables):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return tables[a][0][b]
    left = _only_choice(a, tables)
    right = _only_choice(b, tables)
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


def _expand(node, tables):
    # One byte per column exponent. At most 64 leaves can contribute
    # factors, so adding packed keys never carries between columns.
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (32 * a + 8 * b): 1}

    left = _expand(a, tables)
    if op == "*" and not left:
        return {}
    right = _expand(b, tables)
    if op != "*":
        for key, c in right.items():
            v = left.get(key, 0) + (c if op == "+" else -c)
            if v:
                left[key] = v
            else:
                del left[key]
        return left

    if not right:
        return {}
    if len(right) < len(left):
        left, right = right, left
    if len(left) == 1:
        key, c = next(iter(left.items()))
        if key == 0 and c == 1:
            return right
        return {key + k: c * v for k, v in right.items()}

    out = {}
    for x, a in left.items():
        for y, b in right.items():
            key = x + y
            out[key] = out.get(key, 0) + a * b
    return {k: c for k, c in out.items() if c}


def _power(column, exponent):
    if exponent == 1:
        return column
    if exponent == 2 and type(column) is tuple:
        return map(mul, column, column)
    return map(pow, column, repeat(exponent))


def _single(rows, word):
    """A lone monomial needs neither a trie nor a saved product vector."""
    prefix = None
    while word:
        shift = (word.bit_length() - 1) & ~7
        column = map(itemgetter(shift // 8), rows)
        tail = _power(column, word >> shift)
        word &= (1 << shift) - 1
        if prefix is None:
            prefix = tail
        elif not word:
            return sumprod(prefix, tail)
        else:
            prefix = map(mul, prefix, tail)
    return sum(prefix)


def _moments(rows, words):
    # Words are distinct nonconstant monomials in four columns.
    if len(words) == 1 or all(k in (1, 1 << 8, 1 << 16, 1 << 24) for k in words):
        return {k: _single(rows, k) for k in words}

    # Keep just the ends of power runs. Clearing the highest nonzero
    # byte removes the last column and exposes an earlier prefix.
    nodes = set()
    for word in words:
        while word and word not in nodes:
            nodes.add(word)
            shift = (word.bit_length() - 1) & ~7
            word &= (1 << shift) - 1

    # Sorted keys put parents first. For x*y^2 and x*y^5, the latter
    # extends x*y^2 by y^3. No nodes for powers 1, 3 or 4 are needed.
    latest = {}
    users = dict.fromkeys(words, 1)
    reads = [0] * 4
    plan = []
    for word in sorted(nodes):
        shift = (word.bit_length() - 1) & ~7
        unit = 1 << shift
        stem = word & (unit - 1)
        family = stem | unit
        parent = latest.get(family, stem)
        latest[family] = word
        if parent:
            users[parent] = users.get(parent, 0) + 1
        col = shift // 8
        reads[col] += 1
        plan.append((word, parent, col, (word - parent) >> shift))

    # Limit the number of saved values even with many shared prefixes.
    saved = sum(n > 1 for n in users.values()) + sum(n > 1 for n in reads)
    step = 65536 // max(1, saved)
    totals = dict.fromkeys(words, 0)
    for start in range(0, len(rows), step):
        block = rows[start:start + step]
        columns = [None] * 4
        for col, count in enumerate(reads):
            if count:
                values = map(itemgetter(col), block)
                columns[col] = tuple(values) if count > 1 else values
        prefixes = {}
        for word, parent, col, degree in plan:
            tail = _power(columns[col], degree)
            shared = users[word] > 1
            if not shared and word in totals:
                # Fuse the final multiplication with the reduction.
                totals[word] += sumprod(prefixes[parent], tail) if parent else sum(tail)
                continue
            values = map(mul, prefixes[parent], tail) if parent else tail
            prefixes[word] = tuple(values) if shared else values
            if word in totals:
                totals[word] += sum(prefixes[word])
    return totals


def solve(tables, expr):
    choices = prod(map(len, tables))
    if not choices:
        return 0
    if type(expr) is int:
        return choices * expr
    if choices == 1:
        return _only_choice(expr, tables)
    if expr[0] == "col":
        rows = tables[expr[1]]
        return (choices // len(rows)) * sum(map(itemgetter(expr[2]), rows))

    poly = _expand(expr, tables)
    scale = 1
    for i in range(len(tables) - 1, -1, -1):
        if not poly:
            return 0
        if len(poly) == 1:
            # No more terms can merge. Skip all remaining dictionaries.
            key, value = next(iter(poly.items()))
            for j in range(i + 1):
                word = key & 0xFFFFFFFF
                rows = tables[j]
                value *= _single(rows, word) if word else len(rows)
                if not value:
                    return 0
                key >>= 32
            return scale * value

        # Higher table indices have already disappeared. Replace each
        # local monomial by its sum, then merge equal remaining terms.
        rows = tables[i]
        shift = 32 * i
        words = {key >> shift for key in poly}
        words.discard(0)
        if not words:
            scale *= len(rows)
            continue
        moments = _moments(rows, words)
        moments[0] = len(rows)
        if not shift:
            return scale * sum(c * moments[k] for k, c in poly.items())
        mask = (1 << shift) - 1
        reduced = {}
        for key, coefficient in poly.items():
            rest = key & mask
            reduced[rest] = reduced.get(rest, 0) + coefficient * moments[key >> shift]
        poly = {k: c for k, c in reduced.items() if c}
    return scale * poly.get(0, 0)

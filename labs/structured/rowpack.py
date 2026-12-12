"""Lossless column metadata for ordered JSON object arrays, Python 3.10+.

Wire = ["rp1", mode, keys, schema, dictionary, rows]. Indices start at zero.

d  schema=[]; each row has exactly one cell per key.
s  schema lists unique ordered lists of key indices, most frequent first
   with ties in encounter order. Prefix each row with its schema index,
   then store its cells in the specified order.
o  schema is a string used only for an absent cell. All rows have full width.
m  schema lists optional key indices. Prefix a row with the integer whose
   bit i indicates that schema[i] is missing. Store only present cells.

dictionary=[] or [coded_key_indices, pool_of_strings]. Only for these keys,
an integer cell is an index in the string pool. Null stays null. Any other
JSON subtrees remain ordinary JSON. Arrays, object key order and types survive
a compact JSON serialization and parse with order-preserving implementations.

The encoder compares exact compact UTF-8 sizes of the applicable layouts
with no dictionary, a frequency-ranked pool and, when useful, a greedily
pruned pool. This is a bounded search over dictionary subsets. The wire has
fixed overhead. Tiny or highly heterogeneous tables can grow.
"""
from __future__ import annotations

import heapq
import json
import math
from collections import Counter


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _text(value):
    _require(type(value) is str, "JSON object keys and strings must be text")
    if not value.isascii():
        value.encode("utf-8")  # Reject lone surrogates.
    return value


def _cell(x, path=None):
    """Check and copy a finite JSON tree. Do not coerce keys or booleans."""
    t = type(x)
    if t is str:
        return _text(x)
    if x is None or t is bool or t is int:
        return x
    if t is float:
        _require(math.isfinite(x), "nonfinite float")
        return x
    _require(t is list or t is dict, "non-JSON cell")
    if path is None:
        path = set()
    tag = id(x)
    _require(tag not in path, "cyclic value")
    path.add(tag)
    if t is list:
        result = [_cell(v, path) for v in x]
    else:
        result = {_text(k): _cell(v, path) for k, v in x.items()}
    path.remove(tag)
    return result


def _size(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False).encode("utf-8"))


def _order(width, signatures):
    """Merge row key orders if their adjacency constraints are acyclic."""
    edges = [set() for _ in range(width)]
    degree = [0] * width
    for sig in signatures:
        for a, b in zip(sig, sig[1:]):
            if b not in edges[a]:
                edges[a].add(b)
                degree[b] += 1
    ready = [i for i, d in enumerate(degree) if d == 0]
    result = []
    while ready:
        a = heapq.heappop(ready)
        result.append(a)
        for b in edges[a]:
            degree[b] -= 1
            if not degree[b]:
                heapq.heappush(ready, b)
    return result if len(result) == width else None


def _pool(counts):
    # Stable tie order from first occurrence.
    pool = {}
    terms = {}
    savings = 0
    for word, n in counts.most_common():
        if n == 1:
            break
        length = _size(word)
        index = len(pool)
        hit = length - len(str(index))
        benefit = n * hit
        if benefit > length + 1:
            pool[word] = index
            terms[word] = hit, length + 1, benefit - length - 1
            savings += benefit
    return pool, savings, terms


def _dictionary(plan, ids, occurrences):
    """Compare no pool, full pool, and one greedy subset by exact byte cost.

    For nonempty ID and word lists, dictionary bytes above [] equal three
    plus one comma and the literal length for each ID and word. A column
    can therefore pay for itself poorly even when its word is frequent.
    """
    pool, savings, terms = plan
    if not pool:
        return 0, [], {}
    candidate = [ids, list(pool)]
    delta = _size(candidate) - 2 - savings
    best = (delta, candidate, pool) if delta < 0 else (0, [], {})
    if len(ids) == 1:
        return best
    maximum = len(str(ids[-1])) + 1
    if all(hit >= maximum and margin >= maximum * len(ids)
           for hit, _, margin in terms.values()):
        return best

    # A sparse histogram avoids constructing every absent cell. First discard
    # columns whose savings do not beat their ID. Charge a word for an ID
    # only when no other pooled word in that column shares the cost.
    by_column = {i: {} for i in ids}
    for i, word in occurrences():
        if word in pool:
            hits = by_column[i]
            hits[word] = hits.get(word, 0) + 1
    retained = Counter()
    exclusive = Counter()
    keep = {}
    for i, counts in by_column.items():
        cost = len(str(i)) + 1
        if sum(terms[w][0] * n for w, n in counts.items()) <= cost:
            continue
        if len(counts) == 1:
            exclusive[next(iter(counts))] += cost
        retained.update(counts)
        keep[i] = counts
    selected = Counter({w: retained[w] for w, (hit, cost, _) in terms.items()
                        if retained[w] * hit > cost + exclusive[w]})
    if not selected or (len(selected) == len(pool) and len(keep) == len(ids)):
        return best

    # Re-index after pruning. Shorter decimal IDs can change the result.
    smaller, saved, _ = _pool(selected)
    if smaller:
        active = [i for i, counts in keep.items() if any(w in smaller for w in counts)]
        candidate = [active, list(smaller)]
        delta = _size(candidate) - 2 - saved
        if delta < best[0]:
            return delta, candidate, smaller
    return best


def _strings(value, eligible):
    counts = Counter(x for row in value for k, x in row.items()
                     if k in eligible and x is not None)
    plan = _pool(counts)
    pool = plan[0]
    if not pool:
        return set(), plan
    coded = {k for row in value for k, x in row.items()
             if k in eligible and x in pool}
    return coded, plan


def _layouts(keys, signatures, freq, strings):
    """Yield (extra bytes, mode, key order, schema, per-signature row prefix).

    Subtract the common size of all present cells, row delimiters, keys,
    and an empty schema. The row prefix is an additional comma except on [].
    """
    if len(signatures) <= 1:
        yield 0, "d", keys, [], None
        return
    # ID width is nondecreasing. Swapping any inverted pair of frequencies
    # cannot increase the total prefix cost. Python's sort preserves ties.
    ranked = sorted(range(len(signatures)), key=freq.__getitem__, reverse=True)
    groups = [list(signatures[i]) for i in ranked]
    ids = [0] * len(ranked)
    extra = 0
    for rank, i in enumerate(ranked):
        ids[i] = rank
        extra += freq[i] * (len(str(rank)) + bool(signatures[i]))
    yield _size(groups) - 2 + extra, "s", keys, groups, ids

    order = _order(len(keys), signatures)
    if order is None:
        return
    merged = [keys[i] for i in order]
    sentinel = ""
    n = 0
    while sentinel in strings:
        sentinel = "~" if n == 0 else "~" + str(n)
        n += 1
    # All sentinels constructed above are unescaped ASCII.
    length = len(sentinel) + 2
    extra = sum(n * ((len(keys) - len(sig)) * (length + 1) - (not sig))
                for sig, n in zip(signatures, freq))
    yield length - 2 + extra, "o", merged, sentinel, None

    common = set(signatures[0])
    for sig in signatures[1:]:
        common.intersection_update(sig)
    # JSON integers through 2**53-1 also round-trip via IEEE binary64.
    if len(keys) - len(common) > 53:
        return
    optional = [i for i, col in enumerate(order) if col not in common]
    bit = {order[i]: 1 << b for b, i in enumerate(optional)}
    all_bits = (1 << len(optional)) - 1
    masks = [all_bits ^ sum(bit.get(col, 0) for col in sig)
             for sig in signatures]
    extra = sum(n * (len(str(mask)) + bool(sig))
                for sig, n, mask in zip(signatures, freq, masks))
    yield _size(optional) - 2 + extra, "m", merged, optional, masks


def _direct(value):
    """Return None on a schema change, otherwise bypass signature bookkeeping."""
    keys = [_text(k) for k in value[0]]
    width = len(keys)
    eligible = [True] * width
    rows = []
    for row in value:
        if type(row) is not dict or len(row) != width:
            return None
        cells = []
        for i, (k, x) in enumerate(row.items()):
            if type(k) is not str or k != keys[i]:
                return None
            t = type(x)
            if t is str:
                if not x.isascii():
                    x.encode("utf-8")
            elif x is not None:
                eligible[i] = False
                if t is float:
                    if not math.isfinite(x):
                        raise ValueError("nonfinite float")
                elif t is not int and t is not bool:
                    x = _cell(x)
            cells.append(x)
        rows.append(cells)
    dictionary = []
    positions = [i for i, ok in enumerate(eligible) if ok]
    if positions and len(rows) * len(positions) > 1:
        counts = Counter(cells[i] for cells in rows for i in positions
                         if cells[i] is not None)
        plan = _pool(counts)
        if plan[0]:
            ids = [i for i in positions if any(cells[i] in plan[0] for cells in rows)]
            _, dictionary, pool = _dictionary(
                plan, ids, lambda: ((i, cells[i]) for cells in rows for i in ids))
            if dictionary:
                for cells in rows:
                    for i in dictionary[0]:
                        cells[i] = pool.get(cells[i], cells[i])
    return ["rp1", "d", keys, [], dictionary, rows]


def encode(value):
    """Encode a list of plain JSON dicts. Raise ValueError on a bad shape."""
    _require(type(value) is list, "expected a list of objects")
    if value and type(value[0]) is dict:
        wire = _direct(value)
        if wire is not None:
            return wire
    return _encode_general(value)


def _encode_general(value):
    index = {}
    ineligible = set()
    strings = set()
    shape = {}
    row_ids = []
    freq = []
    for row in value:
        _require(type(row) is dict, "expected a list of objects")
        for k, x in row.items():
            if type(k) is not str or k not in index:
                index[_text(k)] = len(index)
            if type(x) is str:
                strings.add(x)
            elif x is not None:
                ineligible.add(k)
        sig = tuple(index[k] for k in row)
        i = shape.setdefault(sig, len(shape))
        if i == len(freq):
            freq.append(0)
        freq[i] += 1
        row_ids.append(i)
    keys = list(index)
    eligible = set(keys) - ineligible
    coded, plan = _strings(value, eligible)
    best = None
    previous = None
    for extra, mode, cols, schema, prefix in _layouts(keys, list(shape), freq, strings):
        if previous is not cols:
            # Both optional layouts use the same merged order.
            previous = cols
            ids = [i for i, k in enumerate(cols) if k in coded]

            def occurrences():
                lookup = {cols[i]: i for i in ids}
                return ((lookup[k], x) for row in value for k, x in row.items()
                        if k in lookup)

            delta, dictionary, pool = _dictionary(plan, ids, occurrences)
        extra += delta
        if best is None or extra < best:
            best = extra
            chosen = mode, cols, schema, prefix, dictionary, pool

    mode, cols, schema, prefix, dictionary, pool = chosen
    coded = {cols[i] for i in dictionary[0]} if dictionary else set()
    rows = []
    for row, i in zip(value, row_ids):
        cells = [] if prefix is None else [prefix[i]]
        items = ((k, row.get(k, schema)) for k in cols) if mode == "o" else row.items()
        for k, x in items:
            if k in coded and x in pool:
                cells.append(pool[x])
            else:
                cells.append(_cell(x))
        rows.append(cells)
    return ["rp1", mode, cols, schema, dictionary, rows]


def _index(i, n):
    _require(type(i) is int and 0 <= i < n, "invalid index")
    return i


def _indices(indices, n):
    _require(type(indices) is list, "expected an array of indices")
    for i in indices:
        _index(i, n)
    _require(len(set(indices)) == len(indices), "duplicate index")
    return indices


def _texts(items):
    _require(type(items) is list, "expected a string array")
    for word in items:
        _text(word)
    _require(len(set(items)) == len(items), "duplicate string")


def _header(wire):
    _require(type(wire) is list and len(wire) == 6 and wire[0] == "rp1",
             "expected six rp1 fields")
    _, mode, keys, schema, dictionary, rows = wire
    _require(type(mode) is str and mode in ("d", "s", "o", "m"), "invalid mode")
    _require(type(rows) is list and type(dictionary) is list, "invalid arrays")
    return mode, keys, schema, dictionary, rows


def _decode_direct(keys, rows, coded, words):
    width = len(keys)
    count = len(words)
    result = []
    for cells in rows:
        if type(cells) is not list or len(cells) != width:
            raise ValueError("invalid direct row")
        row = {}
        for i, x in enumerate(cells):
            t = type(x)
            if i in coded:
                if t is int:
                    if x < 0 or x >= count:
                        raise ValueError("invalid string index")
                    row[keys[i]] = words[x]
                    continue
                if x is not None and t is not str:
                    raise ValueError("invalid coded cell")
            if t is str:
                if not x.isascii():
                    x.encode("utf-8")
            elif t is float:
                if not math.isfinite(x):
                    raise ValueError("nonfinite float")
            elif x is not None and t is not int and t is not bool:
                x = _cell(x)
            row[keys[i]] = x
        result.append(row)
    return result


def decode(wire):
    """Validate rp1 and reconstruct independent, insertion-ordered dicts."""
    return _decode(wire, direct=True)


def _decode(wire, direct):
    mode, keys, schema, dictionary, rows = _header(wire)
    _texts(keys)
    width = len(keys)
    positions = range(width)
    if mode == "d":
        _require(type(schema) is list and not schema, "unexpected direct schema")
    elif mode == "s":
        _require(type(schema) is list and schema, "missing signatures")
        seen = set()
        for sig in schema:
            t = tuple(_indices(sig, width))
            _require(t not in seen, "duplicate signature")
            seen.add(t)
    elif mode == "o":
        _text(schema)
    else:
        _indices(schema, width)
        _require(1 <= len(schema) <= 53, "invalid optional columns")
        bits = {i: 1 << b for b, i in enumerate(schema)}

    coded = set()
    words = []
    if dictionary:
        _require(len(dictionary) == 2, "invalid dictionary")
        ids, words = dictionary
        coded = set(_indices(ids, width))
        _texts(words)
        _require(coded and words, "empty dictionary")
        _require(mode != "o" or schema not in words, "absence marker in pool")

    if direct and mode == "d":
        return _decode_direct(keys, rows, coded, words)
    result = []
    for cells in rows:
        _require(type(cells) is list, "non-array row")
        start = 0
        columns = positions
        if mode in ("s", "m"):
            _require(cells, "missing row prefix")
            start = 1
            if mode == "s":
                columns = schema[_index(cells[0], len(schema))]
            else:
                mask = _index(cells[0], 1 << len(schema))
                columns = [i for i in positions if not mask & bits.get(i, 0)]
        _require(len(cells) == start + len(columns), "wrong row width")
        row = {}
        for j, i in enumerate(columns, start):
            x = cells[j]
            if mode == "o" and type(x) is str and x == schema:
                continue
            if i in coded and type(x) is int:
                row[keys[i]] = words[_index(x, len(words))]
            else:
                _require(i not in coded or x is None or type(x) is str,
                         "invalid coded cell")
                row[keys[i]] = _cell(x)
        result.append(row)
    return result


def guide(wire):
    """Give a one-line description of the selected format."""
    mode, _, _, dictionary, _ = _header(wire)
    instructions = {
        "d": "Zip keys with each row.",
        "s": "Row[0] selects a schema of key indices. Zip those keys with row[1:].",
        "o": "Zip keys with each row, omitting cells equal to schema.",
        "m": "Bit i of row[0] omits key index schema[i]. Zip remaining keys with row[1:].",
    }
    text = '["rp1",mode,keys,schema,dictionary,rows], zero-based. ' + instructions[mode]
    if dictionary:
        text += " Dictionary=[key indices,strings]. Integer cells at those keys index strings."
    return text

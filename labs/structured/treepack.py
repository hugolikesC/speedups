"""Lossless JSON column packing for Python 3.10+.

encode(value) returns a JSON value. Shorter or equally short ordinary JSON is
passed through, apart from the reserved singleton object {"~": ...}. Such
objects always get a packet so that decode(encode(value)) is unambiguous.
Size comparisons use compact UTF-8 JSON, preserving insertion order.

A packet {"~": p} describes a batch of n values, initially n=1. Recursion
always knows n. The grammar for p is:

    scalar                 same primitive in all n positions
    {field: p, ...}        zip the field batches in object key order
    [v, ...]               n literal values unless v starts a tagged batch
    ["!", [v, ...]]        n literal values regardless of the first value
    ["@", lengths, p]      n arrays, packed together as one flat batch
    ["+", first, step]     n integers in arithmetic progression
    ["=", table, ids]      n indices into a table of literal primitives
    ["*", p]               n independent copies of a single packed item
    ["|", tags, p0, ...]   interleave groups in the order given by tags

Array lengths are a nonnegative integer for equal lengths, else n integers.
Indices and tags are zero-based. A tagged batch starts with one of the six
single-character strings above. No marker has meaning inside literal data.
Use order-preserving JSON serialization. The codec distinguishes false from zero and
preserves integer versus float and both signs of floating-point zero.

decode(wire, max_values=...) optionally bounds expanded JSON tree size.
The bound counts every array, object and scalar, excluding object keys.
Use a bound for untrusted packets. It does not limit input bytes or depth.

project(wire, path) reads a selected field through ordered columns, repeated
data, arrays and heterogeneous groups. For example, (None, "events", None,
"id") maps rows to lists of their event IDs. Skipped siblings are not
decoded, traversed or included in the output node budget. Projection works
on an existing wire value, so parsing JSON text is outside its cost.
"""
import json
import math
import sys


_TAGS = frozenset("!@+=*|")


def _size(value):
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)
    return len(text.encode("utf-8", "surrogatepass"))


def _packet(value):
    return isinstance(value, dict) and len(value) == 1 and "~" in value


def _tag(values):
    if values and isinstance(values[0], str) and values[0] in _TAGS:
        return values[0]
    return None


def _same(a, b):
    """JSON equality including object order, number type and the sign of zero."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return (list(a) == list(b)
                and all(_same(v, b[k]) for k, v in a.items()))
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and a == b == 0.0:
        return math.copysign(1, a) == math.copysign(1, b)
    return a == b


def _atom_key(x):
    if isinstance(x, float) and x == 0.0:
        return float, x, math.copysign(1, x)
    return type(x), x


def _copy_tree(x):
    """Copy mutable JSON containers. Scalars can be shared."""
    if type(x) is list:
        return [_copy_tree(v) for v in x]
    if type(x) is dict:
        return {k: _copy_tree(v) for k, v in x.items()}
    return x


def _choose(a, b):
    return b if _size(b) < _size(a) else a


def _atoms(values, raw):
    first = values[0]
    if len(values) == 1 or all(_same(first, x) for x in values):
        return first
    if len(values) < 3:
        return raw
    if all(type(x) is int for x in values):
        step = values[1] - first
        if all(x == first + i*step for i, x in enumerate(values)):
            return _choose(raw, ["+", first, step])
    ids, table, seen = [], [], {}
    for x in values:
        key = _atom_key(x)
        if key not in seen:
            seen[key] = len(table)
            table.append(x)
        ids.append(seen[key])
    if len(table) == len(values):
        return raw
    return _choose(raw, ["=", table, ids])


def _shape(x):
    if isinstance(x, dict):
        return tuple(x)
    if isinstance(x, list):
        return list
    return None


def _pack(values, root=False):
    n = len(values)
    if not n:
        return []
    first = values[0]
    raw = ["!", values] if _tag(values) else values
    shape = _shape(first)
    if all(_shape(x) == shape for x in values):
        if shape is None:
            return _atoms(values, raw)
        if shape is list:
            if n > 1 and all(_same(first, x) for x in values):
                return _choose(raw, ["*", _pack([first])])
            lengths = [len(x) for x in values]
            if all(k == lengths[0] for k in lengths):
                lengths = lengths[0]
            flat = first if n == 1 else [item for x in values for item in x]
            arrays = ["@", lengths, _pack(flat)]
            return arrays if root else _choose(raw, arrays)
        columns = {key: _pack([x[key] for x in values]) for key in shape}
        # A literal column adds at most n+1 bytes around its values and
        # at most six more to escape a leading tag. Removing n-1 copies
        # of each key and its separators saves at least 4*(n-1) bytes.
        # For n>=4 that covers the column, even for an empty key.
        return columns if root or n >= 4 else _choose(raw, columns)

    # Mixed record shapes, optional objects and primitive sentinels.
    groups, ids, tags = [], {}, []
    for x in values:
        kind = _shape(x)
        if kind not in ids:
            ids[kind] = len(groups)
            groups.append([])
        i = ids[kind]
        groups[i].append(x)
        tags.append(i)
    if len(groups) == n:
        return raw
    return _choose(raw, ["|", tags, *(_pack(group) for group in groups)])


def encode(value):
    """Return a JSON-native packet or the original JSON when no smaller.

    Outputs may borrow literal subtrees from the input. Serialize the wire
    or copy it before mutating either side if separate ownership is needed.
    """
    reserved = _packet(value)
    if not isinstance(value, (list, dict)):
        return value
    try:
        packed = {"~": _pack([value], root=not reserved)}
        return packed if reserved or _size(packed) < _size(value) else value
    except RecursionError:
        # Deep data can exceed the compressor's stack before JSON's own limit.
        return {"~": [value]} if reserved else value


def _require(condition):
    if not condition:
        raise ValueError("invalid treepack batch")


def _count(value):
    _require(type(value) is int and 0 <= value <= sys.maxsize)
    return value


class _Decoder:
    def __init__(self, limit):
        self.left = None if limit is None else _count(limit)

    def _check(self, n):
        if n > sys.maxsize or (self.left is not None and n > self.left):
            raise ValueError("treepack expansion exceeds value limit")

    def _charge(self, n):
        self._check(n)
        if self.left is not None:
            self.left -= n

    def literal(self, value, weight=1):
        if self.left is None:
            return
        self._charge(weight)
        if isinstance(value, dict):
            for x in value.values():
                self.literal(x, weight)
        elif isinstance(value, list):
            for x in value:
                self.literal(x, weight)

    def selected(self, value, path, weight=1):
        if not path:
            self.literal(value, weight)
            return value
        step, rest = path[0], path[1:]
        if step is None:
            if not isinstance(value, list):
                raise TypeError("treepack projection expected an array")
            self._charge(weight)
            self._check(len(value)*weight)
            return [self.selected(x, rest, weight) for x in value]
        if not isinstance(value, dict):
            raise TypeError("treepack projection expected an object")
        return self.selected(value[step], rest, weight)

    def _raw(self, values, n, weight, path):
        _require(isinstance(values, list) and len(values) == n)
        if path:
            return [self.selected(x, path, weight) for x in values]
        if self.left is not None:
            for x in values:
                self.literal(x, weight)
        return values

    def unpack(self, p, n, weight=1, path=()):
        self._check(n*weight)
        if path and not n:
            return []
        if isinstance(p, dict):
            if path:
                if path[0] is None:
                    raise TypeError("treepack projection expected an array")
                return self.unpack(p[path[0]], n, weight, path[1:])
            self._charge(n*weight)
            rows = [{} for _ in range(n)]
            for key, col in p.items():
                for row, x in zip(rows, self.unpack(col, n, weight)):
                    row[key] = x
            return rows
        if not isinstance(p, list):
            if path:
                raise TypeError("treepack projection reached a scalar")
            self._charge(n*weight)
            return [p]*n
        tag = _tag(p)
        if tag is None:
            return self._raw(p, n, weight, path)
        if tag == "!":
            _require(len(p) == 2)
            return self._raw(p[1], n, weight, path)
        if tag == "@":
            _require(len(p) == 3)
            if path and path[0] is not None:
                raise TypeError("treepack projection expected an object")
            self._charge(n*weight)
            lengths = p[1]
            if isinstance(lengths, list):
                _require(len(lengths) == n)
                total = sum(_count(k) for k in lengths)
            else:
                total = n*_count(lengths)
            flat = self.unpack(p[2], total, weight, path[1:])
            if n == 1:
                return [flat]
            rows, start = [], 0
            for i in range(n):
                k = lengths[i] if isinstance(lengths, list) else lengths
                rows.append(flat[start:start+k])
                start += k
            return rows
        if path and tag in ("+", "="):
            raise TypeError("treepack projection reached a scalar")
        if tag == "+":
            _require(len(p) == 3 and type(p[1]) is int and type(p[2]) is int)
            self._charge(n*weight)
            start, step = p[1:]
            return list(range(start, start + n*step, step)) if step else [start]*n
        if tag == "=":
            _require(len(p) == 3 and isinstance(p[1], list)
                     and isinstance(p[2], list) and len(p[2]) == n)
            table, ids = p[1:]
            _require(all(not isinstance(x, (list, dict)) for x in table))
            self._charge(n*weight)
            _require(all(_count(i) < len(table) for i in ids))
            return [table[i] for i in ids]
        if tag == "*":
            _require(len(p) == 2 and n > 0)
            item = self.unpack(p[1], 1, weight*n, path)[0]
            if type(item) not in (list, dict):
                return [item]*n
            return [item] + [_copy_tree(item) for _ in range(n-1)]
        _require(tag == "|" and len(p) >= 4 and isinstance(p[1], list)
                 and len(p[1]) == n and len(p)-2 <= n)
        tags = p[1]
        counts = [0]*(len(p)-2)
        for i in tags:
            _require(_count(i) < len(counts))
            counts[i] += 1
        _require(all(counts))
        parts = [iter(self.unpack(part, k, weight, path))
                 for part, k in zip(p[2:], counts)]
        return [next(parts[i]) for i in tags]


def decode(wire, *, max_values=None):
    """Unpack a value. Set max_values to limit the total expanded node count."""
    decoder = _Decoder(max_values)
    if not _packet(wire):
        decoder.literal(wire)
        return wire
    return decoder.unpack(wire["~"], 1)[0]


def project(wire, path, *, max_values=None):
    """Read selected fields without reconstructing sibling columns.

    A path is a list or tuple. A string selects a required object field.
    None maps the rest of the path over each array element, preserving its
    nesting and length. Empty arrays produce empty arrays. An empty path
    decodes the whole value. No implicit arrays or index selectors are used.
    Missing fields raise KeyError. Invalid paths or types raise TypeError.
    Explicit JSON nulls are ordinary leaf values. max_values counts only
    output nodes. Projection assumes a valid packet and skips validation of
    unselected branches.
    """
    if not isinstance(path, (tuple, list)) or any(
            step is not None and not isinstance(step, str) for step in path):
        raise TypeError("treepack path must be a list or tuple of strings and None")
    decoder = _Decoder(max_values)
    if not _packet(wire):
        return decoder.selected(wire, path)
    return decoder.unpack(wire["~"], 1, path=tuple(path))[0]


_HELP = {
    "@": '["@",lengths,p] splits flat p into arrays by lengths (one number if equal).',
    "+": '["+",a,d] gives a+i*d for i=0..n-1.',
    "=": '["=",table,ids] selects table entries by zero-based ids.',
    "*": '["*",p] repeats one packed item n times.',
    "|": '["|",tags,p0,...] interleaves groups in zero-based tag order.',
    "!": '["!",values] gives n literal values.',
}


def _modes(p):
    if isinstance(p, dict):
        for child in p.values():
            yield from _modes(child)
    elif isinstance(p, list):
        tag = _tag(p)
        if tag:
            yield tag
            if tag == "@":
                yield from _modes(p[2])
            elif tag == "*":
                yield from _modes(p[1])
            elif tag == "|":
                for child in p[2:]:
                    yield from _modes(child)


def guide(wire):
    """One-line decoding directions, restricted to the tags in this packet."""
    if not _packet(wire):
        return "Ordinary JSON."
    modes = set(_modes(wire["~"]))
    base = ('Decode "~" as a batch of n=1. Objects zip ordered field batches, '
            'primitives repeat n times, untagged arrays give n literal values.')
    return " ".join([base] + [s for tag, s in _HELP.items() if tag in modes])

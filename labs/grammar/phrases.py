"""An interned straight-line grammar of binary records with exact search."""
from array import array
from operator import index
from struct import Struct
import sys
from zlib import crc32

if __package__:
    from ._byte_inputs import entry_limit, exact_bytes
else:
    from _byte_inputs import entry_limit, exact_bytes

_HEADER = Struct("<4sIII")
_NODE = Struct("<II")
_CRC = Struct("<I")
_TAG = 1 << 31
_MAX = (1 << 63) - 1
_MAGIC = b"SGR1"


def _check(ok):
    if not ok:
        raise ValueError("invalid SGR1 archive")


def _words(raw):
    if sys.byteorder == "little":
        return raw.cast("I")
    out = array("I")
    out.frombytes(raw)
    out.byteswap()
    return memoryview(out)


class _Builder:
    def __init__(self):
        self.leaves = {}
        self.joins = {}
        self.table = bytearray()
        self.payload = bytearray()
        self.roots = array("I")
        self.sizes = array("Q", [0])
        self.heights = bytearray([0])

    def _node(self, a, b, length, height):
        no = len(self.sizes)
        if no >= _TAG or length > _MAX or height > 128:
            raise OverflowError("grammar size, height or record length exceeds SGR1 limits")
        self.table.extend(_NODE.pack(a, b))
        self.sizes.append(length)
        self.heights.append(height)
        return no

    def literal(self, data):
        if type(data) is not bytes:
            data = exact_bytes(data)
        if not data:
            return 0
        node = self.leaves.get(data)
        if node is None:
            lo = len(self.payload)
            hi = lo + len(data)
            if hi >= _TAG:
                raise OverflowError("literal payload exceeds 2^31-1 bytes")
            self.payload.extend(data)
            self.leaves[data] = node = self._node(lo | _TAG, hi, len(data), 1)
        return node

    def join(self, a, b):
        if not a or not b:
            return a or b
        pair = (a, b)
        node = self.joins.get(pair)
        if node is None:
            size = self.sizes[a] + self.sizes[b]
            height = max(self.heights[a], self.heights[b]) + 1
            self.joins[pair] = node = self._node(a, b, size, height)
        return node

    def power(self, data, repetitions):
        n = index(repetitions)
        if n < 0:
            raise ValueError("negative repetition count")
        if type(data) is not bytes:
            data = exact_bytes(data)
        if not n or not data:
            return 0
        if n > _MAX // len(data):
            raise OverflowError("record too large")
        node = self.literal(data)
        result = 0
        while n:
            if n & 1:
                result = self.join(result, node)
            n >>= 1
            if n:
                node = self.join(node, node)
        return result

    def record(self, nodes):
        # Carry equal-size groups of adjacent chunks, then attach the
        # shorter rightmost groups. Only logarithmically many roots stay open.
        groups = []
        for v in nodes:
            if not v:
                continue
            j = 0
            while j < len(groups) and groups[j]:
                v = self.join(groups[j], v)
                groups[j] = 0
                j += 1
            if j == len(groups):
                groups.append(v)
            else:
                groups[j] = v
        root = 0
        for v in groups:
            root = self.join(v, root)
        self.roots.append(root)

    def finish(self):
        if self.roots.itemsize != 4 or len(self.roots) >= 1 << 32:
            raise OverflowError("SGR1 requires 32-bit indices")
        header = _HEADER.pack(_MAGIC, len(self.roots), len(self.sizes) - 1, len(self.payload))
        if sys.byteorder == "big":
            self.roots.byteswap()
        pieces = [header, self.table, self.roots.tobytes(), self.payload]
        checksum = 0
        for piece in pieces:
            checksum = crc32(piece, checksum)
        pieces.append(_CRC.pack(checksum))
        return b"".join(pieces)


def encode_parts(records):
    """Encode an iterable of records. Each record concatenates byte chunks."""
    builder = _Builder()
    for record in records:
        builder.record(map(builder.literal, record))
    return builder.finish()


def encode_runs(records):
    """Encode rows of (byte chunk, nonnegative count) without expanding them."""
    builder = _Builder()
    for record in records:
        builder.record(builder.power(data, n) for data, n in record)
    return builder.finish()


def encode(records, *, width=None):
    """Share identical lines, including line endings, or fixed-width pieces."""
    if width is not None:
        width = index(width)
        if width < 1:
            raise ValueError("expected a positive byte width")

    def chunks(record):
        if type(record) is not bytes:
            record = exact_bytes(record)
        if width is None:
            return record.splitlines(keepends=True)
        return (record[i:i + width] for i in range(0, len(record), width))

    return encode_parts(map(chunks, records))


class _Decoder:
    """Cache shared expansions up to a fixed cumulative byte allowance."""

    def __init__(self, archive):
        self.archive = archive
        self.cache = {0: b""}
        self.space = 2 << 20

    def full(self, i):
        cached = self.cache.get(i)
        if cached is not None:
            return cached
        a = self.archive
        left, right = a._left[i - 1], a._right[i - 1]
        if left & _TAG:
            out = a._blob[a._base + (left ^ _TAG):a._base + right]
        elif left == right:
            out = self.full(left) * 2
        else:
            out = self.full(left) + self.full(right)
        if a._shared[i] > 1 and len(out) <= self.space:
            self.cache[i] = out
            self.space -= len(out)
        return out

    def part(self, i, start, stop):
        a = self.archive
        if start == 0 and stop == a._sizes[i]:
            return self.full(i)
        left, right = a._left[i - 1], a._right[i - 1]
        if left & _TAG:
            base = a._base + (left ^ _TAG)
            return a._blob[base + start:base + stop]
        cut = a._sizes[left]
        if stop <= cut:
            return self.part(left, start, stop)
        if start >= cut:
            return self.part(right, start - cut, stop - cut)
        return self.part(left, start, cut) + self.part(right, 0, stop - cut)


class _Scan:
    """A grammar node is a deterministic transducer on incoming search state."""

    def __init__(self, archive, matcher, limit):
        self.archive = archive
        self.step = matcher.step
        self.cache = {}
        self.scanned = self.hits = self.visits = 0
        self.limit = entry_limit(limit)

    def visit(self, i, state):
        if not i:
            return state, 0
        a = self.archive
        shared = a._shared[i] > 1
        if shared:
            key = (i, state)
            answer = self.cache.get(key)
            if answer is not None:
                self.hits += 1
                return answer
        self.visits += 1
        left, right = a._left[i - 1], a._right[i - 1]
        if left & _TAG:
            start = left ^ _TAG
            self.scanned += right - start
            answer = self.step(state, a._blob[a._base + start:a._base + right])
        else:
            mid, x = self.visit(left, state)
            end, y = self.visit(right, mid)
            answer = (end, x + y)
        if shared:
            if self.limit is not None and len(self.cache) >= self.limit:
                raise MemoryError("search cache entry limit reached")
            self.cache[key] = answer
        return answer


class Archive:
    """An immutable binary-string grammar with signed slicing and exact search."""

    def __init__(self, blob, *, max_materialize=64 << 20):
        blob = exact_bytes(blob)
        self.max_materialize = index(max_materialize)
        if self.max_materialize < 0:
            raise ValueError("negative output limit")
        if array("I").itemsize != 4:
            raise RuntimeError("SGR1 requires a 32-bit unsigned int")
        _check(len(blob) >= _HEADER.size + 4)
        magic, n, m, payload = _HEADER.unpack_from(blob)
        table_end = _HEADER.size + m * 8
        base = table_end + n * 4
        _check(magic == _MAGIC and m < _TAG and payload < _TAG)
        _check(len(blob) == base + payload + 4)
        raw = memoryview(blob)
        _check(crc32(raw[:-4]) == _CRC.unpack_from(blob, -4)[0])
        self._base, self._blob = base, blob
        self.literal_bytes, self.nodes = payload, m
        table = _words(raw[_HEADER.size:table_end])
        self._left, self._right = table[::2], table[1::2]
        self._roots = _words(raw[table_end:base])
        self._sizes = sizes = array("Q", [0])
        self._shared = refs = bytearray(m + 1)
        heights = bytearray([0])
        pos = 0
        for i, (a, b) in enumerate(zip(self._left, self._right), 1):
            if a & _TAG:
                _check(a ^ _TAG == pos and pos < b <= payload)
                size, height = b - pos, 1
                pos = b
            else:
                _check(0 < a < i and 0 < b < i)
                size = sizes[a] + sizes[b]
                height = max(heights[a], heights[b]) + 1
                _check(size <= _MAX and height <= 128)
                refs[a] = min(2, refs[a] + 1)
                refs[b] = min(2, refs[b] + 1)
            sizes.append(size)
            heights.append(height)
        _check(pos == payload)
        total = 0
        for root in self._roots:
            _check(root <= m)
            refs[root] = min(2, refs[root] + 1)
            total += sizes[root]
        _check(refs.find(b"\x00", 1) < 0)
        self.raw_bytes = total

    def __len__(self):
        return len(self._roots)

    def length(self, i):
        return self._sizes[self._roots[index(i)]]

    def _allow(self, n):
        if n > self.max_materialize:
            raise ValueError("output exceeds max_materialize, request a smaller part")

    def part(self, i, start=None, stop=None):
        """Expand only the requested interval, with bytes slice semantics."""
        node = self._roots[index(i)]
        lo, hi, _ = slice(start, stop).indices(self._sizes[node])
        if lo >= hi:
            return b""
        self._allow(hi - lo)
        return _Decoder(self).part(node, lo, hi)

    def __getitem__(self, i):
        return self.part(i)

    def __iter__(self):
        decoder = _Decoder(self)
        for root in self._roots:
            self._allow(self._sizes[root])
            yield decoder.full(root)

    def count(self, matcher, *, max_entries=None):
        """Count overlapping matches in all records, resetting state per row."""
        scan = _Scan(self, matcher, max_entries)
        return sum(scan.visit(root, 0)[1] for root in self._roots)

    def counts(self, matcher, *, max_entries=None):
        """Count overlapping matches for each record in original order."""
        scan = _Scan(self, matcher, max_entries)
        return [scan.visit(root, 0)[1] for root in self._roots]

    def profile(self, matcher, *, max_entries=None):
        """Count matches and report actual transducer work for this query."""
        scan = _Scan(self, matcher, max_entries)
        total = sum(scan.visit(root, 0)[1] for root in self._roots)
        return dict(matches=total, bytes_scanned=scan.scanned, calls=scan.visits,
                    cache_hits=scan.hits, entries=len(scan.cache))


def _right(a, b, i, j):
    """Equal bytes directly after a verified anchor, without a Python byte loop."""
    hi = min(len(a) - i, len(b) - j)
    if not hi or a[i] != b[j]:
        return 0
    if b.startswith(a[i:i + hi], j):
        return hi
    lo = 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if b.startswith(a[i + lo:i + mid], j + lo):
            lo = mid
        else:
            hi = mid - 1
    return lo


def _left(a, b, i, j):
    """Equal bytes before a verified anchor, with no full reversal."""
    hi = min(i, j)
    if not hi or a[i - 1] != b[j - 1]:
        return 0
    if b.startswith(a[i - hi:i], j - hi):
        return hi
    lo = 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if b.startswith(a[i - mid:i - lo], j - mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


def _spans(template, row, anchors, minimum):
    """Return nonoverlapping, verified (row offset, reference lo, reference hi)."""
    if len(row) < minimum:
        return []
    if template == row:
        return [(0, 0, len(template))]
    hits = []
    shift = len(row) - len(template)
    for p, literal in anchors:
        w = len(literal)
        if any(lo <= p and p + w <= hi for _, lo, hi in hits):
            continue
        # Prefer a direct alignment, then one relative to the right edge.
        if row.startswith(literal, p):
            q = p
        elif shift and p + shift >= 0 and row.startswith(literal, p + shift):
            q = p + shift
        else:
            q = row.find(literal)
            if q < 0:
                continue
        before = _left(template, row, p, q)
        after = _right(template, row, p + w, q + w)
        lo, hi = p - before, p + w + after
        start, end = q - before, q + w + after
        if hi - lo < minimum:
            continue
        if any(start < k + b - a and k < end for k, a, b in hits):
            continue
        hits.append((start, lo, hi))
        if end - start == min(len(row), len(template)):
            break
    return sorted(hits)


class _Intervals:
    """Balanced reference cuts. Each node ID can be shared between intervals."""

    def __init__(self, builder, template, cuts):
        self.tree = {}
        self.b = builder
        self.cuts = cuts
        self.end = len(cuts) - 1
        self._build(template, 0, self.end)

    def _build(self, template, i, j):
        if j == i + 1:
            v = self.b.literal(template[self.cuts[i]:self.cuts[j]])
        else:
            m = (i + j) // 2
            v = self.b.join(self._build(template, i, m), self._build(template, m, j))
        self.tree[i, j] = v
        return v

    def interval(self, lo, hi, i=0, j=None):
        if j is None:
            j = self.end
        if lo == self.cuts[i] and hi == self.cuts[j]:
            return self.tree[i, j]
        m = (i + j) // 2
        if hi <= self.cuts[m]:
            return self.interval(lo, hi, i, m)
        if lo >= self.cuts[m]:
            return self.interval(lo, hi, m, j)
        return self.b.join(self.interval(lo, self.cuts[m], i, m),
                           self.interval(self.cuts[m], hi, m, j))


def encode_shared(records, *, reference=0, minimum=64):
    """Store exact intervals shared with one existing record, even at shifted offsets.

    Anchor sampling is heuristic only. Missed matches are stored literally.
    The returned bytes use the same SGR1 format as encode().
    """
    minimum = index(minimum)
    if minimum < 1:
        raise ValueError("minimum match length must be positive")
    data = list(records)
    for i, row in enumerate(data):
        if type(row) is not bytes:
            data[i] = exact_bytes(row)
    if not data:
        return encode_parts(())
    template = data[index(reference)]
    n = len(template)
    if n < minimum:
        return encode_parts((row,) for row in data)
    width = min(24, minimum)
    positions = dict.fromkeys((n - width) * k // 8 for k in (4, 2, 6, 0, 8, 1, 3, 5, 7))
    anchors = [(p, template[p:p + width]) for p in positions]
    matches = [_spans(template, row, anchors, minimum) for row in data]
    # Split at the union of all verified endpoints. The reference itself
    # uses every leaf, so even gaps not shared elsewhere are reachable.
    cuts = sorted({p for hits in matches for _, a, b in hits for p in (a, b)})
    b = _Builder()
    bank = _Intervals(b, template, cuts)
    for row, hits in zip(data, matches):
        prev = 0
        nodes = []
        for start, lo, hi in hits:
            if start > prev:
                nodes.append(b.literal(row[prev:start]))
            nodes.append(bank.interval(lo, hi))
            prev = start + hi - lo
        if prev < len(row):
            nodes.append(b.literal(row[prev:]))
        b.record(nodes)
    return b.finish()

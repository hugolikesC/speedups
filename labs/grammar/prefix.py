"""Lossless radix archive for ordered byte records. Python 3.10+, no dependencies."""
from array import array
from bisect import bisect_right
from operator import index
from struct import Struct
import sys
from zlib import crc32

if __package__:
    from ._byte_inputs import exact_bytes
else:
    from _byte_inputs import exact_bytes

_HEADER = Struct("<4sIII")
_CRC = Struct("<I")
_U32 = (1 << 32) - 1
_MAGIC = b"PFX1"


def _valid(ok):
    if not ok:
        raise ValueError("malformed PFX1 archive")


def _common(a, b, pos):
    """Longest common prefix after pos bytes already known to agree."""
    end = min(len(a), len(b))
    if pos == end or a[pos] != b[pos]:
        return pos
    pos += 1
    # Compare only the remaining interval, in C, with geometrically
    # decreasing slice lengths. A failed slice excludes its upper endpoint.
    while pos < end:
        mid = (pos + end + 1) // 2
        if a[pos:mid] == b[pos:mid]:
            pos = mid
        else:
            end = mid - 1
    return pos


def _little(a):
    if sys.byteorder == "big":
        a.byteswap()
    return a.tobytes()


def _view(blob, first, end):
    raw = memoryview(blob)[first:end]
    if sys.byteorder == "little":
        return raw.cast("I")
    values = array("I")
    values.frombytes(raw)
    values.byteswap()
    return memoryview(values)


def encode(records):
    """Pack a finite iterable of bytes. Iteration order and duplicates survive."""
    data = list(records)
    n = len(data)
    if n > _U32 or array("I").itemsize != 4:
        raise OverflowError("PFX1 requires 32-bit unsigned indices")
    for i, item in enumerate(data):
        if type(item) is not bytes:
            data[i] = exact_bytes(item)
    order = sorted(range(n), key=data.__getitem__)
    ordered = [data[i] for i in order]
    nodes = array("I")
    payload = bytearray()
    # Each item opens a child range or closes an unfinished node. A sorted
    # range has the same common prefix as its lexicographic endpoints.
    jobs = [(0, n, 0, 0)]
    while jobs:
        job = jobs.pop()
        if isinstance(job, int):
            nodes[4 * job + 3] = len(nodes) // 4
            continue
        lo, hi, parent, depth = job
        node = len(nodes) // 4
        if node >= _U32:
            raise OverflowError("too many radix nodes")
        end = depth
        if node:
            a, b = ordered[lo], ordered[hi - 1]
            end = len(a) if a == b else _common(a, b, depth + 1)
            if len(payload) + end - depth > _U32:
                raise OverflowError("more than 2^32-1 distinct nonempty prefixes")
            payload.extend(a[depth:end])
        while lo < hi and len(ordered[lo]) == end:
            lo += 1
        nodes.extend((parent, len(payload), lo, node + 1))
        if lo == hi:
            continue
        jobs.append(node)
        # Push siblings from right to left so preorder is lexicographic.
        while hi > lo:
            first = hi - 1
            c = ordered[first][end]
            while first > lo and ordered[first - 1][end] == c:
                first -= 1
            jobs.append((first, hi, node, end))
            hi = first
    header = _HEADER.pack(_MAGIC, n, len(nodes) // 4, len(payload))
    parts = [header, _little(nodes), _little(array("I", order)), payload]
    checksum = 0
    for part in parts:
        checksum = crc32(part, checksum)
    parts.append(_CRC.pack(checksum))
    return b"".join(parts)


class Archive:
    """Validated, read-only index. Offsets, labels and ordinals share the blob."""

    def __init__(self, blob):
        blob = exact_bytes(blob)
        if array("I").itemsize != 4:
            raise RuntimeError("PFX1 requires a 32-bit unsigned int")
        _valid(len(blob) >= _HEADER.size + _CRC.size)
        magic, n, m, size = _HEADER.unpack_from(blob)
        table_end = _HEADER.size + 16 * m
        base = table_end + 4 * n
        _valid(magic == _MAGIC and 1 <= m <= 2 * n + 1)
        _valid(len(blob) == base + size + _CRC.size)
        _valid(crc32(memoryview(blob)[:-4]) == _CRC.unpack_from(blob, -4)[0])
        self._blob = blob
        self._base = base
        self.edge_bytes = size
        self.nodes = m
        table = _view(blob, _HEADER.size, table_end)
        self._parent = parent = table[0::4]
        self._edge = edge = table[1::4]
        self._rank = rank = table[2::4]
        self._stop = stop = table[3::4]
        self._order = order = _view(blob, table_end, base)
        self._owner = owner = array("I", [m]) * n
        self._branches = branches = array("I")
        _valid(parent[0] == edge[0] == 0 and stop[0] == m)
        _valid(edge[m - 1] == size and rank[m - 1] == n)
        stack = []
        prev = 0
        total = longest = 0
        for i in range(m):
            _valid(prev <= rank[i] <= n and i < stop[i] <= m)
            depth = 0
            if i:
                _valid(edge[i - 1] < edge[i] <= size)
                sibling = None
                while stack and stop[stack[-1][0]] == i:
                    sibling = stack.pop()[0]
                _valid(stack and stack[-1][0] == parent[i] and stop[i] <= stop[parent[i]])
                if sibling is not None:
                    _valid(blob[base + edge[sibling - 1]] < blob[base + edge[i - 1]])
                depth = stack[-1][1] + edge[i] - edge[i - 1]
                if rank[i] == prev:
                    # A nonterminal radix node must branch, or else its
                    # incoming label should have absorbed its sole child.
                    _valid(i + 1 < stop[i] and stop[i + 1] < stop[i])
                if i + 1 < stop[i]:
                    branches.append(i)
            stack.append((i, depth))
            total += depth * (rank[i] - prev)
            if depth > longest:
                longest = depth
            last = -1
            for k in range(prev, rank[i]):
                j = order[k]
                _valid(last < j < n and owner[j] == m)
                owner[j] = i
                last = j
            prev = rank[i]
        self.raw_bytes = total
        self.max_length = longest

    def __len__(self):
        return len(self._owner)

    def _get(self, node):
        parts = []
        edge, base, blob = self._edge, self._base, self._blob
        while node:
            parts.append(blob[base + edge[node - 1]:base + edge[node]])
            node = self._parent[node]
        return b"".join(reversed(parts))

    def length(self, i):
        """Number of bytes in an original record, without expanding it."""
        node = self._owner[index(i)]
        total = 0
        while node:
            total += self._edge[node] - self._edge[node - 1]
            node = self._parent[node]
        return total

    def __getitem__(self, i):
        return self._get(self._owner[index(i)])

    def __iter__(self):
        for node in self._owner:
            yield self._get(node)

    def _descend(self, node, key, p=0, exact=False):
        """Return the subtree under a matched key, including partial last edges."""
        blob, base, edge, stop = self._blob, self._base, self._edge, self._stop
        while p < len(key):
            child = node + 1
            while child < stop[node]:
                start = base + edge[child - 1]
                leading = blob[start]
                if leading >= key[p]:
                    break
                child = stop[child]
            else:
                return None
            if leading != key[p]:
                return None
            width = edge[child] - edge[child - 1]
            if len(key) - p <= width:
                if exact and len(key) - p < width:
                    return None
                return child if blob.startswith(key[p:], start) else None
            if not key.startswith(blob[start:start + width], p):
                return None
            p += width
            node = child
        return node

    def _range(self, node, exact=False):
        lo = self._rank[node - 1] if node else 0
        return lo, self._rank[node if exact else self._stop[node] - 1]

    def lookup(self, record):
        """Original zero-based indices whose entire record equals record."""
        record = exact_bytes(record)
        node = self._descend(0, record, exact=True)
        if node is None:
            return []
        lo, hi = self._range(node, exact=True)
        return list(self._order[lo:hi])

    def starts(self, prefix):
        """Original indices of all records beginning with prefix, in order."""
        prefix = exact_bytes(prefix)
        node = self._descend(0, prefix)
        if node is None:
            return []
        lo, hi = self._range(node)
        return sorted(self._order[lo:hi])

    def _long_contains(self, key):
        """Propagate an optimized Knuth-Morris-Pratt state down the tree."""
        # skip[j] is the next suffix to try when key[j] mismatches. Skip
        # candidate suffixes expecting the very byte that just failed.
        width = len(key)
        skip = array("I", [0]) * width
        k = 0
        for j in range(1, width):
            byte = key[j]
            skip[j] = skip[k] if key[k] == byte else k
            while k and key[k] != byte:
                k = skip[k]
            if key[k] == byte:
                k += 1
        states = array("I", [0]) * self.nodes
        blob, base, edge = self._blob, self._base, self._edge
        first = key[:1]
        result = []
        i = 1
        while i < self.nodes:
            k = states[self._parent[i]]
            p, end = base + edge[i - 1], base + edge[i]
            while p < end and k != width:
                if not k:
                    p = blob.find(first, p, end)
                    if p < 0:
                        break
                c = blob[p]
                while k and c != key[k]:
                    k = skip[k]
                if c == key[k]:
                    k += 1
                p += 1
            if k == width:
                lo, hi = self._range(i)
                result.extend(self._order[lo:hi])
                i = self._stop[i]
            else:
                states[i] = k
                i += 1
        result.sort()
        return result

    def contains(self, needle):
        """Original indices with at least one exact byte substring match."""
        needle = exact_bytes(needle)
        if not needle:
            return list(range(len(self)))
        if len(needle) > self.max_length:
            return []
        if self._branches and len(needle) > 64:
            return self._long_contains(needle)
        blob, base, edge, stop = self._blob, self._base, self._edge, self._stop
        limit, width = base + self.edge_bytes, len(needle)
        found = set()
        # Interior occurrences can be found with one native substring search
        # over the concatenation. Discard matches straddling unrelated edges.
        p = base
        while True:
            p = blob.find(needle, p, limit)
            if p < 0:
                break
            i = bisect_right(edge, p - base)
            if p + width <= base + edge[i]:
                found.add(i)
                p = base + edge[stop[i] - 1]
            else:
                # Even the earliest start here did not fit this edge.
                p = base + edge[i]
        # A crossing occurrence starts in one particular internal edge.
        # Try its proper suffixes and follow the remaining key from that node.
        if width > 1:
            first = needle[:1]
            covered = 0
            for i in self._branches:
                if i < covered:
                    continue
                if i in found:
                    covered = stop[i]
                    continue
                end = base + edge[i]
                p = max(base + edge[i - 1], end - width + 1)
                while True:
                    p = blob.find(first, p, end)
                    if p < 0:
                        break
                    n = end - p
                    if blob.startswith(needle[:n], p):
                        child = self._descend(i, needle, n)
                        if child is not None:
                            found.add(child)
                    p += 1
        result = []
        done = 0
        for i in sorted(found):
            if i >= done:
                lo, hi = self._range(i)
                result.extend(self._order[lo:hi])
                done = stop[i]
        result.sort()
        return result

    def _walk(self, matcher, by_record):
        """Propagate deterministic automaton states once per radix edge."""
        blob, base, edge, rank = self._blob, self._base, self._edge, self._rank
        step = matcher.step
        states = [0] * self.nodes
        total = 0
        if by_record:
            ends = [0] * self.nodes
        for i in range(1, self.nodes):
            parent = self._parent[i]
            states[i], delta = step(states[parent], blob[base + edge[i - 1]:base + edge[i]])
            if by_record:
                ends[i] = ends[parent] + delta
            else:
                total += delta * (rank[self._stop[i] - 1] - rank[i - 1])
        if by_record:
            return [ends[i] for i in self._owner]
        return total

    def count(self, matcher):
        """Aggregate overlapping dictionary occurrences across all records."""
        return self._walk(matcher, False)

    def counts(self, matcher):
        """One overlapping dictionary count per original record."""
        return self._walk(matcher, True)

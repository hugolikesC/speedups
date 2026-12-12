"""Threshold connectivity on a static, undirected, weighted network.

An edge is active when its cost is at most the query threshold.
Vertex IDs are integers in range(n). Inputs are copied and validated once.
All backends support arbitrary query order and preserve answer order.
"""

from dataclasses import dataclass
from math import inf, isfinite
from operator import itemgetter


_weight = itemgetter(2)


def _vertex(n, vertex):
    if type(vertex) is not int or not 0 <= vertex < n:
        raise ValueError(f"Vertex {vertex!r} is outside range({n})")


def _cost(value):
    if type(value) is int or (type(value) is float and isfinite(value)):
        return
    raise ValueError("Use finite integer or floating-point weights and thresholds")


def _check(n, u, v, value):
    _vertex(n, u)
    _vertex(n, v)
    _cost(value)


@dataclass(frozen=True, init=False)
class Queries:
    """Validated queries reusable on any network with the same vertex count."""

    n: int
    rows: tuple
    ordered: bool
    lowest: object
    highest: object

    def __init__(self, n, rows):
        if type(n) is not int or n < 0:
            raise ValueError("The vertex count must be a nonnegative integer")
        out = []
        low, high, previous = inf, -inf, -inf
        ordered = True
        for u, v, threshold in rows:
            _check(n, u, v, threshold)
            out.append((u, v, threshold))
            if threshold < previous:
                ordered = False
            if threshold < low:
                low = threshold
            if threshold > high:
                high = threshold
            previous = threshold
        object.__setattr__(self, "n", n)
        object.__setattr__(self, "rows", tuple(out))
        object.__setattr__(self, "ordered", ordered)
        object.__setattr__(self, "lowest", low)
        object.__setattr__(self, "highest", high)

    def __len__(self):
        return len(self.rows)


def _batch(n, queries):
    if isinstance(queries, Queries):
        if queries.n != n:
            raise ValueError("Query and network vertex counts differ")
        return queries
    return Queries(n, queries)


def _find(parent, u):
    """Negative entries store component sizes. Halve paths on lookup."""
    while parent[u] >= 0:
        v = parent[u]
        if parent[v] < 0:
            return v
        parent[u] = parent[v]
        u = parent[u]
    return u


def _partition(n, edges, threshold, ordered):
    """Assign all vertex labels at a single threshold in one pass."""
    parent = [-1] * n
    for u, v, w in edges:
        if w > threshold:
            if ordered:
                break
            continue
        a, b = _find(parent, u), _find(parent, v)
        if a == b:
            continue
        if parent[a] > parent[b]:
            a, b = b, a
        parent[a] += parent[b]
        parent[b] = a
        if parent[a] == -n:
            return (0,) * n
    return tuple(_find(parent, v) for v in range(n))


def _sweep(n, edges, packet):
    """Edges and processing order are nondecreasing."""
    rows = packet.rows
    m = len(edges)
    if not rows:
        return []
    if len(rows) >= n and packet.lowest == packet.highest:
        labels = _partition(n, edges, packet.highest, True)
        return [labels[u] == labels[v] for u, v, _ in rows]
    out = [False] * len(rows)
    order = range(len(rows))
    if not packet.ordered:
        order = sorted(order, key=lambda i: rows[i][2])
    parent = [-1] * n
    find = _find
    i = 0
    for j in order:
        u, v, threshold = rows[j]
        if u == v:
            out[j] = True
            continue
        while i < m and edges[i][2] <= threshold:
            a, b, _ = edges[i]
            i += 1
            a, b = find(parent, a), find(parent, b)
            if a == b:
                continue
            if parent[a] > parent[b]:
                a, b = b, a
            parent[a] += parent[b]
            parent[b] = a
            if parent[a] == -n:
                # Every later threshold has one component.
                i = m
                break
        out[j] = find(parent, u) == find(parent, v)
    return out


@dataclass(frozen=True, init=False)
class Network:
    """Static snapshot. Parallel edges are accepted, self-loops are discarded."""

    n: int
    edges: tuple

    def __init__(self, n, edges):
        if type(n) is not int or n < 0:
            raise ValueError("The vertex count must be a nonnegative integer")
        out = []
        for u, v, weight in edges:
            _check(n, u, v, weight)
            if u != v:
                out.append((u, v, weight))
        object.__setattr__(self, "n", n)
        object.__setattr__(self, "edges", tuple(out))

    def queries(self, rows):
        return _batch(self.n, rows)

    def partition(self, threshold):
        """Return reusable vertex labels for one cut. Compare labels by equality."""
        _cost(threshold)
        return _partition(self.n, self.edges, threshold, False)

    def connected_once(self, u, v, threshold):
        """One unsorted scan with early exit as soon as the two roots coincide."""
        _check(self.n, u, v, threshold)
        if u == v:
            return True
        parent = [-1] * self.n
        for a, b, w in self.edges:
            if w > threshold:
                continue
            a, b = _find(parent, a), _find(parent, b)
            if a == b:
                continue
            if parent[a] > parent[b]:
                a, b = b, a
            parent[a] += parent[b]
            parent[b] = a
            if u == b:
                u = a
            if v == b:
                v = a
            if u == v:
                return True
        return False

    def sweep_once(self, queries):
        """One packet. Ignore unusable edges and avoid sorting at a single cut."""
        packet = self.queries(queries)
        if not packet.rows:
            return []
        if len(packet.rows) == 1:
            return [self.connected_once(*packet.rows[0])]
        maximum = packet.highest
        if packet.lowest == maximum:
            labels = self.partition(maximum)
            return [labels[u] == labels[v] for u, v, _ in packet.rows]
        active = [edge for edge in self.edges if edge[2] <= maximum]
        active.sort(key=_weight)
        return _sweep(self.n, active, packet)


class Traversal:
    """Repeated bidirectional searches over per-vertex sorted adjacency lists."""

    def __init__(self, network):
        self.n = network.n
        self.adj = [[] for _ in range(self.n)]
        for u, v, w in network.edges:
            self.adj[u].append((w, v))
            self.adj[v].append((w, u))
        for row in self.adj:
            row.sort(key=itemgetter(0))

    def _search(self, u, v, threshold, marks, stamp):
        if u == v:
            return True
        adj = self.adj
        if not adj[u] or not adj[v] or adj[u][0][0] > threshold or adj[v][0][0] > threshold:
            return False
        left, right = [u], [v]
        marks[u], marks[v] = stamp, -stamp
        while left and right:
            if len(left) > len(right):
                left, right, stamp = right, left, -stamp
            nxt = []
            for x in left:
                for cost, y in adj[x]:
                    if cost > threshold:
                        break
                    if marks[y] == -stamp:
                        return True
                    if marks[y] != stamp:
                        marks[y] = stamp
                        nxt.append(y)
            left = nxt
        return False

    def connected(self, u, v, threshold):
        _check(self.n, u, v, threshold)
        return self._search(u, v, threshold, [0] * self.n, 1)

    def batch(self, queries):
        rows = _batch(self.n, queries).rows
        marks = [0] * self.n
        return [self._search(u, v, limit, marks, j)
                for j, (u, v, limit) in enumerate(rows, 1)]


class UnionSweep:
    """Offline baseline. Pay for sorting edges once, then sweep each packet."""

    def __init__(self, network):
        self.n = network.n
        self.edges = sorted(network.edges, key=_weight)

    def connected(self, u, v, threshold):
        return self.batch([(u, v, threshold)])[0]

    def batch(self, queries):
        return _sweep(self.n, self.edges, _batch(self.n, queries))


def _merges(network):
    """Yield the surviving and absorbed roots at each Kruskal merge."""
    n = network.n
    parent = [-1] * n
    for u, v, weight in sorted(network.edges, key=_weight):
        a, b = _find(parent, u), _find(parent, v)
        if a == b:
            continue
        if parent[a] > parent[b]:
            a, b = b, a
        parent[a] += parent[b]
        parent[b] = a
        yield a, b, weight
        if parent[a] == -n:
            break


class MergeHistory:
    """Linear-space online index with at most floor(log2(n)) links per vertex."""

    def __init__(self, network):
        self.n = network.n
        self.parent = [-1] * self.n
        self.death = [inf] * self.n
        for keep, lose, weight in _merges(network):
            # Record the uncompressed history, separately from the temporary DSU.
            self.parent[lose] = keep
            self.death[lose] = weight

    def connected(self, u, v, threshold):
        _check(self.n, u, v, threshold)
        while self.death[u] <= threshold:
            u = self.parent[u]
        while self.death[v] <= threshold:
            v = self.parent[v]
        return u == v

    def batch(self, queries):
        parent, death = self.parent, self.death
        out = []
        for u, v, threshold in _batch(self.n, queries).rows:
            while death[u] <= threshold:
                u = parent[u]
            while death[v] <= threshold:
                v = parent[v]
            out.append(u == v)
        return out


def _boundaries(network):
    """Join component lists in constant time. Each new boundary stores its cut."""
    n = network.n
    tail = list(range(n))
    successor = [-1] * n
    cost = [inf] * n
    is_head = bytearray([1]) * n
    for keep, lose, weight in _merges(network):
        successor[tail[keep]] = lose
        cost[tail[keep]] = weight
        tail[keep] = tail[lose]
        is_head[lose] = 0
    position = [0] * n
    boundaries = []
    for head in range(n):
        if is_head[head]:
            v = head
            while v != -1:
                position[v] = len(boundaries)
                boundaries.append(cost[v])
                v = successor[v]
    if boundaries:
        boundaries.pop()
    return position, boundaries


class ThresholdIndex:
    """Constant-time online queries using Kruskal order and range maxima."""

    def __init__(self, network):
        self.n = network.n
        self.position, row = _boundaries(network)
        self.levels = [row]
        half = 1
        while 2 * half <= self.n - 1:
            row = [a if a >= b else b for a, b in zip(row, row[half:])]
            self.levels.append(row)
            half *= 2

    def bottleneck(self, u, v):
        """Least sufficient edge limit, -inf for self and +inf across components."""
        _vertex(self.n, u)
        _vertex(self.n, v)
        a, b = self.position[u], self.position[v]
        if a == b:
            return -inf
        if a > b:
            a, b = b, a
        k = (b - a).bit_length() - 1
        row = self.levels[k]
        return max(row[a], row[b - (1 << k)])

    def connected(self, u, v, threshold):
        _cost(threshold)
        return self.bottleneck(u, v) <= threshold

    def batch(self, queries):
        pos, levels = self.position, self.levels
        out = []
        for u, v, threshold in _batch(self.n, queries).rows:
            a, b = pos[u], pos[v]
            if a == b:
                out.append(True)
                continue
            if a > b:
                a, b = b, a
            k = (b - a).bit_length() - 1
            row = levels[k]
            out.append(row[a] <= threshold and row[b - (1 << k)] <= threshold)
        return out

"""Per-pattern occurrence counts on raw records, radix trees and phrase DAGs.

Each pattern ID receives its own count, even if its bytes duplicate another ID.
No individual occurrence or expanded grammar record needs to be emitted.
"""
from collections import defaultdict

if __package__:
    from . import phrases, prefix
    from ._byte_inputs import entry_limit, exact_bytes
else:
    import phrases
    import prefix
    from _byte_inputs import entry_limit, exact_bytes


class _Histogram:
    def __init__(self, matcher):
        self.matcher = matcher
        self.visits = [0] * matcher.state_count
        self.bytes = 0

    def scan(self, state, data, copies):
        self.bytes += len(data)
        visits = self.visits
        for state in self.matcher._states(state, data):
            visits[state] += copies
        return state

    def finish(self):
        m, freq = self.matcher, self.visits
        ans = [0] * len(m.patterns)
        terminals = []
        # Nonterminal visits belong to the longest terminal suffix, if any.
        for i in range(1, m.state_count):
            if m._ends[i]:
                terminals.append(i)
            elif m._link[i] and freq[i]:
                freq[m._link[i]] += freq[i]
        # Propagating in decreasing length visits every terminal suffix once.
        terminals.sort(key=m._widths.__getitem__, reverse=True)
        for i in terminals:
            for ident in m._ends[i]:
                ans[ident] = freq[i]
            if m._link[i]:
                freq[m._link[i]] += freq[i]
        return ans

    def tree(self, a):
        states = [0] * a.nodes
        pos = a._base
        for i in range(1, a.nodes):
            stop = a._base + a._edge[i]
            weight = a._rank[a._stop[i] - 1] - a._rank[i - 1]
            states[i] = self.scan(states[a._parent[i]], a._blob[pos:stop], weight)
            pos = stop


class _Product:
    """Reachable pairs of grammar symbol and incoming automaton state."""

    def __init__(self, archive, counter, limit):
        self.a = archive
        self.counter = counter
        self.limit = limit
        self.width = counter.matcher._longest
        self.ends = {}
        self.memo = {}
        self.order = []
        self.weights = []
        self.suffix_bytes = 0

    def end(self, node, state, lo, hi):
        # A trie suffix state reaches back at most width bytes. Once a
        # literal supplies that many, its final state is independent of entry.
        independent = hi - lo >= self.width
        if independent:
            if node in self.ends:
                return self.ends[node]
            lo, state = hi - self.width, 0
        self.suffix_bytes += hi - lo
        data = self.a._blob[self.a._base + lo:self.a._base + hi]
        for state in self.counter.matcher._states(state, data):
            pass
        if independent:
            self.ends[node] = state
        return state

    def pair(self, node, state):
        key = node, state
        cached = self.memo.get(key)
        if cached is not None:
            return cached
        x = self.a._left[node - 1]
        y = self.a._right[node - 1]
        if x & phrases._TAG:
            end = self.end(node, state, x ^ phrases._TAG, y)
            item = (node, state, None)
        else:
            left, mid = self.pair(x, state)
            right, end = self.pair(y, mid)
            item = (0, left, right)
        if self.limit is not None and len(self.order) >= self.limit:
            raise MemoryError("histogram product entry limit reached")
        self.memo[key] = answer = (len(self.order), end)
        self.order.append(item)
        self.weights.append(0)
        return answer

    def run(self):
        for root in self.a._roots:
            if root:
                position, _ = self.pair(root, 0)
                self.weights[position] += 1
        # Parents were appended after both children, even when a child was
        # already memoized. Add twice when left and right are the same pair.
        inputs = defaultdict(list)
        for j in range(len(self.order) - 1, -1, -1):
            node, x, y = self.order[j]
            weight = self.weights[j]
            if node:
                inputs[node].append((x, weight))
            else:
                self.weights[x] += weight
                self.weights[y] += weight
        for node, starts in inputs.items():
            lo = self.a._base + (self.a._left[node - 1] ^ phrases._TAG)
            hi = self.a._base + self.a._right[node - 1]
            if len(starts) == 1:
                state, copies = starts[0]
                self.counter.scan(state, self.a._blob[lo:hi], copies)
                continue
            # The first width-1 endpoints can depend on the incoming
            # state. Every subsequent state is identical across all starts.
            cut = min(hi, lo + self.width - 1)
            prefix_bytes = self.a._blob[lo:cut]
            copies = 0
            for state, weight in starts:
                after = self.counter.scan(state, prefix_bytes, weight)
                copies += weight
            if cut < hi:
                self.counter.scan(after, self.a._blob[cut:hi], copies)


def profile(records, matcher, *, max_entries=None):
    """Return per-ID counts and literal byte work. Input records stay independent."""
    max_entries = entry_limit(max_entries)
    counter = _Histogram(matcher)
    suffix_bytes = entries = 0
    if matcher.patterns:
        if isinstance(records, phrases.Archive):
            product = _Product(records, counter, max_entries)
            product.run()
            entries = len(product.memo)
            suffix_bytes = product.suffix_bytes
        elif isinstance(records, prefix.Archive):
            counter.tree(records)
        else:
            for row in records:
                if type(row) is not bytes:
                    row = exact_bytes(row)
                counter.scan(0, row, 1)
    return dict(counts=counter.finish(), bytes_scanned=counter.bytes,
                suffix_bytes=suffix_bytes, entries=entries)


def counts(records, matcher, *, max_entries=None):
    """Count every pattern's overlapping occurrences over a collection of records."""
    return profile(records, matcher, max_entries=max_entries)["counts"]

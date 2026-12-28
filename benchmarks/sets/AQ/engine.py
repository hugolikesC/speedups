"""Exact batch top k via a blocked tree of sorted partial winners."""


def make(spec):
    initial, k = spec
    return _Winners(initial, k)


class _Winners:
    __slots__ = ("k", "width", "base", "rank", "tree", "cut", "pending", "answer")

    def __init__(self, initial, k):
        self.k = k
        # At most k winners per internal node. Give each leaf at least
        # k slots so the sum of all internal capacities stays linear.
        width = self.width = max(32, k)
        base = self.base = 1 << ((len(initial) - 1) // width).bit_length()
        self.rank = [(-score, i) for i, score in enumerate(initial)]
        self.tree = [[] for _ in range(2 * base)]
        self.cut = [None] * (2 * base)
        self.pending = [None] * (2 * base)
        for start in range(0, len(initial), width):
            self.tree[base + start // width] = list(
                range(start, min(start + width, len(initial)))
            )
        for node in range(2 * base - 1, 0, -1):
            self._refresh(node)
        self.answer = tuple(self.tree[1][:k])

    def _refresh(self, node):
        tree, k = self.tree, self.k
        if node < self.base:
            left = node * 2
            if left >= self.base and k < self.width:
                # A leaf's tail can be out of order after skipped updates.
                row = tree[left][:k] + tree[left + 1][:k]
            else:
                row = tree[left] + tree[left + 1]
            tree[node] = row
        else:
            # Leaves retain all IDs so demotions can expose any outsider.
            row = tree[node]
        if row:
            row.sort(key=self.rank.__getitem__)
            if node < self.base:
                del row[k:]
            self.cut[node] = self.rank[row[min(k, len(row)) - 1]]

    def _schedule(self, level, node, best):
        if best > self.cut[node]:
            return
        prior = self.pending[node]
        if prior is None:
            level.append(node)
        elif prior <= best:
            return
        self.pending[node] = best

    def apply(self, request):
        if not request:
            return self.answer

        rank, pending = self.rank, self.pending
        base, width = self.base, self.width
        level = []
        for i, score in request:
            old = rank[i]
            neg = -score
            if old[0] != neg:
                new = rank[i] = (neg, i)
                self._schedule(level, base + i // width, old if old < new else new)

        # Each parent still has its pre-batch cutoff when scheduled.
        # Refresh it only after all its changed children are ready.
        while level:
            parents = []
            for node in level:
                best = pending[node]
                pending[node] = None
                self._refresh(node)
                if node == 1:
                    self.answer = tuple(self.tree[1][:self.k])
                else:
                    self._schedule(parents, node // 2, best)
            level = parents
        return self.answer

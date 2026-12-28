"""Exact batched top-k using cached rankings of contiguous ID blocks."""


def make(spec):
    initial, k = spec
    return _Ranking(initial, k)


class _Ranking:
    def __init__(self, initial, k):
        n = len(initial)
        self._scores = list(initial)
        self._k = k
        self._shift = (n.bit_length() - 1) // 2
        width = 1 << self._shift
        count = (n + width - 1) // width

        # Try about twice the proportional share plus two per full block.
        self._take = min(k, 2 + (2 * width * k) // n)
        self._blocks = [()] * count
        self._heads = [()] * count
        self._marked = [False] * count
        for group in range(count):
            self._refresh(group)
        self._answer = self._select()

    def _refresh(self, group):
        start = group << self._shift
        stop = min(start + (1 << self._shift), len(self._scores))
        ids = range(start, stop)
        score = self._scores.__getitem__
        if self._k == 1:
            winners = (max(ids, key=score),)
        else:
            winners = tuple(sorted(ids, key=score, reverse=True)[:self._k])
        self._blocks[group] = winners
        self._heads[group] = winners[:self._take]

    def _select(self):
        scores = self._scores
        score = scores.__getitem__
        candidates = []
        for head in self._heads:
            candidates.extend(head)
        k = self._k
        if k == 1:
            return (max(candidates, key=score),)
        candidates.sort(key=score, reverse=True)

        # The provisional cutoff can only improve when we add more IDs.
        take = self._take
        if take < min(k, 1 << self._shift):
            last = candidates[k - 1]
            floor = scores[last]
            parts = None
            for group, block in enumerate(self._blocks):
                if len(block) <= take:
                    continue
                first = block[take]
                if scores[first] > floor or (scores[first] == floor and first < last):
                    if parts is None:
                        parts = self._heads.copy()
                    parts[group] = block
            if parts is not None:
                # Restore block order before stable sorting, including on ties.
                candidates = []
                for part in parts:
                    candidates.extend(part)
                candidates.sort(key=score, reverse=True)
        return tuple(candidates[:k])

    def apply(self, request):
        if not request:
            return self._answer

        scores = self._scores
        blocks = self._blocks
        marked = self._marked
        shift = self._shift
        last = self._answer[-1]
        floor = scores[last]
        dirty = []
        changed = False
        for item, new in request:
            old = scores[item]
            if new == old:
                continue
            peak = new if new > old else old
            group = item >> shift
            # An unmarked block still has its original cutoff. Editing the
            # cutoff ID itself always marks the block before the write.
            if not marked[group]:
                local = blocks[group][-1]
                bound = scores[local]
                if peak > bound or (peak == bound and item <= local):
                    marked[group] = True
                    dirty.append(group)
            if not changed and (peak > floor or (peak == floor and item <= last)):
                changed = True
            scores[item] = new

        for group in dirty:
            self._refresh(group)
            marked[group] = False
        if changed:
            self._answer = self._select()
        return self._answer

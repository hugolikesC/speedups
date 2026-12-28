"""Maintain an exact top k inside a sorted list with spare candidates."""

from bisect import bisect_left


_EDIT_LIMIT = 16


def make(spec):
    return _Ranking(*spec)


class _Ranking:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.target = min(len(initial), max(64, 2 * k))
        self._refill()

    def _set_cutoff(self):
        # Every key through this inclusive boundary is present. Keep the
        # boundary fixed between resets, even if its original owner leaves.
        if self.target == len(self.scores):
            self.floor = -10**12
            self.last = self.target - 1
        else:
            neg, self.last = self.keys[-1]
            self.floor = -neg

    def _refill(self):
        scores, target = self.scores, self.target
        n = len(scores)
        if n >= 16 * target:
            # At least target IDs rank as well as the sample's last
            # qualifier, even if scores are correlated with the stride.
            stride = 1 << (((n // target).bit_length() - 1) // 2)
            sample = list(range(0, n, stride))
            sample.sort(key=scores.__getitem__, reverse=True)
            last = sample[target - 1]
            floor = scores[last]
            ids = [i for i, score in enumerate(scores)
                   if score > floor or (score == floor and i <= last)]
        else:
            ids = list(range(n))
        ids.sort(key=scores.__getitem__, reverse=True)
        self.ids = ids[:target]
        self.keys = [(-scores[i], i) for i in self.ids]
        self._set_cutoff()
        self.answer = tuple(self.ids[:self.k])
        return self.answer

    def apply(self, request):
        if not request:
            return self.answer

        scores, floor, last = self.scores, self.floor, self.last
        removed, added = [], []
        losses = 0
        for i, score in request:
            old = scores[i]
            if old == score:
                continue
            scores[i] = score
            if old > floor or (old == floor and i <= last):
                losses += 1
                if losses <= _EDIT_LIMIT:
                    removed.append((-old, i))
            if score > floor or (score == floor and i <= last):
                added.append(i)

        edits = losses + len(added)
        if not edits:
            return self.answer

        keys, ids, k = self.keys, self.ids, self.k
        count = len(keys) - losses + len(added)
        if count < k or edits >= len(scores):
            return self._refill()

        if edits <= _EDIT_LIMIT:
            # Mirroring IDs makes a changed reply a slice and a tuple copy.
            dirty = False
            for key in removed:
                pos = bisect_left(keys, key)
                keys.pop(pos)
                ids.pop(pos)
                if pos < k:
                    dirty = True
            for i in added:
                key = (-scores[i], i)
                pos = bisect_left(keys, key)
                keys.insert(pos, key)
                ids.insert(pos, i)
                if pos < k:
                    dirty = True
        else:
            # Each ID occurs at most once, so stale pairs are exactly the
            # removals. Sorting the concatenation merges two ordered runs.
            if losses:
                keys = [p for p in keys if scores[p[1]] == -p[0]]
                self.keys = keys
            if added:
                incoming = [(-scores[i], i) for i in added]
                incoming.sort()
                keys.extend(incoming)
                keys.sort()
            dirty = True

        if count > 2 * self.target:
            del keys[self.target:]
            if edits <= _EDIT_LIMIT:
                del ids[self.target:]
            self._set_cutoff()
        if edits > _EDIT_LIMIT:
            self.ids = ids = [i for _, i in keys]
        if dirty:
            self.answer = tuple(ids[:k])
        return self.answer

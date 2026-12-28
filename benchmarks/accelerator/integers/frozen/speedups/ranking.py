"""Exact, ordered top-k IDs after batches of score replacements."""

from bisect import bisect_left

__all__ = ("TopK",)


def _validate_initial(initial, k):
    if type(initial) is not tuple:
        raise TypeError("initial must be a plain tuple")
    if type(k) is not int:
        raise TypeError("k must be a plain integer")
    if not 1 <= k <= len(initial):
        raise ValueError("k must be between 1 and the number of scores")
    for score in initial:
        if type(score) is not int:
            raise TypeError("scores must be plain integers")


def _validate_updates(scores, updates):
    """Validate before writing and save the affected scores for rollback."""
    if type(updates) is not tuple:
        raise TypeError("updates must be a plain tuple")
    n = len(scores)
    old = {}
    for pair in updates:
        if type(pair) is not tuple:
            raise TypeError("each replacement must be a plain tuple")
        if len(pair) != 2:
            raise ValueError("each replacement must contain an ID and a score")
        i, value = pair
        if type(i) is not int or type(value) is not int:
            raise TypeError("IDs and scores must be plain integers")
        if not 0 <= i < n:
            raise ValueError("ID outside the score table")
        old[i] = scores[i]
    if len(old) != len(updates):
        raise ValueError("duplicate ID in one batch")
    return old


class TopK:
    """Rank fixed IDs by decreasing integer score, then increasing ID.

    Initial scores are a nonempty plain tuple. Each position is an ID.
    Pass a tuple of distinct (ID, replacement_score) pairs to apply().
    Empty batches read the current result. Use one caller at a time.
    """

    __slots__ = ("_scores", "_k", "_target", "_front", "_keys", "_floor",
                 "_edge", "_answer")

    def __init__(self, initial: tuple[int, ...], k: int):
        _validate_initial(initial, k)
        self._scores = list(initial)
        self._k = k
        self._target = min(len(initial), max(32, 2 * k))
        self._discard_index()

    def _discard_index(self):
        self._answer = self._front = self._keys = self._floor = self._edge = None

    def apply(self, updates: tuple[tuple[int, int], ...]) -> tuple[int, ...]:
        """Commit one batch and return the k winning IDs as an immutable tuple.

        Types must be exact built-ins. Invalid types raise TypeError.
        Invalid IDs, pair lengths and duplicates raise ValueError. A
        rejected batch leaves the scores unchanged.
        """
        if type(updates) is tuple and not updates and self._answer is not None:
            return self._answer

        scores = self._scores
        old = _validate_updates(scores, updates)
        try:
            if self._front is None or 4 * len(updates) >= len(scores):
                # First call and mass refreshes need no per-winner maintenance.
                changed = self._front is None
                for i, value in updates:
                    if scores[i] != value:
                        scores[i] = value
                        changed = True
                if changed:
                    return self._rebuild(reserve=False)
                return self._answer
            return self._edit(updates)
        except BaseException:
            # Never try to repair a partially updated search index.
            for i, value in old.items():
                scores[i] = value
            self._discard_index()
            raise

    def _set_boundary(self):
        if len(self._front) == len(self._scores):
            self._floor = self._edge = None
        else:
            self._edge = self._front[-1]
            self._floor = self._scores[self._edge]

    def _rebuild(self, reserve):
        scores, k = self._scores, self._k
        n = len(scores)
        if k == 1 and not reserve:
            # Both scans are builtins. index returns the first maximum.
            ids = [scores.index(max(scores))]
        else:
            target = self._target
            if n >= 8 * target:
                # Even this subset supplies target scores at or above low.
                # Include ties. A biased sample can admit the whole table.
                stride = 1 << (((n // target).bit_length() - 1) // 2)
                low = sorted(scores[::stride])[-target]
                ids = [i for i, score in enumerate(scores) if score >= low]
            else:
                ids = list(range(n))
            # IDs enter in ascending order, so stable sorting breaks ties.
            ids.sort(key=scores.__getitem__, reverse=True)
            del ids[target:]
        self._front = ids
        self._keys = None
        self._set_boundary()
        self._answer = tuple(ids[:k])
        return self._answer

    def _edit(self, updates):
        scores, ids = self._scores, self._front
        floor, edge = self._floor, self._edge
        count = len(ids)
        affected = []
        for i, value in updates:
            before = scores[i]
            if before == value:
                continue
            scores[i] = value
            # A fixed cutoff certifies completeness, even after its owner moves.
            if floor is not None:
                was = before > floor or (before == floor and i <= edge)
                now = value > floor or (value == floor and i <= edge)
                if not (was or now):
                    continue
                count += now - was
            affected.append(i)

        if not affected:
            return self._answer
        k = self._k
        if count < k:
            return self._rebuild(reserve=True)

        # All changed candidates, including demotions, join the sorted list.
        # Exactly its first count entries still qualify. One point of score
        # outweighs any ID difference, including for unbounded signed scores.
        n = len(scores)
        keys = self._keys
        if keys is not None and len(affected) <= 8:
            lookup = keys.__getitem__
            dirty = False
            for i in affected:
                prior = keys.get(i)
                if prior is not None:
                    pos = bisect_left(ids, prior, key=lookup)
                    ids.pop(pos)
                    if pos < k:
                        dirty = True
                value = keys[i] = i - n * scores[i]
                pos = bisect_left(ids, value, key=lookup)
                ids.insert(pos, i)
                if pos < k:
                    dirty = True
        else:
            # Build the auxiliary keys only once an edit reaches the front.
            if keys is None:
                self._keys = keys = {i: i - n * scores[i] for i in ids}
            for i in affected:
                if i not in keys:
                    ids.append(i)
                keys[i] = i - n * scores[i]
            ids.sort(key=keys.__getitem__)
            dirty = True

        keep = self._target if count > 2 * self._target else count
        if keep < len(ids):
            for i in ids[keep:]:
                del keys[i]
            del ids[keep:]
        if keep < count:
            self._set_boundary()
        if dirty:
            self._answer = tuple(ids[:k])
        return self._answer

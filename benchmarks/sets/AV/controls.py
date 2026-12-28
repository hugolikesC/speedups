"""Exact top-k controls for batches of score replacements."""

import heapq


class _Control:
    __slots__ = ("_scores", "_ids", "_k", "_answer")

    def __init__(self, spec):
        initial, self._k = spec
        self._scores = list(initial)
        self._ids = range(len(initial))
        self._answer = self._select()

    def apply(self, request):
        if request:
            scores = self._scores
            for item, score in request:
                scores[item] = score
            self._answer = self._select()
        return self._answer


# Both selectors preserve input order on ties. The range visits smaller IDs first.
class Whole(_Control):
    """Sort every ID by descending score, then keep the first k."""

    __slots__ = ()

    def _select(self):
        ranked = sorted(self._ids, key=self._scores.__getitem__, reverse=True)
        return tuple(ranked[:self._k])


class Basic(_Control):
    """Select the first k IDs with heapq.nlargest."""

    __slots__ = ()

    def _select(self):
        return tuple(heapq.nlargest(self._k, self._ids, key=self._scores.__getitem__))

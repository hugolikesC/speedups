"""Exact snapshot summaries with demand-driven binary subdivision."""

_MIN = 4096
_DEPTH = 5


class _Engine:
    __slots__ = ("_scan", "_merge", "_last")

    def __init__(self, scan, merge):
        self._scan = scan
        self._merge = merge
        self._last = None

    def apply(self, data):
        old = self._last
        if old is not None:
            raw = old[0]
            if data == raw:
                return old[1]
            # Every reuse path needs at least one unchanged end byte.
            if (len(data) >= _MIN and raw
                    and (data[0] == raw[0] or data[-1] == raw[-1])):
                self._last = self._replace(old, data, _DEPTH)
                return self._last[1]
        answer = self._scan(data)
        self._last = (data, answer, None, None)
        return answer

    def _leaf(self, data):
        return data, self._scan(data), None, None

    def _join(self, data, left, right):
        return data, self._merge(left[1], right[1]), left, right

    def _replace(self, old, data, depth):
        # A node holds its bytes, answer and either two children or none.
        raw, answer, left, right = old
        n = len(data)
        m = len(raw)
        if n < m and left is not None:
            if data == left[0]:
                return left
            if data == right[0]:
                return right
        if depth == 0 or n < _MIN or m < _MIN or n > 2 * m or m > 2 * n:
            return self._leaf(data)

        if n > m:
            # Keep only the combined answer, never a chain of versions.
            if data.startswith(raw):
                return data, self._merge(answer, self._scan(data[m:])), None, None
            if data.endswith(raw):
                return data, self._merge(self._scan(data[:-m]), answer), None, None

        if left is not None:
            a = len(left[0])
            b = len(right[0])
            # The matched child stays at its end. Its sibling absorbs the
            # entire length change. Reject a cut that would become too skewed.
            if n <= 4 * a <= 3 * n and data.startswith(left[0]):
                tail = self._replace(right, data[a:], depth - 1)
                return self._join(data, left, tail)
            if n <= 4 * b <= 3 * n and data.endswith(right[0]):
                head = self._replace(left, data[:-b], depth - 1)
                return self._join(data, head, right)

            # An edit may straddle the cut. Only descend on both sides if
            # each has a reusable outer grandchild at the original offsets.
            if (m == n and left[2] is not None and right[3] is not None
                    and data.startswith(left[2][0]) and data.endswith(right[3][0])):
                head = self._replace(left, data[:a], depth - 1)
                tail = self._replace(right, data[a:], depth - 1)
                return self._join(data, head, tail)

        # Promote just one level. Probe two bytes before slicing a flank.
        # An off-centre cut leaves a middle edit on one side.
        k = 3 * n // 8
        if data[0] == raw[0] and data[k - 1] == raw[k - 1]:
            head = raw[:k]
            if data.startswith(head):
                return self._join(data, self._leaf(head), self._leaf(data[k:]))
        if data[-1] == raw[-1] and data[-k] == raw[-k]:
            tail = raw[-k:]
            if data.endswith(tail):
                return self._join(data, self._leaf(data[:-k]), self._leaf(tail))
        return self._leaf(data)


def make(scan, merge):
    """Return an independent engine for deterministic concatenation summaries."""
    return _Engine(scan, merge)

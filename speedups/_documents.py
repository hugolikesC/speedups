"""Compose a whole-document reduction with reusable pure transformations."""
from __future__ import annotations

from struct import Struct
from typing import NamedTuple

from .revisions import SnapshotReducer


__all__ = ("Documents", "DocumentStats")
_DOUBLE = Struct("!d")


class DocumentStats(NamedTuple):
    """Work on successful requests since clear, excluding verification."""

    requests: int
    scans: int
    bytes_scanned: int
    merges: int
    transforms: int
    reused_transforms: int


_EMPTY = DocumentStats(0, 0, 0, 0, 0, 0)


def _scalar(a, b, checking):
    kind = type(a)
    if kind is not type(b):
        return False
    if a is None or kind is bool or kind is int or kind is str or kind is bytes:
        return a == b
    if kind is float:
        # A transform can observe the sign of zero. Never admit NaNs as
        # keys. Verification compares their exact binary representation.
        if not checking and a != a:
            return False
        return _DOUBLE.pack(a) == _DOUBLE.pack(b)
    if checking:
        raise TypeError("verification requires plain immutable scalars or tuples of them")
    return False


def _same(a, b, checking=False):
    """Exact value equivalence without hashing summaries or invoking their hooks."""
    if type(a) is not tuple:
        return _scalar(a, b, checking)
    if type(b) is not tuple or len(a) != len(b):
        return False
    # Avoid deep recursion and exponential visits to shared subtuples.
    # The roots keep all descendants alive for this single comparison.
    pending = [zip(a, b)]
    seen = set()
    while pending:
        for x, y in pending[-1]:
            if type(x) is tuple:
                if type(y) is not tuple or len(x) != len(y):
                    return False
                pair = id(x), id(y)
                if pair not in seen:
                    seen.add(pair)
                    pending.append(zip(x, y))
                    break
            elif not _scalar(x, y, checking):
                return False
        else:
            pending.pop()
    return True


class _Callbacks:
    """Count reducer work without holding a reference back to its owner."""

    __slots__ = ("scan", "merge", "scans", "volume", "merges")

    def __init__(self, scan, merge):
        self.scan, self.merge = scan, merge
        self.reset()

    def reset(self):
        self.scans = self.volume = self.merges = 0

    def read(self, raw):
        self.scans += 1
        self.volume += len(raw)
        return self.scan(raw)

    def join(self, left, right):
        self.merges += 1
        return self.merge(left, right)


class Documents:
    """Reduce complete bytes, then transform the resulting summary in order.

    Supply pure callbacks and immutable shareable values. For every pair of
    byte strings, merge(scan(a), scan(b)) must be equivalent to scan(a+b).
    Each transformation must depend on its input value alone. Use a separate
    instance per stream and one caller per instance at a time.
    """

    __slots__ = ("_ops", "_strategy", "_verify", "_reducer", "_posts", "_history",
                 "_stats", "_busy")

    def __init__(self, scan, merge, *, strategy="auto", verify=False):
        if not callable(scan) or not callable(merge):
            raise TypeError("scan and merge must be callable")
        if type(strategy) is not str:
            raise TypeError("strategy must be a plain string")
        if strategy not in ("auto", "reuse", "direct"):
            raise ValueError("unknown documents strategy")
        if type(verify) is not bool:
            raise TypeError("verify must be a boolean")
        self._ops = ops = _Callbacks(scan, merge)
        self._strategy = strategy
        self._verify = verify
        self._reducer = None if strategy == "direct" else SnapshotReducer(ops.read, ops.join)
        self._posts = ()
        self._history = None
        self._stats = _EMPTY
        self._busy = False

    def then(self, post) -> Documents:
        """Return an independent, empty stream with one more pure transformation."""
        if self._busy:
            raise RuntimeError("Documents is already in use")
        if not callable(post):
            raise TypeError("post must be callable")
        child = Documents(self._ops.scan, self._ops.merge, strategy=self._strategy, verify=self._verify)
        child._posts = self._posts + (post,)
        return child

    @property
    def stats(self) -> DocumentStats:
        """Return immutable cumulative counts. Repeated inputs count as requests."""
        return self._stats

    def _forget(self):
        self._history = None
        if self._reducer is not None:
            self._reducer.clear()

    def clear(self) -> None:
        """Release all saved state and reset counts, retaining the callbacks."""
        if self._busy:
            raise RuntimeError("Documents is already in use")
        self._busy = True
        try:
            self._forget()
            self._stats = _EMPTY
        finally:
            self._busy = False

    def _transform(self, summary):
        old = self._history
        values = [summary]
        for i, post in enumerate(self._posts):
            # Induction on the remaining pure functions gives an unchanged
            # suffix whenever the next input has the same exact value.
            if old is not None and _same(values[-1], old[i]):
                if i == 0:
                    return old, 0
                values.extend(old[i+1:])
                return tuple(values), i
            values.append(post(values[-1]))
        return tuple(values), len(self._posts)

    def _check(self, data, values):
        reference = self._ops.scan(data)
        if not _same(reference, values[0], checking=True):
            raise AssertionError("document summary failed verification")
        for i, post in enumerate(self._posts, 1):
            reference = post(reference)
            if not _same(reference, values[i], checking=True):
                raise AssertionError(f"document transformation {i} failed verification")

    def apply(self, data: bytes):
        """Return the last stage's immutable result for the complete document."""
        if self._busy:
            raise RuntimeError("Documents is already in use")
        if type(data) is not bytes:
            raise TypeError("data must be plain bytes")
        ops, reducer, prior = self._ops, self._reducer, self._stats
        self._busy = True
        try:
            if reducer is None:
                summary = ops.scan(data)
                scans, volume, merges = 1, len(data), 0
            else:
                ops.reset()
                summary = reducer.apply(data)
                scans, volume, merges = ops.scans, ops.volume, ops.merges
            if not self._posts:
                answer, ran = summary, 0
                if self._verify:
                    self._check(data, (summary,))
            elif reducer is None and not self._verify:
                # A direct pipeline needs no history of intermediate results.
                answer, ran = summary, len(self._posts)
                for post in self._posts:
                    answer = post(answer)
            else:
                values, ran = self._transform(summary)
                if self._verify:
                    self._check(data, values)
                if reducer is not None:
                    self._history = values
                answer = values[-1]
            self._stats = DocumentStats(
                prior.requests + 1, prior.scans + scans, prior.bytes_scanned + volume,
                prior.merges + merges, prior.transforms + ran,
                prior.reused_transforms + len(self._posts) - ran)
            return answer
        except BaseException as error:
            # SnapshotReducer may already have advanced before a later stage
            # failed. The next request must start from a clean reduction.
            self._forget()
            self._stats = prior
            if isinstance(error, StopIteration):
                raise RuntimeError("a document callback raised StopIteration") from error
            raise
        finally:
            self._busy = False

"""Rank statistics and threshold optimization under exact count changes.

A row is (integer score, positive: bool). Larger scores mean higher
priority. Equal scores cannot be split. One can also use the dense ranks
of any fixed collection of distinct sortable values.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, NamedTuple


class Selection(NamedTuple):
    threshold: int
    positive: int
    negative: int


@dataclass(frozen=True, slots=True)
class Report:
    positive: int
    negative: int
    twice_wins: int
    threshold: int
    accepted_positive: int
    accepted_negative: int
    utility: int

    @property
    def auc(self) -> Fraction | None:
        """P(a positive row outranks a negative row) + half the tie probability."""
        den = 2 * self.positive * self.negative
        return Fraction(self.twice_wins, den) if den else None

    @property
    def coverage(self) -> Fraction | None:
        n = self.positive + self.negative
        k = self.accepted_positive + self.accepted_negative
        return Fraction(k, n) if n else None

    @property
    def recall(self) -> Fraction | None:
        """Fraction of all positives that are selected."""
        return Fraction(self.accepted_positive, self.positive) if self.positive else None

    @property
    def precision(self) -> Fraction | None:
        """Positive share among selected rows, undefined if all are rejected."""
        k = self.accepted_positive + self.accepted_negative
        return Fraction(self.accepted_positive, k) if k else None


# A node stores (positive, negative, twice_wins, best_gain, best_count, cut).
# Its left child has strictly HIGHER scores than its right child.
def _join(left, right, reward, penalty):
    if left is None:
        return right
    if right is None:
        return left
    a, b, wins, gain, count, cut = left
    c, d, other, gain2, count2, cut2 = right
    # A prefix either stays on the left or takes all of it and a nonempty
    # optimal prefix of the right. The latter accepts more on a gain tie.
    if count2:
        combined = reward * a - penalty * b + gain2
        if combined >= gain:
            gain, count, cut = combined, a + b + count2, cut2
    return a + c, b + d, wins + other + 2 * a * d, gain, count, cut


def _leaf(score, positive, negative, reward, penalty, reject):
    if not (positive or negative):
        return None
    gain = reward * positive - penalty * negative
    if gain < 0:
        return positive, negative, positive * negative, 0, 0, reject
    return positive, negative, positive * negative, gain, positive + negative, score


def _integer(value, name):
    if type(value) is not int:
        raise TypeError(f"{name} must be a plain integer")


def _row(score, positive, bins):
    _integer(score, "score")
    if not 0 <= score < bins:
        raise ValueError("score outside the configured range")
    if type(positive) is not bool:
        raise TypeError("positive must be a bool")


def _histogram(bins, rows):
    _integer(bins, "bins")
    if bins < 1:
        raise ValueError("need bins >= 1")
    yes, no = [0] * bins, [0] * bins
    for score, positive in rows:
        if type(score) is not int or type(positive) is not bool or not 0 <= score < bins:
            _row(score, positive, bins)
        (yes if positive else no)[score] += 1
    return yes, no


class RankTable:
    """Maintain tied AUROC and the best reject threshold over integer scores.

    The objective is reward * accepted_positive - penalty * accepted_negative.
    Rejecting all is always possible. On ties accept the most rows, then
    use the highest threshold giving that set. Threshold bins rejects all rows.

    Only counts are retained, so the caller must identify rows and supply
    their old values for corrections. This mutable table is single-writer.
    """
    __slots__ = ("_bins", "_reward", "_penalty", "_size", "_tree")

    def __init__(self, bins: int, rows: Iterable[tuple[int, bool]] = (), *,
                 reward: int = 1, penalty: int = 1):
        _integer(reward, "reward")
        _integer(penalty, "penalty")
        if reward < 1 or penalty < 0:
            raise ValueError("need reward >= 1 and penalty >= 0")
        yes, no = _histogram(bins, rows)
        self._bins, self._reward, self._penalty = bins, reward, penalty
        self._size = size = 1 << (bins - 1).bit_length()
        self._tree = tree = [None] * (2 * size)
        for score in range(bins):
            tree[size + bins - 1 - score] = _leaf(
                score, yes[score], no[score], reward, penalty, bins)
        for i in range(size - 1, 0, -1):
            tree[i] = _join(tree[2*i], tree[2*i + 1], reward, penalty)

    @property
    def bins(self) -> int:
        return self._bins

    def report(self) -> Report:
        """Return integer sufficient statistics. The rational fields are lazy."""
        root = self._tree[1]
        if root is None:
            return Report(0, 0, 0, self._bins, 0, 0, 0)
        a, b, wins, gain, count, cut = root
        # gain = reward*good - penalty*(count-good), with exact division.
        good = (gain + self._penalty * count) // (self._reward + self._penalty)
        return Report(a, b, wins, cut, good, count - good, gain)

    def at(self, threshold: int) -> tuple[int, int]:
        """Return (positive, negative) among rows with score >= threshold."""
        _integer(threshold, "threshold")
        if not 0 <= threshold <= self._bins:
            raise ValueError("threshold must be between 0 and bins inclusive")
        end = self._size + self._bins - threshold
        a = b = 0
        tree = self._tree
        # Decompose the half-open prefix into left siblings on its right edge.
        if end == 2 * self._size:
            root = tree[1]
            return (root[0], root[1]) if root else (0, 0)
        while end > 1:
            if end & 1:
                part = tree[end - 1]
                if part:
                    a += part[0]
                    b += part[1]
            end >>= 1
        return a, b

    def top(self, k: int) -> Selection:
        """Return (threshold, positive, negative) for the top k, including ties.

        Select no rows if k is zero. Otherwise select every row tied with
        or above the k-th score. Require 0 <= k <= the total number of rows.
        """
        _integer(k, "k")
        tree = self._tree
        if k == 0:
            return Selection(self._bins, 0, 0)
        root = tree[1]
        if k < 0 or not root or k > root[0] + root[1]:
            raise ValueError("k outside the row count")
        i = 1
        a = b = 0
        while i < self._size:
            i *= 2
            child = tree[i]
            if child:
                n = child[0] + child[1]
                if n >= k:
                    continue
                a += child[0]
                b += child[1]
                k -= n
            i += 1
        leaf = tree[i]
        return Selection(self._size + self._bins - 1 - i, a + leaf[0], b + leaf[1])

    def adjust(self, deltas: Iterable[tuple[int, bool, int]]) -> None:
        """Apply net count changes after validating the entire batch.

        Triples are (score, positive, signed count). Coalescing before checking
        underflow allows arbitrary order within one batch. Invalid input or a
        failing iterator discards this batch. If the iterator independently
        edits the table, those successful edits remain in effect.
        """
        bins, tree = self._bins, self._tree
        reward, penalty = self._reward, self._penalty
        pending = {}
        for score, positive, delta in deltas:
            _row(score, positive, bins)
            _integer(delta, "delta")
            i = self._size + bins - 1 - score
            if i not in pending:
                pending[i] = [0, 0]
            pending[i][0 if positive else 1] += delta
        # Read the table only after consuming the iterator.
        for i, values in pending.items():
            old = tree[i]
            if old:
                values[0] += old[0]
                values[1] += old[1]
            if values[0] < 0 or values[1] < 0:
                raise ValueError("negative count at a score")
        for i, (a, b) in pending.items():
            score = self._size + bins - 1 - i
            tree[i] = _leaf(score, a, b, reward, penalty, bins)
        # Rebuild each affected internal node once, from the leaves upwards.
        # A dense pass avoids constructing large sets for a bulk replacement.
        if 4 * len(pending) >= bins:
            for i in range(self._size - 1, 0, -1):
                tree[i] = _join(tree[2*i], tree[2*i + 1], reward, penalty)
        else:
            level = {i >> 1 for i in pending}
            while level and 0 not in level:
                for i in level:
                    tree[i] = _join(tree[2*i], tree[2*i + 1], reward, penalty)
                level = {i >> 1 for i in level}

    def replace(self, old: tuple[int, bool], new: tuple[int, bool]) -> None:
        """Move one observation, rejecting a missing source even on a no-op."""
        a, u = old
        b, v = new
        _row(a, u, self._bins)
        _row(b, v, self._bins)
        bins, tree = self._bins, self._tree
        reward, penalty = self._reward, self._penalty
        edge = self._size + bins - 1
        i, j = edge - a, edge - b
        source = tree[i]
        if not source or not source[0 if u else 1]:
            raise ValueError("missing observation")
        if a == b and u == v:
            return
        # Avoid a dictionary and a set per level for the common two-bin case.
        p = source[0] - u
        q = source[1] - (not u)
        if i != j:
            tree[i] = _leaf(a, p, q, reward, penalty, bins)
            dest = tree[j]
            p, q = (dest[0], dest[1]) if dest else (0, 0)
        tree[j] = _leaf(b, p + v, q + (not v), reward, penalty, bins)
        while i > 1:
            i >>= 1
            j >>= 1
            tree[i] = _join(tree[2*i], tree[2*i + 1], reward, penalty)
            if i != j:
                tree[j] = _join(tree[2*j], tree[2*j + 1], reward, penalty)

    def frontier(self) -> "Frontier":
        """Freeze an upper hull for many cost ratios or F-scores on this snapshot."""
        return Frontier(self)


class _Edges:
    """Search increasing rational breakpoints with one exact tie check.

    Denominators are at most D, so two distinct breakpoints are at least
    1/D² apart. Their scaled floors are strictly increasing. A query may
    have ANY denominator. At most one edge shares its floor.
    """
    __slots__ = ("scale", "limit", "keys", "ratios")

    def __init__(self, limit, ratios):
        self.limit = limit
        self.scale = limit * limit
        self.ratios = ratios
        self.keys = tuple(self.scale * n // d for n, d in ratios)

    def passed(self, a, b):
        key = self.scale * a // b
        if b <= self.limit:
            # An equal floor then forces equal rationals by the same separation.
            return bisect_right(self.keys, key)
        i = bisect_left(self.keys, key)
        if i < len(self.keys) and self.keys[i] == key:
            n, d = self.ratios[i]
            if a * d >= b * n:
                i += 1
        return i


class Frontier:
    """Upper convex hull of achievable cuts, stored in decreasing score order.

    The x coordinate is the number of accepted negatives, y the number of
    accepted positives. All retained vertices are actual, unsplit cuts.
    Build a fresh snapshot after updates. Queries take O(log vertices).
    """
    __slots__ = ("_points", "_utility", "_fscore")

    def __init__(self, table: RankTable):
        first = table._size
        self._build(table.bins, (table._tree[first + i] for i in range(table.bins)))

    @classmethod
    def from_rows(cls, bins: int, rows: Iterable[tuple[int, bool]]) -> "Frontier":
        """Build a static hull directly, without allocating a mutable tree."""
        yes, no = _histogram(bins, rows)
        obj = cls.__new__(cls)
        obj._build(bins, zip(reversed(yes), reversed(no)))
        return obj

    def _build(self, bins, descending_counts):
        points = [(bins, 0, 0)]
        positives = negatives = 0
        for i, leaf in enumerate(descending_counts):
            score = bins - 1 - i
            if not leaf or not (leaf[0] or leaf[1]):
                continue
            positives += leaf[0]
            negatives += leaf[1]
            while len(points) >= 2:
                _, y1, x1 = points[-2]
                _, y2, x2 = points[-1]
                # Keep strictly decreasing slopes, including a possible
                # vertical first edge. Collinear ties favor the last point.
                if (y2 - y1) * (negatives - x2) > (positives - y2) * (x2 - x1):
                    break
                points.pop()
            points.append((score, positives, negatives))
        self._points = tuple(Selection(*point) for point in points)
        utility, fscore = [], []
        limit = 1
        for (_, a, b), (_, c, d) in zip(points, points[1:]):
            y, x = c - a, d - b
            if y:  # A horizontal last edge only wins at zero penalty.
                utility.append((x, y))
                fscore.append((a*x - b*y, y))
                limit = max(limit, y)
        self._utility = _Edges(limit, tuple(utility))
        self._fscore = _Edges(limit, tuple(fscore))

    @property
    def vertices(self) -> tuple[Selection, ...]:
        return self._points

    def best(self, reward: int = 1, penalty: int = 1) -> Selection:
        """Maximize reward * accepted positives - penalty * accepted negatives."""
        _integer(reward, "reward")
        _integer(penalty, "penalty")
        if reward < 1 or penalty < 0:
            raise ValueError("need reward >= 1 and penalty >= 0")
        if not penalty:
            return self._points[-1]
        return self._points[self._utility.passed(reward, penalty)]

    def best_many(self, settings: Iterable[tuple[int, int]]) -> list[Selection]:
        """Return the cuts for (reward, penalty) pairs in the supplied order."""
        edges = self._utility
        scale, keys, limit = edges.scale, edges.keys, edges.limit
        points = self._points
        result = []
        for r, p in settings:
            if type(r) is not int or type(p) is not int or r <= 0 or p < 0:
                self.best(r, p)  # Raise the same error as the scalar method.
            if 0 < p <= limit:
                index = bisect_right(keys, scale * r // p)
            else:
                index = edges.passed(r, p) if p else -1
            result.append(points[index])
        return result

    def best_f(self, beta_squared: int | Fraction = 1) -> tuple[Selection, Fraction]:
        """Choose the best F-beta cutoff for a positive rational beta squared.

        A tie favors the largest selected population. With zero positives
        the maximum is defined as zero, selecting all rows under this rule.
        """
        if type(beta_squared) not in (int, Fraction):
            raise TypeError("beta_squared must be an int or Fraction")
        if beta_squared <= 0:
            raise ValueError("beta_squared must be positive")
        points = self._points
        total = points[-1].positive
        if not total:
            return points[-1], Fraction(0)
        u, v = beta_squared.numerator, beta_squared.denominator
        offset = u * total
        choice = points[self._fscore.passed(offset, v)]
        _, a, b = choice
        return choice, Fraction((u + v) * a, offset + v * (a + b))

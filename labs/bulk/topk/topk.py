"""Exact weighted top-k selection for packed Boolean records, Python 3.10+."""

from __future__ import annotations

from dataclasses import dataclass
from operator import mul
from typing import Iterable


def _natural(x: int, name: str) -> int:
    if type(x) is not int or x < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return x


def _masks(items: Iterable[int], width: int) -> tuple[int, ...]:
    items = tuple(items)
    if any(type(x) is not int or x < 0 or x.bit_length() > width for x in items):
        raise ValueError("out-of-range Boolean record or column")
    return items


def _axis(bit: int, byte_count: int) -> int:
    """Mask of packed positions whose bit number has coordinate 'bit' set."""
    if bit < 3:
        pattern = (b"\xaa", b"\xcc", b"\xf0")[bit]
    else:
        size = 1 << (bit - 3)
        pattern = b"\x00" * size + b"\xff" * size
    return int.from_bytes(pattern * (byte_count // len(pattern)), "little")


def _transpose(rows: tuple[int, ...], width: int) -> tuple[int, ...]:
    """Swap row/column coordinates in a zero-padded rectangular bit matrix."""
    if not width or not rows:
        return (0,) * width
    cbits = max(3, (width - 1).bit_length())
    rbits = max(3, (len(rows) - 1).bit_length())
    size = 1 << (cbits + rbits - 3)
    stride = 1 << (cbits - 3)
    packed = int.from_bytes(b"".join(x.to_bytes(stride, "little") for x in rows), "little")
    # Packed bit index originally has the column coordinates at the low end.
    # Exchange two index coordinates at once throughout the entire matrix.
    axes = list(range(cbits + rbits))
    for i in range(len(axes)):
        wanted = (i + cbits) % len(axes)
        if axes[i] == wanted:
            continue
        j = axes.index(wanted, i + 1)
        delta = (1 << j) - (1 << i)
        mask = _axis(i, size) & (_axis(j, size) >> (1 << j))
        differences = (packed ^ (packed >> delta)) & mask
        packed ^= differences ^ (differences << delta)
        axes[i], axes[j] = axes[j], axes[i]
    stride = 1 << (rbits - 3)
    data = packed.to_bytes(size, "little")
    return tuple(int.from_bytes(data[i:i + stride], "little")
                 for i in range(0, width * stride, stride))


def _take_low(mask: int, number: int) -> int:
    """Keep the first 'number' set bits. The caller ensures 0 < number <= count."""
    if number == mask.bit_count():
        return mask
    if number <= 8:
        kept = 0
        for _ in range(number):
            bit = mask & -mask
            kept |= bit
            mask ^= bit
        return kept
    lo, hi = 0, mask.bit_length()
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if (mask & ((1 << mid) - 1)).bit_count() < number:
            lo = mid
        else:
            hi = mid
    return mask & ((1 << hi) - 1)


@dataclass(frozen=True, slots=True)
class Cut:
    """Boundary score and row masks. Selected contains at most k rows."""
    score: int | None
    above: int
    tied: int
    selected: int


def _emit(groups, k: int, ties: bool, eligible: int | None = None):
    result = []
    for score, mask in groups:
        if eligible is not None:
            mask &= eligible
        while mask:
            bit = mask & -mask
            result.append((bit.bit_length() - 1, score))
            if not ties and len(result) == k:
                return result
            mask ^= bit
        if len(result) >= k:
            break
    return result


class Scores:
    """Exact integer scores represented by a constant and descending bit planes."""

    __slots__ = ("_all", "_offset", "_planes")

    def __init__(self, universe: int, offset: int, planes: list[tuple[int, int]]):
        self._all = universe
        self._offset = offset
        # Keep direct queries consistent with cached rankings after caller edits.
        self._planes = tuple(map(tuple, planes))

    def _eligible(self, eligible: int | None) -> int:
        if eligible is None:
            return self._all
        if type(eligible) is not int or eligible < 0 or eligible > self._all:
            raise ValueError("eligible must be a mask of existing rows")
        return eligible

    def score(self, row: int) -> int:
        """Read one final score, for an existing zero-based row."""
        if type(row) is not int or not 0 <= row < self._all.bit_length():
            raise IndexError("invalid row")
        bit = 1 << row
        return self._offset + sum(value for value, mask in self._planes if bit & mask)

    def cut(self, k: int, eligible: int | None = None) -> Cut:
        """Partition eligible rows at the kth score, resolving ties by row number."""
        _natural(k, "k")
        current = self._eligible(eligible)
        remaining = min(k, current.bit_count())
        if not remaining:
            return Cut(None, 0, 0, 0)
        above = 0
        score = self._offset
        for value, plane in self._planes:
            high = current & plane
            count = high.bit_count()
            if count >= remaining:
                current = high
                score += value
            else:
                above |= high
                current ^= high
                remaining -= count
        return Cut(score, above, current, above | _take_low(current, remaining))

    def topk(self, k: int, eligible: int | None = None, *,
             ties: bool = False) -> list[tuple[int, int]]:
        """Return (row, score) ordered by descending score then ascending row.

        Set ties=True to also return every remaining row at the cutoff score.
        """
        _natural(k, "k")
        if type(ties) is not bool:
            raise ValueError("ties must be Boolean")
        mask = self._eligible(eligible)
        if not k or not mask:
            return []
        return _emit(self._groups(mask), k, ties)

    def _groups(self, mask: int):
        planes = self._planes
        stack = [(0, mask, self._offset)] if mask else []
        # Highest branch first. Each pending subtree scores strictly less
        # than the one currently being visited.
        while stack:
            depth, mask, score = stack.pop()
            while depth < len(planes):
                value, plane = planes[depth]
                depth += 1
                high = mask & plane
                if high:
                    if high != mask:
                        stack.append((depth, mask ^ high, score))
                    mask = high
                    score += value
            yield score, mask

    def ranked(self) -> Ranked:
        """Precompute score groups for many eligibility filters at these weights."""
        return Ranked(self)


class Ranked:
    """One disjoint row mask per distinct score, ordered high to low."""

    __slots__ = ("_scores", "_groups", "_prefix")

    def __init__(self, scores: Scores):
        self._scores = scores
        self._groups = tuple(scores._groups(scores._all))
        self._prefix = None

    def __len__(self) -> int:
        return len(self._groups)

    def topk(self, k: int, eligible: int | None = None, *,
             ties: bool = False) -> list[tuple[int, int]]:
        _natural(k, "k")
        if type(ties) is not bool:
            raise ValueError("ties must be Boolean")
        mask = self._scores._eligible(eligible)
        if not k or not mask:
            return []
        return _emit(self._groups, k, ties, mask)

    def cut(self, k: int, eligible: int | None = None) -> Cut:
        """Find a rank boundary by binary search on cumulative group masks."""
        _natural(k, "k")
        mask = self._scores._eligible(eligible)
        number = min(k, mask.bit_count())
        if not number:
            return Cut(None, 0, 0, 0)
        if self._prefix is None:
            prefix = [0]
            for _, rows in self._groups:
                prefix.append(prefix[-1] | rows)
            self._prefix = prefix
        prefix = self._prefix
        lo, hi = 0, len(self._groups)
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if (prefix[mid] & mask).bit_count() < number:
                lo = mid
            else:
                hi = mid
        score, group = self._groups[lo]
        above = prefix[lo] & mask
        tied = group & mask
        picked = _take_low(tied, number - above.bit_count())
        return Cut(score, above, tied, above | picked)


class Records:
    """Boolean data as columns of row masks. Bit 0 is the first row."""

    __slots__ = ("n", "columns")

    def __init__(self, count: int, columns: Iterable[int]):
        self.n = _natural(count, "count")
        self.columns = _masks(columns, count)

    @classmethod
    def from_rows(cls, rows: Iterable[int], width: int) -> Records:
        """Transpose packed rows. Bit j in each input is Boolean field j."""
        _natural(width, "width")
        packed = _masks(rows, width)
        return cls(len(packed), _transpose(packed, width))

    def weigh(self, weights: Iterable[int]) -> Scores:
        """Compute one score vector. Weights may be signed and arbitrarily wide."""
        weights = tuple(weights)
        if len(weights) != len(self.columns):
            raise ValueError("one integer weight per field is required")
        universe = (1 << self.n) - 1
        offset = 0
        pending: dict[int, list[int]] = {}
        for column, w in zip(self.columns, weights):
            if type(w) is not int:
                raise ValueError("weights must be integers")
            if not column or not w:
                continue
            if column == universe:
                offset += w
                continue
            if w < 0:
                # -a*x == -a + a*(1-x), with a >= 0.
                offset += w
                column ^= universe
                w = -w
            while w:
                bit = w & -w
                pending.setdefault(bit, []).append(column)
                w ^= bit

        # Consume powers from least to most significant. A full adder
        # replaces three masks by one sum mask and one double-valued carry.
        levels = sorted(pending, reverse=True)
        planes = []
        while levels:
            value = levels.pop()
            group = pending.pop(value)
            if len(group) > 1:
                next_value = value << 1
                carry = pending.get(next_value)
                if carry is None:
                    carry = pending[next_value] = []
                    levels.append(next_value)
                while len(group) >= 3:
                    a, b, c = group.pop(), group.pop(), group.pop()
                    partial = a ^ b
                    group.append(partial ^ c)
                    carry.append((a & b) | (partial & c))
                if len(group) == 2:
                    a, b = group
                    carry.append(a & b)
                    group[0] = a ^ b
            plane = group[0]
            if plane == universe:
                offset += value
            elif plane:
                planes.append((value, plane))
        planes.reverse()
        return Scores(universe, offset, planes)


def _byte_columns(rows: tuple[int, ...], width: int) -> tuple[int, ...]:
    """Spread one field into the low bit of each byte, preserving row order."""
    stride = (width + 7) // 8
    data = b"".join(x.to_bytes(stride, "little") for x in rows)
    tables = tuple((bytes(1 << j) + b"\x01" * (1 << j)) * (128 >> j) for j in range(8))
    return tuple(int.from_bytes(data[j // 8::stride].translate(tables[j % 8]), "little")
                 for j in range(width))


class FixedSubset:
    """Repeated weights over a fixed eligible subset, with a small-pool fast path."""

    __slots__ = ("_rows", "_ids", "_width", "_spaced", "_units", "_board")

    def __init__(self, rows: Iterable[int], width: int, eligible: int | None = None):
        _natural(width, "width")
        rows = _masks(rows, width)
        if eligible is None:
            self._ids = range(len(rows))
            self._rows = rows
        else:
            if type(eligible) is not int or eligible < 0 or eligible.bit_length() > len(rows):
                raise ValueError("eligible must be a mask of existing rows")
            bits = eligible.to_bytes((len(rows) + 7) // 8, "little")
            self._ids = [i for i in range(len(rows)) if bits[i >> 3] & (1 << (i & 7))]
            self._rows = tuple(rows[i] for i in self._ids)
        self._width = width
        self._spaced = None
        self._units = 0
        self._board = None

    def topk(self, weights: Iterable[int], k: int, *, ties: bool = False):
        _natural(k, "k")
        if type(ties) is not bool:
            raise ValueError("ties must be Boolean")
        weights = tuple(weights)
        if len(weights) != self._width:
            raise ValueError("one integer weight per field is required")
        # A small dense pool can use byte digits when the score range fits.
        size = len(self._rows)
        if size <= 512:
            lo = hi = 0
            for w in weights:
                if type(w) is not int:
                    raise ValueError("weights must be integers")
                if w < 0:
                    lo += w
                else:
                    hi += w
            if not size or not k:
                return []
            if hi - lo < 256:
                if self._spaced is None:
                    self._spaced = _byte_columns(self._rows, self._width)
                    self._units = int.from_bytes(b"\x01" * size, "little")
                packed = sum(map(mul, weights, self._spaced)) - lo * self._units
                digits = packed.to_bytes(size, "little")
                value = max(digits)
                result = []
                target = min(size, k)
                while len(result) < target:
                    i = digits.find(value)
                    while i >= 0:
                        result.append((self._ids[i], value + lo))
                        if not ties and len(result) == target:
                            return result
                        i = digits.find(value, i + 1)
                    value -= 1
                return result
        if self._board is None:
            self._board = Records(size, _transpose(self._rows, self._width))
        result = self._board.weigh(weights).topk(k, ties=ties)
        return [(self._ids[i], score) for i, score in result]


def main() -> None:
    """Read one local JSON object, write one JSON result."""
    import json
    import sys
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or set(data) - {"rows", "weights", "k", "eligible", "ties"}:
            raise ValueError("expected rows, weights, k and optionally eligible and ties")
        rows, weights = data["rows"], data["weights"]
        if not isinstance(rows, list) or not isinstance(weights, list):
            raise ValueError("rows and weights must be lists")
        scores = Records.from_rows(rows, len(weights)).weigh(weights)
        result = scores.topk(data["k"], data.get("eligible"), ties=data.get("ties", False))
        print(json.dumps(result, separators=(",", ":")))
    except (KeyError, ValueError, TypeError) as exc:
        raise SystemExit(f"input error: {exc}") from None


if __name__ == "__main__":
    main()

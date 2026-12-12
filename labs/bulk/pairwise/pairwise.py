"""Exact pairwise Boolean counts for overlapping cohorts, using Python integers."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import sys
from typing import Iterable, Iterator, NamedTuple

_KNOWN = bytes.maketrans(b'0?', b'10')


def _codes(data: str | bytes, alphabet: bytes) -> bytes:
    if isinstance(data, str):
        data = data.encode('ascii')
    if not isinstance(data, bytes):
        raise TypeError('expected a string or bytes')
    if data.translate(None, alphabet):
        raise ValueError('invalid character in a Boolean column or membership vector')
    return data


def _bits(digits: bytes) -> int:
    return int(digits[::-1] or b'0', 2)


def membership(data: str | bytes) -> int:
    """Convert membership digits in record order to an integer, record 0 at bit 0."""
    return _bits(_codes(data, b'01'))


def _validate_mask(mask: int, n: int) -> None:
    if type(mask) is not int or mask < 0 or mask.bit_length() > n:
        raise ValueError('mask outside the record range')


@dataclass(frozen=True, slots=True)
class Column:
    """Known values and true values as masks over the same ordered records."""
    size: int
    known: int
    true: int

    def __post_init__(self) -> None:
        if type(self.size) is not int or self.size < 0:
            raise ValueError('size must be a nonnegative integer')
        _validate_mask(self.known, self.size)
        _validate_mask(self.true, self.size)
        if self.true & self.known != self.true:
            raise ValueError('true bits must be known')

    @classmethod
    def from_codes(cls, data: str | bytes) -> Column:
        """Read '1', '0' and '?' in input record order."""
        digits = _codes(data, b'01?')
        return cls(len(digits), _bits(digits.translate(_KNOWN)),
                   _bits(digits.replace(b'?', b'0')))

    @classmethod
    def from_values(cls, values: Iterable[bool | None]) -> Column:
        """Read ordinary True, False and None values without implicit coercions."""
        digits = bytearray()
        for value in values:
            if value is True:
                digits.extend(b'1')
            elif value is False:
                digits.extend(b'0')
            elif value is None:
                digits.extend(b'?')
            else:
                raise TypeError('expected True, False or None')
        return cls.from_codes(bytes(digits))


class Joint(NamedTuple):
    """Row-major counts, left and right both ordered true, false, unknown."""
    tt: int
    tf: int
    tu: int
    ft: int
    ff: int
    fu: int
    ut: int
    uf: int
    uu: int

    @property
    def wins(self) -> int:
        return self.tf

    @property
    def losses(self) -> int:
        return self.ft

    @property
    def ties(self) -> int:
        return self.tt + self.ff

    @property
    def matched(self) -> int:
        return self.tt + self.tf + self.ft + self.ff

    @property
    def left_only(self) -> int:
        return self.tu + self.fu

    @property
    def right_only(self) -> int:
        return self.ut + self.uf

    @property
    def unknown(self) -> int:
        """Records where either side is unknown, counting each record once."""
        return self.tu + self.fu + self.ut + self.uf + self.uu

    def transpose(self) -> Joint:
        return Joint(self.tt, self.ft, self.ut, self.tf, self.ff, self.uf,
                     self.tu, self.fu, self.uu)


class PairIndex:
    """Prepare cohort margins once. Results retain cohort order and duplicates."""
    __slots__ = ('_masks', '_sizes', '_columns', '_known', '_true')

    def __init__(self, columns: Iterable[Column], cohorts: Iterable[int]):
        source = tuple(columns)
        if not source:
            raise ValueError('at least one column is required')
        n = source[0].size
        if any(col.size != n for col in source):
            raise ValueError('columns have different lengths')
        masks = self._masks = tuple(cohorts)
        union = 0
        for mask in masks:
            _validate_mask(mask, n)
            union |= mask
        self._sizes = tuple(mask.bit_count() for mask in masks)
        self._columns = tuple((col.known & union, col.true & union) for col in source)

        def margins(bits):
            return tuple((bits & mask).bit_count() for mask in masks)

        cache = {union: self._sizes}
        for known, _ in self._columns:
            if known not in cache:
                cache[known] = margins(known)
        self._known = tuple(cache[k] for k, _ in self._columns)
        self._true = tuple(margins(t) for _, t in self._columns)

    def compare(self, left: int, right: int) -> tuple[Joint, ...]:
        """All cohorts for one ordered pair of zero-based column indices."""
        if (type(left) is not int or type(right) is not int or left < 0 or right < 0):
            raise IndexError('column index must be a nonnegative integer')
        lk, lt = self._columns[left]
        rk, rt = self._columns[right]
        lks, rks = self._known[left], self._known[right]
        lts, rts = self._true[left], self._true[right]
        masks, sizes = self._masks, self._sizes
        rows = []
        append = rows.append
        both = lk & rk
        tt_mask = lt & rt
        if lk == rk:
            for c, n, l, r, k in zip(masks, sizes, lts, rts, lks):
                tt = (tt_mask & c).bit_count()
                append(Joint(tt, l-tt, 0, r-tt, k-l-r+tt, 0, 0, 0, n-k))
        elif not both:
            for n, l, r, a, b in zip(sizes, lts, rts, lks, rks):
                append(Joint(0, 0, l, 0, 0, a-l, r, b-r, n-a-b))
        elif both == lk:
            right_on_left = rt & lk
            for c, n, l, r, a, b in zip(masks, sizes, lts, rts, lks, rks):
                tt = (tt_mask & c).bit_count()
                y = (right_on_left & c).bit_count()
                append(Joint(tt, l-tt, 0, y-tt, a-l-y+tt, 0, r-y, b-a-r+y, n-b))
        elif both == rk:
            left_on_right = lt & rk
            for c, n, l, r, a, b in zip(masks, sizes, lts, rts, lks, rks):
                tt = (tt_mask & c).bit_count()
                x = (left_on_right & c).bit_count()
                append(Joint(tt, x-tt, l-x, r-tt, b-x-r+tt, a-b-l+x, 0, 0, n-a))
        else:
            left_on_right = lt & rk
            right_on_left = rt & lk
            for c, n, l, r, a, b in zip(masks, sizes, lts, rts, lks, rks):
                tt = (tt_mask & c).bit_count()
                x = (left_on_right & c).bit_count()
                y = (right_on_left & c).bit_count()
                k = (both & c).bit_count()
                append(Joint(tt, x-tt, l-x, y-tt, k-x-y+tt, a-l-k+x,
                             r-y, b-r-k+y, n-a-b+k))
        return tuple(rows)

    def all_pairs(self) -> Iterator[tuple[int, int, tuple[Joint, ...]]]:
        """Yield i, j, cohort tables in ascending order with i < j."""
        for i, j in combinations(range(len(self._columns)), 2):
            yield i, j, self.compare(i, j)

    def grouped_pairs(self) -> Iterator[tuple[int, int, tuple[Joint, ...]]]:
        """Each i < j once, in blocks that share known-record masks.

        Across a repeated block, project each true mask onto the shared
        support once and retain the cohort counts for only that block.
        """
        groups = {}
        for i, (known, _) in enumerate(self._columns):
            groups.setdefault(known, []).append(i)
        if len(groups) == 1 or len(groups) == len(self._columns):
            yield from self.all_pairs()
            return
        for members in groups.values():
            for i, j in combinations(members, 2):
                yield i, j, self.compare(i, j)
        for (a, xs), (b, ys) in combinations(groups.items(), 2):
            common = a & b
            if not common or common == a or common == b or len(xs) == len(ys) == 1:
                for i in xs:
                    for j in ys:
                        x, y = (i, j) if i < j else (j, i)
                        yield x, y, self.compare(x, y)
                continue
            yield from self._block(common, xs, ys)

    def _block(self, common, xs, ys):
        masks = self._masks
        matched = tuple((common & c).bit_count() for c in masks)
        projected = {}
        for i in xs+ys:
            bits = self._columns[i][1] & common
            projected[i] = tuple((bits & c).bit_count() for c in masks)
        for i in xs:
            for j in ys:
                left, right = (i, j) if i < j else (j, i)
                tt_mask = self._columns[left][1] & self._columns[right][1]
                rows = []
                append = rows.append
                for c, n, l, r, a, b, x, y, k in zip(
                        masks, self._sizes, self._true[left], self._true[right],
                        self._known[left], self._known[right], projected[left],
                        projected[right], matched):
                    tt = (tt_mask & c).bit_count()
                    append(Joint(tt, x-tt, l-x, y-tt, k-x-y+tt, a-l-k+x,
                                 r-y, b-r-k+y, n-a-b+k))
                yield left, right, tuple(rows)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate name in JSON input')
    return result


def records(document, grouped=False):
    """Convert named input vectors to one ordinary dictionary per output row."""
    if not isinstance(document, dict) or document.keys() != {'columns', 'cohorts'}:
        raise ValueError('expected columns and cohorts')
    labels, groups = document['columns'], document['cohorts']
    if not isinstance(labels, dict) or not labels or not isinstance(groups, dict):
        raise ValueError('expected named column and cohort vectors')
    names = list(labels)
    columns = [Column.from_codes(s) for s in labels.values()]
    masks = [membership(s) for s in groups.values()]
    if any(len(s) != columns[0].size for s in groups.values()):
        raise ValueError('cohort and column lengths differ')
    index = PairIndex(columns, masks)
    stream = index.grouped_pairs() if grouped else index.all_pairs()
    for i, j, rows in stream:
        for group, row in zip(groups, rows):
            yield dict(left=names[i], right=names[j], cohort=group, **row._asdict(),
                       wins=row.wins, losses=row.losses, ties=row.ties,
                       matched=row.matched, unknown=row.unknown,
                       left_only=row.left_only, right_only=row.right_only)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', type=Path, help='JSON document, default stdin')
    parser.add_argument('--grouped', action='store_true', help='group pairs by known-record masks')
    args = parser.parse_args()
    try:
        source = args.file.read_text(encoding='utf-8') if args.file else sys.stdin.read()
        for row in records(json.loads(source, object_pairs_hook=_unique), args.grouped):
            print(json.dumps(row, separators=(',', ':')))
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

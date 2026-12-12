"""Prepared grouped counts and sums over half-open row ranges."""

from bisect import bisect_left
from types import MappingProxyType

if __package__:
    from .grouping import TooManyGroups
    from .rowfilter import _HASH_BITS, _key
else:
    from grouping import TooManyGroups
    from rowfilter import _HASH_BITS, _key


def _field(name):
    if type(name) is not str:
        raise TypeError("field names must be strings")
    if not name:
        raise ValueError("field names must be nonempty")


class RangeGroups:
    """Prepare one grouping column and an optional integer sum column.

    Supply an ordered iterable of plain dicts or mapping proxies. Only the
    selected columns are read. Each grouping key must have the same exact
    type, chosen from str, bool and int. Sums require exact int values.
    Pass nonempty string field names. Missing fields raise KeyError.

    Construction consumes the input once. Mutating a source row afterwards
    does not change the snapshot. len(index) gives the original row count.
    Build time and storage are linear in row count under ordinary hashing,
    counting integer operations at unit cost. Python integers retain their
    full precision, so larger values can cost more time and memory.

    A wide query visits the distinct keys, bisects their occurrence lists,
    and sorts the hits by first occurrence in the window. For a window
    shorter than the number of distinct keys, scan just those positions
    using stored keys and values. This costs one extra reference per sum
    row and keeps those original immutable integers alive. The index holds
    no row mappings. Repeated wide windows can amortize preparation quickly.
    """

    __slots__ = ("_groups", "_ids", "_values")

    def __init__(self, rows, group_by, sum_field=None):
        _field(group_by)
        if sum_field is not None:
            _field(sum_field)
        if isinstance(rows, (str, bytes, bytearray, dict, MappingProxyType)):
            raise TypeError("expected an iterable of rows")
        numbers = {}
        groups = []
        ids = []
        values = None if sum_field is None else []
        key_type = None
        for position, row in enumerate(rows):
            if type(row) is not dict and type(row) is not MappingProxyType:
                raise TypeError("each row must be a plain dict or mapping proxy")
            key = row[group_by]
            if key_type is None:
                key_type = type(key)
                if key_type is not bool and key_type is not int and key_type is not str:
                    raise TypeError("group keys must be bool, int or str")
            elif type(key) is not key_type:
                raise TypeError("group keys must have the same exact type")
            # Keep the original key for output. Build with collision-resistant
            # tokens for large integers, then use dense IDs in short windows.
            token = _key(key) if key_type is int and key.bit_length() >= _HASH_BITS else key
            number = numbers.get(token)
            if number is None:
                number = len(groups)
                numbers[token] = number
                groups.append((key, [], None if sum_field is None else [0]))
            _, positions, prefix = groups[number]
            positions.append(position)
            if prefix is not None:
                value = row[sum_field]
                if type(value) is not int:
                    raise TypeError("sum values must be exact integers")
                prefix.append(prefix[-1] + value)
                values.append(value)
            ids.append(number)
        self._groups = tuple(groups)
        self._ids = tuple(ids)
        self._values = None if values is None else tuple(values)

    def __len__(self):
        return len(self._ids)

    def _short_window(self, start, stop, max_groups, count_only):
        ids, groups = self._ids, self._groups
        values = None if count_only else self._values
        records = {}
        for i in range(start, stop):
            number = ids[i]
            record = records.get(number)
            if record is None:
                if max_groups is not None and len(records) >= max_groups:
                    raise TooManyGroups(f"group limit {max_groups} exceeded")
                record = {"key": groups[number][0], "count": 1}
                if values is not None:
                    record["sum"] = values[i]
                records[number] = record
            else:
                record["count"] += 1
                if values is not None:
                    record["sum"] += values[i]
        return list(records.values())

    def aggregate(self, start, stop, max_groups=None, *, count_only=False):
        """Count rows in [start, stop), with sums if prepared.

        Return fresh dicts containing key, count and optionally sum in order
        of first appearance within the window. Pass count_only=True to
        skip sums on a sum index. Require exact integer bounds
        with 0 <= start <= stop <= len(self). Pass a nonnegative integer cap
        or None. Exceeding the cap raises TooManyGroups. Invalid argument
        types raise TypeError and invalid bounds or limits raise ValueError.
        """
        if type(count_only) is not bool:
            raise TypeError("count_only must be a Boolean")
        if type(start) is not int or type(stop) is not int:
            raise TypeError("window bounds must be integers")
        if not 0 <= start <= stop <= len(self._ids):
            raise ValueError("window bounds must satisfy 0 <= start <= stop <= row count")
        if max_groups is not None:
            if type(max_groups) is not int:
                raise TypeError("group limit must be an integer or None")
            if max_groups < 0:
                raise ValueError("group limit must be nonnegative")
        if start == stop:
            return []

        groups = self._groups
        if stop - start < len(groups):
            return self._short_window(start, stop, max_groups, count_only)

        hits = []
        for key, positions, prefix in groups:
            # Groups are ordered by first global appearance.
            if positions[0] >= stop:
                break
            if positions[-1] < start:
                continue
            left = 0 if start <= positions[0] else bisect_left(positions, start)
            first = positions[left]
            if first >= stop:
                continue
            if max_groups is not None and len(hits) >= max_groups:
                raise TooManyGroups(f"group limit {max_groups} exceeded")
            right = (len(positions) if positions[-1] < stop
                     else bisect_left(positions, stop, left+1))
            record = {"key": key, "count": right-left}
            if not count_only and prefix is not None:
                record["sum"] = prefix[right] - prefix[left]
            hits.append((first, record))
        if start:
            # First positions are distinct, so records are never compared.
            hits.sort()
        return [record for _, record in hits]

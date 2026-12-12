"""Exact, first-seen grouped aggregation over prevalidated Cascade rows."""

if __package__:
    from .rowfilter import _HASH_BITS, _key
else:
    from rowfilter import _HASH_BITS, _key


class TooManyGroups(ValueError):
    """A matched row introduced a key beyond the configured group limit."""


def aggregate(rows, indices, group_by, sum_field, max_groups):
    """Count each matched index once, optionally summing its integer field.

    The caller checks that each column has one exact type across all rows.
    In particular Boolean and integer keys cannot mix in a grouping column.
    The index iterable is consumed once, stopping at the first excess key.
    """
    # Python's integer hashes repeat modulo a fixed prime. Preserve the
    # selected integer values while using RowFilter's byte keys internally.
    # The first large integer must be a miss. Activating conversion there
    # keeps bit-length checks out of repeated ordinary lookups.
    original = {}
    if sum_field is None:
        counts = {}
        lookup = counts.get
        for index in indices:
            key = rows[index][group_by]
            if original:
                key = _key(key)
            count = lookup(key)
            if count is None:
                if len(counts) >= max_groups:
                    raise TooManyGroups(f"group limit {max_groups} exceeded")
                if type(key) is int and key.bit_length() >= _HASH_BITS:
                    key = _key(key)
                if type(key) is bytes:
                    original[key] = rows[index][group_by]
                counts[key] = 1
            else:
                counts[key] = count + 1
        return [
            {"key": original[key] if type(key) is bytes else key, "count": count}
            for key, count in counts.items()
        ]

    # A hit updates two integers in place. Allocate the pair on first use
    # and build the public records only once, in dictionary insertion order.
    totals = {}
    lookup = totals.get
    for index in indices:
        row = rows[index]
        key = row[group_by]
        if original:
            key = _key(key)
        pair = lookup(key)
        if pair is None:
            if len(totals) >= max_groups:
                raise TooManyGroups(f"group limit {max_groups} exceeded")
            if type(key) is int and key.bit_length() >= _HASH_BITS:
                key = _key(key)
            if type(key) is bytes:
                original[key] = row[group_by]
            totals[key] = [1, row[sum_field]]
        else:
            pair[0] += 1
            pair[1] += row[sum_field]
    return [
        {"key": original[key] if type(key) is bytes else key, "count": count, "sum": total}
        for key, (count, total) in totals.items()
    ]

"""Exact, first-seen grouped aggregation over prevalidated Cascade rows."""


class TooManyGroups(ValueError):
    """A matched row introduced a key beyond the configured group limit."""


def aggregate(rows, indices, group_by, sum_field, max_groups):
    """Count each matched index once, optionally summing its integer field.

    The caller checks that each column has one exact type across all rows.
    In particular Boolean and integer keys cannot mix in a grouping column.
    The index iterable is consumed once, stopping at the first excess key.
    """
    if sum_field is None:
        counts = {}
        lookup = counts.get
        for index in indices:
            key = rows[index][group_by]
            count = lookup(key)
            if count is None:
                if len(counts) >= max_groups:
                    raise TooManyGroups(f"group limit {max_groups} exceeded")
                counts[key] = 1
            else:
                counts[key] = count + 1
        return [{"key": key, "count": count} for key, count in counts.items()]

    # A hit updates two integers in place. Allocate the pair on first use
    # and build the public records only once, in dictionary insertion order.
    totals = {}
    lookup = totals.get
    for index in indices:
        row = rows[index]
        key = row[group_by]
        pair = lookup(key)
        if pair is None:
            if len(totals) >= max_groups:
                raise TooManyGroups(f"group limit {max_groups} exceeded")
            totals[key] = [1, row[sum_field]]
        else:
            pair[0] += 1
            pair[1] += row[sum_field]
    return [
        {"key": key, "count": count, "sum": total}
        for key, (count, total) in totals.items()
    ]

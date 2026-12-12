"""Exact grouped integer sums on columnpack.Table and indexed.IndexedTable.

If x[i] = a + d*i, a block of k rows beginning at s contributes
k*(a+d*s) + d*k*(k-1)//2. For a periodic group column with period T,
copies of the same width-b block move by T rows, so their sums form an
arithmetic progression of step d*b*T. Sum full copies once and add the
partial final block. Different slots with the same label accumulate in
first-appearance order.

For an affine or constant integer metric this costs one operation per
encoded period slot, run or sparse exception, even for virtual tables.
If both descriptors are periodic, use the exact periodic kernel. Irregular
columns use a single pass over the two selected columns.
"""


if __package__:
    from .periodic import sum_periodic
else:
    from periodic import sum_periodic


def _add(result, label, value):
    if type(label) is not str:
        raise TypeError("sum_by requires string groups")
    result[label] = result.get(label, 0) + value


def _span(a, d, start, size):
    return size*(a+d*start) + d*(size*(size-1)//2)


def _segments(n, spec):
    """Yield only nonempty consecutive runs of a run or default column."""
    start = 0
    if spec[0] == 'r':
        for i in range(1, len(spec), 2):
            size = spec[i]
            yield spec[i+1], start, size
            start += size
    else:
        for i in range(2, len(spec), 2):
            pos = spec[i]
            if start < pos:
                yield spec[1], start, pos-start
            yield spec[i+1], pos, 1
            start = pos+1
        if start < n:
            yield spec[1], start, n-start


def sum_by(table, key, metric):
    """Return {string_group: integer_sum} ordered by first row in each group.

    The empty table has no fields and returns {}. Missing fields on a
    nonempty table raise KeyError. Non-string labels and non-integer metrics
    (including booleans) raise TypeError. Groups totaling zero are retained.
    """
    if type(key) is not str or type(metric) is not str:
        raise TypeError("sum_by requires string field names")
    n = table.n  # Virtual row counts can exceed the limit of len(table).
    if not n:
        return {}
    groups, values = table[key], table[metric]
    if groups.tag in ('+', 't', 'b') or values.tag in ('s', 'b'):
        raise TypeError("sum_by requires string groups and integer measures")
    result = {}
    spec = groups.spec
    if groups.tag == values.tag == 'p':
        return sum_periodic(n, spec[1], spec[2:], values.spec[1], values.spec[2:])
    if groups.tag == '=' or (groups.tag == 's' and spec[3] == 0):
        label = groups[0]
        if type(label) is not str:
            raise TypeError("sum_by requires string groups")
        return {label: values.sum_int()}
    if values.tag == '=' and type(values.spec[1]) is not int:
        raise TypeError("sum_by requires integer measures")
    if values.tag in ('+', '=') and groups.tag in ('p', 'r', 'm'):
        a = values.spec[1]
        d = values.spec[2] if values.tag == '+' else 0
        if groups.tag == 'p':
            b = spec[1]
            period = b*(len(spec)-2)
            cycles, tail = divmod(n, period)
            drift = d*b*period*(cycles*(cycles-1)//2)
            for i in range(len(spec)-2):
                start = i*b
                size = min(b, max(0, tail-start))
                total = cycles*_span(a, d, start, b) + drift
                if size:
                    total += _span(a, d, cycles*period+start, size)
                _add(result, spec[i+2], total)
        else:
            for label, start, size in _segments(n, spec):
                _add(result, label, _span(a, d, start, size))
    else:
        for label, amount in zip(groups, values):
            if type(label) is not str or type(amount) is not int:
                raise TypeError("sum_by requires string groups and integer measures")
            result[label] = result.get(label, 0) + amount
    return result

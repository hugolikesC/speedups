"""Share materialized views by a covered grid point and an exact union sweep."""

from html import escape


def _renderer(kind, data):
    if kind == "track":
        def vectors(lo, hi):
            x, y = data[lo]
            values = []
            for u, v in data[lo + 1:hi + 1]:
                values.append((u - x, v - y))
                x, y = u, v
            return tuple(values)
        return vectors

    if kind == "html":
        def lines(lo, hi):
            if hi == lo:
                return ()
            if hi == lo + 1:
                return (escape(data[lo]),)
            # This separator is absent from both ASCII and the HTML entities.
            return tuple(escape("\x80".join(data[lo:hi])).split("\x80"))
        return lines

    def intensities(lo, hi):
        return bytes([(77 * r + 150 * g + 29 * b) >> 8 for r, g, b in data[lo:hi]])
    return intensities


def _separate(ordered):
    end = 0
    for lo, hi in ordered:
        if lo < end:
            return False
        end = hi
    return True


def _shared(rows, render, mask):
    # Each distinct view keeps a reference to its group's two mutable fields.
    # A common endpoint suffices, since touching windows have no gap.
    groups = {}
    links = []
    for lo, hi in rows:
        pivot = lo | mask
        if pivot > hi:
            pivot = lo
        span = groups.get(pivot)
        if span is None:
            span = groups[pivot] = [lo, hi]
        else:
            if lo < span[0]:
                span[0] = lo
            if hi > span[1]:
                span[1] = hi
        links.append(span)

    # Sort by left edge, since a wide window can extend across many pivots.
    spans = sorted(groups.values())
    i = 0
    while i < len(spans):
        start, end = spans[i]
        j = i + 1
        while j < len(spans) and spans[j][0] < end:
            if spans[j][1] > end:
                end = spans[j][1]
            j += 1
        block = render(start, end)
        # Redirect every link for these groups to the completed union.
        for span in spans[i:j]:
            span[0] = start
            span[1] = block
        i = j

    return tuple([block[lo - start:hi - start]
                  for (lo, hi), (start, block) in zip(rows, links)])


def improved(payload):
    kind, data, requests = payload
    if not requests:
        return ()
    render = _renderer(kind, data)
    if len(requests) == 1:
        return (render(*requests[0]),)

    # Exact duplicate windows can share the entire immutable output.
    try:
        unique = dict.fromkeys(requests)
    except TypeError:
        requests = tuple((a, b) for a, b in requests)
        unique = dict.fromkeys(requests)
    rows = requests if len(unique) == len(requests) else tuple(unique)
    stride = (len(rows) + 15) // 16
    sample = sorted(rows[::stride])
    if _separate(sample) and (stride == 1 or _separate(sorted(rows))):
        # A sample alone cannot certify absence of overlap.
        views = tuple([render(lo, hi) for lo, hi in rows])
    else:
        widths = sorted(hi - lo for lo, hi in sample)
        width = widths[len(widths) // 2]
        mask = (1 << max(0, width.bit_length() - 1)) - 1
        views = _shared(rows, render, mask)
    if len(rows) == len(requests):
        return views
    unique.update(zip(rows, views))
    return tuple(map(unique.__getitem__, requests))

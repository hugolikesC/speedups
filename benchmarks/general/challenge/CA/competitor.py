"""Group immutable views in arrival order with a small set of open spans."""

from html import escape


def _renderer(kind, data):
    if kind == "track":
        def vectors(lo, hi):
            x, y = data[lo]
            out = []
            for u, v in data[lo + 1:hi + 1]:
                out.append((u - x, v - y))
                x, y = u, v
            return tuple(out)
        return vectors

    if kind == "html":
        def lines(lo, hi):
            if lo == hi:
                return ()
            if hi == lo + 1:
                return (escape(data[lo]),)
            # ASCII input and the replacement entities cannot contain U+0080.
            text = "\x80".join(data[lo:hi])
            return tuple(escape(text).split("\x80"))
        return lines

    def gray(lo, hi):
        return bytes([(77*r + 150*g + 29*b) >> 8 for r, g, b in data[lo:hi]])
    return gray


def _finish(span, make, requests, result):
    start, end, slots = span
    block = make(start, end)
    if len(slots) == 1:
        result[slots[0]] = block
    else:
        for i in slots:
            lo, hi = requests[i]
            result[i] = block[lo - start:hi - start]


def competitor(payload):
    kind, data, requests = payload
    make = _renderer(kind, data)
    result = [None] * len(requests)
    spans = []
    for i, (lo, hi) in enumerate(requests):
        for span in spans:
            if lo <= span[1] and hi >= span[0]:
                if lo < span[0]:
                    span[0] = lo
                if hi > span[1]:
                    span[1] = hi
                span[2].append(i)
                break
        else:
            if len(spans) == 8:
                if i == 8:
                    # Nine disjoint initial requests give no reuse signal.
                    return tuple(make(a, b) for a, b in requests)
                _finish(spans.pop(0), make, requests, result)
            spans.append([lo, hi, [i]])
    for span in spans:
        _finish(span, make, requests, result)
    return tuple(result)

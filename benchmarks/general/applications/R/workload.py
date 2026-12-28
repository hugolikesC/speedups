"""Locate complete title fields at both ends of a document archive page."""

from random import Random


_OPEN = b"<title>"
_CLOSE = b"</title>"
_EDGE = max(len(_OPEN), len(_CLOSE)) - 1


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    # An archive viewer starts at a saved byte position and pages forward.
    size = 32768
    stride = size - 256  # Keep a little context across page turns.
    begin = draw(size)
    end = begin + 4 * stride + size
    topics = ("Binding", "Cutting", "Folding", "Embossing", "Collating")
    stocks = ("vellum", "linen", "cotton", "matte", "gloss", "kraft")
    archive = bytearray(b"<collection>\n")
    number = 0
    while len(archive) < end:
        number += 1
        topic = topics[draw(len(topics))]
        stock = stocks[draw(len(stocks))]
        title = f"{topic} trials on {stock} stock - report {number}"
        archive.extend(f"<document><title>{title}</title>\n<body>\n".encode("ascii"))
        for run in range(1, 16 + draw(24)):
            line = (f"Trial {run} produced {100 + draw(900)} sheets. "
                    f"Margin {3 + draw(25)} mm, feed {10 + draw(90)} sheets per minute. "
                    f"Set aside {draw(10)} sheets for inspection.\n")
            archive.extend(line.encode("ascii"))
        archive.extend(b"</body></document>\n")
    pages = tuple(bytes(archive[i:i + size]) for i in range(begin, end - size + 1, stride))
    return {"First and last title spans in archive pages": pages}


def scan(data):
    """Report length, edge bytes, forward landmarks and backward landmarks."""
    start = data.find(_OPEN)
    stop = data.find(_CLOSE)
    last_start = data.rfind(_OPEN) if start >= 0 else -1
    last_stop = data.rfind(_CLOSE) if stop >= 0 else -1
    first_end = last_begin = -1
    if 0 <= start < last_stop:
        first_end = stop if start < stop else data.find(_CLOSE, start + len(_OPEN))
        last_begin = (last_start if last_start < last_stop
                      else data.rfind(_OPEN, 0, last_stop))
    return (len(data), data[:_EDGE], data[-_EDGE:],
            (start, stop, first_end), (last_stop, last_start, last_begin))


def _cross(border, cut, base, tag):
    # Search only starts strictly before the cut whose ends lie beyond it.
    n = len(tag)
    i = border.find(tag, max(0, cut - n + 1), cut + n - 1)
    return base + i if i >= 0 else -1


def _move(triple, n):
    return tuple(i + n if i >= 0 else -1 for i in triple)


def _first(a, b, c):
    return a if a >= 0 else b if b >= 0 else c


def _join(left, start, stop, right):
    """Combine landmarks in traversal order. Offsets already share an origin."""
    if left[0] >= 0:
        paired = _first(left[2], stop, right[1])
    elif start >= 0:
        paired = right[1]
    else:
        paired = right[2]
    return (_first(left[0], start, right[0]),
            _first(left[1], stop, right[1]), paired)


def merge(a, b):
    n, head, tail, front, back = a
    m, head2, tail2, front2, back2 = b
    border = tail + head2
    cut = len(tail)
    start = _cross(border, cut, n - cut, _OPEN)
    stop = _cross(border, cut, n - cut, _CLOSE)
    return (n + m, (head + head2)[:_EDGE], (tail + tail2)[-_EDGE:],
            _join(front, start, stop, _move(front2, n)),
            _join(_move(back2, n), stop, start, back))


class _Preview:
    __slots__ = ()

    def apply(self, data):
        # Native searches can stop near each end on the first page too.
        return scan(data)


def special():
    return _Preview()

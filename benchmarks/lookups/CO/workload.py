"""Recurring reports on the cheapest order recorded each day."""

from random import Random


_YEAR = 52 * 7
_PERIOD = 4 * 7
_CACHE_LIMIT = 128


def cases(seed):
    draw = Random(seed).random
    days = []
    for _ in range(6 + int(3 * draw())):
        # Two year-end sale Saturdays share the year's lowest price.
        sale = 299 + int(201 * draw())
        for day in range(_YEAR):
            days.append(sale if day in (355, 362) else 500 + int(2000 * draw()))

    n = len(days)
    # At rollover, the new period is empty. The last closed period and
    # trailing four weeks coincide, but both fields appear in the report.
    requests = [(), ((n, n), (n - _PERIOD, n), (n - 7, n), (n - 28, n))]
    for _ in range(72 + int(20 * draw())):
        close = n - _PERIOD * int(3 * draw())
        depth = 2 + int(2 * draw())
        short = tuple(w for w in (1, 7, 28, 91, 182) if draw() < 0.6)
        widths = short + (_YEAR, 2 * _YEAR)
        ends = range(close, close - depth * _YEAR, -_YEAR)
        requests.append(tuple((end - w, end) for end in ends for w in widths))
    return {"order-windows": (tuple(days), requests)}


class _Reports(dict):
    """Memoize individual windows so different report layouts share results."""

    def __init__(self, spec):
        super().__init__()
        self._days = spec

    def __missing__(self, window):
        left, right = window
        if left == right:
            result = (None, None)
        else:
            value = min(self._days[left:right])
            result = (value, self._days.index(value, left, right))
        if len(self) >= _CACHE_LIMIT:
            self.clear()
        self[window] = result
        return result

    def apply(self, request):
        return tuple(map(self.__getitem__, request))


def special(spec):
    return _Reports(spec)

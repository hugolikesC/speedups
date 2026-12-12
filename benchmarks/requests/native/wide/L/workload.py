"""A bike-share availability grid with conditional formatting and hourly uploads."""

from itertools import compress
from operator import itemgetter
from random import Random

_ROWS, _HOURS = 192, 24
_CELLS = _ROWS * _HOURS

# Slots 0..4 select docks, percentages, alerts, forecasts and released hour count.
# Both matrices store one contiguous column per hour.
_QC = 5
_SITE = _QC + _HOURS
_OBS = _SITE + 5 * _ROWS
_PLAN = _OBS + _CELLS

# Question offsets. Capacity and alert threshold occupy one row vector each.
_LIVE = 2 * _ROWS
_SRC = _LIVE + _HOURS
_VALUE = _SRC + _CELLS
_DISPLAY = _VALUE + _CELLS
_COUNT = _DISPLAY + _CELLS


def _compute(q, read, ask):
    if q < _ROWS:
        base = _SITE + 5 * q
        return max(0, read(base + 1) - read(base + 2)) if read(base) else 0
    if q < _LIVE:
        row = q - _ROWS
        if not read(2) or not (capacity := ask(row)):
            return None
        percent = read(_SITE + 5 * row + 3 + read(0))
        return (capacity * percent + 99) // 100
    if q < _SRC:
        hour = q - _LIVE
        return int(hour < read(4) and read(_QC + hour))

    j = (q - _SRC) % _CELLS
    hour, row = divmod(j, _ROWS)
    if q < _VALUE:
        if not ask(row):
            return None
        if ask(_LIVE + hour) and read(_OBS + j) is not None:
            return "live"
        if read(3) and read(_PLAN + j) is not None:
            return "plan"
        return None
    if q < _DISPLAY:
        source = ask(_SRC + j)
        if source is None:
            return None
        capacity = ask(row)
        bikes = min(capacity, read((_OBS if source == "live" else _PLAN) + j))
        return capacity - bikes if read(0) else bikes

    value = ask(_VALUE + j)
    if value is None:
        return "—" if ask(row) else "closed"
    minimum = ask(_ROWS + row)
    warning = "!" if minimum is not None and value < minimum else ""
    estimate = "~" if ask(_SRC + j) == "plan" else ""
    if read(1):
        capacity = ask(row)
        return f"{warning}{estimate}{(value * 100 + capacity // 2) // capacity}%"
    return f"{warning}{estimate}{value}"


def _column(rng, sizes, hour):
    # Opposite commuter peaks in residential and business districts.
    swing = max(0, 32 - 8 * abs(hour - 8)) - max(0, 32 - 8 * abs(hour - 18))
    for row, size in enumerate(sizes):
        pct = 50 + (swing if row // 6 % 2 else -swing) + rng.randint(-35, 35)
        yield None if rng.randrange(15) == 0 else min(size, max(0, size * pct // 100))


def _page(hour, first, *, review=False):
    height = 24 if review else 12
    start = hour // 8 * 8
    hours = range(start, start + 8)
    ids = [_LIVE + h for h in hours]
    for row in range(first, first + height):
        ids.append(row)
        if review:
            ids.append(_ROWS + row)
        ids.extend(_DISPLAY + h * _ROWS + row for h in hours)
    focus = hour * _ROWS + first
    ids.extend((_SRC + focus, _VALUE + focus, _DISPLAY + focus))
    return tuple(ids)


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)
    controls = [0, 0, 1, 1]
    data = controls + [0] + [0] * _HOURS
    sizes = [rng.randint(18, 72) for _ in range(_ROWS)]
    for size in sizes:
        data.extend((int(rng.randrange(30) != 0), size, rng.randrange(5),
                     rng.choice((10, 15, 20, 25)), rng.choice((10, 15, 20))))
    data.extend([None] * _CELLS)
    for hour in range(_HOURS):
        data.extend(_column(rng, sizes, hour))

    # The opening forecast overview renders one hour at a time, before uploads.
    frames = []
    for start in range(_DISPLAY, _COUNT, _ROWS):
        frames.append(({}, tuple(range(start, start + _ROWS))))

    for hour in range(_HOURS):
        first = hour % 8 * 24
        top = _page(hour, first)
        bottom = _page(hour, first + 12)
        upload = dict(enumerate(_column(rng, sizes, hour), _OBS + hour * _ROWS))
        upload[4] = hour + 1
        frames.append((upload, top if hour % 6 == 0 else ()))
        frames.append(({_QC + hour: 1}, top))

        target = min(hour + 1, _HOURS - 1)
        forecast = dict(enumerate(_column(rng, sizes, target), _PLAN + target * _ROWS))
        frames.append((forecast, bottom))
        site = _SITE + 5 * rng.randrange(first + 12, first + 24)
        edits = {site + 2: rng.randrange(11)}
        switch = hour % 6
        if switch < 4:
            controls[switch] ^= 1
            edits[switch] = controls[switch]
        elif switch == 4:
            edits[site] = 0
        else:
            edits[site + 3] = 30
        frames.append((edits, bottom))

    # Review all three shifts after quality control, in free-dock percentages.
    for hour in range(_HOURS):
        edits = {0: 1, 1: 1, 2: 1, 3: 1} if hour == 0 else {}
        frames.append((edits, _page(hour, hour % 8 * 24, review=True)))
    return {"bike-dock-heatmap": (tuple(data), _COUNT, _compute, frames)}


class _Grid:
    """Keep headers current and rebuild all three parts of a stale cell together."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.out = [None] * count
        self.dirty = bytearray(count)
        self.all_cells = bytearray([1]) * (3 * _CELLS)
        self.stripe = bytearray([1]) * (3 * _HOURS)
        self.column = bytearray([1]) * _ROWS
        self.labels = [tuple(f"{prefix}{n}{suffix}" for n in range(101))
                       for suffix in ("", "%") for prefix in ("", "!", "~", "!~")]
        for row in range(_ROWS):
            self._row(row)
        # None -> 0 or 1 marks every column dirty on first use.
        for hour in range(_HOURS):
            self._hour(hour)

    def _row(self, row):
        d, out = self.data, self.out
        b = _SITE + row * 5
        cap = max(0, d[b + 1] - d[b + 2]) if d[b] else 0
        low = (cap * d[b + 3 + d[0]] + 99) // 100 if cap and d[2] else None
        changed = out[row] != cap or out[_ROWS + row] != low
        out[row], out[_ROWS + row] = cap, low
        return changed

    def _hour(self, hour):
        live = int(hour < self.data[4] and self.data[_QC + hour])
        if self.out[_LIVE + hour] != live:
            self.out[_LIVE + hour] = live
            for plane in (_SRC, _VALUE, _DISPLAY):
                start = plane + hour * _ROWS
                self.dirty[start:start + _ROWS] = self.column

    def _cell(self, j):
        d, out = self.data, self.out
        hour, row = divmod(j, _ROWS)
        cap = out[row]
        source = value = None
        label = "closed"
        if cap:
            raw = d[_OBS + j] if out[_LIVE + hour] else None
            planned = raw is None
            if planned and d[3]:
                raw = d[_PLAN + j]
            if raw is None:
                label = "—"
            else:
                source = "plan" if planned else "live"
                bikes = min(cap, raw)
                value = cap - bikes if d[0] else bikes
                low = out[_ROWS + row]
                flags = 4 * d[1] + 2 * planned + (low is not None and value < low)
                n = (100 * value + cap // 2) // cap if d[1] else value
                label = self.labels[flags][n]
        out[_SRC + j], out[_VALUE + j], out[_DISPLAY + j] = source, value, label
        dirty = self.dirty
        dirty[_SRC + j] = dirty[_VALUE + j] = dirty[_DISPLAY + j] = 0

    def apply(self, edits, requests):
        d, dirty = self.data, self.dirty
        for i, v in edits.items():
            if d[i] == v:
                continue
            d[i] = v
            if i >= _OBS:
                j = (i - _OBS) % _CELLS
                dirty[_SRC + j] = dirty[_VALUE + j] = dirty[_DISPLAY + j] = 1
            elif i >= _SITE:
                row = (i - _SITE) // 5
                if self._row(row):
                    dirty[_SRC + row::_ROWS] = self.stripe
            elif i >= _QC:
                self._hour(i - _QC)
            elif i == 4:
                for hour in range(_HOURS):
                    self._hour(hour)
            else:
                if i in (0, 2):
                    for row in range(_ROWS):
                        self._row(row)
                dirty[_SRC:] = self.all_cells

        if not requests:
            return ()
        # Lazy selectors see each refresh clear all three flags, even on this page.
        for q in compress(requests, map(dirty.__getitem__, requests)):
            self._cell((q - _SRC) % _CELLS)
        if len(requests) == 1:
            return (self.out[requests[0]],)
        return itemgetter(*requests)(self.out)


def special(initial, count, compute):
    return _Grid(initial, count)

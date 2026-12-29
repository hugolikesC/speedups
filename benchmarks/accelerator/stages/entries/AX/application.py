"""Weekly calendar headings for local job start times."""

from datetime import date as _date


def label():
    return "Weekly headings for a work calendar"


def make(seed, n, k):
    if not n:
        return ()
    shift, start = divmod(seed - 1, 16384)
    first = _date(1990, 1, 1).toordinal() + start
    dates = tuple(_date.fromordinal(first + j).isoformat() for j in range(k))
    entries = []
    for i in range(n):
        # A step coprime to the seconds in a day keeps the clock slots distinct.
        slot = (9 * 3600 + shift + 11 * i) % 86400
        minutes, second = divmod(slot, 60)
        hour, minute = divmod(minutes, 60)
        entries.append(f"{dates[i % k]}T{hour:02d}:{minute:02d}:{second:02d}")
    return tuple(entries)


def prepare(item):
    return item[:10]


def _heading(monday):
    start = _date.fromordinal(monday)
    end = _date.fromordinal(monday + 6)
    year, week, _ = start.isocalendar()
    return f"{year:04d}-W{week:02d} ({start.isoformat()} to {end.isoformat()})"


def finish(value):
    day = _date.fromisoformat(value)
    return _heading(day.toordinal() - day.weekday())


def fast(items):
    by_day = {}
    by_week = {}
    parse = _date.fromisoformat
    result = []
    for item in items:
        stamp = item[:10]
        heading = by_day.get(stamp)
        if heading is None:
            day = parse(stamp)
            monday = day.toordinal() - day.weekday()
            heading = by_week.get(monday)
            if heading is None:
                heading = by_week[monday] = _heading(monday)
            by_day[stamp] = heading
        result.append(heading)
    return tuple(result)

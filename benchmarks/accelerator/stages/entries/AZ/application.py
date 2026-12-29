"""Printable calendar labels for work tickets booked in quarter-hour slots."""

from datetime import date as _date


_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def label():
    return "Work ticket labels with calendar week and time window"


def make(seed, n, k):
    if not n:
        return ()
    ticket_base, first_slot = divmod(seed - 1, 1_000_000)
    epoch = _date(2010, 1, 1).toordinal()
    slots = []
    for r in range(k):
        days, start = divmod(first_slot + r, 96)
        day = _date.fromordinal(epoch + days)
        ymd = (day.year * 100 + day.month) * 100 + day.day
        duration = 1 + (seed + 2 * r) % 9
        slots.append((ymd * 1000 + start * 10 + duration) * 10_000)
    return tuple(slots[i % k] + ticket_base + i + 1 for i in range(n))


def prepare(item):
    """Export the fixed-width ASCII booking code without the ticket number."""
    return b"%011d" % (item // 10_000)


def _heading(ymd):
    ym, day = divmod(ymd, 100)
    year, month = divmod(ym, 100)
    date = _date(year, month, day)
    week_year, week, weekday = date.isocalendar()
    return f"{week_year:04d}-W{week:02d} {_WEEKDAYS[weekday - 1]} {date.isoformat()} "


def _window(code):
    start, length = divmod(code, 10)
    end = start + length
    h1, q1 = divmod(start, 4)
    h2, q2 = divmod(end, 4)
    suffix = " (+1 day)" if end >= 96 else ""
    return f"{h1:02d}:{q1 * 15:02d}-{h2 % 24:02d}:{q2 * 15:02d}{suffix}"


def finish(value):
    """Format one booking code for a weekly dispatch board."""
    ymd, code = divmod(int(value), 1000)
    return _heading(ymd) + _window(code)


def fast(items):
    # A new booking may share its calendar date or its window with older ones.
    headings = {}
    windows = {}
    labels = {}
    result = []
    for item in items:
        booking = item // 10_000
        text = labels.get(booking)
        if text is None:
            ymd, code = divmod(booking, 1000)
            heading = headings.get(ymd)
            if heading is None:
                headings[ymd] = heading = _heading(ymd)
            window = windows.get(code)
            if window is None:
                windows[code] = window = _window(code)
            labels[booking] = text = heading + window
        result.append(text)
    return tuple(result)

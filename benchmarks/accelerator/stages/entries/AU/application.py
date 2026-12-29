"""Turn local work-order timestamps into Monday-to-Friday calendar labels."""

from datetime import date as _date


def label():
    return "Work calendar labels for incoming orders"


def make(seed, n, k):
    if not n:
        return ()
    phase, offset = divmod(seed - 1, 16384)
    start = _date(2000, 1, 7).toordinal() + offset
    orders = []
    for i in range(n):
        day = _date.fromordinal(start + i % k)
        seconds = (9 * 3600 + phase + 7 * i) % 86400
        hour, remainder = divmod(seconds, 3600)
        minute, second = divmod(remainder, 60)
        orders.append(f"{day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}")
    return tuple(orders)


def prepare(item):
    """Extract the calendar day as a Gregorian ordinal."""
    return _date.fromisoformat(item[:10]).toordinal()


def _week_label(week):
    start = 7 * week + 1
    monday = _date.fromordinal(start)
    friday = _date.fromordinal(start + 4)
    year, number, _ = monday.isocalendar()
    return f"{year:04d}-W{number:02d} ({monday.isoformat()} to {friday.isoformat()})"


def finish(value):
    """Saturday and Sunday orders go into the upcoming workweek."""
    return _week_label((value + 1) // 7)


def fast(items):
    by_day = {}
    by_week = {}
    parse = _date.fromisoformat
    labels = []
    for item in items:
        day = item[:10]
        text = by_day.get(day)
        if text is None:
            week = (parse(day).toordinal() + 1) // 7
            text = by_week.get(week)
            if text is None:
                text = _week_label(week)
                by_week[week] = text
            by_day[day] = text
        labels.append(text)
    return tuple(labels)

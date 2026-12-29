"""Build calendar labels for a workshop's twice-monthly order reviews."""

from datetime import date as _date


def label():
    return "Twice-monthly work order review calendar"


def make(seed, n, k):
    """Generate local submission times as decimal YYYYMMDDhhmmss integers."""
    if not n:
        return ()
    # The 14,610 possible starting dates span 2000 through 2039.
    clock, offset = divmod(seed - 1, 14_610)
    start = _date(2000, 1, 1).toordinal() + offset
    days = []
    for j in range(k):
        day = _date.fromordinal(start + j)
        code = day.year * 10000 + day.month * 100 + day.day
        days.append(code * 1_000_000)

    items = []
    for i in range(n):
        hour, rest = divmod((clock + 37 * i) % 86400, 3600)
        minute, second = divmod(rest, 60)
        items.append(days[i % k] + hour * 10000 + minute * 100 + second)
    return tuple(items)


def prepare(item):
    """The daily order register uses compact YYYYMMDD keys."""
    return str(item // 1_000_000)


def _review(year, month, later):
    if later:
        start = _date(year, month, 16)
        review = _date(year + month // 12, month % 12 + 1, 1)
    else:
        start = _date(year, month, 1)
        review = _date(year, month, 16)
    stop = review.toordinal()
    end = _date.fromordinal(stop - 1)
    weekday = review.weekday()
    if weekday >= 5:
        review = _date.fromordinal(stop + 7 - weekday)
        weekday = 0
    name = ("Mon", "Tue", "Wed", "Thu", "Fri")[weekday]
    return (f"{start.isoformat()} to {end.isoformat()}, "
            f"review {name} {review.isoformat()}")


def finish(value):
    """Review each half of the month on the first weekday after it closes."""
    return _review(int(value[:4]), int(value[4:6]), value[6:] >= "16")


def fast(items):
    labels = {}
    result = []
    for item in items:
        # Adding 34 puts days 1..15 in 35..49 and days 16..31 in 50..65.
        period = (item + 34_000_000) // 50_000_000
        text = labels.get(period)
        if text is None:
            year_month, later = divmod(period, 2)
            year, month = divmod(year_month, 100)
            text = _review(year, month, later)
            labels[period] = text
        result.append(text)
    return tuple(result)

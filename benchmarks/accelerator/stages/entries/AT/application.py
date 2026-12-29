"""Workday and ISO week labels for a print workshop's production calendar."""

from datetime import date as _date


_DAY = 86_400_000_000  # microseconds
_OPEN = 21_600_000_000  # 06:00 UTC
_EPOCH = 730120  # ordinal of 2000-01-01
_WEEKDAYS = ("", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def label():
    return "Print workshop workday and ISO week labels"


def make(seed, n, k):
    """Make distinct job timestamps in microseconds since 2000-01-01 UTC."""
    if not n:
        return ()
    first = seed % 10_000
    stride = 10 * (seed % 1000) + 1
    return tuple(
        ((first + stride * (i % k)) % 10_000) * _DAY
        + _OPEN + (seed + 600_000_001 * i) % _DAY
        for i in range(n)
    )


def prepare(item):
    """Find the Gregorian ordinal of the most recent workday opening."""
    return _EPOCH + (item - _OPEN) // _DAY


def finish(value):
    day = _date.fromordinal(value)
    iso_year, week, weekday = day.isocalendar()
    return (f"{_WEEKDAYS[weekday]} {day.day:02d} {_MONTHS[day.month]} "
            f"{day.year} ({iso_year}-W{week:02d})")


def fast(items):
    """Reuse complete labels and the numeric text shared by different dates."""
    if not items:
        return ()
    labels = {}
    years = {}
    digits = [None] * 54  # Day numbers and ISO weeks share the same padding.
    bias = _EPOCH * _DAY - _OPEN
    fromordinal = _date.fromordinal
    lookup = labels.get
    result = []
    append = result.append
    for item in items:
        ordinal = (item + bias) // _DAY
        text = lookup(ordinal)
        if text is None:
            day = fromordinal(ordinal)
            iso_year, week, weekday = day.isocalendar()
            number = day.day
            dd = digits[number]
            if dd is None:
                digits[number] = dd = f"{number:02d}"
            ww = digits[week]
            if ww is None:
                digits[week] = ww = f"{week:02d}"
            year = day.year
            yyyy = years.get(year)
            if yyyy is None:
                years[year] = yyyy = str(year)
            week_year = yyyy if iso_year == year else str(iso_year)
            text = f"{_WEEKDAYS[weekday]} {dd} {_MONTHS[day.month]} {yyyy} ({week_year}-W{ww})"
            labels[ordinal] = text
        append(text)
    return tuple(result)

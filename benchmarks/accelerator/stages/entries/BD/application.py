"""Season and performance date keys for a theatre programme archive."""

from datetime import date as _date


_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def label():
    return "Theatre programme sort keys by season and show date"


def make(seed, n, k):
    first = _date(1980, 1, 1).toordinal()
    span = _date(2020, 1, 1).toordinal() - first
    start = seed * 131
    accession = seed * 10007
    records = []
    for i in range(n):
        show = _date.fromordinal(first + (start + 7 * (i % k)) % span)
        stamp = f"{show.day:02d}{show.month:02d}{show.year:04d}"
        records.append(f"{stamp} scan-{(accession + i) % 10_000_000_000:010d}")
    return tuple(records)


def prepare(item):
    """Read the legacy numeric DDMMYYYY performance field."""
    return int(item[:8])


def finish(value):
    day_month, year = divmod(value, 10000)
    day, month = divmod(day_month, 100)
    show = _date(year, month, day)
    opening = year if month >= 9 else year - 1
    return f"{opening:04d}/{(opening + 1) % 100:02d} {show.isoformat()} {_DAYS[show.weekday()]}"


def fast(items):
    """Reuse whole labels and the parts common to one calendar month."""
    by_date = {}
    by_month = {}
    keys = []
    for item in items:
        stamp = item[:8]
        key = by_date.get(stamp)
        if key is None:
            month_year = stamp[2:]
            layout = by_month.get(month_year)
            if layout is None:
                mm, yyyy = month_year[:2], month_year[2:]
                month, year = int(mm), int(yyyy)
                opening = year if month >= 9 else year - 1
                prefix = f"{opening:04d}/{(opening + 1) % 100:02d} {yyyy}-{mm}-"
                # Convert a one-based day number into a zero-based weekday.
                offset = _date(year, month, 1).weekday() - 1
                layout = by_month[month_year] = (prefix, offset)
            prefix, offset = layout
            day = stamp[:2]
            weekday = _DAYS[(offset + int(day)) % 7]
            key = by_date[stamp] = f"{prefix}{day} {weekday}"
        keys.append(key)
    return tuple(keys)

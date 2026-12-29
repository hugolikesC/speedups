"""Group work orders under the ISO week of their scheduled local date."""

from datetime import date as _date


def label():
    return "Work calendar week labels for scheduled orders"


def make(seed, n, k):
    """Generate distinct orders scheduled across k successive civil dates."""
    if n == 0:
        return ()
    first = _date(1980 + seed % 20, 1 + (seed // 20) % 12, 1 + (seed // 240) % 28)
    start = first.toordinal()
    dates = tuple(_date.fromordinal(start + i).isoformat().encode("ascii")
                  for i in range(k))
    records = []
    for i in range(n):
        slot = (seed + 37 * i) % 48
        suffix = b"T%02d:%02d|WO-%d" % (slot // 2, 30 * (slot % 2), 10000 * seed + i)
        records.append(dates[i % k] + suffix)
    return tuple(records)


def prepare(item):
    """Extract the local calendar date from a work order."""
    return item[:10]


def finish(value):
    """Use the ISO week year, which may differ from the calendar year."""
    year, week, _ = _date.fromisoformat(value.decode("ascii")).isocalendar()
    return b"%04d-W%02d" % (year, week)


def fast(items):
    """Fill one Monday-to-Sunday span on the first visit to any of its days."""
    months = {}
    labels = []
    for item in items:
        month = item[:7]
        cells = months.get(month)
        if cells is None:
            # Six spare cells on either side let a week cross the month edge.
            cells = months[month] = [None] * 43
        day = (item[8] - 48) * 10 + (item[9] - 48)
        cell = day + 5
        label = cells[cell]
        if label is None:
            current = _date.fromisoformat(item[:10].decode("ascii"))
            year, week, weekday = current.isocalendar()
            label = b"%04d-W%02d" % (year, week)
            monday = cell + 1 - weekday
            cells[monday:monday + 7] = [label] * 7
        labels.append(label)
    return tuple(labels)

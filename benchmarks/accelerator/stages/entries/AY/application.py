"""Label each work order with the ISO week of its service date."""

from datetime import date


def label():
    return "Weekly work order labels from service dates"


def make(seed, n, k):
    if not n:
        return ()
    first_day = date(2000, 1, 1).toordinal() + (seed - 1) % 36525
    first_ticket = (seed - 1) * 10000 + 1
    dates = tuple(date.fromordinal(first_day + j).isoformat() for j in range(k))
    return tuple(
        f"{dates[i % k]}|WO-{first_ticket + i:014d}".encode("ascii")
        for i in range(n)
    )


def prepare(item):
    return item[:10].decode("ascii")


def finish(value):
    year, week, _ = date.fromisoformat(value).isocalendar()
    return f"{year:04d}-W{week:02d}"


def fast(items):
    by_day = {}
    by_week = {}
    parse = date.fromisoformat
    labels = []
    for item in items:
        stamp = item[:10]
        label_text = by_day.get(stamp)
        if label_text is None:
            day = parse(stamp.decode("ascii"))
            # Ordinal 1 was a Monday, so these groups never split an ISO week.
            monday_index = (day.toordinal() - 1) // 7
            label_text = by_week.get(monday_index)
            if label_text is None:
                year, week, _ = day.isocalendar()
                label_text = f"{year:04d}-W{week:02d}"
                by_week[monday_index] = label_text
            by_day[stamp] = label_text
        labels.append(label_text)
    return tuple(labels)

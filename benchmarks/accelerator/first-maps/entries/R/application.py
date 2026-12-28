"""Weekly capacity of a group of park courts with a shared maintenance break."""

_WEEKDAYS = (b"06:00-21:00", b"07:30-19:00", b"08:00-18:00",
             b"08:30-16:30", b"09:00-20:00", b"10:00-22:00")
_WEEKENDS = (b"-", b"07:00-12:30", b"08:00-16:00", b"09:00-17:00", b"10:00-18:00")
_DAYS = (b"Mo", b"Tu", b"We", b"Th", b"Fr", b"Sa", b"Su")
_DURATIONS = (30, 45, 60, 90)


def label():
    return "Weekly bookable sessions for park courts"


def unique(seed, n):
    """Produce independent facility records with standard opening schedules."""
    rows = []
    for i in range(n):
        code = seed + 101 * i
        q, courts = divmod(1009 * seed + 91733 * i, 12)
        q, duration = divmod(q, 4)
        q, weekday = divmod(q, 6)
        q, weekend = divmod(q, 5)
        q, quarters = divmod(q, 8)
        q, day = divmod(q, 7)
        if quarters:
            start = 300 + 30 * (q % 32)
            end = start + 15 * quarters
            pause = b"%02d:%02d-%02d:%02d" % (*divmod(start, 60), *divmod(end, 60))
            service = _DAYS[day]
        else:
            service = pause = b"-"
        rows.append(b"P%010d|%d|%d|%s|%s|%s|%s" % (
            code, courts + 1, _DURATIONS[duration], _WEEKDAYS[weekday],
            _WEEKENDS[weekend], service, pause))
    return tuple(rows)


def convert(item):
    """Count whole sessions on both sides of a weekly maintenance break."""
    code, courts, duration, weekday, weekend, day, pause = item.split(b"|")
    size = int(duration)
    spans = []
    for field in (weekday, weekend, pause):
        if field == b"-":
            spans.append((0, 0))
        else:
            start = int(field[:2]) * 60 + int(field[3:5])
            end = int(field[6:8]) * 60 + int(field[9:])
            spans.append((start, end))
    (a, b), (c, d), (lo, hi) = spans
    total = 5 * ((b - a) // size) + 2 * ((d - c) // size)
    if pause != b"-":
        start, end = (c, d) if day in (b"Sa", b"Su") else (a, b)
        total -= (end - start) // size
        total += max(0, min(end, lo) - start) // size
        total += max(0, end - max(start, hi)) // size
    return b"%s|%d" % (code, int(courts) * total)


def fast(items):
    """Share interval parsing and regular schedules within this call only."""
    n = len(items)
    if n < 3:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    sample = items[:16]
    grouped = 4 * len(set(sample)) <= 3 * len(sample)
    rows = dict.fromkeys(items) if grouped else items
    plans = {}
    spans = {b"-": (0, 0)}
    results = []

    def interval(field):
        span = spans.get(field)
        if span is None:
            start = int(field[:2]) * 60 + int(field[3:5])
            end = int(field[6:8]) * 60 + int(field[9:])
            spans[field] = span = (start, end)
        return span

    for item in rows:
        code, courts, duration, weekday, weekend, day, pause = item.split(b"|")
        key = (duration, weekday, weekend)
        plan = plans.get(key)
        if plan is None:
            size = int(duration)
            a, b = interval(weekday)
            c, d = interval(weekend)
            work = (b - a) // size
            rest = (d - c) // size
            plans[key] = plan = (size, 5 * work + 2 * rest, (a, b, work), (c, d, rest))
        size, total, regular, special = plan
        if pause != b"-":
            start, end, usual = special if day in (b"Sa", b"Su") else regular
            lo, hi = interval(pause)
            if lo < end and hi > start:
                total -= usual
                if lo > start:
                    total += (lo - start) // size
                if hi < end:
                    total += (end - hi) // size
        answer = b"%s|%d" % (code, int(courts) * total)
        if grouped:
            rows[item] = answer
        else:
            results.append(answer)
    if grouped:
        return tuple(map(rows.__getitem__, items))
    return tuple(results)

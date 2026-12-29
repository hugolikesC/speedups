"""Workshop calendar labels for orders filed by completion week."""

from datetime import date


def label():
    return "Workshop dates and ISO week filing labels"


def make(seed, n, k):
    if not n:
        return ()
    calendars = ("1111100", "0111110", "0011111", "1111000",
                 "1010100", "0000011", "1111110", "1111111")
    first = date(2024 + (seed - 1) % 12, 1, 1).toordinal()
    # Walk a 52-week release window, eight calendars and 20 durations.
    size = 364 * len(calendars) * 20
    tickets = []
    for residue in range(k):
        slot = (353 * (seed - 1) + 1481 * residue) % size
        plan, day = divmod(slot, 364)
        duration, schedule = divmod(plan, len(calendars))
        release = date.fromordinal(first + day).isoformat()
        tickets.append(f"{release}/{calendars[schedule]}/{duration + 1}")
    base = (seed - 1) * 8192
    return tuple(f"WO{base + i + 1:013d}|{tickets[i % k]}" for i in range(n))


def prepare(item):
    """Extract the ASCII calendar ticket from an order record."""
    return item.partition("|")[2].encode("ascii")


def _open_days(calendar, weekday):
    week = (calendar + calendar)[weekday:weekday + 7]
    return [i for i, flag in enumerate(week) if flag == "1"]


def _end_label(ordinal):
    last = date.fromordinal(ordinal)
    year, week, _ = last.isocalendar()
    return f" to {last.isoformat()} (ISO {year:04d}-W{week:02d})"


def finish(value):
    text, calendar, duration = value.decode("ascii").split("/")
    release = date.fromisoformat(text)
    days = _open_days(calendar, release.weekday())
    weeks, index = divmod(int(duration) - 1, len(days))
    origin = release.toordinal()
    start = date.fromordinal(origin + days[0])
    end = origin + weeks * 7 + days[index]
    return start.isoformat() + _end_label(end)


def fast(items):
    tickets = {}
    releases = {}
    schedules = {}
    starts = {}
    ends = {}
    output = []
    for item in items:
        # The ticket is already ASCII text before the printer encoding.
        key = item.partition("|")[2]
        result = tickets.get(key)
        if result is None:
            text, calendar, duration = key.split("/")
            anchor = releases.get(text)
            if anchor is None:
                release = date.fromisoformat(text)
                anchor = releases[text] = release.toordinal(), release.weekday()
            origin, weekday = anchor
            pattern = calendar, weekday
            days = schedules.get(pattern)
            if days is None:
                days = schedules[pattern] = _open_days(*pattern)

            if days[0] == 0:
                first = text
            else:
                start = origin + days[0]
                first = starts.get(start)
                if first is None:
                    first = starts[start] = date.fromordinal(start).isoformat()

            weeks, index = divmod(int(duration) - 1, len(days))
            end = origin + weeks * 7 + days[index]
            last = ends.get(end)
            if last is None:
                last = ends[end] = _end_label(end)
            result = tickets[key] = first + last
        output.append(result)
    return tuple(output)

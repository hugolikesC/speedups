"""Minutes until the next departure on a repeating weekly timetable."""

_MONDAY = 49  # ASCII digit 1


def label():
    return "Transit board waits for daytime and overnight routes"


def unique(seed, n):
    """Pair 128 weekly service patterns with 64 board refresh times."""
    def clock(minutes):
        return b"%02d:%02d" % divmod(minutes, 60)

    calendars = (b"12345", b"1234567", b"67", b"6", b"7", b"123456", b"1234", b"5")
    headways = (5, 6, 8, 10, 12, 15, 20, 30)
    plans = []
    for group, days in enumerate(calendars):
        for slot in range(16):
            first = 240 + 10 * slot + 5 * ((seed + group + slot) % 2)
            end = 1200 + 5 * ((seed + 7 * group + 11 * slot) % 73)
            gap = headways[(seed // 37 + 3 * group + slot) % len(headways)]
            plans.append(b"%s %s-%s/%02d" % (days, clock(first), clock(end), gap))

    stamps = []
    for tick in range(64):
        now = (37 * seed + tick * 10080 // 64) % 10080
        day, minute = divmod(now, 1440)
        stamps.append(b" %d@%s" % (day + 1, clock(minute)))

    # An odd stride visits every plan and time pair once modulo 8192.
    stride = 2 * ((71 * seed) % 4096) + 1
    pairs = ((97 * seed + stride * i) % 8192 for i in range(n))
    return tuple(plans[p // 64] + stamps[p % 64] for p in pairs)


def convert(item):
    """Consider each listed service day, including its after-midnight trips."""
    days, pattern, stamp = item.split()
    start, rest = pattern.split(b"-")
    end, interval = rest.split(b"/")
    day, time = stamp.split(b"@")
    first = 60 * int(start[:2]) + int(start[3:])
    span = 60 * int(end[:2]) + int(end[3:]) - first
    gap = int(interval)
    now = (int(day) - 1) * 1440 + 60 * int(time[:2]) + int(time[3:])
    best = 10080
    for digit in days:
        opening = (digit - _MONDAY) * 1440 + first
        elapsed = (now - opening) % 10080
        wait = (-elapsed) % gap
        if elapsed + wait > span:
            wait = 10080 - elapsed
        if wait < best:
            best = wait
    return best


def fast(items):
    """Share parsing and resolve each query against one service day."""
    if len(items) < 2:
        return tuple(map(convert, items))
    answers = dict.fromkeys(items)
    if len(answers) == 1:
        return (convert(items[0]),) * len(items)
    if len(answers) <= 4:
        for item in answers:
            answers[item] = convert(item)
        return tuple(map(answers.__getitem__, items))

    plans, stamps, calendars = {}, {}, {}
    for item in answers:
        plan, stamp = item.rsplit(b" ", 1)
        rule = plans.get(plan)
        if rule is None:
            days, window = plan.split()
            first = 60 * int(window[:2]) + int(window[3:5])
            span = 60 * int(window[6:8]) + int(window[9:11]) - first
            gap = int(window[12:])
            last = span - span % gap
            week = calendars.get(days)
            if week is None:
                # For each weekday, store activity and distance to the next opening.
                week = [None] * 7
                following = min(days) - _MONDAY + 7
                for d in range(6, -1, -1):
                    active = d + _MONDAY in days
                    week[d] = active, (following - d) * 1440
                    if active:
                        following = d
                calendars[days] = week
            rule = plans[plan] = first, last, gap, week

        instant = stamps.get(stamp)
        if instant is None:
            minute = 60 * int(stamp[2:4]) + int(stamp[5:])
            instant = stamps[stamp] = stamp[0] - _MONDAY, minute
        day, minute = instant
        first, last, gap, week = rule
        elapsed = minute - first
        if elapsed < 0:
            day -= 1  # Monday wraps to Sunday via index -1.
            elapsed += 1440
        active, following = week[day]
        if active and elapsed <= last:
            answers[item] = (-elapsed) % gap
        else:
            answers[item] = following - elapsed

    if len(answers) == len(items):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, items))

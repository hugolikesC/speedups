"""Convert local television listing starts to a recurring weekly guide grid."""

from datetime import date, timedelta
from random import Random


def label():
    return "Television guide start slots"


def _stamp(day, offset):
    """Encode a local schedule offset, carrying midnight into the date."""
    carry, seconds = divmod(offset, 86400)
    if carry:
        day = day + timedelta(days=carry)
    hour, rest = divmod(seconds, 3600)
    minute, second = divmod(rest, 60)
    return ((day.year * 10000 + day.month * 100 + day.day) * 1000000
            + hour * 10000 + minute * 100 + second)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    origin = date(2024 + draw(6), 1, 1) + timedelta(days=draw(365))
    durations = (1200, 1500, 1800, 1800, 1800, 2100, 2400)
    plans = [[durations[draw(len(durations))] for _ in range(31 + draw(9))]
             for _ in range(3)]
    adjustments = (-90, -60, -30, -15, 15, 30, 60, 90)
    ordinary = []
    for turn in range(22 + draw(7)):
        if turn:
            # One duration edit moves the remaining shows on both airings.
            plan = plans[draw(len(plans))]
            i = draw(2 * len(plan) // 3)
            delta = adjustments[draw(len(adjustments))]
            if plan[i] + delta < 600:
                delta = -delta
            plan[i] += delta
        items = []
        for plan in plans:
            for delay in (0, 3600):
                start = 5 * 3600 + delay
                items.append(_stamp(origin, start))
                for duration in plan:
                    start += duration
                    items.append(_stamp(origin, start))
        ordinary.append(((), tuple(items)))

    # Review successive weekly bulletins. Each incoming feed gets its own
    # channel-wide correction after the first preview of that week's starts.
    monday = origin - timedelta(days=origin.weekday())
    adverse = []
    for week in range(12 + draw(5)):
        first = monday + timedelta(weeks=week)
        starts = [5 * 3600 + hour * 3600 + draw(481) - 240 for hour in range(168)]
        shift = (30 + draw(151)) * (1 if draw(2) else -1)
        for correction in (0, shift):
            items = tuple(_stamp(first, start + correction) for start in starts)
            adverse.append(((), items))

    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}


def score(item):
    """Serial civil seconds since the beginning of Gregorian year 1."""
    day, clock = divmod(item, 1000000)
    year, month_day = divmod(day, 10000)
    month, number = divmod(month_day, 100)
    hour, minute_second = divmod(clock, 10000)
    minute, second = divmod(minute_second, 100)
    days = date(year, month, number).toordinal() - 1
    return days * 86400 + hour * 3600 + minute * 60 + second


def post(value):
    """Five-minute slot within the broadcast week starting Monday at 05:00."""
    return ((value - 5 * 3600) // 300) % 2016


def _layout(weekday):
    # Decimal HHMMSS divided by 500 leaves 20 indices per hour.
    slots = []
    for hour in range(24):
        first = ((24 * weekday + hour - 5) % 168) * 12
        slots.extend(range(first, first + 12))
        slots.extend((0,) * 8)  # Impossible minutes 60 through 99.
    return tuple(slots)


def special(payload):
    """Share calendar decoding by date and the complete display rule by weekday."""
    _, frames = payload
    weekdays = [None] * 7
    dates = {}
    midnight = 0
    layout = ()
    replies = []
    for _, items in frames:
        slots = []
        append = slots.append
        for stamp in items:
            clock = stamp - midnight
            if clock < 0 or clock >= 240000:
                day, clock = divmod(stamp, 1000000)
                midnight = stamp - clock
                layout = dates.get(day)
                if layout is None:
                    year, month_day = divmod(day, 10000)
                    weekday = date(year, month_day // 100, month_day % 100).weekday()
                    layout = weekdays[weekday]
                    if layout is None:
                        layout = weekdays[weekday] = _layout(weekday)
                    dates[day] = layout
            append(layout[clock // 500])
        replies.append(tuple(slots))
    return tuple(replies)
